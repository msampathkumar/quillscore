"""quillscore — grade the quality of developer content.

A public, offline-capable CLI that mixes deterministic language tools with
swappable-model AI passes and produces human-first, actionable feedback.
"""

from __future__ import annotations

__version__ = "0.0.1.dev0"

# Version of the Finding/Report serialization contract (public JSON envelope).
# Bump on any breaking change to the emitted schema.
SCHEMA_VERSION = "1"

__all__ = ["__version__", "SCHEMA_VERSION"]
