+++
id = "symptom_cold_start_stall_and_flooding"
title = "Symptom: Hard Cold Start, Cylinder Flooding, Post-Start Stall, and Hot-Soak Restart Lean"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["cold start", "hard start", "flooding", "cranking stall", "ASE stall", "WUE", "E85 cold start", "hot restart", "heat soak", "vapor lock", "cranking sync", "flood clear"]
sources = ["link_pclink_help", "maxxecu_webhelp", "giryavets_engine_control", "alt_fuels_encyclopedia", "banish_engine_mgmt"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook separating cold-start cranking failures, cylinder washdown/flooding, 3-10 s ASE post-start stalls, sub-10 C E85 volatility walls, and hot-soak restart leanouts."

[[edges]]
type = "related_to"
target = "cranking_ase_wue_dfco"
note = "Prime pulse, cranking fuel, ASE decay, and WUE across ECT govern every cold-start and warm-up transition."

[[edges]]
type = "related_to"
target = "ethanol_e85_flex_fuel_blending"
note = "High-ethanol blends lack gasoline's low-boiling fractions below 10-15 C and require steep cold cranking/ASE multipliers."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-fuel-fuel_start_warmup_ase.html (Cold Start, Cranking & ASE Diagnostics)"
fact = "Separating cranking fuel (below crank-exit RPM), afterstart enrichment (first 5-30 s after catch), and warm-up enrichment (sustained ECT taper) isolates exact failure timing during cold starts."

[[citations]]
source = "giryavets_engine_control"
section = "Starting, Afterstart & Warm-Up Fuel Film Compensation"
fact = "Insufficient vaporized fuel prevents cold ignition while excessive liquid cranking fuel wets spark plugs and strips cylinder wall oil film, dropping compression and worsening no-start flooding."
+++

## L1: Core Invariants & Equations
- **Time-Segmented Cold-Start Triage (Look at Exact Seconds After Key-Turn!):**
  1. **Never Catches During Cranking (`RPM = 180-260 RPM`, `0-5 s`):** Check **Trigger Sync (`0` sync errors!)**, **`V_bat` sag (`< 9.5-10.0 V`)** starving injector dead-time/coil dwell, **Cranking Ignition Advance (`8-12 deg BTDC` -- kickback = too advanced!)**, and **Too Little vs Flooded Cranking Fuel**.
  2. **Fires Crisply, Flares to `1300 RPM`, Then Dies `2-8 Seconds` Later:** Classic **ASE (Afterstart Enrichment)** deficit (magnitude too low or decay too fast!) OR **Idle Base Air Position** too closed at that cold `ECT`!
  3. **Runs Fine for `20+ Seconds`, Then Stumbles/Runs Lean/Rich While Warming (`ECT = 25-70 C`):** **WUE (Warm-Up Enrichment)** table error at those `ECT` cells (wideband is now online and readable!).
  4. **Starts Fine Stone-Cold, Struggles ONLY After Sitting Hot `10-20 min` (`ECT = 85-95 C`, `IAT = 55-70 C`):** **IAT Heat-Soak Leanout** (insufficient `Charge Temp Blend` toward `ECT` at low airflow) or **Fuel Rail Vapor Lock** (missing hot-restart prime/short ASE)!
- **Mandatory Wideband Blindness Rule:** Wideband O2 heaters take **`10-25 seconds`** to reach `780 C`. Never tune initial catch or first-10-second `ASE` from invalid cold wideband numbers!
- **Flooding Recovery Protocol:** If spark plugs are fuel-soaked (strong raw fuel odor, sluggish cranking compression): engage **Flood Clear (`TPS = 100%` -> `0%` fuel)** to air cylinders out; if still wet, remove/dry plugs and inspect engine oil for fuel dilution.

## Observable Datalog Signatures
- **Low-Voltage Cranking Sync / Dead-Time Collapse:** Starter pulls `V_bat` to `8.8 V`; ECU `DeadTime` table only defined down to `10 V` or VR arming threshold sits above `0.4 V` cold cranking signal -> sporadic `Lost Sync` counts and intermittent firing.
- **ASE Drop-Out Stall:** `RPM` flares smoothly from `220 -> 1450 RPM`, `ASE %` decays rapidly from `40% -> 0%` over `4 s`, `RPM` drops straight through `800 -> 0 RPM` with lean exhaust cough before `WUE` catches it.
- **E85 Sub-10 C Volatility Wall:** Engine cranks cleanly (`0` sync errors, healthy spark and fuel pressure) with `Ethanol = 80%` and `ECT = 5 C`, fires weakly or pops on 1-2 cylinders without catching -> requires `+60-150%` cranking multiplier over gasoline, higher cranking airflow, and winter-blend (`E70`) below `-5 C`.
- **Hot-Soak Restart Lean:** Hot `ECT = 92 C`, heat-soaked `IAT = 65 C`, `Charge Temp Blend = 0%` -> ECU cuts `12%` fuel for hot IAT while actual moving air is `25 C` -> wideband climbs to `1.12-1.18` right after restart until `IAT` cools down.

## Ranked Root Causes & Isolation Checks
1. **Verify Cranking Sync, `V_bat`, and Fuel Pressure First:** Confirm `RPM` reads smooth `180-250 RPM` with `0` trigger errors, `V_bat >= 10.0-10.5 V` under starter load, and rail pressure primes cleanly to target within `1-2 s` of KOEO.
2. **Verify Cold-Soaked `ECT` and `IAT` Match Ambient (`+/-2 C`):** A bad `ECT` thermistor reading `80 C` on a `0 C` morning disables all cold cranking, ASE, and WUE -> guaranteed no-start!
3. **Separate Lean vs Flooded Cranking Safely:** Crack throttle `15-20%` during cranking (below flood-clear threshold): if engine suddenly catches -> **too rich / flooded** (or idle base air too closed!). If adding `+20%` cranking fuel makes catch noticeably faster and cleaner -> **too lean**.
4. **Check `Cranking Exit RPM` Threshold:** Must sit cleanly between starter speed (`~220 RPM`) and lowest firing catch (`~400-500 RPM`). Setting it too low (`250 RPM`) drops the ECU out of cranking fuel prematurely on a single compression bounce; too high (`700 RPM`) keeps cranking flood active after startup!
5. **Inspect `Charge Temp Blend` & Hot-Restart ASE:** If hot restarts stumble lean while cold starts are clean, increase low-airflow `Charge Temp Blend` (`40-55%` toward `ECT` at idle) and add `5-12%` short hot-restart ASE (`5-10 s`).

## Corrective Actions & Safety Checks
- Log **every single cold start** (only one true cold soak per day!) and change only one stage (`Cranking` -> `ASE` -> `WUE` -> `Cold Idle Base Air`) per morning.
- Verify **Flood Clear (`TPS > 85%` = `0%` fuel while cranking)** is enabled and tested on every calibration.
- Never allow repeated extended cranking sessions with heavy cold fuel (`E85` or `M100` especially) without checking the oil dipstick for fuel washdown dilution!
