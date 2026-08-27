"""Input loading: resolve a target into raw text + normalized source metadata.

Supports a single local text file, a directory (recursed for text files), and a
glob pattern. Only recognized text extensions (`.md`, `.markdown`, `.txt`) are
graded when a directory or glob resolves to many files; an explicitly named
single file is read regardless of extension. Paths are normalized **relative to
the input root** and emitted with POSIX separators, so a finding's `path` — and
therefore the canonical report — is stable across machines and operating
systems. URL input is a planned future feature. No network here.
"""

from __future__ import annotations

import glob as _glob
from dataclasses import dataclass
from pathlib import Path

from quillscore.errors import InputError

# Extensions graded when expanding a directory or glob. A single file named
# explicitly is always read (the user asked for that exact file).
TEXT_EXTS = {".md", ".markdown", ".txt"}


@dataclass
class LoadedSource:
    """A single loaded input. `source` is the normalized, relative display path
    used as `Locator.path`; `path` is the on-disk location (not serialized)."""

    source: str
    raw: str
    path: Path


def load(target: str) -> list[LoadedSource]:
    """Resolve `target` (file, directory, or glob) into loaded sources.

    Each `source` is normalized relative to the natural input root — a file's own
    parent, the given directory, or the fixed prefix of a glob — so it is
    machine-stable regardless of cwd. Raises `InputError` when nothing resolves.
    """
    path = Path(target)

    if path.is_file():
        # Root = the file's parent, so source is just the filename (cwd-independent).
        return [_read(path, path.parent)]

    if path.is_dir():
        files = sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_EXTS)
        if not files:
            exts = ", ".join(sorted(TEXT_EXTS))
            raise InputError(f"no text files ({exts}) found under directory: {target!r}")
        return [_read(p, path) for p in files]

    base = _glob_base(target)
    matches = sorted(Path(m) for m in _glob.glob(target, recursive=True))
    files = [m for m in matches if m.is_file() and m.suffix.lower() in TEXT_EXTS]
    if not files:
        raise InputError(f"no text files ({', '.join(sorted(TEXT_EXTS))}) matched: {target!r}")
    return [_read(m, base) for m in files]


def _glob_base(pattern: str) -> Path:
    """The fixed directory prefix of a glob (the part before the first wildcard).

    e.g. ``docs/**/*.md`` -> ``docs``; ``/tmp/x/*.md`` -> ``/tmp/x``; ``*.md`` -> cwd.
    """
    fixed: list[str] = []
    for part in Path(pattern).parts:
        if any(ch in part for ch in "*?["):
            break
        fixed.append(part)
    if not fixed:
        return Path.cwd()
    base = Path(*fixed)
    return base if base.is_dir() else base.parent


def _read(path: Path, base: Path) -> LoadedSource:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    try:
        source = path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        # Outside base — fall back to the basename (never an absolute path, which
        # would break cross-OS reproducibility).
        source = path.name
    return LoadedSource(source=source, raw=raw, path=path)
