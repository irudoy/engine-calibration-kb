# Engine Calibration Knowledge Base - Agent Rules

This repository maintains a self-contained, zero-dependency, graph-compiled knowledge base covering internal combustion engine and ECU calibration across SI gasoline, diesel CI, hybrids (HEV/PHEV), alternative fuels, motorsport strategies, and OEM/standalone ECU architectures.

## Repository conventions

- Write all repository content (topics, bootstrap files, documentation, code, tests, and commit messages) in English using pure ASCII characters.
- Keep text declarative and current; do not leave conversation narrative, changelog annotations, or agent/model/tool attribution in repository files or commits.
- Follow the authoring contract in `SCHEMA.md` for frontmatter fields, typed edge semantics, L1/L2 structure, and bootstrap byte budgets.
- Keep all tooling in `tools/` strictly Python 3.11+ standard library only (zero external packages).

## Ownership and generated files

- **Hand-authored sources:** `domains.toml`, `sources.toml`, `SCHEMA.md`, `bootstrap/`, `topics/`, `bench/queries.toml`, `tools/`, `tests/`, and `.github/workflows/`.
- **Generated compiled artifacts:** `build/graph.json`, `build/GRAPH_REPORT.md`, `build/tree.json`, and ephemeral `build/index.sqlite` (gitignored). Never edit `build/` by hand; regenerate via `python3 tools/kb.py build`.
- **Local reference cache:** `raw/` is gitignored and holds downloaded/local source files plus extracted plain text in `raw/_text/`. `sources.lock.toml` tracks reproducible hashes and extraction metadata and is committed.

## Engineering accuracy and safety

- Verify physical equations, units, OEM map mnemonics, and safety bounds against primary references (`python3 tools/kb.py refs search "<query>"`) and built-in calculators (`python3 tools/kb.py calc ...`) before editing `bootstrap/` or `topics/`.
- Keep `bootstrap/02-formulas-quickref.md`, `topics/`, and `tools/calc.py` mathematically consistent.
- Use unambiguous crank-angle sign conventions: write positive `deg BTDC` or positive `deg ATDC` (or negative `deg BTDC`), never double-negative `deg ATDC`.
- Every `[[citations]]` entry must cite a `source` listed in both `sources.toml` and the topic's `sources` array, with a specific section and verified fact.
- Every `kind = "symptom"` topic must have incoming `causes_symptom` edges from its physical/control root causes; every `kind = "platform"` topic must have incoming `implemented_by` edges.
- Keep the `depends_on` subgraph strictly acyclic (DAG) and avoid duplicate `(source, type, target)` edges.

## Adding or updating content

1. Query existing coverage first (`python3 tools/kb.py list`, `search`, `diagnose`, `refs coverage`) to avoid duplicates.
2. When adding a new topic, symptom, or platform card, wire cross-domain edges in the relevant source topics and add regression assertions to `bench/queries.toml`.
3. When adding a new source to `sources.toml`, check for SHA-256 duplicates against existing `raw/local/` files, run `python3 tools/kb.py refs fetch --id <source_id>`, and verify text extraction with `refs status` and `refs search`.
4. After changing `tools/kb.py`, `tools/calc.py`, `tools/mcp_server.py`, or `tools/refs.py`, add or update unit tests in `tests/test_kb.py`.

## Verification gates and git workflow

Run all gates before committing:

```bash
python3 tools/kb.py build
python3 tools/kb.py check
python3 tools/kb.py bench
python3 -m unittest discover -s tests -v
```

- Default branch is `master`.
- Commit coherent, single-purpose changes locally using Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `test`, `ci`, `chore`) with concise present-tense English headers and no breaking-change markers or tool attribution.
- Do not commit anything under `raw/` or `build/index.sqlite`.
- Never push, create remote repositories, or modify external systems without explicit user confirmation.
