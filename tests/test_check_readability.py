"""Tests for the readability check (S3)."""

from __future__ import annotations

import pytest

from quillscore.checks.deterministic import readability as readability_mod
from quillscore.checks.deterministic.readability import ReadabilityCheck
from quillscore.models import CheckContext, Finding
from quillscore.parse import parse


def _run(md: str) -> list[Finding]:
    return ReadabilityCheck().run(parse("p.md", md), CheckContext())


def test_flags_hard_sentence_with_sentence_locator() -> None:
    hard = (
        "The comprehensive implementation subsequently necessitates a fundamentally "
        "sophisticated architectural reconfiguration that inevitably complicates "
        "maintainability considerations across heterogeneous distributed environments."
    )
    findings = _run(f"# H\n\n{hard}\n")
    assert findings, "expected a hard-sentence finding"
    assert findings[0].category == "readability"
    assert findings[0].locator.sentence == 1
    assert findings[0].suggestion


def test_short_clear_sentences_ignored() -> None:
    findings = _run("# H\n\nShort and clear. It works.\n")
    assert findings == []


def test_inline_code_is_quoted_but_not_graded() -> None:
    sentence = (
        "The parent application must never import a driver's external libraries "
        "(like `redis` or `diskcache`) directly, because that couples the core to one "
        "vendor and makes every future migration expensive, risky and slow for the whole team."
    )
    (finding,) = _run(f"# Drivers\n\n{sentence}")
    (without_code,) = _run(sentence.replace("`redis`", "").replace("`diskcache`", ""))
    assert finding.locator.excerpt == sentence
    assert finding.message == without_code.message
    assert finding.severity == without_code.severity


def test_inline_code_punctuation_does_not_split_or_shift_sentences() -> None:
    hard = (
        "`` `Done! Retry?` `` subsequently necessitates a fundamentally sophisticated "
        "architectural reconfiguration that inevitably complicates maintainability "
        "considerations across heterogeneous distributed environments."
    )
    (finding,) = _run(f"- See `first`. {hard} Short and clear.")
    assert finding.locator.sentence == 2
    assert finding.locator.excerpt == hard


def test_missing_textstat_emits_visible_skip_not_silent_pass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # When textstat is absent, the check must NOT return [] (which would read as
    # "your prose is fine"); it emits a single visible INFO with an install hint.
    monkeypatch.setattr(readability_mod, "_HAS_TEXTSTAT", False)
    findings = _run("# H\n\nShort and clear. It works.\n")
    assert len(findings) == 1
    assert findings[0].category == "readability"
    assert findings[0].severity.value == "info"
    assert "skipped" in findings[0].message.lower()
    assert "quillscore[readability]" in (findings[0].suggestion or "")
