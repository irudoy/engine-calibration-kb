+++
id = "electronic_throttle_dbw_control"
title = "Electronic Throttle Control (DBW / ETC): PID, Feedforward, and Dual-Channel Safety"
domain = "07-torque-dbw-idle"
kind = "control"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["DBW", "ETC", "electronic throttle", "e-throttle", "APS", "PPS", "TPS", "H-bridge", "PID", "limp home", "pedal map", "Level 2 safety", "watchdog", "brake override"]
sources = ["bosch_gasoline_mgmt", "bosch_fundamentals_reif", "kiencke_nielsen_acs", "link_pclink_help", "maxxecu_webhelp", "haltech_manuals"]
updated = "2026-12-03"
summary_l0 = "Covers dual-track APS/TPS redundancy, nonlinear pedal-to-throttle mapping, H-bridge PID with limp-spring feedforward, and Level-2 safety monitoring for Drive-By-Wire systems."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Dual-track ratiometric TPS and PPS/APS calibrations with tight voltage plausibility bands are mandatory before enabling DBW."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "H-bridge PWM drive frequency (500-2000 Hz), motor polarity, and mechanical spring-return neutral point must be verified first."

[[edges]]
type = "affects"
target = "idle_speed_airflow_spark_reserve"
note = "Fine sub-percent DBW positioning resolution governs air-path idle stability without requiring a separate IAC valve."

[[edges]]
type = "affects"
target = "oem_torque_structure_coordination"
note = "DBW decouples accelerator pedal angle from throttle blade opening so the ECU can coordinate torque, cruise, idle, and traction."

[[edges]]
type = "causes_symptom"
target = "symptom_dbw_torque_monitor_throttle_cut"
note = "Dual-track APS/TPS correlation mismatch, H-bridge tracking faults, or Level-2 safety trips force immediate DBW limp-home closure."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Electronic Throttle Control (EGAS) & Three-Level Monitoring Concept"
fact = "Bosch EGAS enforces a three-level safety architecture (Level 1 function, Level 2 independent torque/throttle monitoring, Level 3 independent watchdog processor) with dual-track PPS and TPS plausibility checks."

[[citations]]
source = "link_pclink_help"
section = "E-Throttle Setup, Calibration, PID & Safety Fault Modes"
fact = "E-Throttle closed-loop control combines PID feedback with spring-return feedforward around the unpowered neutral crack angle (~5-8% TPS) and disables the H-bridge immediately upon any TPS/APS tracking or correlation fault."

[[citations]]
source = "haltech_manuals"
section = "Haltech DBW Setup & Wiring Guide"
fact = "Dual-track APS and TPS sensors must be wired to independent analog inputs with verified cross-check tolerances (typically 3-5% max deviation) before enabling live DBW motor output."
+++

## L1: Core Invariants & Equations
- **Mandatory Redundancy (Never Violate):** A safe DBW system ALWAYS requires:
  - **2 Pedal Sensors (`APS Main` + `APS Sub`)** + **2 Throttle Position Sensors (`TPS Main` + `TPS Sub`)**.
  - Cross-check fault window: `|Main - Sub| > 3-5%` (or any track outside `0.20-4.80 V`) -> immediate fault reaction (disable H-bridge -> blade snaps to mechanical limp-home spring position `~5-8%` + clamp RPM/torque!).
  - **Tracking Error Watchdog:** `|TPS_target - TPS_actual| > 4-8%` for `> 150-300 ms` -> immediate H-bridge shutdown and limp-home rev limit (`~1800-2500 RPM`).
- **Two-Spring Limp-Home Nonlinearity:**
  Because a DBW throttle body has an opposing return spring holding the unpowered blade at `TPS_limp ~= 5-8%`:
  - Moving **above** `TPS_limp` pushes against the main closing spring (requires positive motor duty).
  - Moving **below** `TPS_limp` (toward `0%` closed idle/DFCO) pushes against the secondary limp-home spring (requires negative motor duty).
  - Crossing `TPS_limp` causes a **step discontinuity in spring torque**! Without a calibrated **Spring Feedforward (or Deadband/Offset)** across `TPS_limp`, idle control oscillates right across the spring transition!
- **Nonlinear Effective Flow Area of a Butterfly Valve:**
  At `15-25%` throttle opening on a low-RPM engine, the throttle blade already delivers `70-85%` of maximum possible cylinder airflow (`P_map ~= 90+ kPa`). Therefore, linear `1:1` pedal-to-throttle maps feel overly sensitive and "twitchy" off idle; well-calibrated **Pedal Demand (`APS x RPM -> TPS` or `Requested Torque`)** maps curve gently at low pedal (`0-30% APS -> 2-15% TPS`) for smooth launch and modulate linearly at high RPM.
- **Brake-Override Safety:** Pressing brake pedal while `APS > 10-20%` (non-heel-toe / sustained fault) should force throttle toward closed/idle on street calibrations unless motorsport left-foot braking is explicitly enabled.

## Physical Principle & Equations

### 1. Butterfly Valve Compressible Flow Equation (Orifice Physics)
Mass airflow past the throttle blade follows compressible orifice flow:
`m_dot_thr = C_d * A_eff(theta_tps) * (P_up / sqrt(R * T_up)) * Psi(P_down / P_up)`
where `Psi` reaches **choked (sonic) flow** whenever `P_down / P_up <= 0.528` (`P_map <= 53 kPa` at sea level). Below `53 kPa MAP` (idle and light cruise), airflow depends purely on `A_eff(theta_tps)` and upstream pressure/temperature -- independent of `P_map`! Above `53 kPa`, `Psi` rolls off sharply toward zero as `P_map -> P_up`, making fine airflow modulation sensitive to small pressure drops across the blade.

### 2. Why DBW Enables Modern Calibration Capabilities
Mechanically decoupling pedal from throttle blade allows:
- **Zero-hardware Idle Control** (`0.1%` blade resolution replaces external IACV).
- **Cruise Control, Pit Speed Limiter, and Traction Control** smooth airflow reduction without harsh fuel/spark cuts.
- **Rev-Match Downshift Throttle Blips** (blipping throttle automatically during clutch-in downshifts).
- **Anti-Lag (ALS) Air Bypass** (cracking DBW `15-35%` on closed pedal without mechanical bypass valves).
- **Torque-Based Consistency** (holding constant wheel torque across boost/altitude/gear changes).

## ECU Implementation Patterns
- **OEM Three-Level Safety (Bosch EGAS / Continental / Hitachi / Denso / GM / Ford):**
  - *Level 1:* Primary control loop (Pedal -> Torque Request -> Target Air -> Target Throttle -> H-bridge PID).
  - *Level 2 (Torque Monitor):* Independent simplified calculation of maximum allowable torque from `APS` compared continuously against estimated actual torque (`MAF`/`MAP`/`Spark`). Any discrepancy (`T_actual > T_allowed`) immediately snaps throttle closed and cuts fuel/spark (`P0606`/`P2101`/`P2135` limp).
  - *Level 3:* Dedicated watchdog MCU monitors Level 2 CPU health via challenge-response arithmetic every few milliseconds.
- **Standalone ECUs (Link G4X/G5, MaxxECU, Emtron, MoTeC M1, Haltech, ECUMaster):** Provide automated `TPS/APS Calibration` (learns Min/Max and Limp Neutral voltage), `E-Throttle Target Table (APS x RPM)` (plus secondary tables for Sport/Wet/Pit/ALS), `H-Bridge PID` (`P, I, D` + `Max Clamp` + `Spring Feedforward`), and configurable `Safety Fault Modes`.

## Calibration Procedure & Dependencies
1. **Engine-OFF Bench Verification First:** Power ECU with fuel pump/coils OFF. Confirm both APS tracks and both TPS tracks read smooth, monotonic voltages across full travel and match opposite/ratio polarity rules.
2. **Run Automated Stop & Limp-Spring Learning:** Let ECU command blade softly to closed stop (`0%`), open stop (`100%`), and unpowered neutral (`~5-8%`), storing exact voltages and verifying motor polarity.
3. **Tune DBW PID (Engine OFF, Logging at `>= 100 Hz`):**
   - Command sharp step inputs (`2% -> 10%`, `10% -> 50%`, `50% -> 2%`, `0% -> 100% -> 0%`) -- especially stepping **across the limp-spring neutral angle** (`3% <-> 12%`)!
   - Tune `P` and `D` for crisp `< 60-90 ms` rise time with `< 1-2%` overshoot and zero ringing/buzzing; add modest `I` and `Feedforward` so steady-state error stays `< 0.1-0.2%` on both sides of the limp spring.
   - Verify H-bridge motor current/duty never overheats holding `0%` closed idle or `100%` WOT.
4. **Verify Safety Fault Injection (Mandatory!):** Unplug one TPS track or induce a simulated fault with engine running at idle/low RPM: verify ECU instantaneously cuts H-bridge power, triggers limp mode, and caps RPM safely!
5. **Shape Pedal-to-Throttle Map:** Keep low-RPM/low-pedal progression smooth (`0-20%` pedal), verify `100%` pedal reaches `100%` TPS cleanly at WOT (with zero blade flutter), and validate crisp street drivability.

## Failure Modes & Safety Limits
- **PID Oscillation Across Limp-Spring Neutral (`~5-8%`):** Causes rhythmic idle RPM surge (`+/-150 RPM`), audible throttle buzz, and excessive H-bridge heat. Fix by tuning spring feedforward/deadband and lowering excessive `P`/`I` right around neutral.
- **Triggering OEM Level-2 Torque Monitor After Modifying Maps:** Raising boost or altering load/VE maps without updating torque-model tables (`KFMIOP`/`KFMIRL` on Bosch, `Torque Inverse` on Ford/GM) trips Level-2 monitoring and slams DBW closed mid-WOT!
- **Bypassing Dual-Track Fault Checks:** Running single-track TPS/APS or widening tracking-error thresholds past `10%` risks unintended acceleration if a wire breaks or blade sticks on ice/carbon. Never weaken DBW safety thresholds!
