"""Golden fixture harness: inputs -> rendered report vs expected.

Layout:
  tests/fixtures/inputs/     hand-written sample posts (committed)
  tests/fixtures/expected/   expected Markdown reports (committed golden)
  tests/fixtures/outputs/    actual reports written each run (git-ignored)

Iterate loop: add/edit an input, run the suite. A changed report fails with a
diff so you can review it; when the change is intended, regenerate the golden:

    QUILLSCORE_UPDATE_FIXTURES=1 pytest tests/test_fixtures.py
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from quillscore.engine import analyze
from quillscore.render import render_markdown

FIXTURES = Path(__file__).parent / "fixtures"
INPUTS = FIXTURES / "inputs"
EXPECTED = FIXTURES / "expected"
OUTPUTS = FIXTURES / "outputs"
UPDATE = os.environ.get("QUILLSCORE_UPDATE_FIXTURES") == "1"


def _cases() -> list[Path]:
    return sorted(INPUTS.glob("*.md"))


def test_have_enough_fixtures() -> None:
    assert len(_cases()) >= 5, "keep a healthy corpus of input fixtures"


@pytest.mark.parametrize("input_path", _cases(), ids=lambda p: p.name)
def test_report_matches_expected(input_path: Path) -> None:
    raw = input_path.read_text(encoding="utf-8")
    actual = render_markdown(analyze(input_path.name, raw))

    OUTPUTS.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / f"{input_path.stem}.report.md").write_text(actual, encoding="utf-8")

    expected_path = EXPECTED / f"{input_path.stem}.report.md"
    if UPDATE or not expected_path.exists():
        EXPECTED.mkdir(parents=True, exist_ok=True)
        expected_path.write_text(actual, encoding="utf-8")
        if not UPDATE:
            pytest.skip(f"created baseline golden for {input_path.name}")
        return

    assert actual == expected_path.read_text(encoding="utf-8"), (
        f"{input_path.name}: report changed vs golden. Review "
        f"tests/fixtures/outputs/{input_path.stem}.report.md; if intended, rerun "
        f"with QUILLSCORE_UPDATE_FIXTURES=1."
    )


# --- semantic checks (beyond byte-golden) ------------------------------------


def test_clean_fixture_has_no_findings() -> None:
    raw = (INPUTS / "01-clean.md").read_text(encoding="utf-8")
    assert analyze("01-clean.md", raw).findings == []


def test_slop_fixture_flags_slop() -> None:
    raw = (INPUTS / "02-slop.md").read_text(encoding="utf-8")
    categories = {f.category for f in analyze("02-slop.md", raw).findings}
    assert "slop" in categories


def test_structure_fixture_flags_structure() -> None:
    raw = (INPUTS / "03-structure.md").read_text(encoding="utf-8")
    messages = [f.message for f in analyze("03-structure.md", raw).findings]
    assert any("Unclosed code fence" in m for m in messages)
    assert any("missing alt" in m.lower() for m in messages)


def test_esl_fixture_not_flagged_as_slop() -> None:
    # By design: substantive non-native-English writing must NOT be flagged as
    # slop. This fixture has ESL-flavored grammar but real content.
    raw = (INPUTS / "06-esl.md").read_text(encoding="utf-8")
    categories = {f.category for f in analyze("06-esl.md", raw).findings}
    assert "slop" not in categories


def test_reproducible_same_input_same_report() -> None:
    raw = (INPUTS / "05-mixed.md").read_text(encoding="utf-8")
    first = render_markdown(analyze("05-mixed.md", raw))
    second = render_markdown(analyze("05-mixed.md", raw))
    assert first == second
