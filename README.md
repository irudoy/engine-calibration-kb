# Engine Calibration Knowledge Base

A local, self-contained, graph-compiled knowledge base covering internal combustion engine calibration across physics, sensors, control theory, spark-ignition (SI), compression-ignition (diesel), hybrid powertrains (HEV/PHEV), alternative fuels, motorsport strategies, and OEM/standalone ECU architectures.

Designed for two primary workflows:
1. **Compact agent bootstrap** (`bootstrap/`) -- deterministic, profile-scoped startup context loaded before starting a calibration or reverse-engineering task.
2. **Graph-assisted technical lookup** (`topics/` + `build/` + `tools/kb.py`) -- fast local FTS5 + Personalized PageRank (PPR) search, causal impact analysis, dependency path tracing, and symptom diagnosis with zero external dependencies (Python 3.11+ standard library only).

## Architecture

```text
engine-calibration-kb/
|-- domains.toml         # Canonical registry of 15 calibration domains
|-- sources.toml         # Provenance registry of open technical sources and textbooks
|-- sources.lock.toml    # Reproducible fetch/extraction lockfile (sha256, file counts)
|-- SCHEMA.md            # Frontmatter, typed-edge ontology, and L1/L2 authoring contract
|-- bootstrap/           # Layer 0: hand-curated startup context + profile overlays
|   |-- 00-core-invariants.md
|   |-- 01-ecu-taxonomy.md
|   |-- 02-formulas-quickref.md
|   `-- profiles/
|       |-- si.md
|       |-- diesel.md
|       |-- hev.md
|       |-- alt-fuel.md
|       `-- motorsport.md
|-- topics/              # Layer 1: 71 domain-grouped Markdown cards (10 symptoms, 6 ECU platforms)
|-- bench/
|   `-- queries.toml     # Regression benchmark suite (search, diagnose, impact, path)
|-- build/               # Compiled deterministic outputs (`kb.py build`)
|   |-- graph.json       # Full typed graph, centrality metrics, communities, topo order
|   |-- GRAPH_REPORT.md  # God nodes, communities, calibration order, cross-domain bridges
|   |-- tree.json        # Hierarchical L0 domain/topic tree
|   `-- index.sqlite     # Local SQLite FTS5 index (gitignored, rebuilt automatically)
|-- tools/
|   |-- kb.py            # Zero-dependency CLI (build, bootstrap, search, show, impact, path, diagnose, calc, stats, feedback, check, bench)
|   |-- calc.py          # Physics-grounded engineering calculators (Draper knock, injector/KRKTE, E85, air mass, turbo, EOI, MAF, BMEP)
|   |-- mcp_server.py    # Zero-dependency local MCP server over stdio (JSON-RPC 2.0)
|   |-- telemetry.py     # Local JSONL usage/feedback loop (OTel GenAI SemConv) and optional OTLP/HTTP traces/metrics/logs exporter
|   `-- refs.py          # Reference fetcher, extractor, OCR fallback, and raw corpus search engine
`-- tests/
    `-- test_kb.py       # Unit, integrity, MCP, and benchmark tests (`python3 -m unittest`)
```

## Quick Start

```bash
# Build compiled graph, report, tree, and local FTS5 index
python3 tools/kb.py build

# Validate schema, provenance, DAG acyclicity, typography, sign gates, budgets, and build freshness
python3 tools/kb.py check

# Run retrieval, symptom diagnosis, impact, and causal path regression benchmarks
python3 tools/kb.py bench

# Print startup context for an agent (profiles: all, si, diesel, hev, alt-fuel, motorsport)
python3 tools/kb.py bootstrap --profile si

# Search using FTS5 BM25 + graph Personalized PageRank (returns direct hits + 1-2 hop neighbors)
python3 tools/kb.py search "wall wetting tip-in lean"

# Read a topic at L0 (1 line), L1 (invariants + equations + edges), or L2 (full article)
python3 tools/kb.py show <topic_id> --level l1

# Trace what physically or procedurally changes when modifying a parameter/subsystem
python3 tools/kb.py impact <topic_id>

# Find the shortest causal/dependency path between two concepts
python3 tools/kb.py path <from_id> <to_id>

# Reverse-trace root causes for a drivability or datalog symptom
python3 tools/kb.py diagnose "lean spike"

# Run verified engineering calculators (list all or compute specific metrics)
python3 tools/kb.py calc list
python3 tools/kb.py calc knock_freq --bore-mm 85
python3 tools/kb.py calc ethanol --e-pct 85 --base-pct 0
python3 tools/kb.py calc injector --rated-cc-min 440 --disp-l 2.0 --cylinders 4
python3 tools/kb.py calc diesel_eoi --rpm 4000 --duration-us 1200 --soi-btdc 14 --iq-mg 65 --air-mg-stroke 1150

# List domains, coverage, or source provenance
python3 tools/kb.py list
python3 tools/kb.py sources

# Inspect local usage telemetry, effectiveness signals, and KB improvement gaps
python3 tools/kb.py stats
python3 tools/kb.py stats --days 30 --gaps

# Record, list, and resolve explicit KB quality feedback
python3 tools/kb.py feedback add --verdict missing --query "x-tau" --note "Add typical tau vs ECT range"
python3 tools/kb.py feedback list --status open
python3 tools/kb.py feedback resolve <fb_id> --note "Updated topic card"

# Manage local raw/ reference cache (gitignored) and sources.lock.toml (tracked)
python3 tools/kb.py refs status
python3 tools/kb.py refs coverage
python3 tools/kb.py refs verify
python3 tools/kb.py refs fetch
python3 tools/kb.py refs search "wall wetting"
python3 tools/kb.py refs probe "https://www.ecumaster.com/user-manuals/"
```

For portal-gated racing ECU software (`motec_manuals`, `haltech_manuals`, `emtron_manuals`, `syvecs_manuals`) or local textbooks (`reference-book`), drop downloaded `.exe`/`.msi`/`.zip`/`.chm`/`.pdf` files into `raw/local/<source_id>/` and run `python3 tools/kb.py refs fetch --id <source_id>` -- the extractor recursively unpacks nested archives/CHMs and extracts plain text into `raw/_text/<source_id>/`.

## Local MCP Server & Agent Integration

`tools/mcp_server.py` exposes the entire knowledge base over standard MCP JSON-RPC 2.0 stdio with zero external dependencies:
- **Tools:** `engine_calibration_kb_bootstrap`, `engine_calibration_kb_search_topics`, `engine_calibration_kb_get_topic`, `engine_calibration_kb_diagnose_symptom`, `engine_calibration_kb_trace_impact`, `engine_calibration_kb_find_causal_path`, `engine_calibration_kb_list_domains`, `engine_calibration_kb_search_manuals`, `engine_calibration_kb_calculate`, `engine_calibration_kb_log_feedback`.
- **Resources:** `engine-calibration-kb://bootstrap/all`, `engine-calibration-kb://graph/report`, `engine-calibration-kb://domains`.

Example MCP client configuration (`mcpServers`; point `command` at a Python 3.11+ binary):

```json
{
  "mcpServers": {
    "engine-calibration-kb": {
      "command": "python3",
      "args": ["/path/to/engine-calibration-kb/tools/mcp_server.py"]
    }
  }
}
```

When using the CLI directly instead of MCP, instruct the agent at the start of a calibration task to:
1. Run `python3 /path/to/engine-calibration-kb/tools/kb.py bootstrap --profile <profile>` to load core invariants, taxonomy, formulas, and the graph map.
2. Use `search`, `diagnose`, `show --level l1`, `impact`, and `path` to pull only the exact nodes needed instead of loading the entire repository.
3. Escalate to `show --level l2` or `refs search` only for the specific topics and primary references relevant to the active decision.

## Usage Telemetry, Feedback Loop & OpenTelemetry Export

Both the MCP server and CLI query commands record lightweight, fail-silent usage events to local `logs/usage.jsonl` (gitignored) using OpenTelemetry GenAI Semantic Conventions (`gen_ai.operation.name`, `gen_ai.tool.name`, `duration_ms`, `error.type`) plus KB-specific signals (`kb.channel`, `kb.hit_count`, `kb.top_id`, `kb.top_score`, `kb.level`, `kb.path_mode`, `kb.calculator`). Explicit outcome feedback (`helpful`, `partial`, `missing`, `inaccurate`) is logged append-only to `logs/feedback.jsonl` via `kb.py feedback` or MCP `engine_calibration_kb_log_feedback`.

- Analyze effectiveness and detect zero-hit queries, weak search scores, `KB -> manual` fallbacks, query reformulation loops, abandoned top-1 hits, unreachable graph paths, `L1 -> L2` escalations, tool errors, and open feedback items:
  ```bash
  python3 tools/kb.py stats
  python3 tools/kb.py stats --days 30 --gaps
  ```
- Export standard OTLP/HTTP JSON traces (`/v1/traces`), Prometheus-compatible cumulative metrics (`/v1/metrics`: `kb_tool_calls`, `kb_tool_duration`, `kb_search_zero_hits`, `kb_feedback`), and feedback logs (`/v1/logs`) to any OpenTelemetry Collector (Grafana `otel-lgtm`, Tempo/Prometheus/Loki, Jaeger, Arize/Phoenix) with zero extra dependencies by setting standard OTel environment variables:
  - `OTEL_EXPORTER_OTLP_ENDPOINT` (e.g., `http://127.0.0.1:4318`) or per-signal `OTEL_EXPORTER_OTLP_{TRACES,METRICS,LOGS}_ENDPOINT`
  - `OTEL_EXPORTER_OTLP_HEADERS`, `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES`, and optional W3C `TRACEPARENT`
- Disable local and OTLP telemetry completely with `ENGINE_KB_TELEMETRY=0`, or redirect log files with `ENGINE_KB_TELEMETRY_PATH` / `ENGINE_KB_FEEDBACK_PATH`.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT -- see [LICENSE](LICENSE).
Note: third-party reference materials cached locally under `raw/` (gitignored) remain subject to their respective publishers' licenses.
