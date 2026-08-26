"""Check registry and isolated execution.

Checks register here; the pipeline selects and runs them. Each check runs in
isolation: if one raises, it becomes a single `error` finding and the run
continues — one bad check never aborts the whole report.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from quillscore.models import Check, CheckContext, Finding, Locator, Post, Severity


class CheckRegistry:
    """An ordered, de-duplicated collection of checks keyed by stable id."""

    def __init__(self) -> None:
        self._checks: dict[str, Check] = {}

    def register(self, check: Check) -> None:
        if check.id in self._checks:
            raise ValueError(f"duplicate check id: {check.id!r}")
        self._checks[check.id] = check

    def all(self) -> list[Check]:
        return list(self._checks.values())

    def select(self, ids: Iterable[str] | None = None) -> list[Check]:
        """Return all checks, or just those whose ids are in `ids` (order preserved)."""
        if ids is None:
            return self.all()
        wanted = set(ids)
        return [c for c in self._checks.values() if c.id in wanted]


def run_checks(post: Post, checks: Sequence[Check], ctx: CheckContext) -> list[Finding]:
    """Run each check against `post`, isolating failures into `error` findings."""
    findings: list[Finding] = []
    for check in checks:
        try:
            findings.extend(check.run(post, ctx))
        except Exception as exc:  # noqa: BLE001 — isolation is the whole point
            findings.append(
                Finding(
                    check_id=check.id,
                    kind=check.kind,
                    category=check.category,
                    severity=Severity.ERROR,
                    locator=Locator(label=f"check {check.id}", path=post.source),
                    message=f"check errored: {exc!r}",
                )
            )
    return findings
