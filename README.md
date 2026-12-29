<p align="center"><img src="assets/logo.svg" alt="quillscore" width="96"></p>

<h1 align="center">🪶 quillscore</h1>

<p align="center"><strong>Grade the quality of developer content — before it ships.</strong></p>

<p align="center">
  <em>offline-first · human-first · actionable, before→after feedback</em>
</p>

---

`quillscore` is an open-source command-line tool that grades your developer content before you publish it. Point it at a Markdown or text file, a folder, or (soon) a URL. It tells you, in plain terms, where the writing is hard to read, where it reads like "AI slop," and where the structure is broken.

It gives you **feedback, not a verdict**: every finding quotes the exact text and suggests a concrete fix. It never edits your writing, and it never phones home.

> **Status: early development.** The offline checks below work today. AI-powered passes, grammar/style packs, and URL input are on the roadmap. Not yet on PyPI — install from GitHub (below).

## Install

Requires **Python ≥ 3.11**. The easiest way is an isolated global command with [uv](https://docs.astral.sh/uv/) or [pipx](https://pipx.pypa.io/) — one line, nothing to clone:

```bash
# with uv (recommended)
uv tool install "quillscore[all] @ git+https://github.com/msampathkumar/quillscore"

# or with pipx
pipx install "quillscore[all] @ git+https://github.com/msampathkumar/quillscore"
```

Then check it works:

```bash
quillscore --version
quillscore --help
```

### Update

```bash
uv tool upgrade quillscore      # uv
pipx upgrade quillscore         # pipx
```

### Uninstall

```bash
uv tool uninstall quillscore    # uv
pipx uninstall quillscore       # pipx
```

<details>
<summary>Lighter installs (only what you use)</summary>

The base install is deliberately light and pure-Python. Features you don't need stay out of your environment:

| Install | Adds |
|---|---|
| `quillscore` | structure, links, and slop checks (pure-Python core) |
| `quillscore[readability]` | readability grading (`textstat`) |
| `quillscore[all]` | every feature (recommended) |

Swap `[all]` for `[readability]` (or drop the extras entirely) in the install command above. If you skip the readability extra, that check doesn't vanish silently — it prints a visible "skipped, install `quillscore[readability]`" note.

</details>

<details>
<summary>Run once without installing</summary>

```bash
uvx --from "quillscore[all] @ git+https://github.com/msampathkumar/quillscore" quillscore README.md
```

</details>

## Quick start

Grade a file:

```console
$ quillscore post.md

# quillscore report — post.md

**10 findings** — 0 error, 1 warning, 9 info.

## Scorecard
- **slop** — grade B (0E / 1W / 9I)

## Findings

### slop
- **warning** · Section 'Overview', paragraph 1
  - why: Filler / weak opener: "Certainly,".
  - before: "Certainly,"
  - after: Open with the concrete point instead.
  … (more findings)
```

Each finding is located the way a **writer** thinks — *"Section 'Overview', paragraph 1"* — quotes the **before**, and gives a concrete **after**. No line/column hunting.

More ways to run it:

```bash
quillscore "docs/**/*.md"                  # grade a whole folder / glob
quillscore post.md --format scorecard      # compact terminal table
quillscore post.md --format json -o r.json # machine-readable (stable / diffable)
quillscore post.md --fail-on warning       # exit non-zero on warnings (CI gate)
quillscore post.md --show-lines            # add line/col for editors
quillscore post.md --only slop_rules       # run specific checks
```

`quillscore` reads `.md`, `.markdown`, and `.txt`. A folder or glob grades every matching file; a file you name explicitly is read as-is.

**Exit codes:** `0` clean · `1` gating findings present (see `--fail-on`) · `2` bad input.

## What it checks

Working today — fully **offline**, with **zero telemetry**:

| Check | Flags |
|---|---|
| **structure** | unclosed code fences, heading-level jumps, missing image alt text, relative/scheme-less links |
| **slop** | overused AI-associated words, weak/filler openers, "not X but Y", heavy em-dash use, decorative-emoji clusters |
| **readability** | hard / very-hard sentences, with inline code preserved in quotes and excluded from grading (needs the `readability` extra) |

**On the roadmap:** grammar/usage (proselint), optional style packs (Vale), and URL input. AI-powered passes will add residual AI-slop judgment, content architecture review, an *advisory* go/no-go, and a fact-check that cites a source or abstains. The AI model will be swappable via one config value. Credentials always come from your environment, never a config file.

## Configuration

All optional. Drop a `quillscore.toml` in your project (or a `[tool.quillscore]` table in `pyproject.toml`):

```toml
[quillscore]
report_format = "markdown"   # markdown | scorecard | json
audience = "developer"

[quillscore.gate]
severity = "error"           # findings at/above this fail the run
```

## Principles

Advisory, not authority (no bare pass/fail) · never silently edits your writing · offline core with zero telemetry · Apache-2.0, no copyleft in the base install · no secrets, no phone-home. It **complements** page-level agent-doc scorers like [afdocs](https://afdocs.dev) rather than reimplementing them.

## How it works

For the architecture, data model, check design, and reproducibility guarantees, see **[DESIGN.md](DESIGN.md)**.

## Contributing

Contributions welcome. See **[CONTRIBUTING.md](CONTRIBUTING.md)** for the dev loop and **[SECURITY.md](SECURITY.md)** to report a vulnerability. By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

[Apache-2.0](LICENSE).
