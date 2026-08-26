"""Tests for the Markdown parser (S2)."""

from __future__ import annotations

from quillscore.parse import parse

MD = """---
title: Hello
tags: a, b
---
# Intro

This is a paragraph with `inlinecode` and a [visible](https://example.com/x) here.

```python
print("not prose")
```

- first item
- second item

![diagram](img/d.png)
"""


def test_extracts_blocks_and_section() -> None:
    post = parse("post.md", MD)
    kinds = [b.kind for b in post.blocks]
    assert "heading" in kinds
    assert any(b.kind == "paragraph" for b in post.blocks)
    assert sum(1 for b in post.blocks if b.kind == "list_item") == 2
    para = next(b for b in post.blocks if b.kind == "paragraph")
    assert para.section == "Intro"


def test_excludes_code_and_urls_keeps_link_text() -> None:
    post = parse("post.md", MD)
    assert "not prose" not in post.prose  # fenced code excluded
    assert "inlinecode" not in post.prose  # inline code excluded
    assert "https://example.com" not in post.prose  # link URL excluded
    assert "visible" in post.prose  # visible link text kept


def test_frontmatter_media_and_links() -> None:
    post = parse("post.md", MD)
    assert post.frontmatter.get("title") == "Hello"
    assert any(m.url == "img/d.png" for m in post.media)
    assert any(link.url == "https://example.com/x" for link in post.links)


def test_frontmatter_excluded_from_prose() -> None:
    post = parse("post.md", MD)
    # frontmatter values/keys must not leak into the analyzed prose
    assert "Hello" not in post.prose
    assert "tags" not in post.prose


def test_line_numbers_account_for_frontmatter() -> None:
    post = parse("post.md", MD)
    heading = next(b for b in post.blocks if b.kind == "heading")
    assert heading.text == "Intro"
    # 4 frontmatter lines precede the body, so '# Intro' is raw line 5.
    assert heading.line == 5


def test_content_hash_set() -> None:
    post = parse("post.md", MD)
    assert post.content_hash == post.compute_hash(MD)
