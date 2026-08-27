"""End-to-end CLI tests for the bare `quillscore <target>` command."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from quillscore import __version__
from quillscore.cli import app

runner = CliRunner()
INPUTS = Path(__file__).parent / "fixtures" / "inputs"


def test_check_clean_exits_zero_markdown() -> None:
    result = runner.invoke(app, [str(INPUTS / "01-clean.md")])
    assert result.exit_code == 0
    assert "quillscore report" in result.stdout


def test_check_json_is_valid_array_with_schema_version() -> None:
    result = runner.invoke(app, [str(INPUTS / "02-slop.md"), "--format", "json"])
    assert result.exit_code in (0, 1)
    data = json.loads(result.stdout)
    assert isinstance(data, list) and data
    assert data[0]["schema_version"]


def test_check_writes_report_file(tmp_path: Path) -> None:
    out = tmp_path / "report.md"
    result = runner.invoke(app, [str(INPUTS / "02-slop.md"), "--report", str(out)])
    assert result.exit_code in (0, 1)
    assert out.exists()
    assert "quillscore report" in out.read_text(encoding="utf-8")


def test_fail_on_warning_returns_exit_1_for_slop() -> None:
    result = runner.invoke(app, [str(INPUTS / "02-slop.md"), "--fail-on", "warning"])
    assert result.exit_code == 1


def test_missing_input_exits_2() -> None:
    result = runner.invoke(app, ["no/such/file-xyzzy.md"])
    assert result.exit_code == 2


def test_show_lines_option_adds_line_refs() -> None:
    result = runner.invoke(app, [str(INPUTS / "02-slop.md"), "--show-lines"])
    assert "at: line" in result.stdout


def test_version_flag_prints_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_no_args_is_usage_error() -> None:
    # A bare call with no target is a usage error (missing required argument).
    result = runner.invoke(app, [])
    assert result.exit_code == 2
