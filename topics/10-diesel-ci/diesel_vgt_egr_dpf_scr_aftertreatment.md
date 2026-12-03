+++
id = "diesel_vgt_egr_dpf_scr_aftertreatment"
title = "Diesel Air & Aftertreatment Control: VGT/VNT, HP/LP EGR, DOC, DPF Regeneration, and SCR"
domain = "10-diesel-ci"
kind = "control"
profiles = ["diesel"]
ecu_families = ["bosch_edc", "all"]
keywords = ["VGT", "VNT", "N75", "EMP", "HP EGR", "LP EGR", "NOx soot", "DOC", "DPF", "DPF regeneration", "differential pressure", "SCR", "AdBlue", "DEF", "urea"]
sources = ["bosch_diesel_mgmt", "diesel_ci_encyclopedia", "isermann_engine_control", "zedsuite_edc_docs"]
updated = "2026-12-03"
summary_l0 = "Covers variable-geometry turbocharger (VGT/VNT) vane control and EMP limits, HP vs LP EGR NOx-soot coupling, and DOC/DPF regeneration plus SCR/AdBlue aftertreatment control."

[[edges]]
type = "depends_on"
target = "bosch_edc_torque_smoke_iq_chain"
note = "IQ and smoke-limited air mass define VGT boost targets, EGR shutoff thresholds, and DPF soot generation rates."

[[edges]]
type = "depends_on"
target = "turbo_compressor_turbine_maps"
note = "VGT vane geometry dynamically shifts turbine swallowing capacity, EMP, and compressor operating line."

[[edges]]
type = "affects"
target = "diesel_ci_combustion_ignition_delay"
note = "EGR dilution reduces oxygen concentration and peak flame temperature, cutting NOx while lengthening ignition delay slightly."

[[edges]]
type = "constrained_by"
target = "bov_recirc_and_fi_thermal_protection"
note = "VGT vane thermal warping (~850 C EGT) and shaft overspeed define hard operating limits."

[[edges]]
type = "causes_symptom"
target = "symptom_diesel_black_smoke_high_egt"
note = "Stuck-open EGR, lagging VGT, or plugged DPF starve cylinders of fresh oxygen and elevate exhaust temperatures."

[[edges]]
type = "causes_symptom"
target = "symptom_boost_oscillation_overboost"
note = "Carbon-seized VGT nozzle rings or poorly shaped N75 feedforward tables cause P0234 overboost limp and surge."

[[edges]]
type = "implemented_by"
target = "platform_bosch_mg1_md1_modern"
note = "Bosch MD1 coordinates dual-loop HP+LP EGR, 2500-bar CRDI, and twin-dosing Euro 6d SCR aftertreatment."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Variable Turbine Geometry (VTG), Exhaust Gas Recirculation & DPF/SCR Systems"
fact = "VGT closes nozzle vanes at low exhaust flow to accelerate turbine spool and opens vanes at high RPM/load to cap boost and exhaust manifold pressure (EMP), interacting tightly with HP-EGR pressure drop."

[[citations]]
source = "diesel_ci_encyclopedia"
section = "Variable-Geometry Turbocharger, EGR, DPF & SCR Technical Overview"
fact = "Active DPF regeneration uses late post-injection oxidized across the DOC to raise filter inlet temp to 580-650 C to burn accumulated soot into CO2, while SCR injects aqueous urea (DEF/AdBlue) to reduce NOx into N2 and H2O."

[[citations]]
source = "isermann_engine_control"
section = "Coupled MIMO Air-Path Control of Diesel VGT and EGR"
fact = "VGT vane position and HP-EGR valve opening form a strongly coupled multivariable (MIMO) loop: closing VGT raises both boost and EMP, simultaneously driving more HP-EGR flow unless coordinated."
+++

## L1: Core Invariants & Equations
- **VGT / VNT Control Physics (Crucial Polarity & EMP Rule!):**
  - **Closing VGT Vanes (smaller nozzle area):** Accelerates exhaust gas velocity -> **faster low-RPM spool**, **HIGHER `EMP` (backpressure)**, and **higher boost**.
  - **Opening VGT Vanes (larger nozzle area):** Relieves exhaust restriction -> **drops `EMP`**, **caps boost**, and protects against high-RPM choking/overspeed.
  - **WARNING -- Vane Pinching Trap:** Closing VGT vanes too aggressively at mid/high RPM does NOT increase boost indefinitely -- past a peak efficiency point, excessive `EMP` (`EMP / MAP > 1.8-2.2`) chokes cylinder gas exchange, spikes pumping loss and EGT, and **reduces** power while risking turbo overspeed!
- **Strong MIMO Coupling Between VGT and HP-EGR:**
  High-Pressure EGR (`HP-EGR`, tapped pre-turbine -> post-intercooler) flows only because **`EMP > MAP`**. Opening the HP-EGR valve bleeds exhaust energy away from the turbine (dropping boost!), while closing VGT vanes raises `EMP` (forcing *more* EGR!). At high load/WOT, OEM ECUs close EGR completely (`0%`) to maximize fresh `O2` and turbine flow.
- **HP-EGR vs LP-EGR (Modern Euro 6 Dual-Loop):**
  - **HP-EGR:** Fast transient response, hot/cooled exhaust taken before turbine; reduces turbine flow and fouls intake manifold with oil+soot sludge.
  - **LP-EGR:** Clean filtered exhaust taken **after the DPF**, cooled and routed **before the compressor** -> preserves full turbine flow, lowers intake charge temp, and reduces soot fouling, at the cost of longer transport delay and compressor condensation risk.
- **Diesel Aftertreatment Stack (`DOC -> DPF -> SCR`):**
  1. **DOC (Diesel Oxidation Catalyst):** Oxidizes `CO`/`HC` and burns **late post-injection fuel** exothermically during DPF regeneration to generate `600-650 C` heat!
  2. **DPF (Diesel Particulate Filter):** Traps `> 99%` of soot; monitors soot loading via **Differential Pressure Sensor (`dP_dpf`)** + modeled soot mass. Triggers **Active Regen** (closes EGR/throttle slightly, injects late post-pulses -> `600-650 C` for `10-20 min`) when soot reaches `~45-65%` load.
  3. **SCR (Selective Catalytic Reduction, `AdBlue / DEF = 32.5%` urea):** Injects urea upstream of SCR catalyst (`T_scr >= 180-200 C`) to convert `NOx + NH3 -> N2 + H2O`, monitored by upstream and downstream **NOx sensors** (`> 90-98%` conversion).

## Physical Principle & Equations

### 1. VGT Feedforward (`N75` / Electric Actuator) & PID Dynamics
Modern VGT actuators (vacuum `N75` solenoid or fast brushless DC electric `REA` servo with internal position feedback) follow the same principle as SI wastegates:
- **Feedforward Vane Position Map (`RPM x IQ`)** holds vanes near `70-85%` closed at low RPM for rapid spool, then smoothly opens vanes (`-> 20-45%`) as exhaust flow climbs with RPM/IQ to hold flat target boost and low `EMP`.
- **Electric VGT Position Feedback:** Eliminates vacuum-diaphragm hysteresis and lets the ECU command exact mechanical vane angle (`%`) directly.
- **Overboost Surge on Tip-In:** Closing vanes too tight at `1800-2200 RPM` produces a sharp `30-50 kPa` boost spike followed by VGT PID slamming vanes wide open -> feels like surging waves! Smooth the feedforward `N75`/VGT map right through the `1800-2600 RPM` spool knee before touching PID gains!

### 2. Why Soot-Free Tuning Is Mandatory on DPF-Equipped Diesels
On a vehicle retaining its factory DPF (standard street legality and reliability):
- Every drop of rich fueling below `lambda = 1.20` increases engine-out soot production exponentially (`5-10x`!).
- Heavy soot plugs the DPF rapidly -> forces constant active regenerations (burning extra fuel, diluting crankcase oil with post-injected diesel, and spiking turbine EGT to `700+ C`) -> eventually exceeds max soot mass (`> 100%` ash/soot lock) and requires forced removal/replacement.
- **DPF-Safe Calibration Rule:** Keep full-load **`lambda >= 1.22-1.28`**, keep **`EOI <= 20-22 deg ATDC`**, and monitor **`dP_dpf`**, **`Pre-DPF Temp`**, and **`Regen Interval (km)`** (healthy interval `>= 400-800 km`).

### 3. SCR Thermal & Ammonia-Slip Coupling
SCR requires exhaust temp `>= 180-200 C` to hydrolyze urea into `NH3` without forming solid white cyanuric acid deposits in the mixer, and `<= 550 C` to avoid oxidizing `NH3` back into `NOx`. Closed-loop SCR dosing models catalyst ammonia storage continuously against the downstream NOx sensor.

## ECU Implementation Patterns
- **Bosch EDC15/16/17/MD1:**
  - `Boost Target (RPM x IQ)` + `Boost Limiter (RPM x Baro)` + `SVBL` (Single-Value Boost Limit) + `VGT Feedforward (N75 / VTG Position vs RPM x IQ)` + `VGT PID`.
  - `EGR Target Air Mass (RPM x IQ)` (ECU modulates EGR valve so measured `MAF` equals target fresh air mass -> `m_egr = m_cyl_total - m_maf`!).
  - `DPF Thermal/Soot Manager`: tracks modeled soot (`g`), measured `dP_dpf`, ash load (`g`, non-regenerable oil residue), and switches seamlessly into Regeneration `SOI`/Post-Injection/Throttle/Boost maps when needed.

## Calibration Procedure & Dependencies
1. Verify VGT actuator moves freely across full `0-100%` mechanical stroke without sticking/binding (soot-coked VGT rings are the #1 cause of `P0234` overboost limp on diesels!).
2. Always match **`Boost Target (RPM x IQ)`** with **`Boost Limiter (Baro)`** and **`SVBL`** (keep `Boost Limiter` `~50-100 mbar` above `Boost Target` at sea level, tapering down at altitude!).
3. Log `Boost Target vs Actual`, `VGT Duty/Position`, `MAF`, `Lambda`, `EGT`, and `dP_dpf` during 3rd and 4th gear pulls:
   - Trim **VGT Feedforward (`N75`)** so actual boost settles onto target with `<= 100-150 mbar` initial spike and zero oscillation.
   - Verify `EGT <= 800-840 C` pre-turbine and `dP_dpf` stays safely within sensor limits at peak RPM/IQ.
4. Keep DPF regeneration maps, EGT limiters, and oil-dilution monitors fully functional on DPF-equipped vehicles.

## Failure Modes & Safety Limits
- **Soot-Stuck VGT Vanes (`P0234` Overboost Limp):** Carbon buildup locks vanes partially closed -> boost spikes past `SVBL` under 4th-gear pull -> ECU drops into limp mode (`0%` boost). Mechanical turbo cleaning/rebuild required; never disable `P0234`!
- **Crankcase Oil Dilution From Aborted DPF Regens:** Frequent short city trips interrupt active late-post regenerations -> unburned late-post diesel washes past piston rings into the oil pan, raising oil level and threatening **diesel runaway** (engine burning its own crankcase oil through PCV!).
- **Excessive `EMP` Pinching VGT Vanes:** Drives exhaust valves open at high RPM (valve float), spikes EGT `> 900 C`, and melts VGT actuator/vanes.
