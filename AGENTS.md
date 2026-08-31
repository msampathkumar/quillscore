# AGENTS.md — quillscore

> **What this file is.** AGENTS.md captures the things that guide *how this project is built*: its **goals**, the **guidelines that drive development**, and the **workflow and rules** contributors (human or AI) should follow. It is the orientation doc you read before writing code here.
>
> **Where technical detail lives.** Anything about *how the system works internally* — architecture, the data model, check design, reproducibility guarantees — lives in **[DESIGN.md](DESIGN.md)**, not here. If you're looking for pipeline internals, read that. User-facing usage lives in the **[README](README.md)**.

## 1. Goal

Build a tool that grades the quality of developer-facing content — a Markdown/text file, a folder, or (later) a published URL — and returns **human-first, actionable, before→after feedback**. It combines **deterministic language tools** (readability, style, structure, "slop" detection — offline and reproducible) with **swappable-model AI passes** (added incrementally on the roadmap). It is offline-capable, permissively licensed, and does not phone home.

## 2. Objectives & scope

**In scope**
- Pre-publish quality checking for developer docs, blogs, and drafts.
- A one-command install; a fast, reproducible, offline deterministic core.
- Feedback a writer can act on: quoted text + a concrete fix, located the way a writer thinks.

**Out of scope (non-goals)**
- Whole-**site** crawling — this grades a page/file; it complements page scorers like [afdocs](https://afdocs.dev) rather than reimplementing them.
- Publishing/CMS integration.
- Security, legal, or leak review — that stays with humans.
- Being the final approver — output is **advisory**; a human decides.
- Silently editing author text.
- A single collapsed "one true score" that hides the individual findings.
- Copyleft or heavyweight runtime dependencies in the base install.

## 3. Status

- **Working today:** the deterministic core — `quillscore <file|dir|glob>`, offline, reproducible (structure, slop, readability checks; Markdown/text input; markdown/scorecard/json reports).
- **Roadmap:** grammar/usage (proselint), optional style packs (Vale), single-URL input, and the AI passes (residual AI-slop judgment, content architecture, an advisory go/no-go, and a cited fact-check). Architecture + the ordered Phase-2 build plan: DESIGN.md §10–§12.

## 4. Guidelines that drive development

These are the **hard design lines** — the reasons the tool behaves the way it does. Don't cross them without a deliberate, discussed decision.

1. **Advisory, not authority.** No bare pass/fail verdict; findings are evidence-linked; a human decides.
2. **Never silently edits.** Fixes are shown as before→after; they apply only on an explicit opt-in, and refuse on a content-hash mismatch.
3. **Fact-check cites or abstains.** A claim is backed by a fetched, verified source, or it is marked unverifiable — never asserted from model memory.
4. **Deterministic checks gate; AI checks annotate** (unless the user opts in with `--fail-on`).
5. **Offline core, zero telemetry.** The deterministic core makes no network calls and phones nothing home.
6. **Human-first feedback.** Locate findings in writer terms (section / paragraph / sentence) with the quoted "before" and a concrete "after"; line/column is secondary (JSON / `--show-lines`).
7. **Permissive & light.** Apache-2.0; a pure-Python base; no copyleft or heavy runtime bundled — heavier or network features live behind optional extras.
8. **No secrets** anywhere in code, config, reports, or logs. Model credentials come only from the ambient environment.
9. **Reproducible AI.** Temperature 0, pinned model, versioned prompts, schema-constrained output, content-keyed cache.
10. **Complement, don't duplicate.** Grade content quality; leave site crawling to the tools built for it.

## 5. Workflow & rules

**Dev loop (every change):** edit → `ruff format . && ruff check .` → `mypy` → `pytest -q`. Proven, not asserted — run it, don't claim it. The deterministic tests block network access (proving zero egress); AI tests mock the model client.

**Fixtures loop:** add or edit a sample under `tests/fixtures/inputs/`, run `pytest`; a changed report fails with a diff. When the change is intended, refresh the golden with `QUILLSCORE_UPDATE_FIXTURES=1 pytest`. Keep adding cases.

**Definition of done (per change):** real tests added/updated; `ruff` + `mypy` (strict) + `pytest` all green; no hard design line crossed; the reproducibility golden still passes.

**Repo hygiene:** the base install stays pure-Python and permissive; new heavy/network deps go behind an extra, never the base. Never add telemetry. Never commit secrets, caches, or virtualenvs.

**Extensibility (plugin design).** Model/agent backends are plugins behind an abstraction: the core depends on interfaces (a `ModelClient` Protocol carried on `CheckContext`), never on an AI/network SDK. Concrete backends (LiteLLM, ADK) live behind extras and are selected by a config string — no auto-discovery. A base class is introduced only where it carries real shared behavior (e.g. `AICheck`); prefer Protocols otherwise. An import-guard test keeps AI SDKs out of the core. Full blueprint: **[DESIGN.md](DESIGN.md) §10**.

**Contributing:** see **[CONTRIBUTING.md](CONTRIBUTING.md)** for setup and the PR flow, and **[SECURITY.md](SECURITY.md)** to report a vulnerability. Participation is under the [Code of Conduct](CODE_OF_CONDUCT.md).

## 6. Map of the docs

| Doc | Answers |
|---|---|
| **README.md** | How do I install and use it? |
| **AGENTS.md** (this file) | What are we building, why, and how do we work? |
| **DESIGN.md** | How does it work internally? |
| **CONTRIBUTING.md** | How do I set up and submit a change? |
