+++
id = "closed_loop_knock_octane_learning"
title = "Closed-Loop Knock Control, Retard/Recovery, and Adaptive Octane Learning (DAM/IAM/KLR)"
domain = "05-ignition-knock"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["knock control", "knock retard", "IAM", "DAM", "FLKC", "FBKC", "KLR", "WKRA", "octane learning", "high octane", "low octane", "knock enrichment", "boost clamp"]
sources = ["bosch_gasoline_mgmt", "bosch_funktionsrahmen", "kiencke_nielsen_acs", "link_pclink_help", "maxxecu_webhelp", "romraider_docs", "ecutek_manuals"]
updated = "2026-12-03"
summary_l0 = "Explains fast per-cylinder knock retard/recovery dynamics, long-term adaptive octane learning (IAM/DAM, Bosch KLR, GM scalar), and multi-stage knock enrichment and boost-derate escalations."

[[edges]]
type = "depends_on"
target = "knock_detection_windowing_filtering"
note = "Closed-loop retard and octane learning require validated bandpass, windowing, and noise-floor thresholds to avoid false pulls."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Base ignition tables must already sit safely below knock threshold so closed-loop knock acts as protection rather than continuous trim."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Fast knock retard delays combustion phasing immediately on the affected cylinder to suppress autoignition."

[[edges]]
type = "affects"
target = "steady_state_lambda_targeting"
note = "Sustained knock retard triggers protective fuel enrichment (e.g., Bosch KFFDLBTS) to cool end-gas and exhaust valves."

[[edges]]
type = "causes_symptom"
target = "symptom_knock_and_dam_drop"
note = "Sustained knock triggers persistent FLKC/wkr retard and drops global DAM/IAM or pushes Ford OAR positive."

[[edges]]
type = "implemented_by"
target = "platform_hitachi_nissan_and_denso_subaru"
note = "Denso/Subaru (IAM/DAM + FLKC/FBKC) and Hitachi/Nissan (Main vs High-Det) realize multi-layer octane learning."

[[edges]]
type = "implemented_by"
target = "platform_bosch_motronic_and_edc"
note = "Bosch Motronic KLR combines per-cylinder fast retard (wkr), adaptive memory (wkra), and KFFDLBTS enrichment."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Knock Control: Fast Per-Cylinder Retard, Recovery & Adaptive Characteristic Map"
fact = "Upon knock detection on cylinder i, Bosch KLR retards that cylinder immediately by a calibrated step (typically 2-3 deg), holds briefly, and ramps advance back slowly while storing persistent retard in an RPM/load adaptive memory."

[[citations]]
source = "ecutek_manuals"
section = "Subaru / Denso Knock Control (FBKC, FLKC & DAM / IAM)"
fact = "Denso/Subaru ECUs combine fast Feedback Knock Correction (FBKC), cell-based Fine Learning Knock Correction (FLKC), and a global Dynamic Advance Multiplier (DAM/IAM, 0.0-1.0) that scales the entire advance table and gates boost."

[[citations]]
source = "link_pclink_help"
section = "Knock Control: Retard Step, Decay Rate, Max Retard & Trim Tables"
fact = "Per-cylinder knock retard steps immediately on threshold breach up to a configurable max retard ceiling, optionally writing persistent trims into individual cylinder knock tables and triggering safety fuel/boost limits."
+++

## L1: Core Invariants & Equations
- **Three-Layer Knock Control Architecture:**
  1. **Layer 1 -- Fast Per-Cylinder Reactive Retard (`FBKC` / Bosch `wkr[i]` / Standalone Fast Retard):**
     Immediately pulls **`1.5-3.0 deg`** on the specific knocking cylinder on the very next firing cycle (up to `max_retard ~= 8-12 deg`), holds for `N` cycles (`~5-20` cycles or `0.2-0.5 s`), then restores slowly (`~0.1-0.3 deg/s` or `0.25 deg` per `20-50` knock-free cycles). Fast attack, slow decay!
  2. **Layer 2 -- Cell-Specific Long-Term Adaptation (`FLKC` / Bosch `WKRA` / Standalone Knock Trim Table):**
     If the same `(RPM, Load)` cell knocks repeatedly, stores persistent negative trim in RAM/EEPROM so the ECU anticipates the knock zone *before* detonation repeats on the next pull.
  3. **Layer 3 -- Global Octane / Fuel-Quality Multiplier (`IAM` / `DAM` / GM Octane Scalar / Hitachi High-Det Blend):**
     When knock persists across multiple cells (e.g., a tank of bad `87`/`91` RON fuel or broken intercooler pump), drops a global scalar (`1.0 -> 0.5 -> 0.0`), shifting the **entire** timing map toward a safe Low-Octane/High-Det map AND immediately cutting **Target Boost**!
- **Escalation Cascade (When Spark Retard Alone Is Not Enough):**
  Because heavy spark retard raises EGT and cannot stop hot-spot pre-ignition, persistent knock retard above `~4-6 deg` MUST trigger:
  1. **Knock Fuel Enrichment** (e.g., `-0.03 to -0.06` lambda for charge cooling; Bosch `KFFDLBTS`),
  2. **Boost Target / Torque Derate** (cut boost back toward spring pressure until knock clears), and
  3. **Hard Engine Protection Limp/Cut** if knock hits `max_retard` ceiling repeatedly.
- **Anti-Masking Invariant:** Never raise knock thresholds or disable octane learning to "make DAM stay at 1.0." A dropping `DAM`/`IAM` or active `FLKC` is a diagnostic alarm demanding fuel, IAT, mechanical, or base-map investigation.

## Physical Principle & Equations

### 1. Why "Fast Attack, Slow Recovery" Prevents Sawtooth Detonation
If recovery rate is too fast (`e.g., +2 deg/s`), the ECU pulls `3 deg`, waits half a second, marches right back into knock, knocks again, pulls `3 deg`, and repeats -- subjecting the piston ringlands to dozens of knock events per highway pull!
- Ideal dynamics:
  - **Attack:** Immediate `2.0-3.0 deg` step on first event (or proportional to `Knock_Level - Threshold` above heavy knock).
  - **Hold:** Hold full retard for `~0.3-1.0 s` (or `10-30` knock-free events on that cylinder) so end-gas boundary layer cools down.
  - **Restore:** Gradual `0.25-0.5 deg/s` only while engine stays in active load band without knock.

### 2. Why Global Octane Learning (`IAM/DAM`) Must Gate Boost
On turbocharged engines, pulling `6-8 deg` of spark while still holding `1.6 bar` of boost on low-octane fuel creates sky-high `EGT` (`> 950 C`) and severe knock margin stress. Coupling `IAM/DAM < 0.8` directly to a **Boost Target reduction** (e.g., dropping target boost to wastegate spring or low-boost table) immediately reduces cylinder pressure and end-gas temperature, breaking the knock-heat feedback loop.

## ECU Implementation Patterns
- **Denso / Subaru (`FBKC`, `FLKC`, `IAM`/`DAM`):**
  - `Spark = Base_Timing + (DAM * Dynamic_Advance) + FBKC + FLKC`
  - `DAM` starts at `0.5` (older 16-bit) or `1.0` (32-bit/newer) after ECU reset, climbs/drops in `Rough Correction` load zones; `FLKC` learns cell-level `+/-` corrections (`-12 to +2 deg`).
- **Bosch Motronic (`KLR`, `wkr`, `wkra`, `KFFDLBTS`):**
  - Per-cylinder fast retard `wkr[i]` (`0..-12 deg`), adaptive array `wkra` across RPM/load, automatic enrichment via `KFFDLBTS` proportional to average knock retard, and boost/load reduction (`rlmax` cap via `ldorxn`) if knock retard exceeds `KRFKLN` threshold!
- **GM (`Knock Retard` + `Octane Scaler`):** Fast attack/decay KR blends `Octane Scaler` (`1.0` High Octane -> `0.0` Low Octane) whenever sustained KR occurs, recovering slowly only after refuel detection or sustained knock-free load.
- **Standalone ECUs (Link G4X/G5, MaxxECU, Emtron, MoTeC M1, ECUMaster):** Per-cylinder fast retard (`Step`, `Max Retard`, `Restore Delay`, `Restore Rate`), optional persistent per-cylinder `Knock Trim Tables` (`RPM x Load`), and programmable `Knock -> Boost Cut / Fuel Enrich / Limp` rules.

## Calibration Procedure & Dependencies
1. Complete `knock_detection_windowing_filtering` (verified SNR on real trace knock) and `mbt_vs_knock_limited_spark` (clean knock-free base timing with `2-4 deg` safety margin) first.
2. Set active enable window: `RPM >= 1200-1500 RPM`, `Load/MAP >= 70-85 kPa` (above noisy idle/cruise), `ECT >= 60 C`, plus brief transient suppression (`~50-100 ms` on extreme `dTPS` if throttle slam causes mechanical driveline clunk -- keep minimal so tip-in knock is NOT blinded!).
3. Configure fast retard parameters: `Step = 2.0-3.0 deg`, `Max Retard = 8-10 deg`, `Hold = 0.5-1.0 s`, `Restore = 0.25-0.5 deg/s`.
4. Wire escalation protections: `Knock Retard > 4 deg` -> add `-0.04` lambda enrichment; `Knock Retard > 6-7 deg` -> reduce boost target by `30-50%` (or drop to low-boost map).
5. **Functional Verification Test:** Temporarily advance one safe mid-load cell by `+2-3 deg` until trace knock occurs on the dyno; inspect the `>= 50 Hz` log to confirm single-cylinder immediate step retard, clean hold, smooth slow restore, and zero false triggers on neighboring cylinders. Restore safe base timing afterward.

## Failure Modes & Safety Limits
- **Running Out of Retard Authority (`Max Retard` Hit):** If a bad fuel tank or failed intercooler forces knock past `max_retard` (`e.g., -10 deg`) without a linked **boost/torque reduction**, the engine continues knocking unprotected at full boost -> melted pistons.
- **Tip-In Mechanical Blanking Set Too Long (`> 300-500 ms`):** Blinds knock control during the exact lean transient window when tip-in detonation is most likely!
- **Resetting `IAM`/`DAM` Without Fixing Root Cause:** Clearing ECU memory restores `DAM = 1.0` temporarily, exposing the engine to another full cycle of heavy detonation while it re-learns the exact same fault (bad gas, oil in intake, boost leak, hot IAT, or overly aggressive map).
