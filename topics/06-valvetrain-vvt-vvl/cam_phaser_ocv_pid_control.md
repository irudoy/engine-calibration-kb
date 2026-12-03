+++
id = "cam_phaser_ocv_pid_control"
title = "Cam Phaser Hydraulics, OCV PWM Control, and VVT PID Calibration"
domain = "06-valvetrain-vvt-vvl"
kind = "control"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["VVT PID", "OCV", "oil control valve", "cam phaser", "hold duty", "cam angle offset", "locking pin", "oil pressure", "P0011", "P0016", "AVCS", "VANOS", "VTC"]
sources = ["link_pclink_help", "maxxecu_webhelp", "bosch_gasoline_mgmt", "ms4x_wiki", "emtron_manuals"]
updated = "2026-12-03"
summary_l0 = "Details hydraulic vane cam phaser mechanics, OCV PWM hold-duty calibration, oil pressure/viscosity sensitivity, cam offset homing, and closed-loop VVT PID tuning."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Exact crank-to-cam tooth edge measurement across 720 deg is required to compute live cam phase angle."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "OCV PWM frequency, electrical polarity, and flyback diode clamping govern spool linearity and hysteresis."

[[edges]]
type = "affects"
target = "vvt_cam_phasing_overlap_iegr"
note = "Phaser tracking accuracy and slew rate determine whether commanded cam overlap targets are realized cleanly during transients."

[[edges]]
type = "causes_symptom"
target = "symptom_vvt_tracking_and_bank_skew"
note = "Low hot oil pressure, clogged OCV screens, hold-duty drift, or PID stop-windup cause P0011/P0021 tracking lag and bank-to-bank skew."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-vvt-control_intake_or_exhaust_cam.html (VVT Cam Control & Hold Duty)"
fact = "VVT closed-loop control centers PWM output around an empirically determined hold duty (typically 40-55%) where spool ports close and cam angle stays stationary, adding PID correction above or below hold."

[[citations]]
source = "link_pclink_help"
section = "VVT Control Setup, Cam Angle Test & PID Tuning"
fact = "Each VVT cam must have its mechanical park/home offset measured at 0% OCV duty before closing PID, and VVT activation should be gated by minimum ECT and RPM/oil pressure thresholds."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Variable Valve Timing & Electrohydraulic Camshaft Phasers"
fact = "Vane-type hydraulic cam phasers use a mechanical locking pin at base/home position during cranking and low oil pressure, unlocking automatically once oil pressure exceeds the spring threshold."
+++

## L1: Core Invariants & Equations
- **Hydraulic Vane Phaser & OCV Physics:**
  An Oil Control Valve (OCV) is a proportional 4-way spool valve driven at **`200-350 Hz` PWM** (dither frequency overcomes static spool friction).
  - **`Duty = Duty_hold` (`~40-55%` typical):** Spool blocks both oil galleries -> hydraulic lock holds cam angle constant.
  - **`Duty > Duty_hold`:** Routes oil to advance chamber -> cam rotates forward (`dTheta/dt > 0`).
  - **`Duty < Duty_hold`:** Routes oil to retard chamber (or vents advance chamber against valve-train drag/return spring) -> cam rotates backward (`dTheta/dt < 0`).
- **Actuator Integral Nature (Why Hold-Duty Feedforward Is Essential):**
  Because `dTheta_cam / dt ~= k(P_oil, T_oil) * (Duty - Duty_hold)`, the phaser acts as a **physical integrator**. Running pure proportional control without an accurate `Duty_hold` feedforward forces large steady-state error or slow integral hunting.
- **Mandatory Mechanical Park / Locking Pin Gate:**
  At startup and low oil pressure, an internal spring-loaded locking pin holds the intake cam at full retard (max ECR/easy cranking) and exhaust cam at full advance (zero overlap). Do not command VVT target movement until `RPM > min` (e.g., `600-800 RPM`), `ECT > min` (e.g., `20-40 C`, oil flowing), and oil pressure exceeds unlock threshold (`~1.0-1.5 bar`).
- **Two-Stage Electrical/Mechanical Verification:**
  1. Confirm **Cam Angle Offset** at `0%` duty (park position = `0.0 deg` relative advance/retard).
  2. Sweep manual open-loop OCV duty at steady `2000-2500 RPM` warm idle to identify exact `Duty_hold`, confirm control polarity, and measure full mechanical stop-to-stop authority (typically `35-60 deg CA` intake, `25-50 deg CA` exhaust).

## Physical Principle & Equations

### 1. Oil Pressure & Oil Temperature Coupling
Phaser slew rate `dTheta_cam / dt` increases nearly linearly with engine oil pressure `P_oil` and drops sharply at cold oil temperatures (high kinematic viscosity). Conversely, hot thin oil (`T_oil > 110-120 C`) at low idle RPM (`P_oil < 1.2 bar`) increases internal vane leakage, shifting `Duty_hold` slightly higher (`+3-8%`) and slowing advance rate.
- Electric cam phasers (modern Toyota/Honda/Hyundai e-VVT) eliminate oil-pressure dependence completely, allowing full-speed cam phasing even during cranking and `0 C` cold starts (critical for deep Atkinson HEV cranking).

### 2. Dual-Bank Symmetry (V6 / V8 / Boxer Engines)
Left and right cylinder banks have independent phasers, oil supply lengths, and slightly different mechanical frictions (`Duty_hold` can differ by `2-5%` between Bank 1 and Bank 2). Each cam MUST have its own independent closed-loop PID channel and separate `Cam Offset` calibration so Bank 1 and Bank 2 track within `<= 1-2 deg CA` during fast load transients (avoiding bank-to-bank lambda and torque imbalance).

### 3. Cam-Torsional Pulsation & Derivative Noise
Valve-spring opening and closing pulses apply alternating forward/reverse torque onto the camshaft at firing frequency, inducing small angular ripple (`+/-0.5-1.5 deg`). Excessive PID derivative (`D`) gain amplifies this ripple into OCV chatter and buzzing; use modest `P`, calibrated `Duty_hold`, bounded `I` (with anti-windup when clamped at mechanical stops), and minimal or filtered `D`.

## ECU Implementation Patterns
- **Standalone ECUs (Link G4X/G5, MaxxECU, Emtron, MoTeC M1, Haltech, ECUMaster):** Provide automated `Cam Angle Test` (measures tooth offsets at park), per-cam `Hold Duty` (scalar or 2D vs `ECT`/`RPM`), `PID` gains, `Min/Max Duty Clamps` (e.g., `10-90%`), and `VVT Error` diagnostic counters/limp-home timers.
- **OEM ECUs (Bosch `NWST`, Siemens MS4x VANOS, Hitachi VTC, Denso AVCS):** Continuously adapt `Duty_hold` online at steady state to compensate for oil aging, oil temperature, and valve wear, and monitor tracking error (`|Target - Actual| > 5-10 deg` for `> 1-2 s`) to set `P0011`/`P0012`/`P0021`/`P0022` (over-advanced/retarded) or `P0016`/`P0017` (crank-cam mechanical correlation fault).

## Calibration Procedure & Dependencies
1. Verify hot idle and high-RPM oil pressure meet engine specifications before tuning VVT.
2. Run cam tooth offset learning at `0%` OCV duty with engine fully warm; confirm logged cam position reads `0.0 deg` steady at idle and `2500 RPM` with zero cam sync errors.
3. In open-loop duty test mode at `2000-2500 RPM`: slowly step duty upward (`20% -> 30% -> 40% -> 50% -> 60%`) until cam begins advancing, then step downward until it begins retarding. The midpoint where cam holds steady is `Duty_hold`. Verify full mechanical range without piston contact or sync loss.
4. Enable closed-loop PID with `I = 0`, `D = 0`, and conservative `P`: step target `0 -> 20 -> 0 deg` and tune `P` for brisk response (`~150-300 ms` settle) with `<= 1-2 deg` overshoot.
5. Add small `I` (with anti-windup) to eliminate steady-state offset across cold vs hot oil, then verify tracking across `1000-7000 RPM` WOT ramps and rapid throttle lift.

## Failure Modes & Safety Limits
- **Bank-to-Bank Tracking Skew (`> 4-5 deg` between Bank 1 and Bank 2):** Causes mismatched cylinder filling between banks on V/Boxer engines, pulling opposite STFTs (`+8%` vs `-8%`) and triggering knock on the advanced bank.
- **Clogged OCV Mesh Screen / Low Oil Pressure:** Phaser sticks retarded or lags target by `15-30 deg` during rapid spool, throwing off VE and ignition timing. Configure VVT tracking error fault -> clamp boost and revert to safe spark map!
- **Integral Windup Against Mechanical Stop:** If target requests `45 deg` on a phaser whose physical stop is `40 deg`, unchecked integral error saturates duty at `100%`, causing severe sluggishness when commanding a return to `0 deg`. Always clamp target tables `2-3 deg` inside physical end-stops and enable integrator clamping.
