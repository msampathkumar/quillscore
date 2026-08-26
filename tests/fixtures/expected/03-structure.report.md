# quillscore report — 03-structure.md

**4 findings** — 0 error, 2 warning, 2 info.

**Recommendation:** n/a (deterministic-only run)

## Scorecard
- **structure** — grade B (0E / 2W / 2I)

## Findings

### structure
- **warning** · Image assets/diagram.png
  - why: Image is missing alt text: assets/diagram.png
  - before: "assets/diagram.png"
  - after: Add descriptive alt text for readers and agents.
- **info** · Link setup/guide.md
  - why: Relative or scheme-less link: setup/guide.md
  - before: "setup/guide.md"
  - after: Use an absolute URL, or confirm the relative target resolves.
- **warning** · Document
  - why: Unclosed code fence (odd number of ``` markers).
  - after: Close the code block with a matching ```.
- **info** · Heading 'Deep dive'
  - why: Heading jumps H1 to H3 (skips a level).
  - before: "Deep dive"
  - after: Use H2 here, or add an intermediate heading.
