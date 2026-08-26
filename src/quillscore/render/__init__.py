"""Report renderers: human-first Markdown, terminal scorecard, machine JSON."""

from __future__ import annotations

from quillscore.render.json_out import render_json
from quillscore.render.markdown import render_markdown
from quillscore.render.scorecard import render_scorecard

__all__ = ["render_json", "render_markdown", "render_scorecard"]
