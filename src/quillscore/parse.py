"""Parse Markdown once into the shared `Post` model.

Prose is extracted with code fences, inline code, YAML frontmatter, and link/image
URLs excluded — only what a reader actually reads. Each prose unit becomes a
`ProseBlock` carrying its nearest heading, paragraph index, and 1-based raw line,
so findings can be located in human terms. Images and links are enumerated
separately. Parsing happens once; every check consumes the same `Post`.
"""

from __future__ import annotations

from markdown_it import MarkdownIt
from markdown_it.token import Token

from quillscore.models import LinkRef, MediaRef, Post, ProseBlock

_md = MarkdownIt("commonmark")


def parse(source: str, raw: str) -> Post:
    """Parse `raw` Markdown into a `Post` (source is the display/locator path)."""
    frontmatter, body, fm_lines = _split_frontmatter(raw)
    tokens = _md.parse(body)

    blocks: list[ProseBlock] = []
    media: list[MediaRef] = []
    links: list[LinkRef] = []
    section: str | None = None
    paragraph_no = 0
    open_stack: list[Token] = []

    for tok in tokens:
        if tok.type.endswith("_open"):
            open_stack.append(tok)
        elif tok.type.endswith("_close"):
            if open_stack:
                open_stack.pop()
        elif tok.type == "inline":
            container = open_stack[-1] if open_stack else None
            text, blk_links, blk_media, inline_parts = _render_inline(tok)
            links.extend(blk_links)
            media.extend(blk_media)
            line = _raw_line(container, tok, fm_lines)
            container_type = container.type if container is not None else "paragraph_open"

            if container_type.startswith("heading"):
                section = text or section
                if text:
                    blocks.append(
                        ProseBlock(
                            text=text, kind="heading", section=section, paragraph=0, line=line
                        )
                    )
            elif container_type == "paragraph_open":
                if not text:
                    continue
                in_list = any(t.type == "list_item_open" for t in open_stack)
                paragraph_no += 1
                blocks.append(
                    ProseBlock(
                        text=text,
                        kind="list_item" if in_list else "paragraph",
                        section=section,
                        paragraph=paragraph_no,
                        line=line,
                        inline_parts=inline_parts,
                    )
                )

    prose = "\n\n".join(b.text for b in blocks if b.text)
    frontmatter_data = _parse_frontmatter(frontmatter)
    return Post(
        source=source,
        raw=raw,
        prose=prose,
        frontmatter=frontmatter_data,
        media=media,
        links=links,
        blocks=blocks,
        content_hash=Post.compute_hash(raw),
    )


def _raw_line(container: Token | None, inline: Token, fm_lines: int) -> int:
    token_map = inline.map or (container.map if container is not None else None)
    start = token_map[0] if token_map else 0
    return fm_lines + start + 1


def _render_inline(
    inline_tok: Token,
) -> tuple[str, list[LinkRef], list[MediaRef], list[tuple[str, str]]]:
    """Keep code spans for quoting, separate from prose and visible link text."""
    parts: list[str] = []
    inline_parts: list[tuple[str, str]] = []
    links: list[LinkRef] = []
    media: list[MediaRef] = []
    pending_link_href: str | None = None
    link_text: list[str] = []

    for child in inline_tok.children or []:
        ctype = child.type
        if ctype == "text":
            parts.append(child.content)
            if pending_link_href is not None:
                link_text.append(child.content)
        elif ctype in ("softbreak", "hardbreak"):
            parts.append(" ")
        elif ctype == "code_inline":
            content = child.content
            # CommonMark removes padding around a code span containing backticks.
            if content.startswith("`") or content.endswith("`"):
                content = f" {content} "
            code = f"{child.markup}{content}{child.markup}"
            inline_parts.append(("".join(parts), code))
            parts.clear()
        elif ctype == "link_open":
            href = child.attrGet("href")
            pending_link_href = str(href) if href else ""
            link_text = []
        elif ctype == "link_close":
            if pending_link_href:
                links.append(LinkRef(url=pending_link_href, text="".join(link_text) or None))
            pending_link_href = None
        elif ctype == "image":
            src = child.attrGet("src")
            alt_raw = child.content or child.attrGet("alt")
            media.append(
                MediaRef(
                    kind="image",
                    url=str(src) if src else "",
                    alt=str(alt_raw) if alt_raw else None,
                )
            )
        # strong/em/other markers: ignore; their text arrives as `text` children

    tail = "".join(parts)
    if not inline_parts:
        return tail.strip(), links, media, []
    inline_parts.append((tail, ""))
    text = "".join(prose for prose, _ in inline_parts).strip()
    return text, links, media, inline_parts


def _split_frontmatter(raw: str) -> tuple[str, str, int]:
    """Split leading YAML frontmatter. Returns (frontmatter, body, lines_consumed)."""
    if not (raw.startswith("---\n") or raw.startswith("---\r\n")):
        return "", raw, 0
    lines = raw.splitlines(keepends=True)
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            frontmatter = "".join(lines[1:i])
            body = "".join(lines[i + 1 :])
            return frontmatter, body, i + 1
    return "", raw, 0


def _parse_frontmatter(text: str) -> dict[str, object]:
    """Naive `key: value` extraction (no YAML dependency); best-effort metadata."""
    data: dict[str, object] = {}
    for line in text.splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            key = key.strip()
            if key:
                data[key] = value.strip()
    return data
