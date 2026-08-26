"""Compact terminal scorecard (plain text, deterministic).

Leads with the recommendation and a per-category grade table, then the top
findings. Kept text-only (no colour codes) so it is testable and paste-safe.
"""

from __future__ import annotations

from quillscore.models import Report, Severity

_TOP_N = 8


def render_scorecard(report: Report) -> str:
    out: list[str] = []
    out.append(f"quillscore — {report.post_source}")
    rec = report.recommendation
    out.append(f"Recommendation: {rec.verdict if rec is not None else 'n/a (deterministic-only)'}")
    out.append("")

    if report.category_rollup:
        width = max(len(c) for c in report.category_rollup)
        out.append(f"{'category'.ljust(width)}  grade   E/W/I")
        for category in sorted(report.category_rollup):
            s = report.category_rollup[category]
            out.append(f"{category.ljust(width)}  {s.grade:<5}   {s.errors}/{s.warnings}/{s.infos}")
    else:
        out.append("(no categories evaluated)")

    findings = report.sorted_findings()
    out.append("")
    out.append(f"Findings: {len(findings)}")
    for finding in findings[:_TOP_N]:
        out.append(f"  [{finding.severity}] {finding.locator.label}: {finding.message}")
    if len(findings) > _TOP_N:
        out.append(f"  ... and {len(findings) - _TOP_N} more (see full report)")
    return "\n".join(out) + "\n"


def worst_gate_severity(report: Report, gate: Severity) -> bool:
    """True if any deterministic finding is at/above `gate` (for exit codes)."""
    from quillscore.models import SEVERITY_ORDER, Kind

    threshold = SEVERITY_ORDER[gate]
    return any(
        f.kind == Kind.DETERMINISTIC and SEVERITY_ORDER[f.severity] <= threshold
        for f in report.findings
    )
