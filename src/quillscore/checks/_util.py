"""Shared helpers for building human-first findings from prose blocks."""

from __future__ import annotations

import re
from collections.abc import Iterator

from quillscore.models import Locator, ProseBlock

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def split_sentences(block: ProseBlock) -> Iterator[tuple[str, str]]:
    """Yield (prose to grade, sentence to quote), splitting only outside code."""
    prose: list[str] = []
    quote: list[str] = []
    for text, code in block.inline_parts or [(block.text, "")]:
        for i, part in enumerate(_SENTENCE.split(text)):
            if i:
                yield "".join(prose).strip(), "".join(quote).strip()
                prose.clear()
                quote.clear()
            prose.append(part)
            quote.append(part)
        quote.append(code)
    if sentence := "".join(prose).strip():
        yield sentence, "".join(quote).strip()


def _short(text: str, limit: int = 48) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"


def block_label(block: ProseBlock, sentence_no: int | None = None) -> str:
    """A writer-readable location, e.g. "Section 'Install', paragraph 2, sentence 3"."""
    if block.kind == "heading":
        return f"Heading '{_short(block.text)}'"
    unit = "list item" if block.kind == "list_item" else "paragraph"
    if block.section:
        base = f"Section '{block.section}', {unit} {block.paragraph}"
    else:
        base = f"{unit.capitalize()} {block.paragraph}"
    if sentence_no is not None:
        base += f", sentence {sentence_no}"
    return base


def make_locator(
    block: ProseBlock,
    path: str,
    *,
    sentence_no: int | None = None,
    excerpt: str | None = None,
) -> Locator:
    """Build a human-first Locator from a prose block (line/col stay secondary)."""
    return Locator(
        label=block_label(block, sentence_no),
        section=block.section,
        paragraph=block.paragraph or None,
        sentence=sentence_no,
        excerpt=excerpt,
        path=path,
        line=block.line,
    )
