"""Structure & link hygiene (deterministic, offline).

Flags unclosed code fences, heading-level jumps, images missing alt text, and
scheme-less/relative links. Link *reachability* (HTTP) is intentionally out of
this offline check. Each finding carries a human location + a concrete fix.
"""

from __future__ import annotations

import re

from quillscore.checks._util import make_locator
from quillscore.models import CheckContext, Finding, Kind, Locator, Post, Severity

_ABSOLUTE = re.compile(r"^(https?:|mailto:|tel:|#|/)", re.IGNORECASE)


class StructureCheck:
    id: str = "structure"
    category: str = "structure"
    kind: Kind = Kind.DETERMINISTIC
    check_version: str = "1"
    needs_network: bool = False
    needs_secrets: bool = False
    weight: float = 1.0
    depends_on: tuple[str, ...] = ()

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]:
        findings: list[Finding] = []
        lines = post.raw.splitlines()

        if sum(1 for ln in lines if ln.strip().startswith("```")) % 2 == 1:
            findings.append(
                self._doc(
                    post,
                    "Unclosed code fence (odd number of ``` markers).",
                    "Close the code block with a matching ```.",
                    Severity.WARNING,
                )
            )

        prev_level = 0
        for block in post.blocks:
            if block.kind != "heading":
                continue
            level = _heading_level(lines, block.line)
            if prev_level and level > prev_level + 1:
                findings.append(
                    Finding(
                        check_id=self.id,
                        kind=self.kind,
                        category=self.category,
                        severity=Severity.INFO,
                        locator=make_locator(block, post.source, excerpt=block.text),
                        message=f"Heading jumps H{prev_level} to H{level} (skips a level).",
                        suggestion=f"Use H{prev_level + 1} here, or add an intermediate heading.",
                    )
                )
            if level:
                prev_level = level

        for media in post.media:
            if media.kind == "image" and not (media.alt and media.alt.strip()):
                findings.append(
                    Finding(
                        check_id=self.id,
                        kind=self.kind,
                        category=self.category,
                        severity=Severity.WARNING,
                        locator=Locator(
                            label=f"Image {media.url}", path=post.source, excerpt=media.url
                        ),
                        message=f"Image is missing alt text: {media.url}",
                        suggestion="Add descriptive alt text for readers and agents.",
                    )
                )

        for link in post.links:
            if not _ABSOLUTE.match(link.url):
                findings.append(
                    Finding(
                        check_id=self.id,
                        kind=self.kind,
                        category=self.category,
                        severity=Severity.INFO,
                        locator=Locator(
                            label=f"Link {link.url}", path=post.source, excerpt=link.url
                        ),
                        message=f"Relative or scheme-less link: {link.url}",
                        suggestion="Use an absolute URL, or confirm the relative target resolves.",
                    )
                )

        return findings

    def _doc(self, post: Post, message: str, suggestion: str, severity: Severity) -> Finding:
        return Finding(
            check_id=self.id,
            kind=self.kind,
            category=self.category,
            severity=severity,
            locator=Locator(label="Document", path=post.source, line=1),
            message=message,
            suggestion=suggestion,
        )


def _heading_level(lines: list[str], line: int) -> int:
    if 1 <= line <= len(lines):
        stripped = lines[line - 1].lstrip()
        return len(stripped) - len(stripped.lstrip("#"))
    return 0
