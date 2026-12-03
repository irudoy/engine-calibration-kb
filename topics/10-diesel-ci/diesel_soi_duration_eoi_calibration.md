+++
id = "diesel_soi_duration_eoi_calibration"
title = "Diesel Injection Timing (SOI), Duration Maps, and End-of-Injection (EOI) Physics"
domain = "10-diesel-ci"
kind = "control"
profiles = ["diesel"]
ecu_families = ["bosch_edc", "all"]
keywords = ["SOI", "start of injection", "EOI", "end of injection", "duration map", "IQ", "diesel timing", "PCP", "EDC15", "EDC16", "EDC17", "EGT", "rail pressure", "crank degrees"]
sources = ["bosch_diesel_mgmt", "edc15_eoi_docs", "zedsuite_edc_docs", "edc_mapdetection_docs", "heywood_ice_fundamentals"]
updated = "2026-12-03"
summary_l0 = "Explains the geometric link EOI = Duration_deg - SOI_BTDC across RPM, IQ, and rail pressure, showing why blind duration stretching without SOI adjustment drives runaway EGT and smoke."

[[edges]]
type = "depends_on"
target = "crdi_rail_pressure_multi_injection"
note = "Injector duration maps are strictly indexed by commanded rail pressure and IQ."

[[edges]]
type = "depends_on"
target = "diesel_ci_combustion_ignition_delay"
note = "Ignition delay shifts actual Start of Combustion (SOC) later than SOI, governing PCP and combustion noise."

[[edges]]
type = "affects"
target = "bosch_edc_torque_smoke_iq_chain"
note = "True IQ-to-duration calibration anchors the physical accuracy of the entire torque and smoke limiting chain."

[[edges]]
type = "affects"
target = "diesel_vgt_egr_dpf_scr_aftertreatment"
note = "Late EOI raises exhaust temperature sharply, threatening VGT vanes and elevating soot load on the DPF."

[[edges]]
type = "causes_symptom"
target = "symptom_diesel_black_smoke_high_egt"
note = "Inflating duration without advancing SOI pushes EOI past 25-30 deg ATDC, driving heavy soot and extreme pre-turbine EGT."

[[citations]]
source = "edc15_eoi_docs"
section = "EDC15 EOI Calculation & SOI/Duration Physics (README.md)"
fact = "End of injection in crank degrees ATDC equals Duration_deg(IQ, RPM/P_rail) minus SOI_BTDC(IQ, RPM); extending IQ/duration without advancing SOI proportionally pushes EOI far past TDC and spikes EGT."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Injection Timing (SOI) Control & Duration Characteristic Map"
fact = "CRDI ECUs convert final limited fuel mass IQ [mg/str] into injector energizing time (us) via a 3D Duration(IQ, P_rail) lookup table, then schedule SOI [deg BTDC] across RPM, IQ, ECT, and Baro."

[[citations]]
source = "zedsuite_edc_docs"
section = "Bosch EDC15 & EDC16 Map Architecture (SOI, SOI Limiters & Duration Maps)"
fact = "EDC ECUs enforce explicit SOI advance limiters (vs ECT and RPM) and temperature-indexed SOI selectors (typically 10 maps from -20 C to 90 C) to protect against excessive peak cylinder pressure and cold misfire."
+++

## L1: Core Invariants & Equations
- **Fundamental Crank-Angle Geometry Equation:**
  `Duration_deg = Duration_us * 0.006 * RPM / 1000` (since `1 ms = 6 * RPM / 1000` deg CA, i.e., `0.006 * RPM` deg/ms; e.g., at `4000 RPM`, `1.0 ms = 24 deg CA`!).
  `EOI [deg ATDC] = Duration_deg - SOI [deg BTDC]`
  *(Positive `SOI` = BTDC; positive `EOI` = ATDC.)*
- **Safe Full-Load `EOI` & `SOI` Operating Envelopes (Passenger CRDI Typical):**
  - **Target Full-Load `EOI`:** Keep roughly **`10-22 deg ATDC`** (pushing past `~25-30 deg ATDC` means fuel is still spraying late down the expansion stroke -> steep loss of thermal efficiency, heavy soot, and **rapidly climbing pre-turbine EGT `> 850 C`**!).
  - **Maximum Safe Full-Load `SOI`:** Rarely exceed **`~18-26 deg BTDC`** at `4000-4500 RPM` (and much less at `2000 RPM`, typically `4-12 deg BTDC`!), because early `SOI` at high boost sends **Peak Cylinder Pressure (`PCP`)** past `190-210 bar` (head lift / bent rods!).
- **Why "Duration-Cheat" Tuning ("Tuning Boxes" / Faking Duration Maps) Is Dangerous:**
  Simply adding `+20%` to the `Duration` map to trick the ECU into injecting more fuel without rescaling the `IQ` axes leaves `SOI` calibrated for a *smaller* `IQ` -> `EOI` shifts `+6-10 deg` later ATDC, **smoke limiter and torque model become completely blind**, and EGT rockets past VGT/piston limits!
  **Proper Engineering Rule:** Always keep the `Duration(IQ, P_rail)` map physically **truthful** (only extrapolate upper `IQ` axis breakpoints cleanly using injector flow physics) and request higher `IQ` transparently through Driver Wish -> Torque -> Smoke -> SOI!
- **Cold-Engine & High-Altitude `SOI` Advance:** Cold cylinder walls (`ECT < 40 C`) and thin altitude air lengthen ignition delay `tau_id`; OEM ECUs select more advanced `SOI` maps at low `ECT` and low `Baro` to prevent cold white smoke and misfire.

## Physical Principle & Equations

### 1. Why High RPM Squeezes Diesel Injection Hard
At `2000 RPM`, a `1.0 ms` injection pulse spans only `12 deg CA`. At `4500 RPM`, the **exact same `1.0 ms` pulse spans `27 deg CA`**!
- To inject `75 mg/str` at `4500 RPM` without pushing `EOI` past `25 deg ATDC`, you have only three physical levers:
  1. **Advance `SOI`** (up to `PCP` / head-bolt limit).
  2. **Raise `Rail Pressure`** (shortens `Duration_us` via `1 / sqrt(P_rail)`, up to HPFP/rail limit).
  3. **Install Higher-Flow Nozzles** (re-calibrating the `Duration(IQ, P_rail)` map accurately for the new nozzle flow rate!).
- Notice that advancing `SOI` by `+1 deg` shifts `EOI` earlier by `-1 deg` AND shifts peak pressure earlier by roughly `-1 deg`, simultaneously **lowering EGT**, **improving BSFC**, and **raising `PCP` and `NOx`**.

### 2. Pilot-to-Main Interaction on `SOI`
When Pilot injection is active (`< 2800-3200 RPM`), the pilot pre-heats the chamber and shortens main ignition delay `tau_id` by `~3-6 deg CA`. Therefore, main `SOI` with pilot active is noticeably *later* than without pilot. When Pilot phases out above `~3000-3500 RPM`, `tau_id` jumps slightly longer and main `SOI` advances smoothly to keep `MFB50` continuous.

## ECU Implementation Patterns
- **Bosch EDC15 (`VP37` / `PD` / `CR`):** Multiple temperature-selected `SOI (RPM x IQ)` maps (e.g., 10 maps indexed by `ECT`), `SOI Limiter (RPM x ECT)`, and `Duration` maps (on `PD` unit-injectors: `6` selector maps chosen by `SOI` angle because cam-lobe velocity varies with crank angle!).
- **Bosch EDC16 / EDC17 / MD1 (CRDI):** Single physical `Duration (IQ x P_rail)` injector-energizing map (in `us`) + multiple `SOI` maps per operating mode (normal, EGR-active, warm-up, DPF regen) + `SOI Limiter` + `Pilot Quantity & Separation` maps.
- **Scaling Upper `IQ` Breakpoints Cleanly:** If stock `Duration` and `SOI` tables end at `60 mg/str` and a healthy Stage 1/2 build targets `75 mg/str`, rescale the top 1-2 axis columns (`e.g., 50, 60 -> 60, 75 mg/str`) and extrapolate `Duration` proportionally from measured slope (`dDuration / dIQ` at fixed `P_rail`) and `SOI` smoothly so `EOI` stays `<= 20-24 deg ATDC`.

## Calibration Procedure & Dependencies
1. Extract the stock `Duration(IQ, P_rail)` and `SOI(RPM, IQ)` tables and build a spreadsheet/script calculating **`EOI(RPM, IQ) = Duration_deg - SOI_BTDC`** for the stock file first -- this immediately reveals the factory's exact thermal and mechanical `EOI`/`SOI` design envelope!
2. Never edit `Duration` values for stock `IQ` columns on stock injectors! Only extend the top `IQ` axis columns cleanly if target `IQ` exceeds the stock axis ceiling.
3. Advance `SOI` conservatively in the extended high-`IQ` / high-`RPM` columns (`typically +1.5 to +4.0 deg` max over stock at `3500-4500 RPM`, zero or minimal advance below `2200 RPM` where `PCP` peaks!) while keeping `SOI` safely inside the `SOI Limiter` (update limiter cleanly only in upper RPM/warm ECT cells if required).
4. Validate on road/dyno logs: check `EGT <= 820-850 C` on sustained 4th/5th gear pulls, listen for harsh metallic knock (`dP/dTheta`), and confirm `EOI` stays `<= 22-25 deg ATDC`.

## Failure Modes & Safety Limits
- **Excessive Low-RPM `SOI` Advance (`1800-2500 RPM`):** Cylinder filling and boost are already high while piston speed is slow -> `PCP` spikes violently above `200-220 bar`, bending connecting rods and lifting head bolts even though EGT looks cool!
- **Unadjusted `SOI` With Large `IQ` Extension (`EOI > 30 deg ATDC`):** Fuel continues burning past exhaust valve opening -> glowing red turbine housing (`EGT > 900 C`), seized VGT vanes, and melted aluminum piston bowls.
- **Modifying Cold `ECT` `SOI` Maps Carelessly:** Retarding cold `SOI` causes severe white smoke and misfire at `0 C`; over-advancing cold `SOI` causes deafening cold-start clatter and ringland stress.
