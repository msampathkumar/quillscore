"""Tests for the deterministic AI-slop rules check (S3)."""

from __future__ import annotations

from quillscore.checks.deterministic.slop_rules import SlopRulesCheck
from quillscore.models import CheckContext, Finding
from quillscore.parse import parse


def _run(md: str) -> list[Finding]:
    return SlopRulesCheck().run(parse("p.md", md), CheckContext())


def test_flags_overused_word_with_suggestion() -> None:
    findings = _run("# H\n\nWe must delve into this robust tapestry of ideas here.\n")
    assert any("delve" in f.message for f in findings)
    assert all(f.category == "slop" for f in findings)
    assert all(f.suggestion for f in findings)


def test_weak_opener_flagged() -> None:
    findings = _run("# H\n\nCertainly, this is the correct approach to take.\n")
    assert any("weak opener" in f.message.lower() for f in findings)


def test_not_x_but_y_flagged() -> None:
    findings = _run("# H\n\nThis is not just a tool but a revolution in developer tooling.\n")
    assert any("not X but Y" in f.message for f in findings)


def test_clean_prose_yields_nothing() -> None:
    findings = _run("# H\n\nThis function returns the parsed configuration object.\n")
    assert findings == []


def test_locator_is_human_first() -> None:
    findings = _run("# Setup\n\nWe leverage the framework to configure the pipeline here.\n")
    loc = findings[0].locator
    assert loc.section == "Setup"
    assert loc.label.startswith("Section 'Setup'")
    assert loc.line is not None and loc.line >= 1
