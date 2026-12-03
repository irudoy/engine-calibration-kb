+++
id = "obd_rationality_checks_and_limp_home"
title = "OBD-II / UDS Sensor Rationality Checks, Plausibility Monitors, and Limp-Home Strategies"
domain = "09-closed-loop-diag"
kind = "safety"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["OBD-II", "UDS", "DTC", "rationality check", "plausibility", "limp home", "failsafe", "P0101", "P0068", "P0234", "substitute value", "fault reaction", "diagnostic monitor"]
sources = ["bosch_gasoline_mgmt", "bosch_fundamentals_reif", "denton_automotive_diagnostics", "link_pclink_help", "emtron_manuals", "mxt_me7_med17_docs"]
updated = "2026-12-03"
summary_l0 = "Defines electrical range checks, cross-sensor physics plausibility monitors (MAF/MAP/TPS, boost deviation, torque), substitute fallback models, and structured limp-home degradation levels."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Range and cross-sensor plausibility checks validate MAF, MAP, Baro, TPS, PPS, IAT, and ECT continuously."

[[edges]]
type = "depends_on"
target = "electronic_throttle_dbw_control"
note = "Throttle/pedal rationality and tracking faults drive the highest-priority limp-home reactions."

[[edges]]
type = "depends_on"
target = "oem_torque_structure_coordination"
note = "Model-based torque plausibility (Level 2 monitoring) cross-checks airflow, spark, and pedal demand."

[[edges]]
type = "related_to"
target = "bov_recirc_and_fi_thermal_protection"
note = "Boost positive/negative deviation monitors and thermal cuts share the ECU fault-reaction matrix."

[[edges]]
type = "causes_symptom"
target = "symptom_dbw_torque_monitor_throttle_cut"
note = "Unadjusted MAF/MAP/TPS plausibility thresholds (P0068/P0101) trigger Tier-2 DBW limp closure on modified high-flow engines."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "On-Board Diagnosis (OBD): Electrical, Plausibility & Substitute-Function Monitoring"
fact = "Modern ECUs layer three diagnostic checks per sensor: electrical out-of-range (open/short), cross-sensor physical plausibility (e.g., MAF vs throttle/MAP model), and dynamic stuck-in-range checks, substituting modeled values upon fault."

[[citations]]
source = "denton_automotive_diagnostics"
section = "OBD-II Fault Codes, Freeze-Frame Data & Live Rationality Testing"
fact = "Confirming sensor faults requires inspecting live freeze-frame conditions (RPM, load, ECT, STFT/LTFT, voltage) to distinguish wiring opens/shorts from mechanical leaks or model mismatches."

[[citations]]
source = "link_pclink_help"
section = "Analog Fault Settings, Error Values & Engine Protection Limp Modes"
fact = "Every analog input specifies Error Low, Error High, and a safe Error Substitute Value (e.g., ECT = 90 C, Oil Pressure = 0 kPa to trigger cut) so broken wires never produce silent hazardous fueling or spark."
+++

## L1: Core Invariants & Equations
- **Three Diagnostic Layers for Every Critical Input:**
  1. **Electrical Range Check (Instant `< 50-200 ms`):** Raw voltage `< 0.15-0.25 V` (short to ground / open pull-down) or `> 4.75-4.85 V` (short to 5V / open pull-up).
  2. **Cross-Sensor Physical Plausibility (`0.5-3.0 s` debounce):** Sensor reads a valid voltage (`e.g., 2.1 V`), **yet violates physics** against independent sensors! Classic examples:
     - `P0101` / `P0068`: Measured `MAF` disagrees with modeled `Throttle Angle x RPM x MAP` by `> 20-30%`.
     - `P0234` / `P0299`: Measured `MAP` deviates above/below target boost by `> 20-40 kPa`.
     - `P0128` / `ECT Rationality`: `ECT` fails to rise above `70 C` after modeled cumulative airflow/fuel heat input (stuck-open thermostat or drifting thermistor).
     - `P0016` / `P0017`: Crank-to-cam mechanical tooth phase out of tolerance (stretched/jumped timing chain).
  3. **Dynamic / Stuck-in-Range Check:** Signal stays frozen (`dV/dt == 0`) while operating state swings widely (frozen O2, frozen MAP/MAF, stuck TPS).
- **Safe Substitute Value Principle (Choose Failure Direction Wisely!):**
  - **Temperature Sensors (`ECT`, `IAT`):** Substitute warm/hot conservative values (`ECT = 85-95 C` after warm-up timer, `IAT = 50-60 C` so spark stays conservative and fan turns **ON**!).
  - **Pressure Safety Sensors (`Oil Pressure`, `Fuel Pressure`):** Substitute **`0 kPa` / Fault Flag** -> triggers immediate warning + safe RPM/boost cut (never substitute a fake healthy "4 bar" oil pressure!).
  - **Primary Load Sensor (`MAF` or `MAP`):** Switch immediately to the **secondary model** (`MAF fault -> Speed Density / Alpha-N`; `MAP fault -> MAF / Throttle model`) while clamping boost to `0%` WGDC!
- **Never Blindly Delete DTCs to "Fix" a Tune:** Masking plausibility DTCs (`P0101`, `P0068`, `P0234`, `P0300`) instead of fixing the underlying airflow/torque/boost model turns off the ECU's safety immune system!

## Physical Principle & Equations

### 1. Structured Limp-Home Degradation Matrix
Well-engineered ECUs never treat all faults identically; they map each fault to the minimum safe degradation tier:
- **Tier 0 (Advisory / Feature Disable):** Cruise control, start-stop, or secondary VVT disabled; full drivability intact (e.g., brake switch plausibility, EVAP purge fault).
- **Tier 1 (Power / Boost Derate):** Force `0%` WGDC (spring boost), retard spark to Low-Octane/High-Det map, disable flex boost, enrich slightly (e.g., knock sensor open circuit, VVT tracking fault, flex-fuel sensor fault, mild overheat).
- **Tier 2 (Torque & RPM Clamp):** Cap DBW max opening (`~20-35%`) and cap RPM (`~2500-3500 RPM`) to allow safely pulling off the highway (e.g., severe boost deviation, high coolant/oil temp, low fuel rail pressure, secondary load fallback).
- **Tier 3 (Immediate Engine Stop / Hard Cut):** Instant fuel + spark shutdown (e.g., zero oil pressure under load, catastrophic overboost, critical DBW dual-track mismatch where blade cannot be trusted, hard mechanical overspeed).

### 2. Why Modified Engines Trip OEM Rationality Monitors
Installing a larger turbo, high-flow intake, aftermarket cams, or larger throttle body increases true cylinder mass flow at a given `TPS` and `RPM`. If the calibrator updates the MAF curve (`MLHFM`) without updating the OEM's **Secondary Throttle-Flow / Plausibility Tables** (`MSDK` / `P0068` max airload vs TPS), the ECU concludes the MAF sensor must be lying and drops straight into Tier 2 limp mode under WOT! The right fix is updating the secondary plausibility model cleanly to match the engine's true modified breathing envelope.

## ECU Implementation Patterns
- **OEM UDS (`ISO 14229`) & OBD-II (`SAE J1979`):** Exposes standardized `Mode 01/02` live & freeze-frame data, `Mode 06` internal test monitor limits (showing how close a monitor is to failing *before* it sets a MIL!), and `UDS 0x22` extended manufacturer DIDs (exact internal fault flags, limiting torque source, knock counters, misfire per cylinder).
- **Standalone ECUs (`Link`, `MoTeC M1`, `Emtron`, `MaxxECU`, `Haltech`, `FuelTech`):** Require the **calibrator** to manually configure every `Analog Fault Low/High` voltage, `Error Substitute Value`, and `Engine Protection Table` (Oil Pressure vs RPM minimum curve, Differential Fuel Pressure vs Load, Coolant/Oil Temp RPM limit taper, MAP overboost cut, Lambda Lean Protection under boost!). Skipping this setup leaves a standalone engine completely unprotected against a $5 broken sensor wire!

## Calibration Procedure & Dependencies
1. **On Every Standalone Build (Mandatory Safety Audit Before Dyno WOT):**
   - Configure `Error Low = 0.15-0.20 V`, `Error High = 4.80-4.85 V`, and verified safe `Error Values` on `MAP`, `TPS`, `APS`, `IAT`, `ECT`, `Fuel Pressure`, and `Oil Pressure`.
   - Configure `Oil Pressure vs RPM` hard cut (with `~0.3-0.5 s` debounce and active above `RPM > 1000` + `3-5 s` startup delay).
   - Configure `Differential Fuel Pressure` cut (`dP < target - 50-70 kPa` for `> 0.2-0.3 s` under load).
   - Configure `Boost-Gated Lean Lambda Protection` (`lambda > target + 0.08-0.10` for `> 0.3-0.5 s` above `130-150 kPa MAP` -> cut boost/RPM!).
   - Physically unplug key sensors one by one at idle to verify safe fallback behavior and alarm dash display!
2. **On OEM Builds:** Read full UDS/OBD pending DTCs and `Mode 06` margins after road/dyno tuning; adjust plausibility envelopes truthfully to match verified hardware flow rather than zeroing out DTC error tables.

## Failure Modes & Safety Limits
- **Standalone Left With `Error Value = 0` Default:** A broken `IAT` wire defaulting to `-40 C` or a broken `MAP` wire defaulting to `0 kPa` causes massive instant fuel cuts or `+30%` rich flooding mid-track!
- **Oil/Fuel Pressure Safety Without Debounce or Startup Delay:** Causes nuisance cuts during cranking or brief slosh, prompting drivers to disable protections completely. Always tune realistic debounce (`0.2-0.5 s`) and verify clean logging on hard cornering/braking.
- **Masking `P0300` / `P0234` / `P0171` in OEM Flash:** Hides real hardware failures (boost leak, dying fuel pump, dead coil) until catastrophic mechanical damage occurs.
