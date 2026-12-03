+++
id = "misfire_detection_crank_acceleration"
title = "Misfire Detection via Crankshaft Angular Acceleration and Diagnostic Filtering"
domain = "09-closed-loop-diag"
kind = "control"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["misfire detection", "P0300", "P0301", "crank acceleration", "roughness", "segment time", "flywheel adaptation", "rough road", "lightweight flywheel", "cylinder cut", "catalyst protection"]
sources = ["bosch_gasoline_mgmt", "bosch_funktionsrahmen", "kiencke_nielsen_acs", "isermann_engine_control", "denton_automotive_diagnostics"]
updated = "2026-12-03"
summary_l0 = "Explains crankshaft segment-time angular acceleration misfire detection, tooth-wheel mechanical tolerance learning, rough-road filtering, and mandatory catalyst-saving injector cutoff."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "High-resolution crank tooth timing (e.g. 60-2 / 36-2) and 720-deg cylinder phase sync are essential to measure per-cylinder firing acceleration."

[[edges]]
type = "depends_on"
target = "si_combustion_phasing_mfb50"
note = "Normal combustion torque pulses accelerate the crank each firing segment; delayed or failed combustion drops segment acceleration."

[[edges]]
type = "affects"
target = "catalyst_egt_thermal_models"
note = "Persistent misfire triggers protective fuel-injector cut on the dead cylinder to prevent exothermic catalyst meltdown."

[[edges]]
type = "affects"
target = "closed_loop_lambda_stft_ltft"
note = "Misfire dumps unburned oxygen into exhaust, fooling wideband O2 into reading lean unless misfire monitoring flags or cuts the cylinder."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "OBD Misfire Detection via Crankshaft Speed Fluctuations (Segment Time & Tooth Adaptation)"
fact = "ECU measures crank segment times over each cylinder's power stroke (e.g., 180 deg on 4-cyl, 120 deg on 6-cyl) and computes roughness index LU after subtracting learned trigger-wheel machining tolerances during overrun."

[[citations]]
source = "kiencke_nielsen_acs"
section = "Misfire Detection Algorithms & Rough-Road Suppression"
fact = "Angular deceleration on a misfiring firing stroke scales inversely with rotating inertia J; ABS wheel-speed sensors suppress false misfire counts caused by drivetrain torsional shock on rough roads."

[[citations]]
source = "isermann_engine_control"
section = "Model-Based Fault Detection: Misfire & Cylinder Balance"
fact = "Combining crank-angle torque estimation with per-cylinder speed fluctuations isolates single-cylinder ignition, injector, or mechanical compression faults in real time."
+++

## L1: Core Invariants & Equations
- **Physical Detection Principle (Segment-Time Roughness `LU`):**
  On a 4-stroke engine with `N_cyl` cylinders, each firing segment spans `dTheta_seg = 720 / N_cyl` degrees (`180 deg` on I4, `120 deg` on V6/I6, `90 deg` on V8).
  Each combustion event supplies positive torque `T_comb` that accelerates the crankshaft (`dt_seg` gets slightly shorter). If cylinder `i` misfires (`T_comb = 0`), compression/friction slows the crank immediately (`dt_seg(i)` lengthens sharply):
  `LU(i) ~ (dt_seg(i) - dt_seg(i-1)) / dt_seg(i)^3` (proportional to negative angular acceleration `-d(omega)/dt`).
- **Two OBD-II Severity Tiers (CARB / Euro OBD Standard):**
  1. **Type B (Emissions-Relevant Misfire, `~1.5-2.5%` misfire rate over `1000` rev):** Stores `P0300` (random) or `P030x` (cylinder `x`) and illuminates steady MIL after two drive cycles.
  2. **Type A (Catalyst-Damaging Misfire, `~5-15%+` rate over `200` rev depending on load/RPM):** **Flashes MIL immediately** and executes **selective fuel-injector cutoff** on cylinder `x` to stop raw fuel + `O2` from melting the catalytic converter!
- **Mandatory Mechanical Tolerance Adaptation (Overrun Learning):**
  Stamped `60-2` / `36-2` crank trigger wheels have tiny machining/runout errors (`+/-0.1-0.3 deg`) that look identical to misfire at `6000 RPM` (`dt` differences of microseconds!). OEM ECUs automatically learn a **Tooth-Error Correction Table** during fuel-cut overrun deceleration (`DFCO`, zero combustion torque!). Replacing a flywheel, clutch, or crank sensor without running the **Crank Variation / Segment Adaptation Learn** causes widespread false misfire faults!
- **Lightweight Flywheel / Single-Mass Conversion Trap:** Reducing `J_eng` (swapping a damped dual-mass flywheel for a lightweight single-mass flywheel) amplifies crank torsional ripple by `2-3x`, routinely triggering false `P0300` high-RPM misfires unless misfire roughness thresholds (e.g., Bosch `MDAS` / `KFLUL` maps) are appropriately widened or re-adapted!

## Physical Principle & Equations

### 1. Why High-RPM / High-Cylinder-Count Detection Is Hardest
- At `6000 RPM` on a V8 (`90 deg` segment = `2.5 ms`), crankshaft inertia and overlapping power strokes smooth angular velocity fluctuations (`d(omega) ~ 1 / (J * omega)`), making a single misfire produce a microsecond-scale perturbation easily drowned out by torsional vibration or road bumps.
- Modern ECUs apply **Order-Tracking / DFT filtering** at `0.5x` engine firing order (for single-cylinder repetitive misfire) alongside time-domain roughness `LU`, and blank detection during ABS rough-road wheel-speed spikes, clutch engagement, or active rev/traction cuts.

### 2. Root-Cause Triage Matrix for Real Misfire (`P030x`)
Always separate the four physical causes systematically:
1. **Ignition Fault (Most Common Under High Boost):** Weak coil/dwell, cracked insulator, worn/over-gapped spark plug -> misfire appears primarily at **peak torque / high boost** (`spark blowout`), clean at idle.
2. **Fueling Fault:** Clogged/dead injector, bad wiring, severe lean/rich boundary -> check injector balance, STFT/LTFT divergence, and swap injector to see if `P030x` follows cylinder.
3. **Airflow / Dilution Fault:** Localized intake runner vacuum leak, stuck EGR/iEGR over-dilution, high-overlap cam idle -> misfire worst at **idle / light load**, clears at WOT.
4. **Mechanical Fault:** Burnt valve, low compression, worn cam lobe, broken valve spring -> confirmed via relative-compression cranking test, leakdown test, and vacuum waveform.

## ECU Implementation Patterns
- **OEM ECUs (Bosch `MDAS` / `MDFAW`, GM `Crankshaft Position Variation Learn`, Ford `Misfire Profile Correction`, Hitachi/Denso):** Continuously count per-cylinder misfires across `200`-rev and `1000`-rev sliding windows, suppress counts during `DFCO` / rough road / extreme `dRPM`, learn trigger-wheel tolerance automatically during overrun (`3000 -> 1500 RPM` coast-down in gear), and cut fuel to persistently dead cylinders.
- **Standalone ECUs (MoTeC M1, Emtron, Syvecs, Link, MaxxECU):** High-end motorsport ECUs expose `Crank Roughness` / `Cylinder Torque Balance` channels and per-cylinder `EGT` drop alarms (`dEGT_cyl < avg - 100 C` under load = instant, unambiguous misfire detection even at `9000 RPM`!).

## Calibration Procedure & Dependencies
1. After any flywheel, clutch, harmonic balancer, crank pulley, or crank sensor replacement on an OEM ECU, execute the factory **Crank/Flywheel Tolerance Relearn** (via diagnostic tool or repeated `4500 -> 1500 RPM` DFCO overrun decels in 3rd/4th gear).
2. If converting to a lightweight single-mass flywheel or aggressive camshafts causes **verified false** `P0300` codes (confirmed by steady EGT, clean wideband, smooth pull, and oscilloscope ignition check), raise misfire roughness thresholds selectively in the affected RPM/load/idle cells rather than disabling catalyst-saving misfire protection globally!
3. On motorsport builds without OEM crank-roughness algorithms, configure **Per-Cylinder EGT Deviation Warnings** (`EGT_cyl` dropping `> 120-150 C` below cylinder average under high load -> flag dead cylinder and protect engine).

## Failure Modes & Safety Limits
- **Disabling Misfire Detection Globally on a Catalyst Car:** Eliminates protective cylinder fuel cutoff -> a failed ignition coil melts the catalytic converter within one highway ramp!
- **Chasing Misfire With More Fuel:** Because misfire reads artificially lean on wideband O2, blindly enriching VE/target lambda makes plug fouling and cylinder washdown catastrophically worse. Always inspect ignition, dwell, plug gap, and compression first!
- **Unlearned Trigger-Wheel Tolerance After Clutch Swap:** Triggers false flashing MIL and sudden ECU cylinder cutoff at `4000-6000 RPM`, mimicking a rev limiter or fuel starvation.
