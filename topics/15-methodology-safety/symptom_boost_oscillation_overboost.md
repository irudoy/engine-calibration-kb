+++
id = "symptom_boost_oscillation_overboost"
title = "Symptom: Boost Oscillation (Surge/Waves), Overboost Spike, and High-RPM Boost Creep"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "diesel", "motorsport"]
ecu_families = ["all"]
keywords = ["boost oscillation", "overboost", "boost spike", "boost creep", "WGDC", "wastegate", "VGT stuck", "P0234", "P0299", "PID windup", "boost leak", "4-port solenoid"]
sources = ["maxxecu_webhelp", "link_pclink_help", "mxt_me7_med17_docs", "bosch_diesel_mgmt", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook separating mechanical wastegate/VGT faults (boost creep, leaks, stuck vanes, bad plumbing) from feedforward WGDC errors, spool-stage overshoot, and PID windup."

[[edges]]
type = "related_to"
target = "wastegate_feedforward_pid_boost_control"
note = "Uncalibrated base WGDC, late spool-stage handoff, or aggressive PID gains drive boost overshoot and wave oscillations."

[[edges]]
type = "related_to"
target = "bov_recirc_and_fi_thermal_protection"
note = "Overboost cuts and negative-deviation boost-leak guards prevent rod/piston failure and turbo overspeed."

[[citations]]
source = "maxxecu_webhelp"
section = "advanced-boost_control_closed_loop.html (Spool Stage Offset & PID Oscillation Triage)"
fact = "Running a pull at 0% fixed WGDC immediately isolates mechanical boost creep or stuck wastegates from software feedforward and closed-loop PID tuning issues."

[[citations]]
source = "bosch_diesel_mgmt"
section = "VGT Boost Deviation Diagnostics (P0234 Overboost / P0299 Underboost)"
fact = "Positive boost deviation with VGT commanded fully open indicates carbon-seized nozzle vanes or actuator fault, whereas negative deviation with VGT fully closed indicates boost leaks or exhaust blockage."
+++

## L1: Core Invariants & Equations
- **The 1-Pull Mechanical-vs-Software Isolation Gate:**
  Check **`WGDC` / `VGT Duty` right during the anomaly** in your log:
  1. **Boost climbs above target while `WGDC == 0%` (or VGT commanded `100%` open):** **100% MECHANICAL FAULT!** (Wastegate boost creep, popped/melted reference hose, torn diaphragm, inverted solenoid plumbing, or carbon-seized diesel VGT vanes!). Software PID **cannot** pull duty below `0%`!
  2. **Boost stays far BELOW target while `WGDC == 100%` (or VGT fully closed):** **MECHANICAL BOOST LEAK / EXHAUST RESTRICTION!** (Split intercooler coupler, leaking BOV, pre-turbo exhaust leak, blown wastegate spring/flapper, or plugged DPF/catalyst -> STOP pulling before turbo overspeeds!).
  3. **Boost waves `+/-15-30 kPa` while `WGDC` swings wildly (`20% <-> 80%`):** **CLOSED-LOOP PID / FEEDFORWARD FAULT!** Disable PID (`P = I = D = 0`) and test pure open-loop Base WGDC first!
- **Four Classic Boost Failure Signatures:**
  - **Initial Spool Overshoot (`+20-50 kPa` peak then settles):** Spool-stage threshold too close to target (or integral windup active during spool!).
  - **Continuous Sine-Wave Boost Surge (`0.5-2 Hz`):** Excessive PID `P` or `I` gain, wrong `4-port` gain scaling, or base WGDC far off target.
  - **High-RPM Boost Taper (Falls off toward redline at `90%` WGDC):** Rising `EMP` blowing wastegate open (weak spring -> need stiffer spring/4-port/CO2) OR turbo hitting compressor **choke** limit!
  - **High-RPM Boost Creep (Climbs endlessly at `0%` WGDC):** Undersized internal wastegate port or poor exhaust divider geometry -> requires porting wastegate passage or switching to properly sized external wastegate!

## Observable Datalog Signatures
- **Spool Integral Windup Spike:** `MAP` builds from `100 -> 220 kPa` (`Target = 200 kPa`), `WGDC` stays stuck at `95%` right through `200 kPa` because the I-term wound up during spool, then slams down to `25%` causing a `170 kPa` dip followed by a second bounce!
- **Mechanical Boost Creep:** `WGDC` drops cleanly to `0%` at `4500 RPM`, yet `MAP` marches steadily upward (`180 -> 210 -> 240 kPa`) straight into Overboost Cut by `6500 RPM`!
- **Boost Leak (Turbo Overspeed Hazard):** `WGDC` pegs at `95-100%`, `MAP` stalls at `140 kPa` (`Target = 210 kPa`), `MAF` reads abnormally HIGH (on draw-through MAF -> ultra-rich black smoke!), and `IAT` climbs rapidly!

## Ranked Root Causes & Isolation Checks
1. **Pressure-Test Intake & Wastegate Plumbing (`1.5-2.0 bar` shop air):** Listen/soap-spray every coupler, BOV flange, intercooler weld, and wastegate reference line; verify `0%` WGDC = clean mechanical spring pressure on a baseline pull.
2. **Verify Solenoid Plumbing Polarity & Frequency:** Confirm 3-port/4-port valve vents/pressurizes correctly (`0%` = spring boost!) and PWM carrier matches valve spec (`25-35 Hz` for MAC/Pierburg).
3. **Inspect Open-Loop Base WGDC (PID OFF):** Log 3rd and 4th gear pulls at fixed Base WGDC -> verify boost tracks within `+/-5-10 kPa` of target before re-enabling PID.
4. **Check Spool-Stage Offset & Integrator Gating:** Raise `Activation Offset` (`e.g., from 10 kPa to 30-40 kPa` below target) so spool duty drops to Base WGDC *before* turbo inertia overshoots, and freeze `I-term` outside the active band!
5. **Check Diesel VGT Ring / Actuator Travel:** Command VGT actuator `0% <-> 100%` engine-off/idle and inspect linkage stroke for carbon binding (`P0234`).

## Corrective Actions & Safety Checks
- Always keep **Hard Overboost Cut (`Target + 20-30 kPa`, strictly `< MAP_sensor_max - 15 kPa`)** and **Negative Boost-Deviation WGDC Cap** armed!
- Re-validate boost stability in **4th and 5th gear** (heavier load = slower ramp + hotter turbine = exposes overshoot and creep missed in 2nd/3rd!).
- Remember that fixing a boost leak or eliminating an overboost spike alters high-load airflow/spark cells -> re-verify lambda and knock immediately afterward!
