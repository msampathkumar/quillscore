"""Aggregate findings into a Report: per-category rollup + envelope.

The rollup is a convenience summary (counts + a coarse grade) that sits *beside*
the findings — it never replaces or hides them. Findings are stored as produced;
`Report.sorted_findings()` / `canonical_json` impose the deterministic order.
"""

from __future__ import annotations

from collections.abc import Sequence

from quillscore.models import (
    CategoryScore,
    Finding,
    Recommendation,
    Report,
    RunMeta,
    Severity,
)


def category_rollup(findings: Sequence[Finding]) -> dict[str, CategoryScore]:
    """Count findings per category and assign each category a coarse grade."""
    rollup: dict[str, CategoryScore] = {}
    for finding in findings:
        score = rollup.setdefault(
            finding.category, CategoryScore(category=finding.category, grade="A")
        )
        if finding.severity == Severity.ERROR:
            score.errors += 1
        elif finding.severity == Severity.WARNING:
            score.warnings += 1
        else:
            score.infos += 1
    for score in rollup.values():
        score.grade = _grade(score)
    return rollup


def _grade(score: CategoryScore) -> str:
    if score.errors:
        return "F" if score.errors > 3 else "D"
    if score.warnings > 5:
        return "C"
    if score.warnings:
        return "B"
    return "A"


def build_report(
    post_source: str,
    findings: Sequence[Finding],
    run_meta: RunMeta,
    recommendation: Recommendation | None = None,
) -> Report:
    """Assemble a `Report` from findings + run metadata (recommendation is AI-only)."""
    return Report(
        post_source=post_source,
        findings=list(findings),
        category_rollup=category_rollup(findings),
        recommendation=recommendation,
        run_meta=run_meta,
    )
