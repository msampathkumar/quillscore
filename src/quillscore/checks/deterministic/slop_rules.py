"""Deterministic AI-slop tells (fast, free, reproducible; run before any LLM).

These are advisory flags with quoted evidence and a concrete suggestion — never a
bare "AI-generated"/"reject" verdict (AI-text detection is unreliable/biased).
The guiding question is "is this valuable?", not "was this AI?". Sentence-rhythm
is deliberately excluded here as too bias-prone for a deterministic gate.
"""

from __future__ import annotations

import re

from quillscore.checks._util import make_locator
from quillscore.models import CheckContext, Finding, Kind, Locator, Post, ProseBlock, Severity

# Overused, LLM-associated vocabulary (grounded in Kobak et al. excess-vocabulary
# study; see docs/research/02). Advisory only.
OVERUSED_WORDS: frozenset[str] = frozenset(
    {
        "delve",
        "tapestry",
        "intricate",
        "robust",
        "leverage",
        "showcase",
        "pivotal",
        "underscore",
        "meticulous",
        "seamless",
        "testament",
        "comprehensive",
        "multifaceted",
        "realm",
        "boast",
        "notably",
        "interplay",
        "elevate",
        "embark",
        "unleash",
        "harness",
    }
)

WEAK_OPENERS: tuple[str, ...] = (
    "certainly,",
    "of course,",
    "great question",
    "i'd be happy to",
    "in today's fast-paced",
    "in the ever-evolving",
    "it's important to note",
    "it is important to note",
    "it's worth noting",
    "in conclusion,",
)

_NOT_X_BUT_Y = re.compile(r"\bnot (?:just|only|merely)?\s*[\w ,'-]{1,40}?\s+but\b", re.IGNORECASE)
_EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
_WORD = re.compile(r"\b[\w'-]+\b")


class SlopRulesCheck:
    id: str = "slop_rules"
    category: str = "slop"
    kind: Kind = Kind.DETERMINISTIC
    check_version: str = "1"
    needs_network: bool = False
    needs_secrets: bool = False
    weight: float = 1.0
    depends_on: tuple[str, ...] = ()

    emoji_cluster: int = 3
    emdash_min: int = 3
    emdash_per_100_words: float = 1.5

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]:
        findings: list[Finding] = []

        emdash_total = post.raw.count("\u2014")
        words_total = len(_WORD.findall(post.prose)) or 1
        if (
            emdash_total >= self.emdash_min
            and (emdash_total / words_total) * 100 >= self.emdash_per_100_words
        ):
            findings.append(
                Finding(
                    check_id=self.id,
                    kind=self.kind,
                    category=self.category,
                    severity=Severity.INFO,
                    locator=Locator(label="Document", path=post.source, line=1),
                    message=f"Heavy em-dash use ({emdash_total} across the document).",
                    suggestion="Replace some em-dashes with commas, periods, or parentheses.",
                )
            )

        for block in post.blocks:
            text = block.text
            low = text.lower()

            for word in sorted(OVERUSED_WORDS):
                if re.search(rf"\b{re.escape(word)}\b", low):
                    findings.append(
                        self._finding(
                            post,
                            block,
                            Severity.INFO,
                            excerpt=word,
                            message=f'Overused, AI-associated word: "{word}".',
                            suggestion=f'Replace "{word}" with a plainer word, or cut it.',
                        )
                    )

            for opener in WEAK_OPENERS:
                if low.startswith(opener):
                    findings.append(
                        self._finding(
                            post,
                            block,
                            Severity.WARNING,
                            excerpt=text[: len(opener)],
                            message=f'Filler / weak opener: "{text[: len(opener)].strip()}".',
                            suggestion="Open with the concrete point instead.",
                        )
                    )
                    break

            match = _NOT_X_BUT_Y.search(text)
            if match:
                findings.append(
                    self._finding(
                        post,
                        block,
                        Severity.INFO,
                        excerpt=match.group(0),
                        message='Contrastive "not X but Y" template (a common AI tell).',
                        suggestion="State the point directly, not via the contrast cliche.",
                    )
                )

            if len(_EMOJI.findall(text)) >= self.emoji_cluster:
                findings.append(
                    self._finding(
                        post,
                        block,
                        Severity.INFO,
                        excerpt=None,
                        message="Cluster of decorative emoji.",
                        suggestion="Keep emoji minimal in technical writing.",
                    )
                )

        return findings

    def _finding(
        self,
        post: Post,
        block: ProseBlock,
        severity: Severity,
        *,
        excerpt: str | None,
        message: str,
        suggestion: str,
    ) -> Finding:
        return Finding(
            check_id=self.id,
            kind=self.kind,
            category=self.category,
            severity=severity,
            locator=make_locator(block, post.source, excerpt=excerpt),
            message=message,
            suggestion=suggestion,
        )
