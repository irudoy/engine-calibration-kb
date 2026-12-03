+++
id = "vvl_vvel_valvetronic_lift_control"
title = "Variable Valve Lift & Event Control (VTEC, AVS, MIVEC, VVEL, Valvetronic, MultiAir)"
domain = "06-valvetrain-vvt-vvl"
kind = "control"
profiles = ["si", "hev", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru", "siemens_ms4x"]
keywords = ["VVL", "VTEC", "AVS", "MIVEC", "VVEL", "Valvetronic", "MultiAir", "cam lift", "lobe switch", "unthrottled", "EIVC", "switchover RPM", "hysteresis", "pumping loss"]
sources = ["heywood_ice_fundamentals", "bosch_gasoline_mgmt", "bosch_fundamentals_reif", "link_pclink_help", "emtron_manuals", "ecutek_manuals"]
updated = "2026-12-03"
summary_l0 = "Contrasts two-stage cam-profile switching (VTEC/AVS/MIVEC) with continuously variable lift/event systems (VVEL/Valvetronic/MultiAir) for pumping-loss reduction and seamless torque switchover."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Cam-profile switching and electrohydraulic/eccentric-shaft lift actuation require accurate engine speed and phase sync."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Each distinct cam lobe or lift state exhibits a different VE surface and requires matched airflow calibration."

[[edges]]
type = "depends_on"
target = "vvt_cam_phasing_overlap_iegr"
note = "Continuously variable lift systems operate in strict coordination with intake/exhaust cam phasing."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Switching to a high-lift/long-duration cam lobe dramatically extends high-RPM valve curtain flow and shifts peak VE upward."

[[edges]]
type = "affects"
target = "otto_atkinson_miller_cycles"
note = "Continuous low-lift early-IVC (Valvetronic/VVEL/MultiAir) modulates load directly via the intake valves, minimizing throttle pumping losses."

[[edges]]
type = "causes_symptom"
target = "symptom_vvt_tracking_and_bank_skew"
note = "Eccentric-shaft / VVEL bank-to-bank end-stop drift or binding produces asymmetric bank filling and DBW limp fallback."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Variable Valve Lift & Fully Variable Valve Control (Valvetronic / Electrohydraulic)"
fact = "Continuous intake-valve lift control (0.3-10 mm) regulates cylinder air charge directly via Early Intake Valve Closing (EIVC) with the throttle held near wide-open, reducing part-load pumping work by up to 10-15%."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 6.3: Variable Valve Actuation & Lift Switching"
fact = "Two-stage cam-profile switching resolves the fundamental compromise between low-RPM torque/idle stability (short duration, low overlap) and high-RPM breathing (high lift, long duration)."

[[citations]]
source = "link_pclink_help"
section = "Switched Cam / VTEC Control & Dual Fuel/Ignition Table Switching"
fact = "Switched VVL outputs require minimum RPM, load/TPS, ECT, and oil-pressure interlocks plus switchover hysteresis and simultaneous fuel/ignition table switching to prevent torque steps or lean spikes."
+++

## L1: Core Invariants & Equations
- **Two Distinct Engineering Families:**
  1. **Discrete 2-Stage / 3-Stage Cam-Lobe Switching (`VTEC`, `MIVEC`, `Neo VVL`, `Porsche VarioCam Plus`, `Audi AVS`):** Hydraulically locks rocker arms (or slides cam sleeves) from a mild low-lift/short-duration lobe to an aggressive high-lift/long-duration lobe (or a low-lift Miller/cylinder-deactivation lobe).
  2. **Continuously Variable Valve Lift & Duration (`BMW Valvetronic`, `Nissan VVEL`, `Toyota Valvematic`, `Fiat/Stellantis MultiAir`):** Electrically rotated eccentric shaft (or electrohydraulic intake-valve solenoid in MultiAir) varies intake valve lift continuously from `~0.3-0.8 mm` (idle) to `~10-11 mm` (WOT), regulating engine load **directly at the intake valves** instead of the throttle blade.
- **Optimal 2-Stage Switchover Rule (Zero-Step Crossover):**
  On a dyno, record full WOT torque curves locked on **Low Cam** and locked on **High Cam** separately (with each cam's own VE and spark tuned!). Set the optimal WOT switchover RPM **precisely where the two torque curves intersect** -- switching too early loses mid-range torque ("VTEC bog"); switching too late leaves power on the table and creates an abrupt torque jump.
- **Mandatory Hysteresis & Oil-Pressure Interlocks:**
  - Always configure RPM hysteresis (`~200-400 RPM`, e.g., engage at `5400 RPM`, disengage at `5100 RPM`) and TPS/MAP load gating so part-throttle cruising never oscillates on/off the high cam.
  - Require minimum `ECT` (`>= 50-60 C`) and minimum `Oil Pressure` (hydraulic locking pins require `~2.5-3.5+ bar` to engage cleanly without half-locking!).
- **Unthrottled Load-Modeling Shift (`Valvetronic / VVEL / MultiAir`):**
  Because the intake manifold stays near atmospheric pressure (`~92-98 kPa`, just `~30-50 mbar` light vacuum for PCV/brake booster) across idle and part load, **traditional `MAP`-only Speed Density fails completely!** Load must be modeled via **MAF** and/or **Valve-Lift-Area x RPM** (`Effective Valve Opening Area`, `Lift_mm` sensor).

## Physical Principle & Equations

### 1. Why Discrete VVL Needs Separate Fuel & Ignition Maps
Switching from a `220 deg / 8 mm` low cam to a `270 deg / 12 mm` high cam instantaneously alters:
- Trapped air mass (`VE` often jumps `+15-30%` within `1-2` engine revolutions after pin lock).
- Effective compression ratio (`IVC` moves later) and residual gas fraction.
- In-cylinder tumble/turbulence (changing optimal MBT spark advance by `3-8 deg`).
If an ECU runs only a single VE table across the switchover RPM, the fuel map breaks whenever switchover RPM shifts by load/TPS or whenever oil pressure delays engagement by `100-200 ms`!

### 2. Unthrottled Pumping-Loss Elimination (`Valvetronic / VVEL`)
In a throttled SI engine at idle/light cruise (`MAP = 35 kPa`), the piston expends significant negative work (`PMEP ~= -0.65 bar`) pulling air past a nearly closed throttle plate. With continuous low-lift EIVC (`lift ~= 0.5-1.5 mm`, closing intake valve `~100 deg` early), plenum pressure stays near `~95-98 kPa` and air accelerates to sonic velocity through the tiny valve curtain (boosting fine fuel atomization and tumble!), cutting part-load pumping losses dramatically (`~8-12%` fuel economy improvement).
- **Throttle Body Role on VVEL/Valvetronic:** Held wide open (`~80-100%`) during normal warm operation (or cracked slightly to hold `~50 mbar` vacuum for crankcase ventilation), closing immediately only during cold start (for fallback/high-vacuum atomization), idle safety fallback, or if the eccentric-shaft motor/sensor faults (`limp-home throttle takeover`).

### 3. Hydraulic Pin Actuation Lag (`t_lock`)
From the instant the ECU energizes the VVL solenoid, oil pressure takes `~50-150 ms` to push locking pins across rocker arms (and pins can only slide while the rocker sits on the cam base circle!). Using an **Oil Pressure Confirmation Switch** (or calibrated engagement delay) to trigger the High-Cam fuel/spark table swap prevents a `100 ms` rich or lean glitch during the transition.

## ECU Implementation Patterns
- **Honda / Standalone VVL (`Link`, `MoTeC`, `Emtron`, `Haltech`, `MaxxECU`):** Dual `VE` tables (`Low Cam VE`, `High Cam VE`) + Dual `Ignition` tables + Dual `VVT Target` tables switched cleanly via a `VVL Active` virtual flag (gated by RPM, MAP/TPS, ECT, Oil Pressure, and optionally confirmed by VTEC pressure switch).
- **Nissan `VVEL` (VQ37VHR, Hitachi SH7059):** Dedicated VVEL Control Module (or integrated ECU controller) runs a high-speed closed-loop servo driving the control-shaft DC motor against a contactless position sensor, commanding `Target Lift/Event Angle` from `Torque Request`, coordinated tightly with intake `VTC` cam phasers and a backup DBW throttle safety layer.
- **BMW `Valvetronic` (Bosch MEV/MEVD/MG1):** High-speed eccentric-shaft servo (`~300 ms` min-to-max lift) integrated directly into the Bosch torque structure (`rlsol` -> `Target Valve Lift` instead of throttle angle), with automatic smooth transfer to DBW throttle if eccentric-shaft position sensor fails.
- **Audi/VW `AVS` (Bosch MED17/MG1):** Electromagnetic pin actuators shift splined cam sleeves on intake or exhaust cams within one revolution, switching internal `KFURL` / `KFPRG` / `KFZW` map sets atomically.

## Calibration Procedure & Dependencies
1. **2-Stage VVL (VTEC / MIVEC / Neo VVL) Dyno Crossover Procedure:**
   - First lock VVL **OFF** (`Low Cam` only) up to safe mid-high RPM (`~6000-6500 RPM`); fully calibrate `Low Cam` VVT, VE, and MBT/knock spark, and save the WOT torque curve.
   - Next force VVL **ON** from a safe mid-RPM (`~3500-4000 RPM`) to redline; fully calibrate `High Cam` VVT, VE, and spark, and overlay the two torque curves.
   - Set WOT `Switchover RPM` at the exact intersection point of the two torque curves (and raise switchover RPM at light throttle/cruise so highway passing stays smooth and economical on the low cam).
   - Verify transition logs at `>= 50 Hz`: adjust switchover fuel/table delay (`~30-100 ms`) so wideband lambda shows zero lean spike or rich stumble during pin engagement/disengagement.
2. **Continuous Lift (`VVEL / Valvetronic`) Calibration:**
   - Never force DBW throttle closed to "tune like a normal car" unless specifically isolating a fault; calibrate `Target Lift` and `VTC` together while monitoring `MAF`, `Lift Target vs Actual`, `Throttle Angle`, and `Knock`.
   - Always perform OEM eccentric-shaft / VVEL minimum-lift mechanical end-stop relearn after valvetrain service.

## Failure Modes & Safety Limits
- **Half-Engaged Locking Pin (Low Oil Pressure / Cold Oil):** Actuating hydraulic VVL below safe oil pressure (`< 2.5 bar`) or cold oil viscosity causes pins to partially engage and shear rocker pads or drop high-RPM cylinders unevenly. Always enforce strict `ECT` and `Oil Pressure` interlocks!
- **Fuel Table Switches Before Mechanical Pin Locks (or Vice Versa):** Switching to High-Cam VE (`+20%` fuel) `150 ms` early creates a rich bog; switching late creates a dangerous `150 ms` WOT lean knock spike right at `5500 RPM`.
- **VVEL / Valvetronic End-Stop Drift or Binding:** Causes severe cylinder-to-cylinder idle imbalance (at `0.5 mm` lift, a `0.05 mm` wear/lash error is a `10%` airflow difference between cylinders!) and triggers immediate DBW fallback limp mode.
