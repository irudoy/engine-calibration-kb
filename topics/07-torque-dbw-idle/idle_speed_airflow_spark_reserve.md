+++
id = "idle_speed_airflow_spark_reserve"
title = "Idle Speed Control: Airflow Base Position, Spark Torque Reserve, and Load Feedforwards"
domain = "07-torque-dbw-idle"
kind = "control"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["idle control", "spark reserve", "idle ignition", "IACV", "DBW idle", "dashpot", "anti-stall", "A/C feedforward", "idle hunting", "ISCV", "PID idle"]
sources = ["guzzella_onder_ice", "isermann_engine_control", "bosch_gasoline_mgmt", "motec_manuals", "link_pclink_help", "maxxecu_webhelp"]
updated = "2026-12-03"
summary_l0 = "Combines slow air-path idle control (DBW/IACV base position + PID) with fast bidirectional ignition torque reserve, load feedforwards, and dashpot landing to prevent hunting and stalls."

[[edges]]
type = "depends_on"
target = "electronic_throttle_dbw_control"
note = "DBW-based idle requires clean sub-percent throttle tracking across the limp-spring neutral zone."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Flat, smooth VE and Charge Temperature calibration around idle MAP/RPM prevents airflow-induced lambda swings."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Stable idle lambda (typically 1.00 stock or 0.92-0.96 on big-cam engines) keeps combustion torque steady."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Idle ignition control operates below MBT to maintain fast bidirectional spark torque reserve."

[[edges]]
type = "related_to"
target = "cranking_ase_wue_dfco"
note = "Cold-start high idle, ASE decay, and DFCO resume RPM must hand off cleanly into closed-loop idle."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "Aggressive air-path PID fighting spark reserve, missing dashpot, or zero spark torque reserve causes hunting and stalls."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 4.3: Idle Speed Control (Air Path + Ignition Torque Reserve)"
fact = "Because intake manifold filling introduces a slow lag on the air path (~100-300 ms), modern idle controllers run steady idle spark retarded by 5-15 deg from MBT so fast cycle-by-cycle ignition advance immediately catches sudden torque drops."

[[citations]]
source = "motec_manuals"
section = "M1 Idle Setup & GPRP Pro Setup Guide (Idle Aim, Base Position & Ignition Feedback)"
fact = "Stable idle calibration establishes an accurate ECT-indexed base air position table first with closed-loop PID disabled, then layers fast spark-advance feedback and slow air-path PID plus electrical/A/C feedforwards."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-ignition-idle_control.html & settings-idle_control-settings.html"
fact = "Ignition idle control applies rapid proportional advance/retard versus RPM error around target idle speed while air-path PID trims steady-state load over longer time constants."
+++

## L1: Core Invariants & Equations
- **Two-Timescale Idle Control Law (Why Air Alone Always Hunts!):**
  - **Air Path (DBW blade or IACV stepper/solenoid):** High torque authority (`0-50+ Nm`), **SLOW** (`150-400 ms` manifold filling + actuator lag). Handles steady-state friction (`ECT`), warm-up high idle, and sustained loads.
  - **Spark Path (Ignition Torque Reserve):** Modest torque authority (`+/-10-20%` torque), **INSTANT** (`1` combustion event = `~20-40 ms` at `800 RPM`!). By intentionally running steady idle **`6-12 deg` retarded from MBT** (e.g., `10-14 deg BTDC` instead of `22-26 deg MBT`), the ECU can instantaneously **advance** spark `+8-12 deg` to catch an A/C compressor clutch engagement or power-steering load spike, and **retard** spark `-8-15 deg` to kill RPM flares!
- **Universal Idle Calibration Sequence (Never Tune PID First!):**
  1. Disable air-path PID and idle ignition control; warm engine to `85-95 C`.
  2. Flatten VE and target lambda around the idle zone (`600-1400 RPM x 25-65 kPa`) so tiny RPM dips do NOT swing lambda lean/rich (a tilted VE slope around idle creates self-sustaining hunting!).
  3. Calibrate **Open-Loop Base Air Position (`ECT -> Base Duty / DBW%`)** across cold-to-hot `ECT` so idle sits within `+/-50-100 RPM` of target with PID completely OFF.
  4. Enable **Fast Idle Ignition Control** (`dSpark vs RPM_error`, e.g., `+2 to +4 deg` per `-100 RPM` drop, `-2 to -4 deg` per `+100 RPM` flare, small deadband `+/-15-25 RPM`).
  5. Enable **Slow Air-Path PID** (gentle `P`, slow `I`, minimal `D`, bounded clamps) so air trims long-term drift while letting spark handle fast disturbances.
  6. Add **Feedforward Steps** for every known load (`A/C Clutch +2-4%`, `Cooling Fan +1-2%`, `Auto Gear D/R +2-3%`, `Alternator/PS Switch`, `Dashpot` on decel).
- **Anti-Stall Landing (Dashpot / Coast-Down Offset):** When releasing the throttle while coasting (`VSS > 0` or `TPS` snapping to `0%`), add a temporary `+1.5-3.0%` air offset (`Dashpot`) that decays gently over `1.5-3.0 s` as RPM approaches target, catching lightweight flywheels before RPM plunges below idle!

## Physical Principle & Equations

### 1. Rotational Dynamics & Why Lightweight Flywheels Stall Easily
Crankshaft rotational acceleration obeys:
`J_eng * d(omega)/dt = T_ind(m_air, spark, lambda) - T_friction(ECT, RPM) - T_load(AC, Alt, PS, Trans)`
Replacing a stock `12 kg` flywheel with a `5 kg` aluminum flywheel halves `J_eng`, doubling `d(omega)/dt` deceleration rate on clutch-in! Without higher **Dashpot air offset**, higher **DFCO resume RPM** (`idle + 600-800 RPM`), and crisp **Idle Ignition Advance catch**, RPM plummets from `1500 -> 300 RPM` faster than the slow air path can refill the intake plenum.

### 2. Why Idle Hunting Happens (The Three Classic Feedback Loops)
1. **Air-PID vs Spark Fighting:** Aggressive air-path `P`/`I` overshoots manifold filling lag -> RPM climbs -> spark retards -> air cuts too much -> RPM drops -> repeats at `0.5-1.5 Hz`. Fix: make air-path PID **3-5x slower** than spark feedback, and verify base position is accurate.
2. **VE / Lambda Slope Feedback:** If `VE` at `600 RPM / 55 kPa` is leaner than `800 RPM / 35 kPa`, a small RPM dip shifts load right into a lean cell -> torque drops further -> RPM falls harder -> stall/bounce! Keep idle-zone VE smooth and slightly rich-safe (`lambda = 0.98-1.00`, or `0.90-0.95` on big overlap cams with misfire-prone idle).
3. **Closed-Loop O2 Fighting Idle:** At low idle exhaust flow, wideband transport delay is `300-500 ms`. Overly aggressive STFT PID at idle induces `0.5 Hz` lambda waves that turn directly into `+/-100 RPM` idle hunting. Slow down or narrow STFT gains at idle!

### 3. Idle Thermal Friction & Cold High Idle
At `0 C` cold oil, viscous crank/piston friction `T_friction` is `2-3x` higher than at `90 C` hot oil. Target idle RPM must taper down with `ECT` (e.g., `1400-1600 RPM` at `0 C`, `1100 RPM` at `30 C`, `800-850 RPM` at `80+ C`), backed by a higher `Base Air Position` curve and higher cold ignition reserve.

## ECU Implementation Patterns
- **Bosch Motronic (`LLR` / `MDKOL`):** Computes desired idle torque from RPM error + load feedforwards, splits it into slow **Base Torque** (DBW air path `rlsol`) + **Torque Reserve** (keeps DBW slightly wider while holding `eta_spark < 1.0`, i.e., `8-12 deg` retarded from `KFZWOP`), then modulates `dSpark` instantaneously on every combustion event.
- **Hitachi / Nissan (`Idle Air Volume Learning` / `IAVL`):** Learns exact DBW closed-position airflow baseline automatically at hot no-load idle; must be re-run whenever the throttle body is cleaned, battery disconnected, or intake/cam hardware changed (see UpRev Reset Guide).
- **Standalone ECUs (Link, MoTeC M1, Emtron, MaxxECU, Haltech, ECUMaster):** Separate `Idle Base Position (ECT)` table, `Idle Target RPM (ECT)`, `Idle Ignition Table (RPM Error x ECT)`, `Idle Air PID` (gated by `TPS < 1-2%` and `RPM < Target + 300-500`), `Dashpot / Startup Offset`, and dedicated digital-input/CAN load offsets (`A/C`, `Fan`, `Gear`).

## Calibration Procedure & Dependencies
1. Confirm zero vacuum leaks, verified DBW/IACV linearity, clean hot idle VE/lambda across `600-1400 RPM x 25-70 kPa`, and disabled DFCO/closed-loop O2 during initial setup.
2. Set `Idle Base Air Position` vs `ECT` in open-loop until engine holds `Target RPM + 50 RPM` cleanly at `20 C`, `50 C`, and `90 C` with no accessories on.
3. Verify base idle ignition advance sits `~8-12 deg` below idle MBT (check by slowly advancing spark `2 deg` at a time in open-loop: when MAP stops dropping / RPM stops rising, you have found idle MBT; set steady idle base `~8-10 deg` below that angle).
4. Enable `Idle Ignition Control`: verify rapid load catch by switching headlights + rear defroster + turning steering wheel to full lock at idle (RPM dip should stay `< 50-80 RPM`).
5. Enable `Air-Path PID` with gentle gains + bounded clamp (`+/-5-10%` DBW or `+/-15%` IACV); dial in `A/C`, `Fan`, and `Drive Gear` pre-emptive feedforwards (many ECUs delay A/C clutch engagement by `200-300 ms` after adding air feedforward!).
6. Test clutch-in coast-downs from `4000 RPM` and quick throttle blips in neutral to set `Dashpot` offset and decay time (`0` dip below `Target - 80 RPM`).

## Failure Modes & Safety Limits
- **Zero Spark Torque Reserve (Idle Set Right at MBT):** Advancing spark further during an A/C kick produces **zero** extra torque -> engine stalls immediately on load spikes despite active ignition idle control.
- **Throttle Stop Screw Opened Too Far (IACV) or Too Closed (Carbon Buildup):** Forces air-path PID to peg against its `0%` or `100%` clamp, destroying cold-start or hot-idle authority.
- **Hanging Idle Between Gear Shifts:** Excessive `Dashpot` offset or overly slow dashpot decay (or open-loop base position too high at hot ECT) holds RPM at `1800-2200 RPM` for seconds after lifting off throttle.
