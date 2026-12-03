+++
id = "speed_density_ve_model"
title = "Speed Density, Volumetric Efficiency, and Charge Temperature Modeling"
domain = "03-airflow-load"
kind = "model"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "gm_vve", "ford_hdfx", "denso_subaru", "hitachi_nissan"]
keywords = ["speed density", "VE table", "ideal gas law", "charge temperature", "IAT ECT blend", "manifold filling", "MAP", "MGP", "baro compensation", "modeled fuel"]
sources = ["link_pclink_help", "maxxecu_webhelp", "guzzella_onder_ice", "isermann_engine_control", "banish_engine_mgmt"]
updated = "2026-12-03"
summary_l0 = "Computes cylinder air mass from MAP, displacement, VE, and blended IAT/ECT charge temperature, including manifold filling dynamics and barometric pressure corrections."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Accurate MAP, Baro, IAT, and ECT calibrations are required inputs to the ideal-gas air-charge calculation."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Exact engine speed and cycle synchronization govern synchronous MAP sampling and VE table lookup."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Erroneous injector flow or dead-time directly corrupts the empirically calibrated VE surface."

[[edges]]
type = "related_to"
target = "gas_exchange_volumetric_efficiency"
note = "The VE table empirically encodes runner wave tuning, valve flow, and residual gas behavior."

[[edges]]
type = "causes_symptom"
target = "symptom_tip_in_lean_stumble"
note = "Uncalibrated destination VE cells mimic transient tip-in lean spikes."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "Steep VE/lambda slopes around idle MAP/RPM create self-sustaining idle RPM oscillations."

[[edges]]
type = "causes_symptom"
target = "symptom_cold_start_stall_and_flooding"
note = "Missing low-airflow Charge Temperature Blending causes severe hot-soak restart leanouts when IAT reads 25-40 C above true air."

[[edges]]
type = "implemented_by"
target = "platform_standalone_ecus"
note = "Modern standalone ECUs default to Modeled Speed Density VE with IAT/ECT charge-temperature blending."

[[citations]]
source = "link_pclink_help"
section = "Modelled Fuel Equation & Charge Temperature Approximation (charge_temp_correction.txt)"
fact = "Charge temperature entering the port is blended between IAT (0%) and ECT (100%) across RPM and load, eliminating separate ad-hoc IAT and hot-soak fuel trims once properly calibrated."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 2.2-2.3: Intake Manifold Filling & Speed-Density Air Mass Flow"
fact = "Intake manifold dynamics follow an isothermal/adiabatic receiver mass balance dm_man/dt = m_dot_thr - m_dot_cyl, with cylinder intake flow governed by ideal-gas density and speed-density volumetric efficiency."

[[citations]]
source = "banish_engine_mgmt"
section = "Airflow Estimation: Speed Density vs MAF"
fact = "Speed density estimates trapped mass from manifold pressure, charge temperature, and empirical VE, making it immune to MAF saturation and vented BOVs while sensitive to mechanical changes that alter VE."
+++

## L1: Core Invariants & Equations
- **Ideal-Gas Cylinder Air Mass (4-Stroke):**
  `m_air [kg/cyl] = (P_map [Pa] * V_cyl [m^3] * VE) / (R_air * T_charge [K])`
  where `V_cyl = V_disp / N_cyl`, `R_air = 287.05 J/(kg*K)`, `T_charge [K] = T_charge [C] + 273.15`, and `VE` is manifold-referenced (dimensionless, e.g., `0.85` = `85%`).
- **Charge Temperature Blending (Solves Heat-Soak & Cold/Hot Drift):**
  `T_charge = T_iat + c_blend(RPM, Load) * (T_ect - T_iat)`
  At low mass flow (idle/light cruise), slow-moving intake air absorbs substantial heat from ports and valves (`c_blend ~= 0.30-0.65`). At high mass flow (WOT/boost), residence time is milliseconds and charge tracks manifold `IAT` (`c_blend ~= 0.00-0.10`).
- **Manifold Filling Dynamics (Receiver Equation):**
  `dP_map / dt = (R_air * T_man / V_man) * (m_dot_throttle - m_dot_cyl)`
  During rapid throttle opening, `P_map` rises with a time constant `tau_man ~= V_man / (VE * V_disp * RPM / 120)` (`~20-80 ms` at low RPM). Measuring `MAP` slightly lags true throttle airflow change, which is why transient enrichment uses `dTPS/dt` in addition to `dMAP/dt`.
- **Barometric / Backpressure Correction:** Because manifold-referenced VE depends on `P_exh / P_map` (residual gas fraction), climbing to altitude (`P_baro` drops) reduces exhaust backpressure and *increases* true VE at a given absolute `P_map`. Using `MGP` (`P_map - P_baro`) or an explicit `Baro / P_map` correction prevents altitude-induced lean/rich drift.
- **Model Purity Invariant:** Never alter the VE table to force a richer WOT mixture! Set desired mixture exclusively in the **Target Lambda table**; adjust VE only so measured lambda equals target lambda across steady state.

## Physical Principle & Equations

### 1. Traditional ("Duty/PW") vs Modeled ("VE + Target Lambda") Speed Density
- **Modeled Fuel Equation (Modern Standard: Link Modelled, MoTeC M1, Emtron, MaxxECU VE, Haltech VE, OEM):**
  The ECU computes physical `m_air`, divides by `AFR_stoich * lambda_target` to get `m_fuel`, and converts `m_fuel` into `PW_eff` via verified injector mass flow (`Q_mass(dP)`) plus `DeadTime(V_bat, dP)` and `SPW`. Changing `Target Lambda` from `0.85` to `0.80` or switching fuel from E0 to E85 automatically delivers the exact requested lambda without touching the VE table.
- **Legacy Non-Modeled / "Injection Time" Tables:** Store raw pulsewidth or unnormalized multipliers directly; changing lambda target or injectors invalidates the whole fuel map. Always prefer Modeled VE when supported.

### 2. Why Pure Ideal-Gas `IAT` Compensation Fails Without Charge-Temp Blending
If an ECU computes density purely from `T_iat` (`rho ~ 1 / T_iat`):
- A `30 C` heat-soaked IAT sensor at idle predicts `~10%` lower air density than actual ambient air entering the runner, pulling `10%` fuel and causing hot-restart lean stumble.
- Conversely, on a `-10 C` winter morning at idle, cold air entering a `90 C` cylinder head warms significantly before IVC; pure `T_iat` over-estimates density and runs overly rich.
- Blending `T_charge` toward `T_ect` at low airflow naturally damps both IAT heat-soak sensitivity and cold-ambient idle drift using real port heat-transfer physics.

### 3. Handling Pulsations, Big Cams, and VVT
- **Long-Duration Cams:** Weak idle vacuum (`55-75 kPa` at idle instead of `30-35 kPa`) compresses the low-load MAP axis and amplifies pulsation noise -> enable crank-synchronous MAP sampling and add fine MAP breakpoints in the idle/cruise zone (`40-85 kPa`), or blend Alpha-N at low TPS.
- **Variable Valve Timing (VVT):** Advancing intake cam or increasing overlap can change VE by `+/-15-30%` at identical `RPM x MAP`. Use a 4D VE overlay table (`RPM x Cam Angle`), switchable VVL VE tables, or an OEM multi-point cam-blended airflow model.

## ECU Implementation Patterns
- **Standalone ECUs (Link G4X/G5, MoTeC M1, Emtron, MaxxECU, Haltech, ECUMaster EMU PRO, rusEFI):** All modern platforms default to Modeled Speed Density with a 3D `VE(RPM, MAP/MGP)` base surface, `Charge Temp Blend(RPM, MAP/Airflow)` table, optional 4D VVT/Baro trim table, and fuel-density/stoich table for Flex-Fuel.
- **OEM Speed Density Fallback & Hybrid (Bosch `pbr`/`fupsrl`, GM VVE, Ford Mapped Points, Subaru MerpMod SD):** Use a manifold pressure/temperature air-charge model either continuously (with MAF plausibility/correction) or as a primary model for boosted/modified applications exceeding MAF range.

## Calibration Procedure & Dependencies
1. Lock prerequisites: verified sensor calibrations (`MAP`, `Baro`, `IAT`, `ECT`, wideband O2), accurate injector data (`flow`, `dP`, `dead-time`, `SPW`), fixed VVT base map, and disabled transient AE / closed-loop lambda trims (or log trims explicitly).
2. Establish initial `Charge Temp Blend` curve (typical starting point: `40-50%` at idle/low load tapering smoothly to `5-10%` at high RPM/load; refine by comparing hot-soaked vs cool-IAT steady idle and cruise lambda).
3. Sweep steady-state load and RPM cells on a load-bearing dyno (or clean steady road grades), holding each cell `2-4 s` to clear manifold and wall-wetting transients.
4. Apply multiplicative correction: `VE_new = VE_old * (lambda_measured / lambda_target)`.
5. Inspect the resulting 3D VE surface: it must be physically smooth, peaking near peak torque RPM and sloping cleanly down into vacuum; jagged single-cell spikes indicate transient contamination, misfire, cam-switch unlogged states, or bad injector dead-time.
6. Verify hot-soak restart and cold-to-hot coolant transitions to finalize `Charge Temp Blend` before touching WUE/ASE.

## Failure Modes & Safety Limits
- **Hiding Wrong Injector Dead-Time Inside VE:** Produces artificially inflated or collapsed VE values at low load/idle (`< 35%` or `> 90%` at `30 kPa`) that break whenever `Target Lambda`, fuel blend, or battery voltage changes.
- **Uncompensated Boost / MAP Sensor Range Clipping:** If boost exceeds the MAP sensor ceiling (`e.g., 2.5 bar` sensor at `1.8 bar` boost), calculated air mass flatlines while actual mass keeps rising -> catastrophic WOT lean-out. Always configure an overboost cut strictly below MAP sensor saturation (`>= 10-15 kPa` margin).
- **MAP Axis Extrapolation Errors:** Leaving sparse or uncalibrated VE columns above current target boost risks sudden lean fueling during cold-weather boost creep; always populate and taper safety-margin columns above target boost.
