+++
id = "symptom_diesel_black_smoke_high_egt"
title = "Symptom: Diesel Excessive Black Smoke (Soot), High EGT, and Rapid DPF Plugging"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["diesel"]
ecu_families = ["bosch_edc", "all"]
keywords = ["diesel black smoke", "soot", "high EGT diesel", "DPF plugging", "late EOI", "smoke limiter", "lambda diesel", "boost leak diesel", "stuck EGR", "duration cheat", "VGT", "P0299"]
sources = ["bosch_diesel_mgmt", "diesel_ci_encyclopedia", "edc15_eoi_docs", "zedsuite_edc_docs"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for diesel black smoke, runaway pre-turbine EGT (> 850 C), and frequent DPF regens, isolating boost/EGR air deficits, defeated smoke limiters, and late EOI."

[[edges]]
type = "related_to"
target = "bosch_edc_torque_smoke_iq_chain"
note = "A weakened/defeated MAF or MAP smoke limiter permits fueling below lambda ~1.15-1.20 during spool or boost leaks."

[[edges]]
type = "related_to"
target = "diesel_soi_duration_eoi_calibration"
note = "Stretching duration without advancing SOI or raising rail pressure pushes EOI past 25-30 deg ATDC, driving massive EGT and soot."

[[citations]]
source = "edc15_eoi_docs"
section = "EDC15 EOI & Duration Diagnostics"
fact = "Calculating EOI = Duration_deg - SOI_BTDC immediately reveals late combustion tails (> 25-30 deg ATDC) responsible for high diesel EGT and black smoke even when average lambda looks acceptable."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Diesel Smoke Formation, Air-Path Faults & DPF Soot Loading"
fact = "Excessive diesel soot stems either from insufficient fresh oxygen (boost leak, stuck-open EGR, lagging VGT, defeated smoke limiter) or poor spray atomization/late injection (low rail pressure, worn nozzles, late EOI)."
+++

## L1: Core Invariants & Equations
- **Two Fundamental Physics Causes of Diesel Black Smoke & High EGT (`> 850 C`):**
  1. **Oxygen Deficit (`Actual Lambda < 1.15`, Especially During Spool or WOT):**
     Either **too little fresh air** reaches the cylinder (boost leak post-turbo, stuck-open EGR valve bleeding exhaust into intake, lagging/stuck-open VGT, clogged air filter) OR the **Smoke Limiter (`Lambda_min`) was defeated/tricked** (via duration-cheat boxes or `lambda_min < 1.10`)!
  2. **Late Combustion / Poor Atomization (`EOI > 25-30 deg ATDC` or Low Rail Pressure):**
     Even when average `lambda >= 1.20`, injecting far past TDC (`EOI = Duration_deg - SOI_BTDC > 28 deg ATDC`) or spraying through worn/dripping nozzles at sagging rail pressure leaves unburned soot burning into the exhaust manifold -> **sky-high pre-turbine EGT (`> 880-950 C`)** and heavy haze!
- **Immediate DPF Warning:** Any visible smoke or `lambda < 1.20` on a DPF-equipped diesel overloads the filter within a few hundred kilometers -> forces back-to-back active regens, dilutes crankcase oil with diesel, and plugs/cracks the ceramic DPF substrate!

## Observable Datalog Signatures
- **Post-MAF Boost Leak (Classic Heavy Black Smoke!):** `MAF` reads **VERY HIGH** (air passing MAF then escaping out a split intercooler hose!), so the MAF Smoke Limiter authorizes full `70+ mg/str` `IQ`, while actual **`MAP` lags `50-100 kPa` below target** -> real cylinder `lambda` plunges to **`0.85-1.00`** -> thick black smoke + `EGT > 900 C`!
- **Stuck-Open EGR Valve:** `MAF` reads abnormally LOW at idle/part-load/WOT (exhaust replacing fresh air!), sluggish spool, smoky acceleration, and high intake manifold temp.
- **Late `EOI` ("Duration-Cheat" / Unadjusted `SOI`):** `MAP` tracks target cleanly and `Lambda >= 1.20`, yet calculated **`EOI > 28-35 deg ATDC`** and pre-turbine `EGT` climbs steeply past `850-900 C` by `3800-4200 RPM`!
- **Low Rail Pressure / Worn Injectors:** `P_rail_actual` drops `> 150-200 bar` below `P_rail_target` under load (or injector balance trims diverge `> +/-2.5 mg/str` at idle) -> poor spray atomization -> smoky idle/load and knocking!

## Ranked Root Causes & Isolation Checks
1. **Pressure-Test Boost Tract (`2.0 bar`) & Inspect Intercooler/Hoses:** Even a `2 cm` split in a charge hose causes massive black smoke on MAF-limited diesels!
2. **Verify EGR Valve Closes `100%` Under Load:** Log `MAF Actual vs Target` and `EGR Position` -> confirm EGR seals mechanically shut above light load (carbon chunks often wedge poppet valves partially open!).
3. **Check Live `Lambda` & `IQ` Limiter Channels:** Log `IQ_driver`, `IQ_torque`, `IQ_smoke`, `IQ_final`, and `Wideband Lambda`. If `Lambda < 1.15` (or `< 1.22` with DPF), **raise `Smoke Limiter` minimum lambda** (never tune around smoke by lowering boost)!
4. **Calculate Exact `EOI` Across RPM/IQ:** Check `EOI = (Duration_us * 0.006 * RPM / 1000) - SOI_BTDC`. If `EOI > 24-26 deg ATDC` at full load, remove any fake duration inflation, advance `SOI` safely within `PCP` limits (high RPM only!), or reduce peak `IQ` to match nozzle/pump capacity!
5. **Check `P_rail_actual` vs Target, VGT `EMP`, and `dP_dpf`:** Confirm rail pressure tracks within `+/-30 bar`, VGT isn't over-closed pinching `EMP`, and `dP_dpf` backpressure isn't choking the exhaust!

## Corrective Actions & Safety Checks
- Restore a physically truthful `Duration(IQ, P_rail)` map and clean **`Smoke Limiter` (`lambda_min >= 1.15-1.20` non-DPF; `>= 1.22-1.28` DPF-equipped)**!
- Cap peak `IQ` at high RPM so `EOI <= 22-25 deg ATDC` and sustained 4th/5th-gear pre-turbine `EGT <= 800-840 C`.
- After fixing a smoky/plugged-DPF condition, inspect engine oil level/smell for diesel dilution (change oil immediately if overfull!) and run a clean diagnostic DPF regeneration verifying `dP_dpf` returns to baseline.
