"""Core data contracts for quillscore.

The `Finding` is the stable spine consumed by every renderer; `Report` is the
serialized public JSON envelope (stamped with `schema_version`). Reproducibility
is mechanical, not aspirational: `canonical_dict`/`canonical_json` sort findings
deterministically and drop volatile fields (run timestamp) so unchanged input
yields byte-identical output across machines. Human-first locators are primary;
line/column offsets are secondary metadata.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field

from quillscore import SCHEMA_VERSION

Confidence = Literal["low", "medium", "high"]
Verdict = Literal["GO-recommended", "NO-GO-recommended", "NEEDS-REVIEW"]


class Kind(StrEnum):
    """Whether a check is rule-based (gates) or model-based (annotates only)."""

    DETERMINISTIC = "deterministic"
    AI = "ai"


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


#: Sort/gate ordering: ERROR is most severe.
SEVERITY_ORDER: dict[Severity, int] = {
    Severity.ERROR: 0,
    Severity.WARNING: 1,
    Severity.INFO: 2,
}


class Locator(BaseModel):
    """Where a finding is, expressed human-first.

    `label` (e.g. "Section 'Install', paragraph 2, sentence 3") plus the quoted
    `excerpt` (the "before") are what humans read. `path`/`line`/`col` are
    machine-secondary — surfaced in JSON or with `--show-lines`, never the
    primary locator. Offsets are 1-based and counted in Unicode codepoints.
    """

    label: str
    section: str | None = None
    paragraph: int | None = None
    sentence: int | None = None
    excerpt: str | None = None
    # machine-secondary (never the primary locator)
    path: str = ""
    line: int | None = None
    col: int | None = None
    end_line: int | None = None
    end_col: int | None = None


class Evidence(BaseModel):
    """Support for a finding: a verbatim quote and/or a fetched source URL."""

    quote: str | None = None
    source_url: str | None = None
    note: str | None = None


class SpanFix(BaseModel):
    """A machine-applicable replacement, bound to the post's content hash.

    Never auto-applied. Application must refuse when `anchor_hash` no longer
    matches the current content, so a stale fix can never silently corrupt text.
    Offsets are codepoint indices into `Post.raw`.
    """

    start: int
    end: int
    replacement: str
    anchor_hash: str


class MediaRef(BaseModel):
    kind: Literal["image", "video"]
    url: str
    alt: str | None = None
    caption: str | None = None
    locator: Locator | None = None


class LinkRef(BaseModel):
    url: str
    text: str | None = None
    locator: Locator | None = None


class Finding(BaseModel):
    """A single issue emitted by a check — the stable output contract."""

    check_id: str
    kind: Kind
    category: str
    severity: Severity
    locator: Locator
    message: str  # the "why", short
    suggestion: str | None = None  # the concrete "after" (human-facing)
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: Confidence | None = None  # AI only; from self-consistency
    suggested_fix: SpanFix | None = None  # never auto-applied
    sources: list[str] = Field(default_factory=list)  # fetched URLs (fact-check)
    model_id: str | None = None  # AI only
    prompt_version: str | None = None  # AI only

    def sort_key(self) -> tuple[str, int, int, int, str, str]:
        """Deterministic ordering key (independent of check execution order)."""
        loc = self.locator
        return (
            loc.path,
            loc.line if loc.line is not None else 0,
            loc.col if loc.col is not None else 0,
            SEVERITY_ORDER[self.severity],
            self.check_id,
            self.message,
        )


class Caveat(BaseModel):
    text: str
    finding_ids: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    """Advisory fitness signal — never a bare verdict; a human decides."""

    verdict: Verdict
    advisory: bool = True
    caveats: list[Caveat] = Field(default_factory=list)
    confidence: Confidence = "low"


class CategoryScore(BaseModel):
    category: str
    grade: str
    errors: int = 0
    warnings: int = 0
    infos: int = 0


class RunMeta(BaseModel):
    """Run provenance. `timestamp` is volatile and excluded from canonical form."""

    tool_version: str
    schema_version: str = SCHEMA_VERSION
    model_id: str | None = None
    prompt_versions: dict[str, str] = Field(default_factory=dict)
    checks_run: list[str] = Field(default_factory=list)
    checks_skipped: dict[str, str] = Field(default_factory=dict)  # id -> reason
    offline: bool = False
    content_hash: str = ""
    timestamp: str = ""  # volatile — dropped by canonical_dict


class ProseBlock(BaseModel):
    """One prose unit (paragraph, heading, or list item) with its human coordinates.

    Inline code and link/image URLs are stripped from `text`; the nearest heading
    is `section`. `line` is the 1-based start line in `Post.raw`. These fields are
    what let a finding say "Section 'Install', paragraph 2" instead of "L42:C7".
    """

    text: str
    kind: Literal["paragraph", "heading", "list_item"]
    section: str | None = None
    paragraph: int = 0  # 1-based prose-paragraph index; 0 for headings
    line: int = 1  # 1-based start line in Post.raw
    # (prose, following code span) pairs for quoting blocks that contain inline code.
    inline_parts: list[tuple[str, str]] = Field(default_factory=list, exclude=True)


class Post(BaseModel):
    """A parsed unit of analysis. Parsed once; every check consumes the same Post."""

    source: str
    raw: str
    prose: str = ""
    offset_map: list[tuple[int, int]] = Field(default_factory=list)
    frontmatter: dict[str, object] = Field(default_factory=dict)
    media: list[MediaRef] = Field(default_factory=list)
    links: list[LinkRef] = Field(default_factory=list)
    blocks: list[ProseBlock] = Field(default_factory=list)
    content_hash: str = ""

    @staticmethod
    def compute_hash(raw: str) -> str:
        """Stable content hash of the raw text (sha256 of UTF-8 bytes)."""
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class Report(BaseModel):
    """The serialized public envelope. `schema_version` guards downstream JSON."""

    schema_version: str = SCHEMA_VERSION
    post_source: str
    findings: list[Finding] = Field(default_factory=list)
    category_rollup: dict[str, CategoryScore] = Field(default_factory=dict)
    recommendation: Recommendation | None = None
    run_meta: RunMeta

    def sorted_findings(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: f.sort_key())


# --- Canonical serialization (mechanical reproducibility) --------------------

#: run_meta fields excluded from the canonical form because they vary per run.
VOLATILE_RUNMETA_FIELDS: frozenset[str] = frozenset({"timestamp"})


def canonical_dict(report: Report) -> dict[str, object]:
    """A reproducible dict view: findings sorted, volatile fields removed.

    Two reports that differ only in run timestamp (or finding order) produce an
    identical `canonical_dict`, which is what makes goldens byte-stable.
    """
    data: dict[str, object] = report.model_dump(mode="json")
    data["findings"] = [f.model_dump(mode="json") for f in report.sorted_findings()]
    run_meta = data.get("run_meta")
    if isinstance(run_meta, dict):
        for field in VOLATILE_RUNMETA_FIELDS:
            run_meta.pop(field, None)
    return data


def canonical_json(report: Report) -> str:
    """Deterministic JSON: sorted keys, stable indentation, no volatile fields."""
    return json.dumps(canonical_dict(report), sort_keys=True, ensure_ascii=False, indent=2)


# --- Codepoint offset helpers ------------------------------------------------


def line_col_from_offset(text: str, offset: int) -> tuple[int, int]:
    """Return 1-based (line, column) for a codepoint `offset` into `text`.

    Python string indices are Unicode codepoints, so this is codepoint-correct
    for multibyte content (emoji, em-dashes) — the exact content slop rules
    target. `offset` is clamped to ``[0, len(text)]``.
    """
    if offset < 0:
        raise ValueError("offset must be >= 0")
    offset = min(offset, len(text))
    prefix = text[:offset]
    line = prefix.count("\n") + 1
    col = offset - (prefix.rfind("\n") + 1) + 1
    return line, col


# --- Check protocol (implemented by the registry) ----------------------------


@dataclass
class CheckContext:
    """Runtime context handed to each check. May be extended later (model client,
    HTTP client, config); kept minimal here so the core stays self-contained.
    """

    offline: bool = False
    allow_network: bool = False


@runtime_checkable
class Check(Protocol):
    """Contract every check implements. Deterministic checks may gate; AI checks
    only annotate. A check that cannot be satisfied returns a `skipped` finding
    rather than raising.
    """

    id: str
    category: str
    kind: Kind
    check_version: str
    needs_network: bool
    needs_secrets: bool
    weight: float
    depends_on: tuple[str, ...]

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]: ...
