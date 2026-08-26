"""Configuration loading.

Small on purpose for now: defaults, optionally overlaid by a `quillscore.toml`
discovered by walking up from the target (or a `[tool.quillscore]` table in a
`pyproject.toml`). CLI flags override the file. Credentials are never read from
config — only from the ambient environment.
"""

from __future__ import annotations

import contextlib
import tomllib
from dataclasses import dataclass
from pathlib import Path

from quillscore.models import Severity


@dataclass
class Config:
    model: str = ""
    offline: bool = False
    audience: str = "developer"
    report_format: str = "markdown"
    gate_severity: Severity = Severity.ERROR
    disabled_checks: tuple[str, ...] = ()
    show_lines: bool = False


def _table_from(path: Path) -> dict[str, object] | None:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if path.name == "pyproject.toml":
        tool = data.get("tool")
        if isinstance(tool, dict):
            quill = tool.get("quillscore")
            if isinstance(quill, dict):
                return quill
        return None
    table = data.get("quillscore")
    if isinstance(table, dict):
        return table
    return data


def _discover(start: Path) -> Path | None:
    for directory in [start, *start.parents]:
        candidate = directory / "quillscore.toml"
        if candidate.is_file():
            return candidate
        pyproject = directory / "pyproject.toml"
        if pyproject.is_file() and _table_from(pyproject) is not None:
            return pyproject
    return None


def load_config(start: Path | None = None) -> Config:
    """Load config for a target location; returns defaults if no file is found."""
    base = (start or Path.cwd()).resolve()
    if base.is_file():
        base = base.parent
    path = _discover(base)
    config = Config()
    if path is None:
        return config
    table = _table_from(path) or {}
    return _apply(config, table)


def _apply(config: Config, table: dict[str, object]) -> Config:
    if isinstance(table.get("model"), str):
        config.model = table["model"]  # type: ignore[assignment]
    if isinstance(table.get("offline"), bool):
        config.offline = table["offline"]  # type: ignore[assignment]
    if isinstance(table.get("audience"), str):
        config.audience = table["audience"]  # type: ignore[assignment]
    if isinstance(table.get("report_format"), str):
        config.report_format = table["report_format"]  # type: ignore[assignment]
    if isinstance(table.get("show_lines"), bool):
        config.show_lines = table["show_lines"]  # type: ignore[assignment]

    gate = table.get("gate")
    if isinstance(gate, dict) and isinstance(gate.get("severity"), str):
        with contextlib.suppress(ValueError):
            config.gate_severity = Severity(gate["severity"])

    checks = table.get("checks")
    if isinstance(checks, dict) and isinstance(checks.get("disable"), list):
        config.disabled_checks = tuple(str(x) for x in checks["disable"])

    return config
