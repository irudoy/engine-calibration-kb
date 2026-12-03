+++
id = "bosch_edc_torque_smoke_iq_chain"
title = "Bosch EDC Torque, Smoke (MAF/MAP Lambda), and Injected Quantity (IQ) Limiting Chain"
domain = "10-diesel-ci"
kind = "model"
profiles = ["diesel"]
ecu_families = ["bosch_edc"]
keywords = ["Bosch EDC", "EDC15", "EDC16", "EDC17", "Driver Wish", "Torque Limiter", "Smoke Limiter", "IQ", "IQ to Nm", "Nm to IQ", "lambda limiter", "MAF smoke", "MAP smoke", "minimum selector"]
sources = ["bosch_diesel_mgmt", "zedsuite_edc_docs", "edc_mapdetection_docs", "isermann_engine_control"]
updated = "2026-12-03"
summary_l0 = "Maps the canonical Bosch EDC diesel limiting chain (Driver Wish -> Torque/Gear/Thermal Limiters -> Nm-to-IQ -> MAF/MAP Smoke Lambda Limiter -> Final IQ) ensuring clean smoke-free fueling."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "MAF and MAP measurements supply real-time cylinder air mass for the Smoke/Lambda limiter."

[[edges]]
type = "depends_on"
target = "diesel_soi_duration_eoi_calibration"
note = "Final arbitrated IQ feeds directly into Duration and SOI tables; truthful duration scaling keeps torque and smoke limits exact."

[[edges]]
type = "affects"
target = "diesel_vgt_egr_dpf_scr_aftertreatment"
note = "Requested IQ and smoke-limited air mass govern VGT boost targets, EGR shutoff, and soot loading on the DPF."

[[edges]]
type = "related_to"
target = "oem_torque_structure_coordination"
note = "EDC16/EDC17/MD1 adopt the same unified torque-based arbitration paradigm as Bosch Motronic gasoline ECUs."

[[edges]]
type = "causes_symptom"
target = "symptom_diesel_black_smoke_high_egt"
note = "Weakened or defeated MAF/MAP smoke limiters permit fueling below lambda 1.15-1.20, causing black soot and high EGT."

[[edges]]
type = "implemented_by"
target = "platform_bosch_motronic_and_edc"
note = "Bosch EDC15/EDC16/EDC17/MD1 enforce the Driver Wish -> Torque -> Smoke/Lambda -> IQ chain."

[[citations]]
source = "zedsuite_edc_docs"
section = "Bosch EDC15 & EDC16 Map Architecture (Driver Wish, Torque, Smoke & Conversion Maps)"
fact = "Bosch EDC determines final fuel mass via a strict minimum-selector cascade: IQ_final = min(Driver_Wish, Torque_Limiter, Smoke_Limiter, Gear/Thermal/Clutch_Limiters), with EDC16/17 working in Nm via Nm-to-IQ conversion."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Electronic Diesel Control (EDC): Torque Structure & Full-Load Smoke Limiting"
fact = "To prevent soot formation during turbo lag and high-altitude operation, the smoke limiter computes maximum permitted fuel mass directly from instantaneous cylinder air mass divided by minimum allowed lambda * 14.5."

[[citations]]
source = "edc_mapdetection_docs"
section = "EDC15/EDC16 Calibration Tables & Axis Identification"
fact = "EDC15 limits smoke directly via IQ(RPM, MAF) or IQ(RPM, MAP) tables, whereas EDC16/EDC17 specify minimum allowed Lambda(RPM, MAF) and divide measured air mass per stroke by (Lambda_min * 14.5)."
+++

## L1: Core Invariants & Equations
- **The Sacred Minimum-Selector Chain (Every Bosch EDC15 / EDC16 / EDC17 / MD1):**
  1. **Driver Wish (`Pedal % x RPM`):** Outputs requested `IQ [mg/str]` (EDC15) or requested **`Torque [Nm]`** (EDC16/17/MD1).
  2. **Torque Limiters (Minimum of ALL active limiters):**
     - Main `Torque Limiter (RPM x Baro)` (protects turbocharger at high altitude!).
     - `Gear-Specific Torque Limiters` (protects 1st/2nd gear, dual-mass flywheel, and AT/DCT clutches).
     - `Thermal Limiters` (`ECT`, `Oil Temp`, `Fuel Temp`, `EGT`, `IAT` -> protect engine when hot).
     - `TCU / ESP Torque Intervention` (over CAN).
  3. **Torque-to-IQ Conversion (`Nm -> IQ` map, EDC16/17/MD1):** Converts arbitrated `Torque_req [Nm]` into `IQ_torque [mg/str]` vs `RPM`. *(Must stay physically accurate so TCU clutch pressure and cruise/ESP remain exact!)*
  4. **Smoke / Lambda Limiter (THE Anti-Soot Gatekeeper!):**
     Computes `IQ_smoke` from **actual live cylinder air mass (`m_air [mg/str]`)**:
     `IQ_smoke [mg/str] = m_air [mg/str] / (14.5 * lambda_min(RPM, m_air))`
     - **During turbo spool lag (`1500-2200 RPM`), `m_air` is still building:** the Smoke Limiter holds `IQ` back proportionally to *actual* boost/air mass, eliminating black smoke puffs on tip-in while ramping fuel seamlessly as the turbo spools!
  5. **Final Injected Quantity:**
     `IQ_final = min(IQ_driver_wish, IQ_torque_limit, IQ_smoke_limit, IQ_single_value_limit)`
     -> feeds `Duration(IQ, P_rail)`, `SOI(RPM, IQ)`, `Rail Pressure(RPM, IQ)`, and `Boost Target(RPM, IQ)`!
- **Real-Time Diagnostic Invariant:** Always log **`IQ_driver`, `IQ_torque`, `IQ_smoke`, and `IQ_final`** simultaneously! Whichever channel equals `IQ_final` tells you **instantly** which single map is currently limiting power.

## Physical Principle & Equations

### 1. Computing Exact Cylinder Air Mass per Stroke (`m_air [mg/str]`)
For a 4-stroke engine:
`m_air [mg/str] = (MAF [g/s] * 120000) / (RPM * N_cyl)`
Or from Speed Density (when using a MAP-based smoke limiter):
`m_air [mg/str] ~= (P_map [kPa] * V_cyl [L] * VE * 1000) / (0.28705 * T_charge [K])`
Example (2.0L 4-cyl TDI, `V_cyl = 0.50 L`, `P_map = 240 kPa abs`, `T_charge = 323 K`, `VE = 0.92`):
`m_air ~= (240 * 0.50 * 0.92 * 1000) / (0.28705 * 323) ~= 1190 mg/str`.
At a clean full-load smoke limit of **`lambda_min = 1.18`** (`AFR = 17.1:1`):
`IQ_max_clean = 1190 / (14.5 * 1.18) = 69.5 mg/str`!
Attempting to inject `85 mg/str` without raising boost/air mass forces `lambda = 0.96` -> massive black soot cloud and instant EGT meltdown!

### 2. MAF-Based vs MAP-Based Smoke Limiting
- **MAF Smoke Limiter (Standard OEM):** Automatically adapts to air filter restriction, valve/head flow, and EGR flow, **but** suffers if the MAF ages or reads low (sluggish car) or if an intake leak occurs after MAF (black smoke).
- **MAP Smoke Limiter (EDC15/16 Switchable or EDC17 Dual):** Computes allowable `IQ` from boost `MAP` and `RPM` -> immune to MAF aging/calibration drift on big-turbo setups, provided `IAT` correction is intact. Many Bosch EDC16/17 files contain a software switch selecting MAF-lambda vs MAP-lambda smoke limiting!

### 3. Protecting the Dual-Mass Flywheel (DMF) & Clutch at Low RPM
Diesel engines build massive torque already at `1700-2000 RPM`. Shaping the **`Torque Limiter (RPM)`** smoothly so peak torque ramps progressively from `1800 -> 2200 RPM` (rather than spiking vertically at `1600 RPM`) prevents violent low-RPM DMF chatter/vibration and protects connecting rods from peak-`PCP` shock.

## ECU Implementation Patterns
- **Bosch EDC15 (`IQ`-Native):** `Driver Wish (mg/str)`, `Torque Limiter (mg/str vs RPM x Baro)`, `Smoke Limiter (mg/str vs RPM x MAF or MAP)`.
- **Bosch EDC16 / EDC17 / MD1 (`Nm`-Native):** `Driver Wish (Nm)`, `Torque Limiters (Nm)`, `Nm-to-IQ Conversion (RPM x Nm -> mg/str)`, `Lambda Smoke Limiters (lambda vs RPM x MAF/IQ)`, plus explicit `IQ Limiters` (e.g., `SVIQ`, fuel-temp limiter, EGT limiter).
- **Important EDC16/17 Axis Trap:** Remember that `Boost Target`, `Rail Pressure`, `SOI`, and `Duration` are all indexed by **`IQ`**! If `IQ` exceeds the highest column on `Nm-to-IQ` or `Boost Target`, the ECU clamps lookup at the top axis breakpoint unless you rescale those axes cleanly.

## Calibration Procedure & Dependencies
1. Calculate physically achievable `m_air [mg/str]` at your safe target boost and RPM first, then set target `IQ_max` so **`lambda >= 1.15-1.20`** (DPF-equipped cars: keep **`lambda >= 1.22-1.28`** to avoid saturating the DPF with soot!).
2. Keep `Duration` and `Nm-to-IQ` physically honest; only extend top `Nm`/`IQ` axis columns cleanly if needed.
3. Shape the limiting chain in clean logical order:
   - `Driver Wish`: request slightly above `Torque Limiter` at `100%` pedal (smooth progressive curve across `20-80%` pedal for refined drivability).
   - `Torque Limiter (RPM x Baro)`: set exact desired torque shape at `1000 hPa` sea-level Baro, and **preserve altitude derate** at `750-850 hPa` so the turbo never overspeeds in mountains!
   - `Smoke / Lambda Limiter`: set **`lambda_min = 1.15-1.22`** at high air mass (and `1.20-1.30` at low air mass/spool so spool-up stays crisp without puffing black smoke!).
4. Log `IQ_driver`, `IQ_torque`, `IQ_smoke`, `IQ_final`, `Lambda`, `Boost`, and `EGT` on 3rd and 4th gear pulls: at steady WOT once spooled, **`Torque Limiter`** should be the active ceiling (smooth, repeatable power) while **`Smoke Limiter`** sits just above it as an active spool/boost-leak safety net!

## Failure Modes & Safety Limits
- **Zeroing Out / Flattening the Smoke Limiter (`lambda_min = 0.85`):** Removes the boost-leak and turbo-lag safeguard -> any popped intercooler hose or slow spool dumps full `80+ mg/str` into an unboosted cylinder, blanketing the road in black soot and melting the turbine/DPF.
- **Erasing Altitude Columns of `Torque Limiter (Baro)`:** Copying sea-level torque into `700-800 hPa` Baro columns causes immediate turbocharger shaft overspeed at mountain elevations.
- **Spiking Torque Below `1800 RPM`:** Destroys dual-mass flywheels, slips manual/automatic clutches, and drives severe low-RPM `PCP` spikes.
