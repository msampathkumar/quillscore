"""Tests for the structure & link hygiene check (S3)."""

from __future__ import annotations

from quillscore.checks import default_registry
from quillscore.checks.deterministic.structure import StructureCheck
from quillscore.models import CheckContext, Finding
from quillscore.parse import parse


def _run(md: str) -> list[Finding]:
    return StructureCheck().run(parse("p.md", md), CheckContext())


def test_unclosed_code_fence() -> None:
    findings = _run("# H\n\nintro text here\n\n```python\ncode()\n")
    assert any("Unclosed code fence" in f.message for f in findings)


def test_missing_image_alt() -> None:
    findings = _run("# H\n\n![](img.png)\n")
    assert any("missing alt" in f.message.lower() for f in findings)


def test_relative_link_flagged() -> None:
    findings = _run("# H\n\nSee [the guide](guide/intro.md) for more details here.\n")
    assert any("Relative" in f.message for f in findings)


def test_heading_level_jump() -> None:
    findings = _run("# Title\n\n### Deep\n\nsome body text here now.\n")
    assert any("jumps" in f.message for f in findings)


def test_clean_document_yields_nothing() -> None:
    md = "# Title\n\n## Section\n\n![diagram](img.png)\n\nSee [docs](https://x.example/a) here.\n"
    assert _run(md) == []


def test_default_registry_has_three_checks() -> None:
    ids = {c.id for c in default_registry().all()}
    assert ids == {"readability", "structure", "slop_rules"}
