"""Tests for the check registry + aggregator (S2)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from quillscore.aggregate import build_report, category_rollup
from quillscore.models import (
    CheckContext,
    Finding,
    Kind,
    Locator,
    Post,
    RunMeta,
    Severity,
)
from quillscore.registry import CheckRegistry, run_checks


def _f(category: str, severity: Severity) -> Finding:
    return Finding(
        check_id="x",
        kind=Kind.DETERMINISTIC,
        category=category,
        severity=severity,
        locator=Locator(label="l", path="post.md"),
        message="m",
    )


def _post() -> Post:
    return Post(source="post.md", raw="hello", content_hash=Post.compute_hash("hello"))


@dataclass
class GoodCheck:
    id: str = "good"
    category: str = "readability"
    kind: Kind = Kind.DETERMINISTIC
    check_version: str = "1"
    needs_network: bool = False
    needs_secrets: bool = False
    weight: float = 1.0
    depends_on: tuple[str, ...] = field(default_factory=tuple)

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]:
        return [
            Finding(
                check_id=self.id,
                kind=self.kind,
                category=self.category,
                severity=Severity.WARNING,
                locator=Locator(label="Paragraph 1", path=post.source, line=1, col=1),
                message="wordy sentence",
                suggestion="tighten it",
            )
        ]


@dataclass
class BoomCheck:
    id: str = "boom"
    category: str = "slop"
    kind: Kind = Kind.DETERMINISTIC
    check_version: str = "1"
    needs_network: bool = False
    needs_secrets: bool = False
    weight: float = 1.0
    depends_on: tuple[str, ...] = field(default_factory=tuple)

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]:
        raise RuntimeError("kaboom")


def test_registry_register_select_and_reject_duplicates() -> None:
    reg = CheckRegistry()
    reg.register(GoodCheck())
    assert [c.id for c in reg.all()] == ["good"]
    assert [c.id for c in reg.select(["good"])] == ["good"]
    assert reg.select(["missing"]) == []
    with pytest.raises(ValueError):
        reg.register(GoodCheck())


def test_run_checks_isolates_failures() -> None:
    findings = run_checks(_post(), [GoodCheck(), BoomCheck()], CheckContext())
    by_id = {f.check_id: f for f in findings}
    assert by_id["good"].message == "wordy sentence"
    assert by_id["boom"].severity == Severity.ERROR
    assert "kaboom" in by_id["boom"].message


def test_build_report_rollup_and_grade() -> None:
    findings = run_checks(_post(), [GoodCheck(), BoomCheck()], CheckContext())
    run_meta = RunMeta(tool_version="0.0.1.dev0", content_hash="x", timestamp="t")
    report = build_report("post.md", findings, run_meta)
    assert report.category_rollup["readability"].warnings == 1
    assert report.category_rollup["readability"].grade == "B"
    assert report.category_rollup["slop"].errors == 1
    assert report.category_rollup["slop"].grade == "D"
    assert report.recommendation is None


def test_grade_thresholds() -> None:
    # errors > 3 -> F
    f_rollup = category_rollup([_f("a", Severity.ERROR) for _ in range(4)])
    assert f_rollup["a"].grade == "F"
    # warnings > 5 -> C
    c_rollup = category_rollup([_f("b", Severity.WARNING) for _ in range(6)])
    assert c_rollup["b"].grade == "C"
    # clean -> A
    a_rollup = category_rollup([_f("c", Severity.INFO)])
    assert a_rollup["c"].grade == "A"
