"""quillscore command-line entry point.

`quillscore <target>` runs the deterministic pipeline over a file, directory, or
glob and writes a human-first report. Exit codes: 0 = clean (no gating findings),
1 = gating findings present, 2 = usage / input error.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from quillscore import __version__
from quillscore.config import load_config
from quillscore.engine import analyze
from quillscore.errors import InputError
from quillscore.loader import load
from quillscore.models import Report, Severity
from quillscore.render import render_json, render_markdown, render_scorecard
from quillscore.render.scorecard import worst_gate_severity


class OutputFormat(StrEnum):
    markdown = "markdown"
    scorecard = "scorecard"
    json = "json"


class GateLevel(StrEnum):
    error = "error"
    warning = "warning"
    info = "info"


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


# Single-command app: with exactly one `@app.command()` and no other commands,
# Typer invokes it without requiring the command name, so the CLI is
# `quillscore <target>` (no `check` subcommand).
app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Grade the quality of developer content (deterministic + AI passes).",
)


@app.command()
def check(
    target: Annotated[str, typer.Argument(help="Text file (.md/.txt), directory, or glob.")],
    fmt: Annotated[
        OutputFormat, typer.Option("--format", "-f", help="Output format.")
    ] = OutputFormat.markdown,
    report: Annotated[
        Path | None, typer.Option("--report", "-o", help="Write the report to this file.")
    ] = None,
    only: Annotated[
        str | None,
        typer.Option("--only", help="Comma-separated check ids to run (default: all)."),
    ] = None,
    fail_on: Annotated[
        GateLevel, typer.Option("--fail-on", help="Min severity that fails the run.")
    ] = GateLevel.error,
    show_lines: Annotated[
        bool, typer.Option("--show-lines", help="Include line/col in the report.")
    ] = False,
    offline: Annotated[
        bool, typer.Option("--offline", help="Skip network/AI checks (deterministic core only).")
    ] = False,
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            help="Print the quillscore version and exit.",
            callback=_version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Grade a text file, directory, or glob and report actionable findings."""
    config = load_config(Path(target) if Path(target).exists() else None)

    try:
        sources = load(target)
    except InputError as exc:
        typer.secho(f"error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc

    checks = [c.strip() for c in only.split(",") if c.strip()] if only else None
    gate = Severity(fail_on.value)

    reports: list[Report] = []
    for src in sources:
        reports.append(analyze(src.source, src.raw, checks=checks, offline=offline))

    rendered = _render_all(reports, fmt, show_lines=show_lines or config.show_lines)

    if report is not None:
        report.write_text(rendered, encoding="utf-8")
        typer.secho(f"wrote {report}", fg=typer.colors.GREEN, err=True)
    else:
        typer.echo(rendered)

    failed = any(worst_gate_severity(r, gate) for r in reports)
    raise typer.Exit(code=1 if failed else 0)


def _render_all(reports: list[Report], fmt: OutputFormat, *, show_lines: bool) -> str:
    if fmt is OutputFormat.json:
        # Emit a JSON array so multi-file runs stay valid JSON.
        inner = ",\n".join(render_json(r) for r in reports)
        return f"[\n{inner}\n]\n" if reports else "[]\n"
    if fmt is OutputFormat.scorecard:
        return "\n".join(render_scorecard(r) for r in reports)
    return "\n".join(render_markdown(r, show_lines=show_lines) for r in reports)


def main() -> None:
    """Console-script entry point."""
    app()


if __name__ == "__main__":
    main()
