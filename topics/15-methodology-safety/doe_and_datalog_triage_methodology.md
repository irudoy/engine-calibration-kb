+++
id = "doe_and_datalog_triage_methodology"
title = "Design of Experiments (DoE) and Systematic Datalog Triage Methodology"
domain = "15-methodology-safety"
kind = "procedure"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["DoE", "Design of Experiments", "response surface", "RSM", "datalogging", "sample rate", "log triage", "transport delay alignment", "histogram", "scatter plot", "filtering"]
sources = ["isermann_engine_control", "banish_engine_mgmt", "motec_manuals", "link_pclink_help", "ecutek_manuals", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Covers Design of Experiments (DoE) for high-dimensional VVT/boost/spark optimization and disciplined datalog triage: sample-rate minimums, delay alignment, steady-state filtering, and root-cause isolation."

[[edges]]
type = "related_to"
target = "calibration_workflow_dyno_vs_road"
note = "DoE accelerates multi-variable dyno optimization while structured log triage validates every workflow stage."

[[edges]]
type = "related_to"
target = "closed_loop_lambda_stft_ltft"
note = "Correctly time-aligning exhaust wideband transport delay prevents misdiagnosing steady-state vs transient fueling errors in logs."

[[edges]]
type = "related_to"
target = "wall_wetting_transient_fuel"
note = "High-rate (>= 50-100 Hz) logging and steady-state dTPS/dMAP filtering cleanly separate steady VE errors from transient fuel-film spikes."

[[citations]]
source = "isermann_engine_control"
section = "Design of Experiments (DoE) & Model-Based Calibration Optimization"
fact = "When calibrating coupled variables (intake VVT, exhaust VVT, rail pressure, EGR, boost, spark), D-optimal/Latin-Hypercube DoE sweeps fit smooth polynomial/RBF response surfaces in a fraction of full-factorial dyno time."

[[citations]]
source = "motec_manuals"
section = "M1 Tune & i2 Data Analysis Methodology (Logging Rates, Math Channels & Histograms)"
fact = "Effective log analysis requires matched sample rates (>= 50-100 Hz for transients/knock/boost, 10-20 Hz for temperatures), steady-state data filters (|dTPS|, |dMAP|, ECT, CLL active), and derived math channels."

[[citations]]
source = "banish_engine_mgmt"
section = "Datalogging & Statistical Histogram Filtering for Airflow Calibration"
fact = "Applying strict steady-state filters (excluding DFCO, high dTPS/dMAP transients, cold ECT, and wideband warmup) before averaging lambda-error histograms prevents transient noise from corrupting VE/MAF tables."
+++

## L1: Core Invariants & Equations
- **Minimum Datalog Sample Rates (Nyquist & Event Resolution Rules):**
  - **`100-500+ Hz` (Fast Dynamics):** Crank/trigger errors, knock levels/retards, DBW tracking, shift-cut timing, wheel speeds/traction slip, rail pressure transients, rapid `dTPS/dMAP` tip-in!
  - **`20-50 Hz` (Core Calibration):** RPM, MAP/MAF/Load, TPS/PPS, Target & Measured Lambda, Injector PW/IDC, Differential Fuel Pressure, Ignition Advance, VVT Target/Actual, Boost Target/Actual/WGDC, STFT/LTFT, Torque Limiting Source.
  - **`5-10 Hz` (Slow Thermal):** ECT, IAT, Oil Temp, Fuel Temp, EGT, Baro, Battery Voltage, Ethanol %.
  *(Logging WOT knock or tip-in transients at `4 Hz` via slow OBD-II misses entire `150 ms` lean spikes and single-event detonations!)*
- **Mandatory Steady-State Filter Rules (Before Trusting ANY VE/MAF Histogram!):**
  Exclude every sample where ANY of these hold:
  - `ECT < 75-80 C` (WUE/ASE active) or `Wideband Ready == FALSE`
  - `|dTPS/dt| > 5-10 %/s` or `|dMAP/dt| > 15-20 kPa/s` (transient wall-wetting / manifold filling!)
  - `DFCO / Overrun Cut == ACTIVE` or `Rev/Boost/Traction Cut == ACTIVE`
  - `Transient Enrichment != 0` or `|Lambda_meas - Lambda_target|` outlier right after a cut (`+0.5 s` post-cut blanking!)
  - Require `>= 10-20` clean samples per histogram cell before applying automatic cell-trim updates!
- **Exhaust Transport-Delay Alignment Rule:** When analyzing transient tip-in/tip-out or rapid WOT pulls, shift the wideband `Measured Lambda` trace **backward in time by `tau_total` (`~300-400 ms` idle, `~100-150 ms` mid-load, `~50-80 ms` high-RPM WOT)** so `Lambda` aligns directly over the exact `PW`, `TPS`, and `MAP` event that created that exhaust slug!
- **Design of Experiments (`DoE`) for High-Dimensional Engines (Dual VVT + GDI/CRDI + Boost/EGR):**
  A full-factorial grid of `5` variables (`Int VVT x Exh VVT x Rail Press x EGR x Spark`) at `5` levels each = `5^5 = 3125` steady points *per RPM/load* (impossible!). Space-filling **Latin Hypercube / D-Optimal DoE** measures only **`30-60` strategic points** inside the safe knock/EGT/PCP convex hull, fits a smooth **Response Surface Model (RSM / Kriging / RBF)** for `BSFC`, `Torque`, `NOx`, `Soot`, `EGT`, and `Knock`, and solves mathematically for the globally optimal multi-variable calibration!

## Physical Principle & Equations

### 1. The Five-Step Datalog Triage Protocol (Never Guess -- Read the Evidence!)
When given a problem log (stumble, knock, low power, lean-out, boost surge), execute this exact 60-second checklist from bottom to top of the physical dependency tree:
1. **Check Health & Sync First:** Any `Trigger Errors`, `Battery Voltage` dips (`< 12.5 V` running), `Sensor Faults`, `Oil Pressure` drops, or `Fuel Pressure` (`dP`) drops?
2. **Check Active Limiters / Interventions:** Is `TPS_actual == 100%` when `APS == 100%`? Is an OEM `Torque Source`, `Rev Limit`, `Boost Cut`, `Traction Cut`, `VVT Error`, or `EGT/IAT Derate` actively capping output?
3. **Check Air & Fuel Delivery:** Does `Measured Lambda` track `Target Lambda`? Check `STFT/LTFT`, `IDC` (`< 85%`?), `MAF V` (`< 4.7 V`?), `dP_fuel` flat, and time-aligned transient spikes! Remember: **misfire always reads lean!**
4. **Check Phasing & Knock:** Inspect `Ignition Advance`, `Knock Level` vs `Threshold`, `Knock Retard (per cylinder)`, `DAM/IAM/OAR`, `VVT Target vs Actual` (both banks!).
5. **Check Boost & Thermal Envelope:** Inspect `MAP Target vs Actual`, `WGDC/VGT Duty` (is it pegged at `0%` = creep, or `100%` = boost leak/choke?), `IAT` rise across the pull, and `EGT`!

### 2. Essential Derived Math Channels (Multiply Insight Immediately)
Add these math channels to every log viewer (`MoTeC i2`, `MegaLogViewer`, `PCLink`, `Datazap`, `MTune`):
- `Lambda Error [%] = ((Lambda_meas - Lambda_target) / Lambda_target) * 100`
- `Total Fuel Trim [%] = STFT + LTFT`
- `Differential Fuel Pressure [kPa] = P_fuel_abs - P_map_abs` (or `P_fuel_gauge - Boost_gauge`)
- `Boost Error [kPa] = MAP_actual - MAP_target`
- `Injector Duty Cycle [%] = (PW_total_ms / (120000 / RPM)) * 100`
- `Diesel EOI [deg ATDC] = (Duration_us * 0.006 * RPM / 1000) - SOI_BTDC`
- `Compressor PR = MAP_abs / Baro_abs` and `EMP/MAP Ratio = EMP_abs / MAP_abs`

## ECU Implementation Patterns
- **OEM High-Speed RAM Logging (`UDS 0x22` / `0x2C` Dynamic DIDs, `CAN` CCP/XCP, `SSM`/`ME7Logger`):** Bypass sluggish `5 Hz` OBD-II Mode 01 polling by logging native RAM variables over CAN/XCP/UDS at `25-100 Hz`!
- **On-Board Standalone SD/Flash Logging:** Configure **always-on automatic logging** (`RPM > 400` or `TPS > 20%`) on motorsport/street standalones so intermittent faults, sudden knocks, or fluid-pressure drops are NEVER missed!

## Calibration Procedure & Dependencies
1. Configure a standardized logging profile before starting ANY project, verifying every channel's units (`kPa` vs `bar` vs `psi`, `lambda` vs `AFR`, `deg BTDC` vs `ATDC`).
2. Save clean baseline logs (`stock` or `pre-change`) before editing a single map cell so before/after overlays prove genuine improvement.
3. For steady-state VE/MAF histogram auto-tuning: apply strict steady-state filters, inspect cell hit counts (`N >= 15`), review extreme cell edits manually for mechanical causes (never blindly click "Accept All"!), and smooth the resulting 3D surface physically.
4. For multi-cam/multi-variable OEM or race builds: use structured DoE sweeps on a load-bearing dyno (respecting live knock/EGT/PCP safety envelopes) rather than one-variable-at-a-time guesswork.

## Failure Modes & Safety Limits
- **Auto-Tuning VE Without Steady-State Filters:** Contaminates the VE table with DFCO (`lambda = 2.0`), cold WUE, and tip-in spikes -> ruins the entire fuel map within one drive!
- **Unaligned Wideband Transport Delay:** Causes tuners to adjust steady-state VE cells `500 RPM` too late on fast 2nd-gear pulls instead of the actual cell that ran lean!
- **Low-Rate Logging (`2-5 Hz`) Hiding Detonation or Fuel Drops:** Gives a false sense of security while `100 ms` fuel pressure dips or single-cylinder knock spikes quietly fracture pistons.
