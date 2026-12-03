+++
id = "wastegate_feedforward_pid_boost_control"
title = "Wastegate Boost Control: Feedforward WGDC, Closed-Loop PID, and Solenoid Plumbing"
domain = "08-forced-induction"
kind = "control"
profiles = ["si", "diesel", "motorsport"]
ecu_families = ["all"]
keywords = ["boost control", "WGDC", "wastegate", "3-port solenoid", "4-port solenoid", "MAC valve", "CO2 dome", "PID", "LDRXN", "KFLDRL", "KFLDIMX", "boost by gear", "spring pressure"]
sources = ["link_pclink_help", "maxxecu_webhelp", "fueltech_manuals", "mxt_me7_med17_docs", "bosch_funktionsrahmen", "emtron_manuals"]
updated = "2026-12-03"
summary_l0 = "Covers wastegate actuator mechanics, fail-safe 3-port/4-port and CO2 dome plumbing, base feedforward WGDC calibration before PID, anti-windup staging, and multi-axis boost trims."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Accurate MAP, Baro, and IAT sensors (with headroom above target boost) are mandatory for boost regulation."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "Boost solenoid PWM frequency (20-40 Hz) and fail-safe mechanical plumbing polarity must be verified first."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Fueling must track target lambda cleanly under load before raising boost above wastegate spring pressure."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "High-load spark timing cells above spring pressure must be populated conservatively before increasing boost."

[[edges]]
type = "depends_on"
target = "closed_loop_knock_octane_learning"
note = "Active knock detection and retard protection should be functional before pushing boost toward knock limits."

[[edges]]
type = "affects"
target = "turbo_compressor_turbine_maps"
note = "Commanded boost pressure ratio and flow rate determine where the turbocharger operates relative to surge and choke limits."

[[edges]]
type = "causes_symptom"
target = "symptom_boost_oscillation_overboost"
note = "Uncalibrated base WGDC, late spool-stage handoff, or unchecked PID windup produces boost spikes and waves."

[[edges]]
type = "causes_symptom"
target = "symptom_knock_and_dam_drop"
note = "Transient spool overboost spikes raise cylinder pressure past calibrated spark knock margins."

[[citations]]
source = "maxxecu_webhelp"
section = "advanced-boost_control_closed_loop.html (Closed-Loop Boost & Wastegate Dome Control)"
fact = "Closed-loop boost control uses a calibrated base duty-cycle (WGDC) table as feedforward plus PID feedback gated by a boost-activation threshold so the integrator does not wind up during spool."

[[citations]]
source = "mxt_me7_med17_docs"
section = "ME7 Calibration Guide: Boost Control (LDRXN, KFLDRL, KFLDIMX)"
fact = "Bosch Motronic converts load ceiling LDRXN into target pressure pssol, computes closed-loop PID duty via KFLDIMX (integrator limit) and KFLDRL (solenoid linearization), and enforces torque/load intervention caps."

[[citations]]
source = "fueltech_manuals"
section = "BoostController2 & FT700 Manual (Dual-Solenoid CO2 / Dome Pressure Control)"
fact = "Dual-solenoid dome pressure control (BoostController2) regulates exact pressure on top of the wastegate diaphragm using an increase/decrease valve pair and a dedicated dome pressure sensor, decoupling boost authority from exhaust backpressure."
+++

## L1: Core Invariants & Equations
- **Golden Rule of Boost Calibration (Feedforward First!):** Always calibrate the **open-loop base WGDC table** (`RPM x Target Boost` or `RPM x TPS`) with PID disabled (`P = I = D = 0`) until actual boost tracks within `+/-5-10 kPa` of target across RPM, **before** enabling closed-loop PID. PID corrects weather/gear/fuel variations (`+/-5-15%` duty authority), never a broken base table!
- **Mandatory Fail-Safe Plumbing Invariant:** At **`0%` solenoid duty** (unpowered, blown fuse, or ECU cut), compressor/manifold pressure MUST route directly to the bottom wastegate port so boost falls safely to **base mechanical spring pressure** (`P_spring`). Never plumb a valve so `0%` duty equals infinite boost.
- **Wastegate Force Balance:**
  `F_open = P_bottom * A_diaphragm + P_emp * A_valve`
  `F_close = F_spring + P_top * A_diaphragm`
  At high RPM when exhaust manifold pressure (`EMP`) rises sharply, `P_emp * A_valve` tries to blow the wastegate valve open early ("boost taper"). A **3-port solenoid** controls up to `~2.0-2.5x` spring pressure (`P_bottom` bled down); a **4-port solenoid** or **CO2 dome controller** pressurizes `P_top` simultaneously to hold up to `4-6x+` spring pressure cleanly.
- **Spool-Stage & Anti-Windup Gating:** Hold WGDC at high spool duty (e.g., `85-100%`) ONLY while `MAP < (Target - Stage_Offset)` (typically `20-40 kPa` below target) and **freeze the I-term** until inside the active control band. Un-gated integral windup during spool causes violent `30-60 kPa` boost overshoot spikes!
- **Absolute vs Gauge Target Boost (Altitude Safety):** Targeting **Absolute Pressure (`MAP`)** keeps cylinder air mass constant at elevation, **but** forces higher compressor pressure ratio (`PR = MAP / P_baro`) at high altitude, risking turbo overspeed! Always apply a **Barometric Pressure Target Compensation** table that reduces target MAP at elevation (`P_baro < 90 kPa`).

## Physical Principle & Equations

### 1. Solenoid Linearization (`KFLDRL` / Non-Linear Valve Band)
Typical 3-port MAC/Pierburg solenoids driven at `25-35 Hz` do not modulate flow linearly from `0%` to `100%`:
- Below `~10-15%` duty, the armature never moves (dead zone -> `0%` effect).
- Between `~15-85%` duty, flow is approximately linear.
- Above `~85-90%` duty, the valve stays magnetically latched open (`100%` effect).
Clamping min/max WGDC to the active linear band (`e.g., 10-90%`) prevents PID lag and sudden jumps when crossing the dead zones.

### 2. Multi-Axis Boost Modulation
Because wheel traction, transmission torque capacity, and knock margin vary dramatically with operating state, modern calibrations layer trims onto Base Target Boost:
- **Boost by Gear / Vehicle Speed:** Lower target in 1st-2nd gear for traction and drivetrain life, full target in 3rd-5th.
- **Boost by TPS / Pedal:** Enables smooth, linear part-throttle modulation rather than an uncontrollable "on/off" surge at `40%` pedal.
- **Boost by IAT & ECT:** Taper boost target downward when `ECT < 60 C` (cold engine protection), `ECT > 102 C` (overheat), or `IAT > 55-65 C` (intercooler heat soak -> knock protection).
- **Boost by Flex-Fuel / Knock / Octane Scalar (`IAM/DAM`):** Blend smoothly between lower pump-gas boost and higher E85 boost, and immediately pull boost target if learned octane drops or repeated knock occurs.

### 3. Closed-Loop Dome Pressure Control (Motorsport Gold Standard)
Instead of controlling slow manifold pressure directly through turbo inertia lag (`tau_turbo ~= 0.3-1.0 s`), motorsport ECUs (FuelTech, MoTeC M1, Emtron, MaxxECU, Link) run a fast inner loop on **Wastegate Top-Port Dome Pressure** (`P_dome`, response `< 30 ms`) using a dedicated sensor and CO2 or onboard air compressor, wrapped by a gentle outer loop on `MAP`. This eliminates spool overshoot, EMP blow-open, and gear-to-gear rate sensitivity.

## ECU Implementation Patterns
- **Bosch Motronic (`LDRXN`, `KFMIRL`, `KFLDIMX`, `KFLDRL`, `LDRQ0S/1S/2S`):** Torque-requested load (`rlsol`) bounded by `LDRXN(RPM)` converts into target boost `pssol`; closed-loop PID (`LDRQ` gains) is bounded by `KFLDIMX` (max I-term vs RPM & pressure ratio) and linearized through `KFLDRL` to drive the N75 valve (`~25-30 Hz`).
- **Denso / Subaru & Hitachi / Nissan:** Base `Initial WGDC` + `Max WGDC` tables (`RPM x Throttle`) + `Turbo Dynamics` (proportional + integral error correction vs boost error) with `IAM` knock multiplier gating boost target.
- **Standalone ECUs (Link, MaxxECU, Emtron, MoTeC M1, Haltech, ECUMaster, FuelTech):** `Target Boost` 3D table (`RPM x TPS` or `Gear`) + `Base WGDC` feedforward table (`RPM x Target Boost` or `RPM x RPM/TPS`) + `Stage 1/2/3` closed-loop PID with `Activation Offset` (`MAP_target - offset`), `I-term clamp`, and dedicated `Overboost Cut`.

## Calibration Procedure & Dependencies
1. **Verify Mechanical Spring Baseline (`0%` WGDC):** Perform a clean pull at `0%` duty (valve unplugged or forced `0%`). Log actual boost curve (`P_spring`) and check for **boost creep** (boost climbing uncontrollably above spring pressure at high RPM due to an undersized wastegate or poor turbine porting). Fix mechanical creep before touching electronic control!
2. **Build Feedforward Base WGDC Surface (PID OFF):** Step fixed WGDC (`20%, 30%, 40%, 50%...`) in 3rd/4th gear, logging steady boost vs RPM at each duty level (keeping fuel and knock safe at every step!). Populate the `Base WGDC (RPM x Target)` table directly from this measured matrix.
3. **Set Spool Stage Threshold:** Configure `Stage/Activation Offset` (`~20-40 kPa` below target) so high spool duty drops back to Base WGDC *before* turbo inertia carries boost past target. Tune offset on 3rd and 4th gear pulls until overshoot is `<= 5-10 kPa`.
4. **Enable Closed-Loop PID Gradually:** Start with small `P`, zero `I`, small `D` (to damp fast approach rate). Add bounded `I` (`+/-10-15%` clamp) only to eliminate steady-state droop/error across gears and ambient weather.
5. **Test Gear-to-Gear Dynamics:** Verify 2nd (fast ramp), 3rd, and 5th (high load, slow ramp) gear pulls: 5th gear loads the turbo harder and exposes overshoot or creep invisible in 2nd gear.

## Failure Modes & Safety Limits
- **Unchecked Integral Windup During Spool:** Causes severe `30-80 kPa` transient overboost spikes right at peak torque RPM -> broken rods or detonation.
- **Boost Creep Above Target at High RPM:** Even at `0%` WGDC, boost climbs relentlessly past redline because exhaust gas cannot bypass through a small internal wastegate flapper. Software CANNOT fix `0%` duty creep except via **hard Overboost Fuel/Ignition Cut** or DBW throttle closure.
- **Popped / Melted Wastegate Reference Hose:** Removes `P_bottom` opening pressure -> wastegate stays welded shut -> instant runaway overboost! Always enable a fast **Overboost Cut (`Target + 15-25 kPa` for `100-200 ms`)** as a non-negotiable hardware safety net.
- **4-Port Solenoid Over-Sensitivity:** A 4-port valve multiplies duty-cycle gain by `2-3x` over a 3-port; running unscaled 3-port PID gains causes violent boost oscillation (`+/-30 kPa` waves).
