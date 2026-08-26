"""Human-first Markdown renderer.

Findings are grouped by category and presented as
location -> why -> before -> after. Line/column are shown only when
`show_lines=True`. Output is deterministic (sorted, no timestamps) so it is safe
to use as a golden fixture.
"""

from __future__ import annotations

from quillscore.models import Report, Severity


def _counts(report: Report) -> tuple[int, int, int]:
    errors = sum(1 for f in report.findings if f.severity == Severity.ERROR)
    warnings = sum(1 for f in report.findings if f.severity == Severity.WARNING)
    infos = sum(1 for f in report.findings if f.severity == Severity.INFO)
    return errors, warnings, infos


def render_markdown(report: Report, *, show_lines: bool = False) -> str:
    errors, warnings, infos = _counts(report)
    out: list[str] = []
    out.append(f"# quillscore report — {report.post_source}")
    out.append("")
    out.append(
        f"**{len(report.findings)} findings** — {errors} error, {warnings} warning, {infos} info."
    )
    rec = report.recommendation
    verdict = rec.verdict if rec is not None else "n/a (deterministic-only run)"
    out.append("")
    out.append(f"**Recommendation:** {verdict}")

    out.append("")
    out.append("## Scorecard")
    if report.category_rollup:
        for category in sorted(report.category_rollup):
            score = report.category_rollup[category]
            out.append(
                f"- **{category}** — grade {score.grade} "
                f"({score.errors}E / {score.warnings}W / {score.infos}I)"
            )
    else:
        out.append("- (no categories evaluated)")

    out.append("")
    out.append("## Findings")
    findings = report.sorted_findings()
    if not findings:
        out.append("")
        out.append("_No findings. Looks clean._")
        return "\n".join(out) + "\n"

    for category in sorted({f.category for f in findings}):
        out.append("")
        out.append(f"### {category}")
        for finding in (f for f in findings if f.category == category):
            loc = finding.locator
            out.append(f"- **{finding.severity}** · {loc.label}")
            out.append(f"  - why: {finding.message}")
            if loc.excerpt:
                out.append(f'  - before: "{loc.excerpt}"')
            if finding.suggestion:
                out.append(f"  - after: {finding.suggestion}")
            if show_lines and loc.line is not None:
                where = f"line {loc.line}"
                if loc.col is not None:
                    where += f", col {loc.col}"
                out.append(f"  - at: {where}")

    return "\n".join(out) + "\n"
