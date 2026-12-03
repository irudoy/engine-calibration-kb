+++
id = "transmission_esp_torque_intervention"
title = "Transmission (AT/DCT) and Stability Control (ESP/TCS) Torque Intervention"
domain = "07-torque-dbw-idle"
kind = "control"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["TCU", "torque intervention", "upshift torque cut", "downshift blip", "rev match", "DCT", "automatic transmission", "ESP", "TCS", "ABS", "CAN torque", "clutch pressure", "line pressure"]
sources = ["bosch_funktionsrahmen", "bosch_fundamentals_reif", "kiencke_nielsen_acs", "ecutek_manuals", "maxxecu_webhelp", "link_pclink_help"]
updated = "2026-12-03"
summary_l0 = "Explains CAN-bus fast/slow torque requests from AT/DCT transmissions and ESP/TCS stability controllers, upshift cuts, downshift rev-match blips, and clutch-pressure safety."

[[edges]]
type = "depends_on"
target = "oem_torque_structure_coordination"
note = "TCU and ESP torque interventions execute directly through the ECU's slow air-path and fast spark/cut torque coordinator."

[[edges]]
type = "affects"
target = "mbt_vs_knock_limited_spark"
note = "Fast upshift and TCS interventions primarily execute via rapid 15-40 ms ignition retard (and brief cylinder cut) rather than slow throttle closure."

[[edges]]
type = "affects"
target = "electronic_throttle_dbw_control"
note = "Downshift rev-match blips and sustained traction limits command positive or negative DBW throttle interventions."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Transmission Control, ESP & Powertrain Torque Coordination"
fact = "Automatic and dual-clutch transmissions issue synchronized CAN torque-reduction requests during upshifts to protect friction elements and shorten shift duration, while ESP requests rapid engine torque reduction alongside selective wheel braking."

[[citations]]
source = "kiencke_nielsen_acs"
section = "Driveline Control & Transmission Shift Torque Coordination"
fact = "During an upshift, engine speed must decelerate rapidly to match the next gear ratio; fast spark retard absorbs inertial energy during the inertia phase without closing the throttle and losing turbo boost."

[[citations]]
source = "ecutek_manuals"
section = "TCU Torque Requests, Auto-Blip & CAN Integration Guides"
fact = "Accurate ECU-reported actual engine torque over CAN is essential for automatic and DCT transmissions to calculate required clutch clamping pressure; disabling or under-reporting torque causes clutch slip under tuned power."
+++

## L1: Core Invariants & Equations
- **Two Types of External CAN Torque Requests:**
  1. **Fast Path Request (`T_fast_req`, `10-40 ms` response):** Executed via **ignition retard** (`eta_spark`) and, when deeper cut is needed, **sequential cylinder ignition/fuel cut**. Keeps the throttle blade open and turbocharger spooled across a `100-250 ms` upshift!
  2. **Slow Path Request (`T_slow_req`, `100-500 ms` response):** Executed via **DBW throttle closure** and **boost target reduction**. Used for sustained traction control on snow/rain, transmission overheat protection, or hard gearbox torque ceilings.
- **Why Upshift Torque Cuts Make Automatic/DCT Cars FASTER and SAFER:**
  During a WOT upshift (inertia phase), engine inertia `J_eng` must decelerate by `~1500-2500 RPM` in `~100-250 ms` (`T_inertia = J_eng * d(omega)/dt`). Cutting engine torque by `40-70%` during that brief window lets the clutch synchronize cleanly in half the time with minimal thermal wear while keeping turbo boost ready for the next gear. **Never blindly disable TCU shift torque reduction** on high-power builds!
- **The Line-Pressure Contract (Never Under-Report Engine Torque!):**
  Every modern AT/DCT (`ZF 8HP`, `VAG DSG DQ250/381/500`, `Nissan RE7R01A / GR6`, `GM 6L80/10L80`, `Ford 10R80`) reads `Engine_Actual_Torque [Nm]` over CAN from the ECU to compute hydraulic clutch clamping pressure (`P_clutch ~ T_eng * Safety_Factor`). If you fake lower ECU torque to bypass a TCU torque limit instead of tuning the TCU properly, clutch clamping pressure drops below real torque -> **rapid clutch glazing and transmission failure!**
- **Downshift Rev-Match Blip (`Auto-Blip`):** When downshifting (`RPM_target = RPM_curr * (Ratio_new / Ratio_old)`), TCU or manual clutch/gear-lever sensors command a brief positive torque/DBW blip (`50-200 ms`, scaled by `dRPM` and gear) so engine speed matches the lower gear synchronously without rear-wheel lockup or clutch shock.

## Physical Principle & Equations

### 1. Upshift Inertia-Phase Energy Balance
Total thermal energy absorbed by the engaging clutch pack during an upshift is:
`E_clutch = integral_0^(t_shift) (T_eng(t) + J_eng * |d(omega_eng)/dt|) * (omega_eng(t) - omega_trans(t)) dt`
If `T_eng` stays at full WOT (`500+ Nm`) during the shift:
- `E_clutch` spikes `2-3x`, overheating friction plates (`> 300-400 C` surface flash temp).
- Shift duration lengthens dramatically because the clutch must overpower full engine torque just to pull RPM down.
- Executing a crisp `150 ms` spark retard + brief `30-60 ms` fuel/spark cut slashes `E_clutch` and produces crisp, repeatable race-grade shifts (with the characteristic DCT "upshift fart" from retarded combustion during the brief cut!).

### 2. ESP / TCS Stability Coordination
When wheel-speed sensors detect excessive longitudinal slip (`TCS`) or yaw-rate deviation (`ESP`), the ABS/ESP module simultaneously applies individual wheel brakes and broadcasts `T_fast_req` + `T_slow_req` over CAN:
- `T_fast_req` immediately pulls spark to arrest wheelspin within `~20 ms` (before chassis yaw builds).
- `T_slow_req` smoothly trims DBW/boost if slippery surface persists so the engine does not sit indefinitely on heavy retarded spark (which would overheat exhaust valves/catalyst).

## ECU Implementation Patterns
- **OEM ECU + TCU Pairs (ZF 8HP + Bosch MG1/MED17, DSG + MED9/MED17, Nissan GT-R GR6 + Hitachi, GM/Ford):** Exchange `10 ms` high-priority CAN frames containing `Actual Indicated Torque`, `Actual Brake Torque`, `Friction Torque`, `Fast Intervention Request`, `Slow Intervention Request`, `Intervention Mode (Spark vs Cut)`, and `Gear/Shift State`. Properly tuned builds update **both** ECU torque ceiling AND TCU clutch-pressure/torque-limit maps (`TCU tune`).
- **Standalone ECUs Controlling OEM AT/DCT (`MaxxECU`, `Link`, `MoTeC M1`, `Emtron`, `Syvecs`):** Native OEM CAN templates (`ZF 8HP / TurboLamik / Cantcu`, `VAG DSG`, `BMW DCT`, `Nissan 370Z/GTR`) broadcast accurate computed engine torque (derived from modeled airflow/VE + `eta_spark`) and accept CAN fast-spark-retard, ignition-cut, and DBW rev-match blip requests directly!

## Calibration Procedure & Dependencies
1. Verify ECU's modeled `Actual Brake Torque [Nm]` matches steady-state dyno flywheel torque within `+/-5-10%` across load/RPM so the TCU computes accurate clutch pressures.
2. When raising engine torque above OEM gearbox limits:
   - **Correct path:** Keep ECU reported torque truthful AND recalibrate the TCU (raise TCU torque limiters, increase clutch line pressure tables, tighten shift fill times).
   - **Emergency / Stock-TCU Limit:** If TCU cannot be flashed, keep real engine torque within safe mechanical clutch capacity; do not cheat reported torque by more than tiny margins without monitoring transmission oil temp and slip ratios!
3. Tune upshift cut timing and depth on logged `>= 100 Hz` data (`Engine RPM`, `Trans Input Shaft RPM`, `Target Gear`, `Spark Advance`, `Cut %`, `MAP`): verify `Engine RPM` drops crisply onto the new gear ratio with zero flare (`RPM` jumping upward mid-shift = clutch slip!) and zero harsh torque-reapplication shock.
4. For manual/sequential downshift **Auto-Blip**: calibrate `Blip DBW %` and `Blip Duration (ms)` vs `RPM` and `Gear` so `Engine RPM` lands within `+/-100-150 RPM` of target gear speed without overshooting into brake zones.

## Failure Modes & Safety Limits
- **Shift Flare (RPM Spikes Upward During Upshift):** Indicates clutch slip from under-reported ECU torque, worn clutches, or disabled/insufficient shift torque cut. Stop WOT pulls immediately before burning transmission packs!
- **Exhaust / Catalyst Overheat From Prolonged ESP/TCS Spark Retard:** If a driver holds full throttle on ice/wet track while TCS executes only `T_fast_req` spark retard without `T_slow_req` DBW reduction, pre-cat EGT skyrockets in seconds -> always ensure slow DBW path takes over within `~0.5-1.0 s` of sustained TCS intervention.
- **Unintended Downshift Blip Under Braking:** Faulty clutch/brake/gear-lever switch triggering a false DBW blip during corner entry reduces engine braking unexpectedly -> always gate Auto-Blip strictly with brake-pressure, clutch-switch, wheel-speed, and maximum blip-duration (`<= 250-350 ms`) watchdogs!
