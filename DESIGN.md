# DESIGN.md — quillscore technical design

How quillscore is built: a current-state technical reference for contributors and
the curious. User-facing usage lives in the [README](README.md); this document is
the "how it works" underneath it.

## 1. Pipeline

```
input → loader → parse(→Post) → registry.select(config, flags)
      → run checks (deterministic first; AI only on residual/flagged spans)   [AI = roadmap]
      → re-anchor AI quotes on post.raw (drop unlocatable) → aggregate(sort) → Recommendation
      → render (markdown | scorecard | json) → write report → exit code (gate rules)
```

- **Parse once → `Post`.** Every check consumes the same parsed `Post`. No check re-parses.
- **Checks are independent + isolated.** A raising check becomes one `error` finding; the run continues.
- **Deterministic-first.** Cheap rule/stat checks run over full text; AI passes (roadmap) receive only flagged/skeleton spans ("prose ghosting") to cut tokens.
- **Single engine.** `engine.analyze(source, raw, ...)` is the one pipeline shared by the CLI and the tests — no divergent second implementation. Interactive mode (roadmap) reuses it too.

## 2. Core data contracts (`src/quillscore/models.py`)

Pydantic v2. `SCHEMA_VERSION` (in `__init__.py`) stamps the serialized envelope.

- **`Post`** — `source`, `raw` (offset source of truth), `prose` (code/frontmatter/URLs stripped), `offset_map`, `frontmatter`, `media[]`, `links[]`, **`blocks[]`**, `content_hash` (sha256 of raw). `Post.compute_hash(raw)`.
- **`ProseBlock`** — `text`, `kind` (paragraph|heading|list_item), `section` (nearest heading), `paragraph` (1-based), `line` (1-based raw line). Enables writer-style locators.
- **`Locator`** — **human-first**: `label` ("Section 'Install', paragraph 2, sentence 3"), `section`, `paragraph`, `sentence`, `excerpt` (the "before"); **machine-secondary**: `path`, `line`, `col`, `end_line`, `end_col` (1-based, Unicode codepoints).
- **`Finding`** (the stable spine) — `check_id`, `kind` (deterministic|ai), `category`, `severity` (error|warning|info), `locator`, `message` (why), `suggestion` (the concrete "after"), `evidence[]`, `confidence` (AI), `suggested_fix` (`SpanFix`, never auto-applied), `sources[]`, `model_id`, `prompt_version`. `sort_key()` = `(path, line, col, severity, check_id, message)`.
- **`SpanFix`** — `start`, `end` (codepoint offsets), `replacement`, `anchor_hash` (content hash at suggestion time; apply refuses on mismatch → no silent corruption).
- **`Recommendation`** — `verdict` (GO-recommended|NO-GO-recommended|NEEDS-REVIEW), `advisory=True`, `caveats[]` (each links findings), `confidence`. Never bare. (AI-produced; `None` for deterministic-only runs.)
- **`Report`** — `schema_version`, `post_source`, `findings[]`, `category_rollup{category→CategoryScore}`, `recommendation?`, `run_meta`. `sorted_findings()`.
- **`RunMeta`** — tool/schema version, model id, prompt versions, `checks_run`, `checks_skipped{id→reason}`, `offline`, `content_hash`, `timestamp` (volatile).
- **`Check` protocol / `CheckContext`** — `id, category, kind, check_version, needs_network, needs_secrets, weight, depends_on`, `run(post, ctx) -> list[Finding]`.

**Determinism helpers:** `canonical_dict`/`canonical_json` sort findings and drop volatile fields (`run_meta.timestamp`) → byte-stable output for goldens. `line_col_from_offset(text, offset)` → 1-based codepoint (line, col).

## 3. Module map (`src/quillscore/`)

| Module | Status | Purpose |
|---|---|---|
| `__init__.py` | ✅ | `__version__`, `SCHEMA_VERSION` |
| `models.py` | ✅ | all data contracts + canonical serialization + offset helper |
| `errors.py` | ✅ | `QuillscoreError`, `InputError` |
| `loader.py` | ✅ | file / dir / glob → `LoadedSource`; `.md`/`.markdown`/`.txt`; paths normalized relative to input root (POSIX; never absolute) |
| `parse.py` | ✅ | markdown-it-py → `Post`; excludes code/frontmatter/URLs; keeps link text; structural coords; media/links |
| `registry.py` | ✅ | `CheckRegistry` + `run_checks` (per-check isolation) |
| `aggregate.py` | ✅ | `category_rollup` + grade + `build_report` |
| `engine.py` | ✅ | `analyze()` — the one pipeline |
| `config.py` | ✅ | `quillscore.toml` / `[tool.quillscore]` loader |
| `render/{markdown,scorecard,json_out}.py` | ✅ | human-first md, plain scorecard, canonical json |
| `cli.py` | ✅ | typer app: bare `quillscore <target>` + `--version`; flags `--format/-f`, `--report/-o`, `--only`, `--fail-on`, `--show-lines`, `--offline` |
| `checks/deterministic/{readability,structure,slop_rules}.py` | ✅ | the working checks |
| `checks/_util.py` | ✅ | human-locator + sentence-split helpers |
| `checks/__init__.py` | ✅ | `default_registry()` |
| `checks/deterministic/proselint_check.py` | ▪ TODO | grammar/usage (deferred — see §7) |
| `checks/deterministic/vale.py` | ▪ TODO | optional Vale style pack |
| `models_client.py`, `cache.py`, `prompts/`, `checks/ai/*`, `agent.py` | ▪ TODO | AI layer |

## 4. Stack + rationale

Python ≥3.11 (stdlib `tomllib`, `StrEnum`) · **hatchling** (src layout, data files) · **typer**+**rich** (CLI) · **pydantic v2** (models = validation + JSON schema for future structured LLM output) · **markdown-it-py** (token stream with line maps) · **textstat** (MIT, readability) + **proselint** (BSD-3, usage) as the pure-Python core · **Vale** (MIT Go binary) as an optional enhancement · **LiteLLM** for a swappable model + optional **google-adk** for chat · **trafilatura** (Apache-2.0 ≥1.8) for URL → Markdown · **platformdirs** (cache/config outside the repo). Dev: **ruff**, **mypy** (strict), **pytest** (+syrupy). Heavy/copyleft/network deps sit behind extras: `url`, `ai`, `adk`, `grammar` — base stays permissive + pure-Python + offline.

## 5. Checks

**Implemented (deterministic, offline):**
- `readability` — Flesch-Kincaid grade per sentence; ≥14 = very-hard (warning), ≥10 = hard (info); min 14 words; sentence quoted + suggestion. Inline code is retained in quotes and excluded from sentence splitting, word counts and grading. Requires the `readability` extra; without it, the check reports a visible skip (never a silent false-clean).
- `structure` — unclosed code fences (odd ``` count), heading-level jumps, missing image alt, relative/scheme-less links.
- `slop_rules` — overused AI-associated vocabulary, weak/filler openers, "not X but Y", em-dash overuse (doc-level density), decorative-emoji clusters. Advisory + quoted; **never** a bare "AI-generated" verdict; sentence-rhythm deliberately excluded (ESL-bias risk).

**Planned:** proselint (usage), Vale (style packs), and the AI passes (slop-residual, content architecture incl. media, intent classify + advisory go/no-go, cited fact-check).

## 6. Reproducibility, offline, config

- **Reproducible deterministic output:** stable finding sort + `canonical_json` (no timestamp/abs-path) → byte-identical across machines. Golden fixtures assert it.
- **Offline:** deterministic core = zero network, zero telemetry. `--offline` (and `--only deterministic`) forces the network/AI tier to skip cleanly. AI reproducibility (roadmap) is cache-scoped: temp 0 + pinned model + versioned prompt + cache keyed on `(content_hash + prompt_version + model_id + schema_hash)`.
- **Config precedence:** CLI flags > `[tool.quillscore]` in pyproject > `quillscore.toml` (cwd upward) > shipped default. Credentials never in config — ambient env only.

## 7. Key technical decisions

- **Name:** distribution / import / command are all **`quillscore`**. GitHub repo `msampathkumar/quillscore`.
- **Single bare command:** the CLI is `quillscore <target>` (one Typer command), not a subcommand tree — the tool does one thing. `--version` is a flag.
- **Vale pure-Python-core-first:** the always-on core is textstat+proselint (no Java, no binary). Vale is a detect-or-fetch enhancement; no bundled binary in 0.1.0 (supply-chain + licensing). Platform wheels deferred.
- **LanguageTool never bundled** — LGPL engine + GPL-3.0 wrapper + Java + ~8 GB n-grams. Only ever a thin HTTP client to a user-run server, behind the `grammar` extra.
- **proselint 0.16 deferred:** its API changed (`tools.lint` gone; global registry not auto-populated; `LintFile.lint(config)` needs the registry bootstrapped via `build_modules_register(modules,'proselint.checks')`). Needs a focused spike; its hedges/weasels/cliches partly overlap the current slop rules.
- **Path normalization** in the loader (relative, POSIX, never absolute) is what makes cross-OS goldens stable.
- **`StrEnum`** for `Kind`/`Severity`/CLI enums (clean JSON values).
- **litellm** pinned `>=1.84`, excluding the compromised 1.82.7/1.82.8.

## 8. Testing

- **Gate:** `ruff format --check`, `ruff check`, `mypy` (strict), `pytest` — full suite green across 3 OS × py3.11–3.13.
- **Unit:** models/canonical/offsets (multibyte), loader (incl. abs-path stability, `.txt` support), parser (exclusions incl. frontmatter), registry isolation, rollup grades, each check (flags known issues, ignores clean text, human locators).
- **CLI:** end-to-end via `CliRunner` (exit codes, JSON validity, `--report`, `--show-lines`, `--version`, missing input).
- **Fixtures harness** (`tests/fixtures/`): `inputs/` (committed) → rendered report vs `expected/` golden (committed); actual to `outputs/` (git-ignored). `QUILLSCORE_UPDATE_FIXTURES=1` refreshes goldens. Semantic assertions: clean=0 findings, slop flagged, structure flagged, **ESL not flagged as slop**, reproducibility.
- **CI** (`.github/workflows/ci.yml`): 3 OS × py3.11–3.13; ruff/mypy/pytest.

## 9. Known limitations

- **Readability vs. Markdown tables:** the readability check treats table rows as prose sentences, so wide tables can raise false "hard sentence" findings. Fix on the roadmap: skip table content in the readability pass.

## 10. AI layer architecture (plugin design — blueprint)

> Roadmap, not built yet. This is the contract the AI layer will follow. Interfaces are written **together with their first real consumer** (Phase 2), not merged ahead of it.

Design goals: keep the offline core free of AI/network dependencies, make model and agent backends swappable as plugins, and let the AI checks share one flow.

- **Dependency inversion (the hard rule).** The pure-Python core defines the seams; concrete backends (LiteLLM, ADK) live behind the `[ai]` / `[adk]` extras and are **never imported by the core**. The core depends on an interface, not on any SDK. An **import-guard test** asserts `litellm` and `google-adk` are absent from the core's import graph — the same discipline as the zero-egress test (§6).
- **`ModelClient` (Protocol, carried on `CheckContext`).** A structural interface for a schema-constrained, temperature-0 generate call, matching the house style (`Check` is a Protocol, not an ABC). The client is wired onto `CheckContext` at the CLI edge — the extension point `CheckContext` already reserves — so an `AICheck` pulls the client off `ctx` and never knows which backend it is. No second registry.
- **Backends (concrete, behind extras, selected by config string).** `LiteLLMClient` (`[ai]`) is the default. `ADKModelClient` (`[adk]`) is an alternative implementation built on Google's ADK. A small internal `dict[str, factory]` maps a config string → backend factory; the CLI constructs only the one backend the user selected. **No entry-point / auto-discovery** — that would make the active backend depend on the ambient install, breaking reproducibility and widening the supply-chain surface.
- **`AICheck` (base class, Template Method).** The one place a base class is warranted: it owns the shared AI-check flow — span-select → cache lookup → schema-constrained model call → re-anchor quotes on `post.raw` → attach confidence — and concrete checks (`slop_residual`, `architecture`, `factcheck`) fill the hooks. AI checks **annotate, never gate** (unless the user opts in with `--fail-on`) and stay off the offline path.
- **Chat / agent surface (deferred).** An `AgentBackend` interface for interactive/agentic use (ADK) is intentionally **not** defined yet — it is last on the roadmap and has no consumer. When it lands it stays firmly behind `[adk]`, is a network + secrets surface, and never touches the gate path.

**Folder layout** (interfaces separate from implementations; package-per-concept):

```
src/quillscore/ai/
  __init__.py
  base.py              # ModelClient (Protocol), AICheck (Template-Method base)
  backends/
    __init__.py        # config-string → factory (internal dict)
    litellm_backend.py # LiteLLMClient          [ai]
    adk_backend.py     # ADKModelClient         [adk]
  checks/
    __init__.py
    slop_residual.py
    architecture.py
    factcheck.py
  prompts/             # versioned prompt templates
  cache.py             # content-keyed reproducibility cache
```

Reproducibility for AI checks follows §6: temperature 0, pinned model, versioned prompt, and a cache keyed on `(content_hash + prompt_version + model_id + schema_hash)`; `RunMeta` records the model id, prompt versions, and the checks that ran.

## 11. Phase 2 build plan (AI layer)

The concrete, ordered plan for building §10. Each step is independently useful, ships with real tests, and holds the Phase-1 gate (`ruff` + `mypy` strict + `pytest`, offline goldens still byte-stable). Recommended model of work: **write each interface in the same change as its first real consumer** — never merge a naked Protocol/ABC.

### 11.1 Contracts (the detail behind §10)

**`ModelClient` (Protocol, on `CheckContext`).** One schema-constrained, temperature-0, version-pinned call:

```python
class ModelClient(Protocol):
    model_id: str

    def run_check(
        self,
        *,
        prompt_id: str,
        variables: dict[str, str],
        schema: type[BaseModelT],
        samples: int = 1,
    ) -> BaseModelT | list[BaseModelT]: ...
```

- **Implementations** (concrete, behind extras, selected by config string via the `backends/` dict-factory): `LiteLLMClient` (`[ai]`, wraps `litellm.completion(..., temperature=0, response_format={"type":"json_schema", ...})`); `ADKModelClient` (`[adk]`, wraps an ADK model connector). The core references only the Protocol.
- **Backends by config string** (LiteLLM format): `openai/<model>`, `gemini/<model>`, `anthropic/<model>`, `ollama_chat/<model>` (offline), plus provider-hosted variants. Empty string or `--offline` → deterministic-only, `ctx.model_client is None`.
- **Auth** comes only from the ambient environment (provider keys / ADC / `GOOGLE_APPLICATION_CREDENTIALS`) — **never** from config or CLI args.
- **`samples > 1`** runs self-consistency; disagreement maps to a `confidence` bucket on the `Finding`. Confidence is sampling disagreement, **not** the model's self-reported percentage.

**`cache.py`.** Content-keyed cache under `platformdirs.user_cache_dir` (never cwd/project tree — a sensitive draft must not land beside the repo). Key = `sha256(content_hash + prompt_version + model_id + schema_hash + variables)`. The **schema hash** is in the key so a schema change never returns a stale, wrong-shaped hit. Any prompt/response audit log is opt-in, cache-dir-scoped, redacted, and never logs secrets.

**`AICheck` (base, Template Method).** Fixed flow: `select_spans(post)` → cache lookup → `ctx.model_client.run_check(...)` → **re-anchor** every verbatim quote via `str.find` on `post.raw`, dropping any critique that will not locate → attach `confidence`/`SpanFix`. Subclasses supply `prompt_id`, response `schema`, span selection, and finding mapping. AI checks **annotate, never gate** unless `--fail-on` is set, and are skipped cleanly whenever `ctx.model_client is None`.

**Trust discipline.** Structured output only. Quotes must re-anchor on `post.raw` or be dropped. Fact-check verdicts are `supported | contradicted | unverifiable`; `supported`/`contradicted` must carry a fetched, verified `source_url`, otherwise the check abstains (`unverifiable`) — never asserted from model memory.

### 11.2 New config keys (add to §6 precedence)

```toml
[quillscore]
model = "openai/gpt-4o"   # any LiteLLM string; "" or --offline → deterministic-only
offline = false
```

`--offline` (flag) and `model = ""` both force the deterministic-only path; credentials are never read from config.

### 11.3 Ordered steps

1. **P2-1 — model plumbing.** `ai/base.py` (`ModelClient` Protocol + `AICheck` base) + `ai/backends/` (`LiteLLMClient`, config-string dict-factory) + `ai/cache.py` + `ai/prompts/` versioning. Wire `model_client` onto `CheckContext` at the CLI edge behind `[ai]`. **Ship with the import-guard test** (core import graph excludes `litellm`/`google-adk`). Tests mock `ModelClient` with recorded responses.
2. **P2-2 — first AI check: `slop_residual`.** Subclass `AICheck`; evidence-quoted findings with `SpanFix`. Add `--apply-fixes` (explicit, per-fix confirm, refuses on `anchor_hash` mismatch — never silent). This is the first real consumer that justifies the P2-1 interfaces.
3. **P2-3 — content `architecture` check + intent `classify`** feeding the advisory `Recommendation` builder (verdict is advisory, links findings, never bare).
4. **P2-4 — single-URL input** (`trafilatura`, `[url]`): URL → Markdown + media refs in the loader; still one page, no crawl.
5. **P2-5 — cited `factcheck` check** (`supported|contradicted|unverifiable`, source-or-abstain).
6. **P2-6 — ADK chat surface** (`AgentBackend`, `[adk]`): linters exposed as ADK function-tools; network + secrets surface, off the gate path. Interface defined only here, with its consumer.

### 11.4 Acceptance criteria (per step)

- Import-guard test proves the offline core never imports an AI/network SDK; the zero-egress deterministic tests stay green.
- AI checks are fully exercised against a **mocked** `ModelClient` (no live calls in the suite); quote re-anchoring drops unlocatable critiques; `--apply-fixes` refuses on hash mismatch; fact-check abstains with no source.
- Deterministic goldens remain byte-identical (AI additions never perturb the deterministic layer).
- `RunMeta` records model id + prompt versions + checks run/skipped for every AI-enabled run.

## 12. Remaining technical work

Proselint bootstrap spike → wire `proselint_check` · Vale detect/fetch (`quillscore setup`) · AI layer per §10–§11 (P2-1…P2-6) · multimodal + score history + skill/extension distribution · formal discrimination-margin metric + hard-negative corpus · release gate → PyPI 0.1.0.
