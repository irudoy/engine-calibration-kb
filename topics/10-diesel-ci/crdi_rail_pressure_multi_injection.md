+++
id = "crdi_rail_pressure_multi_injection"
title = "Common Rail Direct Injection (CRDI): Rail Pressure Control and Multi-Pulse Scheduling"
domain = "10-diesel-ci"
kind = "actuator"
profiles = ["diesel"]
ecu_families = ["bosch_edc", "all"]
keywords = ["CRDI", "common rail", "rail pressure", "CP3", "CP4", "IMV", "MPROP", "DRV", "PCV", "pilot injection", "main injection", "post injection", "piezo injector", "solenoid injector", "IMA coding"]
sources = ["bosch_diesel_mgmt", "diesel_ci_encyclopedia", "isermann_engine_control", "zedsuite_edc_docs"]
updated = "2026-12-03"
summary_l0 = "Explains CRDI hydraulics (250-2500 bar), dual IMV/DRV rail pressure control, solenoid vs piezo multi-pulse injection (pilot/main/post), minimum separation dwell, and IMA calibration codes."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Exact 720-deg crank/cam synchronization phases pilot, main, and post injection events relative to TDC."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "High-pressure rail sensor (0-2500+ bar) and fuel temperature sensor feedback close the CRDI pressure loop."

[[edges]]
type = "affects"
target = "diesel_soi_duration_eoi_calibration"
note = "Higher rail pressure raises instantaneous mass flow (~sqrt(P_rail)), shortening injection duration for a fixed IQ."

[[edges]]
type = "affects"
target = "diesel_ci_combustion_ignition_delay"
note = "Pilot injection pre-heats the chamber to slash main ignition delay and noise, while higher rail pressure shrinks spray droplet size."

[[edges]]
type = "causes_symptom"
target = "symptom_gdi_hpfp_rail_pressure_drop"
note = "Lift-pump starvation, worn CP4/CP3 plungers, leaking injector returns, or PRV trips cause CRDI rail pressure collapse (P0087/P0088)."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Common-Rail Injection System (CP3/CP4 Pumps, MPROP/DRV & CRI/CRIN Injectors)"
fact = "Common-rail decouples injection pressure (250-2500 bar) from engine speed and load, using a suction metering valve (MPROP/IMV) and/or high-pressure rail valve (DRV/PCV) plus up to 5-8 pilot/main/post events per cycle."

[[citations]]
source = "diesel_ci_encyclopedia"
section = "Common Rail & Multi-Stage Injection Architecture"
fact = "Solenoid servo-hydraulic injectors balance needle force via a control chamber bleed valve, whereas piezoelectric injectors switch in ~0.1 ms to allow tightly spaced double-pilot and post pulses."

[[citations]]
source = "isermann_engine_control"
section = "Common-Rail Pressure Dynamics & Injector Control"
fact = "Rail pressure dynamics follow fluid bulk-modulus compressibility dP_rail/dt = (E_bulk / V_rail) * (Q_pump - Q_inj - Q_leak - Q_drv), requiring feedforward plus PID metering control."
+++

## L1: Core Invariants & Equations
- **Core CRDI Advantage (Decoupled Pressure):** Unlike mechanical rotary or unit-injector (`PD`) pumps where pressure scales strictly with RPM, Common Rail sets `P_rail` independently (`250-350 bar` quiet idle -> `1600-2500+ bar` full load) regardless of engine speed!
- **Rail Hydraulic Compressibility Equation:**
  `dP_rail / dt = (E_bulk / V_rail) * (Q_pump(IMV) - Q_inj - Q_return_leak - Q_drv)`
  where diesel bulk modulus `E_bulk ~= 1400-1800 MPa`. Because diesel is slightly compressible, sudden WOT fuel demand causes a pressure dip unless **IMV feedforward** opens immediately with requested `IQ`.
- **Two-Valve Rail Pressure Control (Modern Bosch CP3/CP4 Systems):**
  1. **Suction Metering Unit (`IMV` / `MPROP` / `ZME` on HPFP inlet):** Regulates how much fuel enters the high-pressure plungers -> high efficiency (avoids compressing and heating unneeded fuel). Primary actuator under mid/high load.
  2. **Rail Pressure Regulator Valve (`DRV` / `PCV` on rail end):** Fast-bleed relief valve used at cold start (heats fuel), idle/decel (fast pressure drop when throttle lifts), and dual-mode stability.
- **Multi-Pulse Injection Structure (Per 720-deg Cycle):**
  - **Pilot 1 / Pilot 2 (`1-3 mg/str`, `10-30 deg` before Main):** Initiates gentle early heat release, raising chamber temperature so Main ignites with minimal delay (`tau_id`), cutting combustion noise (`dP/dTheta`) by `6-10 dB` and trimming NOx. (Often phased out at high RPM/load `> 3000-3500 RPM` to save nozzle energy and lower EGT.)
  - **Main Injection:** Delivers primary torque (`IQ`).
  - **Close Post (`5-15 deg` after Main):** Re-oxidizes soot inside the cylinder while temperatures are still high (`-20-40%` particulate reduction).
  - **Late Post (`40-100+ deg` ATDC):** Does NOT produce torque; delivers unburned hydrocarbon vapor into exhaust to burn exothermically across the DOC (`550-650 C`) for **active DPF regeneration**!
- **IMA / ISA Injector Trim Coding (Never Ignore!):** Individual CRDI injectors have factory micro-machining tolerances encoded as a 6-to-10-character alphanumeric **IMA code** printed on the injector top. Replacing an injector without coding its IMA into the ECU ruins pilot quantity accuracy, causing idle knock rattle and uneven cylinder balance!

## Physical Principle & Equations

### 1. Solenoid (`CRI`) vs Piezo (`CRI3`) CRDI Injectors
- **Solenoid Servo-Hydraulic:** Energizing the coil lifts a tiny pilot ball off an orifice, dropping pressure above the needle piston so `P_rail` lifts the nozzle needle. Minimum practical electrical-to-hydraulic separation between pulses: `~0.4-0.8 ms`; max ~`3-5` pulses/cycle.
- **Piezoelectric Stack (`~100-180 V`):** Direct or hydraulic-coupler expansion switches `3-4x` faster (`~0.1 ms` opening/closing), enabling ultra-tiny `0.5-1.0 mg` double pilots and up to `7-8` pulses/cycle with tight hydraulic separation.
- **Pressure-Wave Hydraulic Interaction:** Closing a pilot pulse launches a `+/-100-200 bar` acoustic pressure wave back and forth along the high-pressure steel feed line between the rail and injector! If Main starts on the crest vs trough of that wave, actual `IQ` shifts by `+/-5-15%` -> OEM ECUs store **Minimum Dwell / Wave-Compensation Maps** vs rail pressure and pulse separation.

### 2. Why Over-Raising Rail Pressure Destroys Pumps & Injectors
Flow scales only with the **square root** of pressure (`Q ~ sqrt(P_rail)`):
- Raising `P_rail` from `1600` to `1800 bar` (`+12.5%` pressure) increases peak flow by only **`+6.1%`**, while dramatically raising pump plunger Hertzian contact stress (especially on fragile Bosch **CP4** single-cam pumps!), nozzle seat erosion, and rail/sensor fatigue!
- Never exceed verified hardware rail-pressure ceilings (`~1600-1650 bar` on 1600-bar CP1/CP3; `~1800-1850 bar` on 1800-bar CP4; stay below the mechanical Pressure Relief Valve `PRV` crack pressure and sensor ceiling!).

## ECU Implementation Patterns
- **Bosch EDC16 / EDC17 / MD1:**
  - `Rail Pressure Target (RPM x IQ)` + `Rail Pressure Limiters (RPM x Fuel Temp, Single-Value Max, PRV Protect)`.
  - `Fuel Temp Derate`: diesel viscosity drops sharply above `80-95 C` fuel temperature (risking HPFP seizure on CP4!) -> ECU cuts rail pressure and `IQ` above `80-90 C` fuel temp.
  - `Zero-Fuel Calibration (ZFC)` / `Minimum Quantity Adaptation`: during overrun decel, ECU fires micro-pulses (`0.5-1.5 mg`) on one cylinder at a time and measures crank acceleration to continuously self-adapt pilot drift as injectors wear!

## Calibration Procedure & Dependencies
1. Verify low-pressure lift pump supply (`3-5 bar`), clean fuel filter, zero air in supply, and exact IMA injector codes programmed in ECU.
2. Log `P_rail_target`, `P_rail_actual`, `IMV Duty`, `DRV Duty`, `Fuel Temp`, and `IQ` during full-load pulls across RPM:
   - Healthy system holds `|P_rail_target - P_rail_actual| <= 20-40 bar` (`< 2-3%`).
   - If `P_rail_actual` drops `> 100-150 bar` below target while `IMV` pegs at max flow, you have hit the **HPFP volume ceiling** (or leaky injector return flow) -> reduce requested `IQ` or upgrade HPFP (e.g., CP3 conversion).
3. Raise `Rail Pressure Target` modestly (`+5-10%` max within verified sensor/pump/PRV limits) only in upper `IQ`/RPM zones where shorter injection duration (`EOI`) is genuinely needed to lower EGT and smoke.
4. Keep `Rail Pressure Limiters` and `Fuel Temperature Limiters` intact (never raise rail target above the rail pressure sensor's physical measurement ceiling!).

## Failure Modes & Safety Limits
- **CP4 HPFP Metal Shavings Catastrophe:** Excessive rail pressure, air ingestion, water/low-lubricity fuel, or overheating fuel (`> 90 C`) causes the CP4 cam roller to turn sideways and grind aluminum/steel glitter through the entire rail and all injectors.
- **Popping Mechanical Rail Relief Valve (`PRV`):** Exceeding rail limiter pops the mechanical safety valve -> rail pressure collapses to limp mode (`~400-800 bar`) and triggers `P0087` (rail pressure too low) / `P0088` (too high).
- **Rail Pressure Oscillation ("Surging" at Idle/Cruise):** Worn IMV/DRV valve or aggressive PID gains create `+/-100 bar` rail pressure waves felt as rhythmic idle/cruise bucking.
