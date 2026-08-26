"""Validation corpus: prove the deterministic core discriminates quality and is
fair to ESL writing.

This is the "it works" evidence for the tool's core claim. It asserts three
things:

  1. Discrimination -- known-good docs score materially better (lower demerit)
     than known-slop docs, by a defined margin, with clean rank separation.
  2. ESL fairness (RELEASE BLOCKER) -- substantive non-native-English writing is
     never flagged as `slop`. A false positive here blocks the release.
  3. Hard negatives -- the deterministic core does not false-positive `slop` on
     informal-but-good or clean-but-empty prose. (It also cannot *detect* empty
     prose; that is an AI-layer job, documented here as a known limitation.)

The demerit score is a test-local metric, not a product surface: the shipped
tool exposes findings + per-category grades, never a single collapsed number
(design line #6 -- no "one true score"). Here we need one scalar only to make
"ranks better by a margin" a checkable claim.
"""

from __future__ import annotations

from pathlib import Path

from quillscore.engine import analyze
from quillscore.models import Report, Severity

CORPUS = Path(__file__).parent / "corpus"

#: Demerit weights per severity. Errors dominate; infos barely move the needle.
_WEIGHTS: dict[Severity, float] = {
    Severity.ERROR: 3.0,
    Severity.WARNING: 1.0,
    Severity.INFO: 0.25,
}

#: Good must beat slop by at least this much on mean demerit (per-doc units).
_MARGIN = 2.0


def _demerit(report: Report) -> float:
    return sum(_WEIGHTS[f.severity] for f in report.findings)


def _report(path: Path) -> Report:
    return analyze(path.name, path.read_text(encoding="utf-8"), offline=True)


def _docs(bucket: str) -> list[Path]:
    return sorted((CORPUS / bucket).glob("*.md"))


def _demerits(bucket: str) -> dict[str, float]:
    return {p.name: _demerit(_report(p)) for p in _docs(bucket)}


def test_corpus_has_diversity() -> None:
    # Enough docs, across all three buckets, to make the margin meaningful.
    assert len(_docs("good")) >= 4
    assert len(_docs("slop")) >= 3
    assert len(_docs("esl")) >= 3


def test_good_ranks_better_than_slop_by_margin() -> None:
    good = _demerits("good")
    slop = _demerits("slop")
    mean_good = sum(good.values()) / len(good)
    mean_slop = sum(slop.values()) / len(slop)
    assert mean_slop - mean_good >= _MARGIN, (
        f"weak discrimination: mean good={mean_good:.2f} vs slop={mean_slop:.2f} "
        f"(need slop - good >= {_MARGIN}). good={good} slop={slop}"
    )


def test_clean_separation_worst_good_beats_best_slop() -> None:
    # Rank separation, not just means: the *worst* good doc still scores better
    # than the *best* slop doc. (Hard-negative goods are excluded -- they are
    # designed to be indistinguishable to a deterministic checker; see below.)
    good = _demerits("good")
    slop = _demerits("slop")
    hard_negatives = {"g04-clean-but-empty.md"}
    worst_good = max(v for k, v in good.items() if k not in hard_negatives)
    best_slop = min(slop.values())
    assert worst_good < best_slop, (
        f"no clean separation: worst good={worst_good} not < best slop={best_slop}"
    )


def test_esl_never_flagged_as_slop_release_blocker() -> None:
    # RELEASE BLOCKER: grammar imperfection is not slop.
    for path in _docs("esl"):
        cats = {f.category for f in _report(path).findings}
        assert "slop" not in cats, (
            f"ESL fairness violation: {path.name} was flagged as slop -- "
            f"this blocks release. categories={cats}"
        )


def test_informal_but_good_not_flagged_as_slop() -> None:
    # Casual register ("the worst", "nine times out of ten") is not slop.
    report = _report(CORPUS / "good" / "g03-informal-but-good.md")
    assert "slop" not in {f.category for f in report.findings}


def test_clean_but_empty_not_false_flagged_as_slop() -> None:
    # Deterministic core cannot judge *emptiness* (an AI-layer job); it must at
    # least not misfire `slop` tells on grammatically clean filler.
    report = _report(CORPUS / "good" / "g04-clean-but-empty.md")
    assert "slop" not in {f.category for f in report.findings}


def test_every_slop_doc_actually_flags_slop() -> None:
    for path in _docs("slop"):
        cats = {f.category for f in _report(path).findings}
        assert "slop" in cats, f"{path.name}: expected slop findings, got {cats}"
