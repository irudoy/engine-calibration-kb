# Knowledge Base Schema

This file defines the canonical authoring contract, node taxonomy, edge ontology, and validation rules for `engine-calibration-kb`.

## 1. Repository Layers

| Layer | Directory | Ownership | Purpose |
|---|---|---|---|
| Layer 0 (Bootstrap) | `bootstrap/` | Hand-authored | Compact startup context loaded at the start of a calibration task (core invariants + ECU taxonomy + quick formulas + profile overlays). |
| Layer 1 (Topics) | `topics/<domain>/<slug>.md` | Hand-authored | Canonical technical articles with structured TOML frontmatter, explicit typed graph edges, L1 summary block, and full L2 technical content. |
| Metadata | `domains.toml`, `sources.toml`, `sources.lock.toml` | Hand-authored + lockfile | Canonical domain registry, open-source provenance catalog, and reproducible fetch lockfile (`sha256`, timestamps, file counts). |
| Local Reference Cache | `raw/` (gitignored) | Fetched (`tools/kb.py refs fetch`) | Locally cached open PDFs, HTML pages, shallow git clones, optional user-supplied `raw/local/<id>/` books, and extracted plain text in `raw/_text/<id>/`. |
| Compiled Artifacts | `build/` | Generated (`tools/kb.py build`) | Deterministic `graph.json`, `GRAPH_REPORT.md`, `tree.json`, and ephemeral `index.sqlite` (FTS5). Never edit `build/` by hand. |

## 2. Topic Frontmatter Format

Every topic file in `topics/<domain>/<slug>.md` begins with a TOML frontmatter block delimited by `+++` lines:

```toml
+++
id = "wall_wetting_fuel_film"
title = "Transient Fueling & Wall-Wetting (X-tau / EAE)"
domain = "04-fueling-si"
kind = "model"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru", "gm_vve", "ford_hdfx"]
keywords = ["wall wetting", "x-tau", "tau-x", "eae", "acceleration enrichment", "tip-in", "fuel film"]
sources = ["guzzella_onder_ice", "ms3_tunerstudio_ref", "giryavets_engine_control", "banish_engine_mgmt"]
updated = "2026-12-03"
summary_l0 = "Models intake runner liquid fuel film deposition (X) and evaporation (tau) so rapid throttle changes do not cause tip-in lean spikes or tip-out rich overshoots."

[[edges]]
type = "depends_on"
target = "injector_characterization"
note = "Dead-time and low-pulsewidth nonlinearity must be accurate before calibrating transient adders."

[[edges]]
type = "causes_symptom"
target = "symptom_tip_in_lean_stumble"
note = "Insufficient film-deposition compensation causes immediate lean excursion on rapid TPS opening."
+++
```

### Required Frontmatter Fields

* `id` (string): Globally unique `snake_case` identifier.
* `title` (string): Clear technical title.
* `domain` (string): Must match an `id` declared in `domains.toml` and the parent directory name under `topics/`.
* `kind` (string): One of:
  * `physics` -- physical laws, combustion, thermodynamics, gas dynamics
  * `sensor` -- physical sensors, trigger wheels, signal conditioning
  * `actuator` -- injectors, coils, DBW, OCV, wastegates, VGT, EGR valves
  * `model` -- mathematical estimation models (air charge, wall-wetting, torque, EGT)
  * `control` -- open/closed-loop control strategies and PID loops
  * `platform` -- specific OEM or standalone ECU architecture and map conventions
  * `symptom` -- observable drivability, datalog, or failure symptoms for reverse diagnosis
  * `procedure` -- calibration workflows, test-bench/road procedures, DoE methods
  * `safety` -- protection cutoffs, knock/EGT/overspeed limits, validation gates
  * `fuel` -- fuel chemistry, flex-fuel blending, alternative fuel properties
* `profiles` (list of strings): Non-empty subset of `["si", "diesel", "hev", "alt-fuel", "motorsport"]`.
* `ecu_families` (list of strings): Applicable ECU classes (e.g. `"standalone"`, `"bosch_motronic"`, `"bosch_edc"`, `"siemens_ms4x"`, `"hitachi_nissan"`, `"denso_subaru"`, `"gm_vve"`, `"ford_hdfx"`, `"saab_trionic"`, `"hev_supervisor"`, `"all"`).
* `keywords` (list of strings): High-signal search terms, map names, acronyms, and equations.
* `sources` (list of strings): Non-empty list of source IDs defined in `sources.toml`.
* `updated` (string): ISO date `YYYY-MM-DD`.
* `summary_l0` (string): Single-sentence L0 summary (<= 220 characters) used for routing and `tree.json`.
* `edges` (optional array of tables `[[edges]]`): Each entry has `type`, `target` (existing topic `id`), and `note` (concise mechanistic explanation).
* `citations` (optional array of tables `[[citations]]`): Pinpoint provenance entries linking key equations or claims to exact sections/pages in fetched sources: `{ source = "<source_id>", section = "Section/Page", fact = "Short verified claim" }`. Every `citations[].source` must exist in `sources.toml`.

## 3. Typed Edge Ontology

Every `[[edges]]` entry must use one of these 7 semantic types:

| Edge Type | Direction (`source -> target`) | Meaning |
|---|---|---|
| `affects` | `A affects B` | Physical or mathematical coupling: changing A shifts B (used by `impact`). |
| `depends_on` | `A depends_on B` | Calibration prerequisite: B must be calibrated/verified before A. Must form a DAG (acyclic). |
| `constrained_by` | `A constrained_by B` | Operating envelope or limiter: A is bounded by protection/limit B. |
| `causes_symptom` | `A causes_symptom B` | Diagnostic link: miscalibration or fault in A produces symptom B (used by `diagnose`). |
| `implemented_by` | `A implemented_by B` | Platform mapping: abstract concept A is realized by platform-specific mechanism B. |
| `tradeoff_with` | `A tradeoff_with B` | Engineering trade-off between competing physical objectives (e.g. NOx vs soot). |
| `related_to` | `A related_to B` | Close conceptual link not covered by the stronger causal types above. |

## 4. Required Body Structure (L1 / L2 Split)

To enable token-efficient progressive disclosure (`kb.py show <id> --level l1` vs `l2`), every topic body must start with an explicit L1 section followed by L2 sections:

```markdown
## L1: Core Invariants & Equations
- Concise bullet points (~150-350 words) with key equations, physical invariants, calibration order, and hard safety bounds.

## Physical Principle & Equations
...

## ECU Implementation Patterns
...

## Calibration Procedure & Dependencies
...

## Failure Modes & Safety Limits
...
```

For `kind = "symptom"` topics, the L2 sections may use: `## Observable Datalog Signatures`, `## Ranked Root Causes & Isolation Checks`, and `## Corrective Actions & Safety Checks`.

## 5. Quality & Validation Gates (`tools/kb.py check`)

1. All TOML frontmatter parses cleanly and contains every required field with valid enum values.
2. Every `domain` matches both `domains.toml` and its parent directory under `topics/`.
3. Every `id` is globally unique.
4. Every `sources` entry exists in `sources.toml`.
5. Every `edges.target` resolves to an existing topic `id` (no dangling links, no self-loops).
6. The `depends_on` subgraph is strictly acyclic (DAG).
7. Every topic contains an `## L1:` section and a `summary_l0` within 220 characters.
8. Bootstrap size budget: `kb.py bootstrap --profile all` stays under 34 KB (and each single profile stays under 24 KB) so startup context stays compact and bounded O(1) as the topic count grows.
9. Compiled artifacts (`build/graph.json`, `build/GRAPH_REPORT.md`, `build/tree.json`) match the current source tree.
