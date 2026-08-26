# Contributing to quillscore

Thanks for your interest in improving quillscore! This project grades the quality
of developer-facing content. Contributions of all kinds are welcome — bug reports,
new checks, docs, and fixtures.

## Development setup

Requires **Python ≥ 3.11**.

```bash
git clone https://github.com/msampathkumar/quillscore
cd quillscore

# editable install with all features + the dev toolchain
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## The dev loop

Run all of these before opening a pull request — they must be green:

```bash
ruff format .      # format
ruff check .       # lint
mypy               # type-check (strict)
pytest             # tests
```

## Tests are not optional

Every behavior change needs a real test. The suite includes:

- **Unit tests** per check (`tests/test_check_*.py`).
- **Golden fixtures** — `tests/fixtures/inputs/*.md` render to expected reports.
  Add or edit an input, run `pytest`; a changed report fails with a diff. When the
  change is intended, refresh the golden:
  `QUILLSCORE_UPDATE_FIXTURES=1 pytest`.
- **Validation corpus** — `tests/corpus/{good,slop,esl}` proves the tool
  discriminates quality and never penalizes non-native-English (ESL) writing.
- **Offline guarantee** — `tests/test_offline_no_egress.py` proves the
  deterministic core makes zero network calls.

## Design principles (please respect them)

- **Advisory, not authority** — no bare GO/NO-GO; findings carry evidence, a human decides.
- **Never silently edits** author text.
- **Offline core, zero telemetry** — the deterministic core must not phone home.
- **Human-first feedback** — locate findings the way a writer thinks (section,
  paragraph, quoted text), not primarily by line/column.
- **Apache-2.0 clean** — the base install stays pure-Python with no copyleft deps.

## Pull requests

- Keep changes focused and small.
- Update docs and tests in the same PR.
- Make sure `ruff`, `mypy`, and `pytest` are green (CI runs them on Linux, macOS,
  and Windows across Python 3.11–3.13).

## License

By contributing, you agree that your contributions are licensed under the
[Apache-2.0 License](LICENSE).
