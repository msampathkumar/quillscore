"""Guardrail: the deterministic/offline core makes zero network calls.

Design line #5 -- "offline core, zero telemetry: `--only deterministic` = zero
egress" -- is a *testable* claim, so we test it, and we do so now, before the AI
layer exists, so the guard predates the thing it guards.

We neuter the socket layer so any attempt to open a connection raises, then run
the full deterministic pipeline over every corpus + fixture input. If a check
ever quietly reaches out (telemetry, a "helpful" fetch), these tests fail.
"""

from __future__ import annotations

import socket
from pathlib import Path

import pytest

from quillscore.engine import analyze

_CORPUS = Path(__file__).parent / "corpus"
_FIXTURES = Path(__file__).parent / "fixtures" / "inputs"


class _NoNetwork(RuntimeError):
    pass


@pytest.fixture
def block_sockets(monkeypatch: pytest.MonkeyPatch) -> None:
    def _deny(*_args: object, **_kwargs: object) -> object:
        raise _NoNetwork("offline core attempted a network connection")

    # Cover the common egress paths: raw sockets and outbound connects.
    monkeypatch.setattr(socket, "socket", _deny)
    monkeypatch.setattr(socket, "create_connection", _deny)


def _inputs() -> list[Path]:
    return sorted(_CORPUS.glob("**/*.md")) + sorted(_FIXTURES.glob("*.md"))


def test_have_inputs() -> None:
    assert _inputs(), "expected corpus/fixture inputs to exercise"


@pytest.mark.parametrize("path", _inputs(), ids=lambda p: p.name)
def test_offline_analyze_opens_no_socket(path: Path, block_sockets: None) -> None:
    raw = path.read_text(encoding="utf-8")
    # Must complete without touching the (now-poisoned) socket layer.
    report = analyze(path.name, raw, offline=True)
    assert report.run_meta.offline is True
