# Engine Calibration Knowledge Base - Agent Rules

## Hard constraints

- Write all repository content (topics, bootstrap, docs, code, tests, commits) in English using pure ASCII.
- Keep `tools/` strictly Python 3.11+ standard library only (zero external dependencies).
- Never edit `build/` by hand; regenerate it with `python3 tools/kb.py build`.
- Follow `SCHEMA.md` for topic frontmatter, typed edges, L1/L2 split, and bootstrap size budgets.

## Engineering workflow

- Verify formulas, units, OEM symbols, and safety limits against cached primary sources (`python3 tools/kb.py refs search "<query>"`) before editing `bootstrap/` or `topics/`.
- Keep `bootstrap/02-formulas-quickref.md`, `topics/`, and `tools/calc.py` mathematically consistent.
- When adding a topic, symptom, or platform card, add regression assertions in `bench/queries.toml`.
- When adding a source to `sources.toml`, check for SHA-256 duplicates in `raw/local/` and update `sources.lock.toml` via `python3 tools/kb.py refs fetch --id <source_id>`.

## Gates and commits

Run before committing:

```bash
python3 tools/kb.py build
python3 tools/kb.py check
python3 tools/kb.py bench
python3 -m unittest discover -s tests -v
```

- Use Conventional Commits (`type(scope): description`) in concise present-tense English, without breaking-change markers (`!`).
