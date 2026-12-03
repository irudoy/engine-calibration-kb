+++
id = "closed_loop_lambda_stft_ltft"
title = "Closed-Loop Lambda Control: STFT/LTFT Adaptation and Exhaust Transport Delay"
domain = "09-closed-loop-diag"
kind = "control"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["closed-loop lambda", "STFT", "LTFT", "fuel trims", "transport delay", "Smith predictor", "wideband PID", "narrowband dithering", "lambda authority", "fuel adaptation"]
sources = ["guzzella_onder_ice", "bosch_gasoline_mgmt", "link_pclink_help", "maxxecu_webhelp", "motec_manuals", "giryavets_engine_control"]
updated = "2026-12-03"
summary_l0 = "Covers closed-loop STFT/LTFT fuel trim control, flow-dependent exhaust transport delay stability limits, narrowband vs wideband PID tuning, and safe authority clamping."

[[edges]]
type = "depends_on"
target = "lambda_o2_egt_knock_flex_sensors"
note = "Wideband/narrowband heater readiness, exhaust leak integrity, and accurate CAN/analog scaling are mandatory before enabling closed-loop fuel."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Closed-loop feedback tracks the commanded steady-state lambda target surface."

[[edges]]
type = "depends_on"
target = "wall_wetting_transient_fuel"
note = "Open-loop wall-wetting must handle rapid tip-in/tip-out because exhaust transport delay prevents closed-loop O2 from catching fast transients."

[[edges]]
type = "affects"
target = "catalyst_egt_thermal_models"
note = "Holding lambda tightly around 1.00 (with narrowband/wideband oscillation) sustains peak three-way catalyst oxygen storage and conversion efficiency."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 2.4.3 & Sec. 4.2: Gas Mixing, Transport Delays & Air/Fuel Ratio Control (pp. 63-68)"
fact = "Total lambda loop dead-time comprises cycle delay (intake to exhaust), exhaust runner plug-flow transport delay (inversely proportional to mass flow), and sensor response time, strictly bounding PID bandwidth."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-fuel-lambda_control.html & settings-fuel-adaptation.html"
fact = "Closed-loop wideband lambda control uses RPM/load-indexed transport delay and gain tables with strict min/max trim clamps (+/-10-15%) and disables during DFCO, cranking, cold ECT, and sensor faults."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Lambda Closed-Loop Control & Additive/Multiplicative Mixture Adaptation (fra / rka)"
fact = "OEM Motronic separates additive idle trim (rka, catching small air leaks or injector dead-time offsets) from multiplicative part/full-load trim (fra, catching MAF/fuel-pressure/density drift)."
+++

## L1: Core Invariants & Equations
- **Total Exhaust Loop Dead-Time (`tau_delay`) Equation:**
  `tau_total = tau_cycle + tau_transport + tau_sensor`
  - `tau_cycle ~= 720 deg / (6 * RPM) = 120 / RPM [s]` (injection -> combustion -> exhaust valve opening).
  - `tau_transport ~= (rho_exh * V_exh_to_O2) / m_dot_exh` (scales inversely with exhaust mass flow: **`250-500 ms` at idle**, dropping to **`25-60 ms` at high-RPM WOT**!).
  - `tau_sensor ~= 50-120 ms` (LSU 4.9 step response).
- **Stability Law (Why Fixed-Gain O2 PID Always Oscillates!):**
  Maximum stable proportional/integral gain is inversely proportional to `tau_total`. Gains fast enough to correct WOT pulls (`tau ~= 80 ms`) will cause violent `0.5-1.0 Hz` lambda limit-cycle oscillations at idle (`tau ~= 500 ms`). Always scale closed-loop **Update Rate / Gain / Transport Delay Table** with **RPM and Airflow/MAP**!
- **Bounded Authority Safety Rule:**
  - Never give closed-loop lambda unlimited pull/add authority! Typical safe bounds: **`+15% / -10%` at cruise**, and **`+10% to +15% add / -3% to -5% max lean pull` at high-load WOT** (asymmetric clamp so a failing wideband sensor or misfire-induced lean reading cannot lean out WOT and melt pistons, while still letting CLL save the engine if a fuel pump weakens slightly!).
- **STFT vs LTFT Separation (OEM Two-Term Adaptation):**
  - **STFT (Short-Term Fuel Trim):** Fast PID error correction (`0%` at key-on).
  - **LTFT (Long-Term Fuel Trim):** Slow learned memory (`additive` at idle vs `multiplicative` under load) that pulls STFT back toward `0%` over time. Diagnostic rule: large **additive** idle LTFT (`+10%` idle, `0%` cruise) = **vacuum leak or wrong injector dead-time**; large **multiplicative** LTFT (`+10%` everywhere) = **MAF/VE scaling error, wrong fuel pressure, or uncompensated ethanol blend**.

## Physical Principle & Equations

### 1. Narrowband Two-Point Control vs Wideband Continuous Control
- **Narrowband (`ZrO2`) Control:** Because narrowband voltage switches almost vertically at `lambda = 1.00`, the ECU executes an intentional **forced triangular limit-cycle dither (`+/-0.01-0.02` lambda at `~0.5-2 Hz`)** using a P-jump (`step`) + I-ramp (`slope`) tuned to match the three-way catalyst's oxygen-storage capacity (`OSC`).
- **Wideband (`LSU`) Control:** Measures continuous proportional lambda error `e = lambda_meas - lambda_target` across `0.70-1.30+` -> supports true continuous **PID** (or Smith-predictor dead-time compensated) closed-loop control even during **full-load WOT** (`lambda = 0.78-0.85`)!

### 2. Mandatory Disable / Freeze Interlocks
Closed-loop lambda MUST freeze (`STFT -> 0%`, `LTFT` learning paused) during:
- Sensor heater warm-up (`< 780 C` or fault flag active).
- Cranking, ASE, and cold `ECT < 40-50 C` (or until stable warm-up).
- **DFCO / Overrun Fuel Cut** (exhaust reads pure air `lambda > 2.0` -> freezes integrator instantly and holds a `0.5-1.5 s` resume delay until burned exhaust reaches the sensor!).
- **Hard Rev / Boost / Traction Cuts** (misfire/cut dumps free `O2` -> reads lean -> would spike STFT `+15%` right as power resumes!).
- **Rapid `dTPS/dt` Transients** (optional brief `150-300 ms` lock during wall-wetting transient calibration so PID does not fight `X-tau`).

## ECU Implementation Patterns
- **OEM Dual-Bank Closed-Loop (V6/V8/Boxer):** Runs completely independent Bank 1 and Bank 2 STFT/LTFT controllers with separate pre-cat widebands and post-cat narrowband trim feedback (post-cat O2 trims out pre-cat sensor aging bias).
- **Standalone ECUs (Link G4X/G5, MoTeC M1, Emtron, MaxxECU, Haltech, ECUMaster):** Provide `Closed-Loop Lambda (CLL)` with 3D `Update Rate` / `Delay` table, `Gain` table, asymmetric `Min/Max Authority` vs Load/RPM, `Dual-Bank` support, and optional `Long-Term Fuel Trim (LTFT)` 3D cell tables (always disable LTFT learning until the base VE table is fully calibrated!).

## Calibration Procedure & Dependencies
1. Tune open-loop steady-state VE/MAF until measured lambda tracks target within `+/-2-3%` across the whole operating map BEFORE enabling CLL/LTFT.
2. Measure actual **Exhaust Transport Delay** on logs (`>= 50 Hz`): at steady `1000`, `2500`, and `5000 RPM`, inject a brief `10%` fuel step (or toggle DFCO) and measure milliseconds from `PW` change to wideband `lambda` knee (`tau_total`). Populate the ECU's `Lambda Transport Delay` / `Update Rate` table directly from this measurement.
3. Tune CLL gains starting conservatively at cruise (`lambda = 1.00`), verifying clean `1-2 s` step settling with zero continuous oscillation.
4. Configure strict asymmetric WOT clamps (e.g., `+12% / -4%`) and verify immediate freeze during DFCO, rev limiter, and wideband sensor disconnect (unplug sensor test -> confirm immediate safe fallback to `0%` trim!).

## Failure Modes & Safety Limits
- **Misfire Fooled Into Rich Washdown:** A dead coil or fouled spark plug dumps oxygen into the exhaust -> wideband reads lean -> unbounded CLL adds `+25%` fuel to the remaining healthy cylinders, causing rich misfire and washing oil off cylinder walls. Keep `Max Add <= +15%` and pair with misfire/bank-divergence fault alarms.
- **Exhaust Leak Upstream of O2 Sensor:** Draws ambient air during exhaust pressure troughs -> wideband reads falsely lean at idle/cruise -> LTFT learns `+15-20%` rich everywhere, fouling plugs and overheating the catalyst.
- **Forgetting Asymmetric WOT Pull Limit:** A dying/contaminated wideband that drifts artificially rich under boost will cause symmetric `-15%` CLL authority to pull `15%` fuel at peak boost -> instant engine failure.
