"""Tests for the input loader (S2)."""

from __future__ import annotations

import pytest

from quillscore.errors import InputError
from quillscore.loader import load


def test_load_single_file(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    (tmp_path / "post.md").write_text("# Hi\n", encoding="utf-8")
    out = load("post.md")
    assert len(out) == 1
    assert out[0].source == "post.md"
    assert out[0].raw == "# Hi\n"


def test_load_directory_is_recursive_sorted_and_posix(tmp_path) -> None:  # type: ignore[no-untyped-def]
    (tmp_path / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "b.markdown").write_text("b", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.md").write_text("c", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    (tmp_path / "ignore.rst").write_text("x", encoding="utf-8")  # unsupported ext
    out = load(str(tmp_path))
    assert [s.source for s in out] == ["a.md", "b.markdown", "notes.txt", "sub/c.md"]


def test_load_directory_includes_txt(tmp_path) -> None:  # type: ignore[no-untyped-def]
    (tmp_path / "readme.txt").write_text("hello world\n", encoding="utf-8")
    out = load(str(tmp_path))
    assert [s.source for s in out] == ["readme.txt"]


def test_load_glob(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "b.md").write_text("b", encoding="utf-8")
    out = load("*.md")
    assert [s.source for s in out] == ["a.md", "b.md"]


def test_single_file_source_is_stable_regardless_of_cwd(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # Absolute path to a file outside cwd must still yield a relative, basename source.
    monkeypatch.chdir(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "post.md").write_text("hi", encoding="utf-8")
    out = load(str(other / "post.md"))
    assert out[0].source == "post.md"  # never an absolute path


def test_absolute_glob_sources_are_relative_to_glob_root(tmp_path) -> None:  # type: ignore[no-untyped-def]
    (tmp_path / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "b.md").write_text("b", encoding="utf-8")
    out = load(str(tmp_path / "*.md"))
    assert [s.source for s in out] == ["a.md", "b.md"]
    assert all(not s.source.startswith("/") for s in out)


def test_missing_target_raises(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    with pytest.raises(InputError):
        load("does-not-exist-*.md")


def test_empty_directory_raises(tmp_path) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(InputError):
        load(str(tmp_path))
