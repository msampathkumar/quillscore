<p align="center"><img src="assets/logo.svg" alt="quillscore" width="96"></p>

<h1 align="center">🪶 quillscore</h1>

<p align="center"><strong>Grade the quality of developer content — before it ships.</strong></p>

<p align="center">
  <em>deterministic language tools + swappable-model AI · offline-first · human-first, actionable feedback</em>
</p>

---

`quillscore` is a public, open-source, offline-capable Python CLI that scores a Markdown file, a folder of Markdown, or (soon) a published URL for writing quality, "AI slop," structure, fitness-for-purpose, and factual legitimacy. It mixes **deterministic language tools** (readability/style/structure — fully offline, reproducible) with **swappable-model AI passes**, and returns **actionable, evidence-backed feedback** — never a bare score, never a silent edit.

> **Status: early development (Phase 1).** The deterministic core is working and usable today. AI passes, proselint, Vale, URL input, and the interactive chat are on the roadmap. Not yet published to PyPI.

## Why

Developer docs and blogs now have two readers: the developer, and the agent they send ahead. Low-signal or wrong content ships silently and costs adoption. `quillscore` makes pre-publish quality a repeatable, shareable check.

## Install

Requires **Python ≥ 3.11**. Until the PyPI release, install from source.

```bash
git clone https://github.com/msampathkumar/quillscore
cd quillscore

# Recommended: install as an isolated global command, with all features
uv tool install ".[all]"          # or:  pipx install ".[all]"

quillscore --help
```

The **base install is deliberately light** (pure-Python). Optional features live
in extras, so you only download what you use:

| Install | Adds |
|---|---|
| `quillscore` | structure, links, slop rules (pure-Python core) |
| `quillscore[readability]` | Flesch-Kincaid readability grading (`textstat`) |
| `quillscore[all]` | every feature (recommended) |

If you install the bare base, the readability check doesn't silently disappear —
it reports a visible "skipped, install `quillscore[readability]`" note.

<details>
<summary>Alternative: run without installing / set up for development</summary>

```bash
# one-off run without a global install
uvx --from ".[all]" quillscore check README.md

# development environment (editable install + linters/tests)
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
ruff check . && mypy && pytest -q
```
</details>

_Coming with the 0.1.0 release:_ `uvx "quillscore[all]"` / `pipx install "quillscore[all]"`.

## Quick demo

Grade a Markdown file:

```console
$ quillscore check post.md

# quillscore report — post.md

**10 findings** — 0 error, 1 warning, 9 info.

**Recommendation:** n/a (deterministic-only run)

## Scorecard
- **slop** — grade B (0E / 1W / 9I)

## Findings

### slop
- **warning** · Section 'Overview', paragraph 1
  - why: Filler / weak opener: "Certainly,".
  - before: "Certainly,"
  - after: Open with the concrete point instead.
- **info** · Section 'Overview', paragraph 1
  - why: Overused, AI-associated word: "delve".
  - before: "delve"
  - after: Replace "delve" with a plainer word, or cut it.
  … (more findings)
```

Notice the feedback style: each finding is located the way a writer thinks (**Section 'Overview', paragraph 1**), quotes the **before**, and gives a concrete **after** — not a line/column number.

More ways to run it:

```bash
quillscore check "docs/**/*.md"                 # grade a whole folder / glob
quillscore check post.md --format scorecard     # compact terminal table
quillscore check post.md --format json -o r.json # machine-readable (stable/diffable)
quillscore check post.md --fail-on warning      # exit non-zero on warnings (CI gate)
quillscore check post.md --show-lines           # add line/col for editors
quillscore check post.md --only slop_rules      # run specific checks
```

**Exit codes:** `0` clean · `1` gating findings present (see `--fail-on`) · `2` bad input.

## What it checks

**Working today (deterministic, offline, zero telemetry):**

| Check | Flags |
|---|---|
| `structure` | unclosed code fences, heading-level jumps, missing image alt text, relative/scheme-less links |
| `slop_rules` | overused AI-associated vocabulary, weak/filler openers, "not X but Y", heavy em-dash use, decorative-emoji clusters |
| `readability` | hard / very-hard sentences (Flesch-Kincaid), with the sentence quoted — needs `quillscore[readability]` |

**On the roadmap:** proselint (grammar/usage), Vale (optional style packs), single-URL input, and the AI passes — AI-slop residual judgment, content architecture (incl. images/video), intent classification + an **advisory** go/no-go, and a **separate fact-check** that cites a fetched source or abstains. The model will be swappable via one config value (LiteLLM model string — e.g. Gemini, Claude, GPT, or a local Ollama model). Credentials come from your environment, never config.

## Configuration

Optional `quillscore.toml` (or a `[tool.quillscore]` table in `pyproject.toml`):

```toml
[quillscore]
report_format = "markdown"   # markdown | scorecard | json
audience = "developer"

[quillscore.gate]
severity = "error"           # findings at/above this fail the run
```

## Principles (non-negotiable)

Advisory, not authority (no bare GO/NO-GO) · never silently edits your writing · fact-check cites a source or abstains · deterministic core is offline + zero-telemetry · Apache-2.0, no copyleft in the base install · no secrets, no phone-home · complements agent-docs scorers like [afdocs](https://afdocs.dev), it doesn't reimplement them.

## Contributing

Contributions are welcome — see **[CONTRIBUTING.md](CONTRIBUTING.md)** for the dev
loop and **[SECURITY.md](SECURITY.md)** to report a vulnerability. By participating
you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

Quick start: `pip install -e ".[dev]"`, then `ruff check . && mypy && pytest`.

Fixtures loop: edit or add a sample under `tests/fixtures/inputs/`, run `pytest`; a changed report fails with a diff. When the change is intended, refresh the golden with `QUILLSCORE_UPDATE_FIXTURES=1 pytest`.

## License

[Apache-2.0](LICENSE).
