+++
id = "calibration_workflow_dyno_vs_road"
title = "End-to-End Engine Calibration Workflow: Steady-State Dyno vs Road Tuning"
domain = "15-methodology-safety"
kind = "procedure"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["calibration workflow", "dyno tuning", "road tuning", "steady state", "ramp pull", "load-bearing dyno", "inertia dyno", "isolation", "pre-dyno checklist", "validation"]
sources = ["banish_engine_mgmt", "motec_manuals", "link_pclink_help", "isermann_engine_control", "ecutek_manuals", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Establishes the disciplined 10-stage calibration sequence from mechanical pre-checks and steady-state load-bearing dyno mapping to real-world road, cold-start, and thermal validation."

[[edges]]
type = "depends_on"
target = "hard_safety_limits_and_validation_gates"
note = "Hard safety limits (oil/fuel pressure, overboost, rev/EGT/lean cuts) must be armed before any loaded dyno or road pull."

[[edges]]
type = "related_to"
target = "crank_cam_triggers_sync"
note = "Verified crank/cam sync and base timing light alignment are the universal entry gate to engine calibration."

[[edges]]
type = "related_to"
target = "injector_characterization_spw"
note = "Actuator and injector characterization always precedes airflow and spark calibration."

[[edges]]
type = "related_to"
target = "doe_and_datalog_triage_methodology"
note = "Structured datalogging and DoE design govern how efficiently each calibration stage converges."

[[citations]]
source = "banish_engine_mgmt"
section = "Complete Calibration Workflow & Dyno Methodology"
fact = "Disciplined calibration changes one degree of freedom per pass: verify mechanical/sensor health and injector data first, lock closed-loop/transients to establish steady-state airflow, optimize cam/spark on load-bearing dyno, then tune transients and edge cases."

[[citations]]
source = "motec_manuals"
section = "GPRP Pro Setup and Tuning Guide (Pre-Start, First Start & Dyno Tuning Sequence)"
fact = "Pre-start bench checks (sensor zero/span, output test, fuel pressure, trigger offset) and load-holding steady-state dyno sweeps eliminate compounding model errors before full-load ramps."

[[citations]]
source = "isermann_engine_control"
section = "Engine Calibration & Test-Bench Optimization"
fact = "Load-bearing eddy-current/hydrostatic dynamometers hold arbitrary steady-state (RPM, Load) points for exact MBT spark and VVT sweeps, whereas inertia-only dynos only measure transient acceleration ramps."
+++

## L1: Core Invariants & Equations
- **The Unbreakable 10-Step Calibration Dependency Chain:**
  1. **Mechanical & Pre-Dyno Audit:** Compression/leakdown, boost/vacuum pressure test (`1.5-2.0 bar`), exhaust pre-O2 leak check, fresh oil/coolant/plugs, verified fuel octane, rail pressure check.
  2. **Hard Safety Gates Armed:** Rev limit, MAP overboost cut, differential fuel pressure cut, oil pressure cut, ECT/IAT/EGT derates, analog sensor fault bounds.
  3. **Sensors & Trigger Sync:** KOEO sanity (`MAP == Baro`, cold `ECT ~= IAT ~= Oil Temp`), TPS/PPS/DBW learn, zero trigger errors, **timing light verification** at idle + `4000-5000 RPM`.
  4. **Injector & Actuator Data:** Verified flow, differential pressure, dead-time (`V_bat x dP`), SPW, coil dwell, OCV/boost polarity (`0%` duty = spring pressure!).
  5. **Hot Idle Baseline:** Flatten idle VE, set open-loop base air position, verify spark torque reserve (`6-12 deg` below idle MBT), tune idle PID & load feedforwards.
  6. **Steady-State Airflow (`VE` / `MAF` / `VVE` / `Mapped Points`):** Lock CLL/VVT/AE; hold cells steady until `|lambda_meas - lambda_target| <= +/-2%`.
  7. **Valvetrain (`VVT` / `VVL`):** Optimize cam phase targets and VVL switchover on dyno, then **immediately re-trim steady-state VE/MAF** in shifted cells!
  8. **Combustion Phasing (`Spark` / `SOI`):** Advance toward **MBT plateau** OR stop at **knock limit minus `2-4 deg` safety margin** (SI); optimize `SOI`/`Duration`/`EOI` within `PCP` and `EGT` ceilings (CI).
  9. **Boost Control (`WGDC` / `VGT`):** Verify `0%` spring pull first, build **Feedforward WGDC/VGT table with PID OFF**, then enable bounded anti-windup PID and gear/IAT/Baro trims.
  10. **Transients, Closed-Loop & Real-World Edge Cases:** Tune wall-wetting (`X-tau`/`AE`), re-enable bounded STFT/LTFT, tune cold starts (`Cranking -> ASE -> WUE`), DFCO, hot-soak restarts, altitude/heat-soak margins, and TCU/ESP integration!
- **Load-Bearing Dyno vs Inertia Dyno vs Road Tuning:**
  - **Load-Bearing Dyno (Mainline / Mustang / Maha / SuperFlow / Hub Dyno -- Gold Standard):** Holds constant RPM at any load (`steady-state cell holding`) -> **ONLY** safe, exact way to find true **MBT spark** (critical on E85!), optimize **VVT cam angles**, and calibrate part-load cruise/knock thresholds cleanly.
  - **Inertia-Only Dyno (Dynojet):** Only measures WOT acceleration ramps (`d(omega)/dt`) -> great for repeatable WOT power comparisons and boost-ramp checks, poor for steady-state part-load VE or precise MBT sweeps.
  - **Road Tuning (Essential Final Polish, Never Sole MBT Tool):** Captures real aerodynamic cooling (`IAT` / intercooler airflow!), real 4th/5th-gear sustained turbo load (`EGT` / creep!), real throttle tip-in/tip-out drivability, clutch-in idle landing, and multi-day cold starts!

## Physical Principle & Equations

### 1. Why "One Degree of Freedom Per Pass" Prevents Infinite Loops
If you tune VE, VVT, Spark, Boost, and Wall-Wetting simultaneously on the same pull:
- A `10 deg` VVT shift changes VE by `+15%` -> lambda leans out -> knock triggers -> spark pulls `-4 deg` -> boost slows -> you wrongly edit VE or boost PID trying to fix a VVT/knock side effect!
- Locking everything except the **single layer currently under calibration** (e.g., `CLL = OFF`, `VVT = fixed`, `Boost = spring 0% WGDC` during initial VE) guarantees every observed error maps 1-to-1 to the single table being tuned!

### 2. Dyno Thermal Trap vs Real Road Airflow
Dyno fans rarely match `160 km/h` road ram-air through the intercooler and radiator (making dyno `IAT` climb faster on consecutive pulls), **yet** a 5-second 3rd-gear dyno pull heats the exhaust manifold and turbocharger far *less* than a 20-second 5th-gear highway pull!
- Maintain consistent dyno cooldown intervals (`ECT` and `IAT` standardized between comparative spark/VVT pulls so torque comparisons aren't skewed by `20 C` IAT drift!).
- Always validate final boost overshoot, boost creep, and EGT on higher-load gears (4th/5th) or prolonged simulated road-load pulls.

## ECU Implementation Patterns
- **Versioned Calibration Discipline (Never Overwrite Your Last Good File!):**
  Save incremental snapshots after every milestone (`01_bench_sync`, `02_idle_base`, `03_ve_spring`, `04_vvt_ve`, `05_spark_spring`, `06_boost_base`, `07_transients_cll`, `08_coldstart_final`) paired with matching timestamped datalogs. If a weird symptom appears after step 6, diffing step 5 vs step 6 isolates the exact change in seconds!

## Calibration Procedure & Dependencies
1. Execute the **Pre-Dyno Mechanical Checklist** BEFORE strapping the car down (boost-leak test, fuel pressure gauge, fresh properly gapped plugs, oil/coolant levels, tire pressures, zero exhaust leaks!).
2. Complete Steps 1-9 on a load-bearing dyno (starting strictly at `0%` WGDC spring pressure for initial VE and base spark, only raising boost once fueling and knock detection are 100% verified!).
3. Perform **Street / Track Verification Pass**: verify part-throttle drivability, crisp tip-in/tip-out, clutch-in coasting anti-stall, A/C + full electrical load idle, hot-soak restart (`sit 15 min hot -> restart`), and multi-morning cold starts (`ECT = ambient`).
4. Deliver final calibration with a clear **Operating Envelope Sheet** documenting exact fuel octane/ethanol requirement, boost targets per map slot, active safety cut thresholds, and spark-plug / maintenance specs.

## Failure Modes & Safety Limits
- **Skipping Boost-Leak / Pre-O2 Exhaust Leak Checks:** Wastes hours tuning a corrupted MAF/VE/WGDC map that goes dangerously lean or overboosts the instant a loose clamp slips further!
- **Tuning High-Boost E85 Spark on the Street Without a Dyno:** Impossible to feel a `1%` torque plateau by seat-of-the-pants -> extreme risk of advancing `+5 deg` past MBT and bending rods silently!
- **Stopping Calibration Right After Peak WOT Dyno Number:** Leaves `80%` of real driving (cold start, hot restart, light cruise, tip-in, clutch-in idle, sustained 5th-gear EGT) unverified -> produces an unreliable "dyno queen" tune.
