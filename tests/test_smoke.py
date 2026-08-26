"""Smoke tests: package imports and CLI wiring."""

from __future__ import annotations

from typer.testing import CliRunner

from quillscore import SCHEMA_VERSION, __version__
from quillscore.cli import app

runner = CliRunner()


def test_version_is_nonempty_str() -> None:
    assert isinstance(__version__, str)
    assert __version__


def test_schema_version_is_nonempty_str() -> None:
    assert isinstance(SCHEMA_VERSION, str)
    assert SCHEMA_VERSION


def test_cli_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_cli_check_missing_input_exits_2() -> None:
    result = runner.invoke(app, ["check", "no/such/post-xyzzy.md"])
    assert result.exit_code == 2
