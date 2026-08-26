"""Tests for the core data contracts and canonical serialization (S1b)."""

from __future__ import annotations

import json

from quillscore import SCHEMA_VERSION
from quillscore.models import (
    Finding,
    Kind,
    Locator,
    Post,
    Recommendation,
    Report,
    RunMeta,
    Severity,
    canonical_dict,
    canonical_json,
    line_col_from_offset,
)


def _finding(check_id: str, path: str, line: int, col: int, sev: Severity) -> Finding:
    return Finding(
        check_id=check_id,
        kind=Kind.DETERMINISTIC,
        category="readability",
        severity=sev,
        locator=Locator(label=f"{path}:{line}", path=path, line=line, col=col),
        message=f"issue from {check_id}",
    )


def _report(findings: list[Finding], timestamp: str) -> Report:
    return Report(
        post_source="post.md",
        findings=findings,
        run_meta=RunMeta(
            tool_version="0.0.1.dev0",
            content_hash="abc123",
            timestamp=timestamp,
        ),
    )


# --- content hash ------------------------------------------------------------


def test_compute_hash_is_stable_and_content_sensitive() -> None:
    assert Post.compute_hash("hello") == Post.compute_hash("hello")
    assert Post.compute_hash("hello") != Post.compute_hash("hello ")


# --- codepoint offset helper -------------------------------------------------


def test_line_col_first_char() -> None:
    assert line_col_from_offset("hello", 0) == (1, 1)


def test_line_col_after_newline() -> None:
    # "a\nbc" -> offset 3 is 'c' on line 2, col 2
    assert line_col_from_offset("a\nbc", 3) == (2, 2)


def test_line_col_is_codepoint_correct_for_multibyte() -> None:
    # Emoji and em-dash are single codepoints in Python strings.
    text = "a\N{GRINNING FACE}\nb\N{EM DASH}c"  # "a😀\nb—c"
    # index of 'c' is 4 (a,😀,\n,b,—,c) -> offset 5
    assert text[5] == "c"
    assert line_col_from_offset(text, 5) == (2, 3)


def test_line_col_clamps_and_rejects_negative() -> None:
    assert line_col_from_offset("ab", 999) == (1, 3)
    try:
        line_col_from_offset("ab", -1)
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ValueError for negative offset")


# --- deterministic ordering --------------------------------------------------


def test_sorted_findings_is_deterministic_regardless_of_input_order() -> None:
    a = _finding("a-check", "post.md", 10, 1, Severity.WARNING)
    b = _finding("b-check", "post.md", 2, 5, Severity.ERROR)
    c = _finding("c-check", "post.md", 2, 1, Severity.INFO)
    order1 = _report([a, b, c], "t1").sorted_findings()
    order2 = _report([c, b, a], "t2").sorted_findings()
    assert [f.check_id for f in order1] == [f.check_id for f in order2]
    # sorted by (path, line, col): c (2,1) then b (2,5) then a (10,1)
    assert [f.check_id for f in order1] == ["c-check", "b-check", "a-check"]


# --- canonical serialization -------------------------------------------------


def test_canonical_excludes_volatile_timestamp() -> None:
    findings = [_finding("a-check", "post.md", 1, 1, Severity.WARNING)]
    r1 = _report(list(findings), "2026-01-01T00:00:00Z")
    r2 = _report(list(findings), "2026-12-31T23:59:59Z")
    assert canonical_json(r1) == canonical_json(r2)
    run_meta = canonical_dict(r1)["run_meta"]
    assert isinstance(run_meta, dict)
    assert "timestamp" not in run_meta


def test_canonical_is_order_independent_and_byte_stable() -> None:
    a = _finding("a-check", "post.md", 10, 1, Severity.WARNING)
    b = _finding("b-check", "post.md", 2, 5, Severity.ERROR)
    r1 = _report([a, b], "t1")
    r2 = _report([b, a], "t2")
    assert canonical_json(r1) == canonical_json(r2)


def test_canonical_json_is_valid_and_carries_schema_version() -> None:
    r = _report([_finding("a-check", "post.md", 1, 1, Severity.INFO)], "t1")
    parsed = json.loads(canonical_json(r))
    assert parsed["schema_version"] == SCHEMA_VERSION
    assert parsed["run_meta"]["schema_version"] == SCHEMA_VERSION


# --- recommendation contract -------------------------------------------------


def test_recommendation_is_advisory_by_default() -> None:
    rec = Recommendation(verdict="NEEDS-REVIEW")
    assert rec.advisory is True
    assert rec.confidence == "low"
