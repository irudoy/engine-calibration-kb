+++
id = "symptom_idle_hunting_and_stall"
title = "Symptom: Idle RPM Hunting, Surge, Hanging Idle, and Clutch-In Decel Stall"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["idle hunting", "idle surge", "stall", "clutch-in stall", "hanging idle", "dashpot", "DFCO stall", "vacuum leak", "spark reserve", "IACV", "DBW idle", "IAVL"]
sources = ["guzzella_onder_ice", "motec_manuals", "link_pclink_help", "maxxecu_webhelp", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for idle oscillation/hunting, decel clutch-in stalling, and hanging RPM, separating vacuum leaks and VE/O2 slope loops from air-PID vs spark-reserve and DFCO/dashpot faults."

[[edges]]
type = "related_to"
target = "idle_speed_airflow_spark_reserve"
note = "Air-path PID fighting spark reserve or missing base-position/dashpot calibration causes classic 0.5-1.5 Hz hunting and stalls."

[[edges]]
type = "related_to"
target = "cranking_ase_wue_dfco"
note = "DFCO resume RPM set too close to idle or missing resume wall-wetting prime causes clutch-in coasting stalls."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 4.3: Idle Speed Control Stability & Disturbance Rejection"
fact = "Excessive air-path PID gain across intake manifold filling delay or missing ignition torque reserve induces self-sustaining 0.5-1.5 Hz idle speed oscillations."

[[citations]]
source = "uprev_manuals"
section = "Resets for Nissan/Infiniti Functions (Idle Air Volume Learning / IAVL)"
fact = "Unlearned DBW closed-throttle airflow offsets or vacuum leaks cause hanging idle or stalling until throttle body cleaning and Idle Air Volume Learning are completed."
+++

## L1: Core Invariants & Equations
- **Lock-Out Isolation Method (Finds the Exact Culprit in 2 Minutes!):**
  At hot idle (`85-95 C`), temporarily disable **Closed-Loop Lambda (`STFT = 0`)**, **Idle Air PID**, and **Idle Ignition Control** (lock fixed base air % and fixed base spark `12 deg BTDC`):
  - **RPM STILL surges/hunts in pure open-loop ->** Cause is **VE/Lambda slope around idle**, **bad injector dead-time/SPW**, **vacuum/BOV leak**, **misfire**, or **DBW fluttering across limp-spring neutral**!
  - **RPM sits rock-steady in open-loop ->** Re-enable **one loop at a time** (`1. Idle Ignition` -> `2. Idle Air PID` -> `3. Closed-Loop O2`) to identify the exact oscillating feedback loop!
- **Three Distinct Failure Modes (Never Mix Their Fixes!):**
  1. **Rhythmic Idle Hunting (`+/-100 to +/-300 RPM` at `0.5-1.5 Hz`):** Air-PID too aggressive, VE leaning out as MAP rises at low RPM, or O2 PID oscillating across `400 ms` idle transport delay.
  2. **Clutch-In / Coasting Stall (Engine Dies Approaching Stop Signs):** `DFCO Resume RPM` too low (`< Idle + 500 RPM`), missing **Dashpot** decel air cushion (especially with lightweight flywheel!), **VTA BOV venting metered air** on a draw-through MAF car, or zero **Spark Torque Reserve**!
  3. **Hanging Idle (`1500-2200 RPM` Stuck After Lifting Off Gas):** Post-throttle vacuum leak, throttle blade sticking / stop screw too far open, `Base Air Position` too high, excessive `Dashpot` hold/decay, or unlearned OEM `IAVL`!

## Observable Datalog Signatures
- **Air-PID vs Spark Fighting:** `Idle Air Duty / DBW%` and `RPM` swing `90-180 deg` out of phase at `~0.5-1.0 Hz` while `Idle Spark` bangs against its min/max clamps (`0 deg <-> 25 deg`).
- **VE / Lambda Slope Hunting:** As `RPM` dips `850 -> 650` and `MAP` rises `35 -> 50 kPa`, `Measured Lambda` swings lean (`1.00 -> 1.12`) -> torque collapses -> ECU flares air -> repeats!
- **DFCO / Lightweight-Flywheel Stall:** Driver pushes clutch in at `2500 RPM` in DFCO (`PW = 0 ms`, `DBW = 1%`), `RPM` plunges vertically (`-2500 RPM/s`) past `1000 RPM` before DFCO resumes fuel and rebuilds intake port wall film -> engine stalls cleanly!
- **Draw-Through MAF + VTA BOV Stall:** Immediately after throttle lift from light boost, `MAF` drops to near zero while unmetered vented air drops `Lambda` to **`0.62` ultra-rich** -> floods plugs and stalls!

## Ranked Root Causes & Isolation Checks
1. **Check Mechanical / Vacuum / BOV / DBW Integrity:** Smoke-test intake for vacuum leaks (unmetered air = high/hunting idle + `+15%` additive idle LTFT); clean carbon from throttle body bore; check BOV spring stays tightly shut at idle vacuum; verify DBW does not buzz across limp-spring neutral (`~5-8%`).
2. **Check Idle VE Flatness & Injector SPW:** Verify hot idle `PW_eff` is above ballistic chaos (`>= 0.6-0.8 ms`) and flatten VE cells across `600-1400 RPM x 25-65 kPa` so `Lambda` stays steady (`~0.98-1.00` stock; `~0.92-0.96` aggressive cams) across minor MAP/RPM dips.
3. **Check Spark Torque Reserve:** Verify steady idle base spark sits **`6-12 deg` retarded from idle MBT** so advancing spark immediately catches sudden torque drops (A/C, power steering, clutch slip).
4. **Check Air-PID vs O2-PID Bandwidth:** Slow down Idle Air `P`/`I` gains (`3-5x` slower than spark feedback!) and reduce Closed-Loop O2 gain/update rate at idle (`< 1200 RPM`) to respect `300-500 ms` idle exhaust lag.
5. **Check DFCO Resume & Dashpot:** Verify `DFCO Resume RPM >= Idle + 500-700 RPM`, enable DFCO Resume Wall-Wetting Prime, and verify Dashpot adds `+1.5-3.0%` air on throttle release decaying smoothly over `1.5-2.5 s`.

## Corrective Actions & Safety Checks
- Perform OEM **Idle Air Volume Learn (`IAVL`)** after throttle cleaning or battery disconnect on Hitachi/Nissan and similar OEM platforms.
- Verify hot idle stability under **worst-case combined load**: A/C MAX + headlights + rear defroster + cooling fans ON + steering wheel turned to full lock + auto transmission shifted `N -> D -> R`!
- Test repeated clutch-in stops from `4000 RPM` (in DFCO) and brief neutral revs to confirm crisp landing at `Target Idle` with `< 80 RPM` undershoot and zero hanging.
