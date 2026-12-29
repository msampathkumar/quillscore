"""Readability check (deterministic, offline) — Hemingway-style hard-sentence flags.

Uses textstat's Flesch-Kincaid grade per sentence; long/complex sentences are
flagged with a human locator, the quoted sentence, and a concrete suggestion.

`textstat` is an optional dependency (`quillscore[readability]`), so the base
install stays light. When it is absent this check does NOT silently pass — it
emits a single visible INFO telling the user how to enable it, so a missing
engine can never read as "your prose is fine".
"""

from __future__ import annotations

from importlib.util import find_spec

from quillscore.checks._util import make_locator, split_sentences
from quillscore.models import CheckContext, Finding, Kind, Locator, Post, Severity

_HAS_TEXTSTAT = find_spec("textstat") is not None
_SKIP_HINT = 'install "quillscore[readability]" (adds textstat) to enable readability grading'


class ReadabilityCheck:
    id: str = "readability"
    category: str = "readability"
    kind: Kind = Kind.DETERMINISTIC
    check_version: str = "1"
    needs_network: bool = False
    needs_secrets: bool = False
    weight: float = 1.0
    depends_on: tuple[str, ...] = ()

    hard_grade: float = 10.0
    very_hard_grade: float = 14.0
    min_words: int = 14

    def run(self, post: Post, ctx: CheckContext) -> list[Finding]:
        if not _HAS_TEXTSTAT:
            return [self._skipped_finding(post)]

        import textstat

        findings: list[Finding] = []
        for block in post.blocks:
            if block.kind == "heading":
                continue
            for i, (sentence, excerpt) in enumerate(split_sentences(block), start=1):
                if len(sentence.split()) < self.min_words:
                    continue
                grade = float(textstat.flesch_kincaid_grade(sentence))
                if grade >= self.very_hard_grade:
                    severity, label = Severity.WARNING, "very hard to read"
                elif grade >= self.hard_grade:
                    severity, label = Severity.INFO, "hard to read"
                else:
                    continue
                findings.append(
                    Finding(
                        check_id=self.id,
                        kind=self.kind,
                        category=self.category,
                        severity=severity,
                        locator=make_locator(block, post.source, sentence_no=i, excerpt=excerpt),
                        message=f"Sentence is {label} (reading grade ~{grade:.0f}).",
                        suggestion="Shorten it or split into two; prefer plainer words.",
                    )
                )
        return findings

    def _skipped_finding(self, post: Post) -> Finding:
        return Finding(
            check_id=self.id,
            kind=self.kind,
            category=self.category,
            severity=Severity.INFO,
            locator=Locator(label="Document", path=post.source, line=1),
            message=f"Readability check skipped — {_SKIP_HINT}.",
            suggestion='Run: pipx install "quillscore[readability]"  (or "quillscore[all]").',
        )
