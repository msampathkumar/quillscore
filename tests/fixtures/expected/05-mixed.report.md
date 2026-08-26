# quillscore report — 05-mixed.md

**6 findings** — 0 error, 2 warning, 4 info.

**Recommendation:** n/a (deterministic-only run)

## Scorecard
- **slop** — grade B (0E / 1W / 3I)
- **structure** — grade B (0E / 1W / 1I)

## Findings

### slop
- **warning** · Section 'Getting started', paragraph 1
  - why: Filler / weak opener: "In today's fast-paced".
  - before: "In today's fast-paced"
  - after: Open with the concrete point instead.
- **info** · Section 'Getting started', paragraph 1
  - why: Overused, AI-associated word: "robust".
  - before: "robust"
  - after: Replace "robust" with a plainer word, or cut it.
- **info** · Section 'Getting started', paragraph 2
  - why: Overused, AI-associated word: "delve".
  - before: "delve"
  - after: Replace "delve" with a plainer word, or cut it.
- **info** · Section 'Getting started', paragraph 2
  - why: Overused, AI-associated word: "showcase".
  - before: "showcase"
  - after: Replace "showcase" with a plainer word, or cut it.

### structure
- **warning** · Image diagram.png
  - why: Image is missing alt text: diagram.png
  - before: "diagram.png"
  - after: Add descriptive alt text for readers and agents.
- **info** · Link docs/index.md
  - why: Relative or scheme-less link: docs/index.md
  - before: "docs/index.md"
  - after: Use an absolute URL, or confirm the relative target resolves.
