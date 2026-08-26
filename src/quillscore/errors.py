"""quillscore error types."""

from __future__ import annotations


class QuillscoreError(Exception):
    """Base class for expected, user-facing quillscore errors."""


class InputError(QuillscoreError):
    """Raised when an input target cannot be resolved or read."""
