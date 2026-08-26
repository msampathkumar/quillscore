"""Machine-readable JSON renderer.

Uses the canonical form (findings sorted, volatile timestamp dropped) so JSON
output is stable and diffable, while still carrying full detail incl. line/col.
"""

from __future__ import annotations

from quillscore.models import Report, canonical_json


def render_json(report: Report) -> str:
    return canonical_json(report)
