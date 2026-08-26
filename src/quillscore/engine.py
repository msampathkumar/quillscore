"""The analysis engine: input text -> parsed Post -> checks -> Report.

Single entry point shared by the CLI and the tests, so there is exactly one
pipeline (no divergent second implementation).
"""

from __future__ import annotations

from collections.abc import Iterable

from quillscore import __version__
from quillscore.aggregate import build_report
from quillscore.checks import default_registry
from quillscore.models import CheckContext, Report, RunMeta
from quillscore.parse import parse
from quillscore.registry import CheckRegistry, run_checks


def analyze(
    source: str,
    raw: str,
    *,
    registry: CheckRegistry | None = None,
    checks: Iterable[str] | None = None,
    offline: bool = False,
) -> Report:
    """Run the deterministic pipeline over one document and return a Report."""
    registry = registry if registry is not None else default_registry()
    ctx = CheckContext(offline=offline, allow_network=not offline)
    post = parse(source, raw)
    selected = registry.select(checks) if checks is not None else registry.all()
    findings = run_checks(post, selected, ctx)
    run_meta = RunMeta(
        tool_version=__version__,
        content_hash=post.content_hash,
        offline=offline,
        checks_run=[c.id for c in selected],
    )
    return build_report(post.source, findings, run_meta)
