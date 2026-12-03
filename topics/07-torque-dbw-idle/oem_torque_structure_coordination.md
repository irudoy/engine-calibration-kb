+++
id = "oem_torque_structure_coordination"
title = "OEM Torque-Based ECU Structure: Driver Wish, Limiters, Efficiency Cascade, and Air/Spark Paths"
domain = "07-torque-dbw-idle"
kind = "model"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["bosch_motronic", "bosch_edc", "gm_vve", "ford_hdfx", "hitachi_nissan", "siemens_ms4x", "saab_trionic"]
keywords = ["torque structure", "torque model", "Driver Wish", "KFMIRL", "KFMIOP", "KFZWOP", "efficiency cascade", "eta_spark", "eta_lambda", "air path", "spark path", "torque limiter", "torque monitor"]
sources = ["bosch_funktionsrahmen", "bosch_gasoline_mgmt", "kiencke_nielsen_acs", "mxt_me7_med17_docs", "me7_tuner_helper", "isermann_engine_control"]
updated = "2026-12-03"
summary_l0 = "Maps the unified OEM torque-coordination pipeline from pedal Driver Wish through arbitrated limiters and spark/lambda efficiency cascades into slow air-path and fast spark-path actuators."

[[edges]]
type = "depends_on"
target = "oem_vve_and_mapped_points"
note = "Accurate cylinder air-charge estimation (rl / VVE / Mapped Points) anchors the physical torque-to-load forward and inverse tables."

[[edges]]
type = "depends_on"
target = "electronic_throttle_dbw_control"
note = "DBW executes the slow air-path torque request alongside wastegate boost control."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "MBT optimum spark (KFZWOP) versus actual spark defines spark torque efficiency eta_spark."

[[edges]]
type = "affects"
target = "transmission_esp_torque_intervention"
note = "TCU, ESP, cruise control, and hybrid supervisors all communicate torque requests in Nm or % relative torque through this central coordinator."

[[edges]]
type = "affects"
target = "wastegate_feedforward_pid_boost_control"
note = "In torque-based turbo ECUs, desired air-path torque converts directly into target cylinder load (rlsol) and boost pressure (pssol)."

[[edges]]
type = "implemented_by"
target = "platform_bosch_motronic_and_edc"
note = "Bosch ME7/MED9/MED17/MG1 execute the canonical KFMIRL/KFMIOP/KFZWOP torque coordinator."

[[edges]]
type = "implemented_by"
target = "platform_gm_vve_and_ford_hdfx"
note = "GM Virtual Torque and Ford HDFX Forward/Inverse Torque coordinate DBW, boost, and automatic TCUs."

[[edges]]
type = "causes_symptom"
target = "symptom_dbw_torque_monitor_throttle_cut"
note = "Mismatched forward/inverse torque tables (KFMIRL/KFMIOP) or unraised torque limiters force mid-WOT DBW throttle closure."

[[citations]]
source = "bosch_funktionsrahmen"
section = "MDFAW / MDKOL / MDVER / MDZUL (Torque Coordinator & Efficiency Cascade, VAG MED9.1)"
fact = "Bosch Motronic arbitrates all torque requests (driver wish, cruise, idle, TCU, ESP, rev/speed/thermal limiters) in indicated torque space, splitting execution into a slow filling path (KFMIRL -> throttle/boost) and fast ignition/cut path (eta_spark)."

[[citations]]
source = "kiencke_nielsen_acs"
section = "Torque-Based Engine Management Structure"
fact = "Representing all subsystems in a single physical currency (indicated/brake torque) allows friction losses, auxiliary loads, spark retard efficiency, and lambda efficiency to be inverted cleanly into air mass and ignition commands."

[[citations]]
source = "me7_tuner_helper"
section = "KFMIRL, KFMIOP, KFZWOP & LDRXN Coupling"
fact = "KFMIOP (Load -> Optimum Indicated Torque) is the mathematical inverse of KFMIRL (Desired Torque -> Target Load rlsol); mismatching their axes or scaling trips torque monitoring and caps actual load below LDRXN."
+++

## L1: Core Invariants & Equations
- **The Universal OEM Pipeline (One Currency = Torque):**
  `Pedal (APS) -> Driver Wish (T_driver)`
  `-> Arbitration with External/Safety Requests (Idle, Cruise, TCU, ESP, Thermal, Speed, Rev Limiters) -> T_brake_req`
  `-> Add Mechanical Losses (+ T_friction + T_pumping + T_aux) -> T_ind_req`
  `-> Divide by Thermal Efficiencies (T_opt_req = T_ind_req / (eta_spark * eta_lambda))`
  `-> Split Execution:`
  1. **Slow Air Path:** `T_opt_req -> Target Cylinder Load (rlsol) -> DBW Throttle + Wastegate Boost + VVT/VVL`.
  2. **Fast Torque Path:** Compares `T_ind_actual_at_MBT` vs `T_ind_req_fast` -> commands exact **Ignition Retard (`eta_spark`)** and/or **Cylinder Cut** within `1` combustion event!
- **Fundamental Torque Efficiency Cascade Equation:**
  `T_ind_actual = T_opt(RPM, Load, VVT) * eta_spark(Spark_MBT - Spark_actual) * eta_lambda(lambda) * (1 - f_cut)`
  `T_brake_actual = T_ind_actual - T_friction(RPM, ECT) - T_pumping - T_aux(AC, Alt)`
- **Forward / Inverse Consistency Law (`KFMIRL` <-> `KFMIOP`):**
  Every torque-based OEM ECU holds a **Forward Model** (`Load -> T_opt`, e.g., Bosch `KFMIOP`, Ford `Torque Table`) AND an **Inverse Model** (`T_opt -> Load`, e.g., Bosch `KFMIRL`, Ford `Inverse Torque`). If you raise `KFMIRL` without extending `KFMIOP`'s load axis and values consistently, the torque monitor sees `T_estimated > T_permitted` and silently **intervenes** (closing DBW or pulling spark/boost) even when `LDRXN` is raised!
- **Never Lie to the Torque Model:** Scaling down MAF/load or under-reporting `T_opt` to "trick" torque limiters corrupts TCU automatic clutch pressure (burning clutches!), breaks ESP braking math, and blinds catalyst/EGT protection. Calibrate physical torque tables truthfully and raise explicit torque/load limiters instead.

## Physical Principle & Equations

### 1. Why Modern ECUs Abandoned Direct `Pedal -> Throttle` & `RPM x MAP` Control
In a modern vehicle, `6-10` independent controllers simultaneously demand torque changes: Driver Pedal, Idle Governor, Cruise/ACC, Automatic/DCT Transmission (upshift torque cut & downshift blip), ABS/ESP/Traction Control, Hybrid Supervisor, Catalyst Heating, and Speed/Rev/Thermal Limiters.
- Without a unified physical torque coordinator, these systems fight each other chaotically.
- By translating every request into **Indicated Torque (`Nm` or `%` relative torque)** and adding modeled friction/pumping/accessory drag, the same pedal angle delivers consistent wheel acceleration whether the A/C is on, the engine is cold (`+15 Nm` friction), or the car is climbing a mountain pass!

### 2. Slow Path vs Fast Path Coordination
- **Slow Path (`T_air_req`):** Intake manifold filling and turbo spool take `100-800 ms`. Used for smooth driver demand, cruise control, and long-term thermal/boost ceilings.
- **Fast Path (`T_fast_req`):** Spark retard and cylinder cut respond in **`15-40 ms`** (`1` firing event). Used for idle speed stabilization, sudden traction-control wheelspin, TCU 100-ms upshift cuts, and driveline anti-jerk damping.
- **Torque Reserve (`T_air_req > T_fast_req`):** When the ECU anticipates needing instant *positive* torque (idle, catalyst warm-up, pre-shift blip readiness), it opens the throttle wider (`T_air_req` higher) while pulling spark slightly (`eta_spark < 1.0`) so actual brake torque stays unchanged until spark instantaneously advances back toward MBT!

### 3. Spark Efficiency (`eta_spark`) & Lambda Efficiency (`eta_lambda`)
- `eta_spark(dSpark)` is a smooth monotonically decreasing curve (`1.00` at `dSpark = 0 deg` MBT, `~0.95` at `8 deg` retard, `~0.83` at `16 deg` retard, `~0.50` at `32 deg` retard; clamped at combustion misfire limit `~35-45 deg` retard -> beyond that, fast path escalates to **cylinder cut**).
- `eta_lambda(lambda)` peaks near `1.00` at `lambda ~= 0.88-0.90`, sits near `~0.96-0.97` at `lambda = 1.00`, and drops sharply on the lean side (`lambda > 1.10`) or ultra-rich side (`lambda < 0.72`).

## ECU Implementation Patterns
- **Bosch Motronic (`ME7`, `MED9`, `MED17`, `MG1`):**
  - `KFPED`: Pedal + RPM -> Desired Relative Torque (`mrfa`).
  - `KFMIRL`: Desired Relative Torque + RPM -> Target Cylinder Load (`rlsol`).
  - `LDRXN` / `LDRXNZK`: Maximum allowed `rlsol` ceiling (normal / knock).
  - `KFMIOP`: Actual Load (`rl`) + RPM -> Optimum Indicated Torque (`miopt`) (also used for torque-monitor ceiling `mimax`!).
  - `KFZWOP`: Optimum MBT Ignition Advance -> calculates `dSpark` -> `eta_spark` (`etazwbm`).
- **Ford (`HDFX` / Copperhead / MG1):** `Driver Demand` (`Nm`) -> `Torque Limiters` (gear, speed, thermal, clutch) -> `Inverse Torque (Mapped Point)` -> `Desired Load` -> `ETC` & `Boost`, cross-checked by `Forward Torque (Mapped Point)` and `Torque Source` diagnostic flag (`IPC` = Independent Plausibility Checker).
- **GM Gen IV/V (`E38`/`E67`/`E92`):** `Driver Demand` -> `Peak Torque / Axle / Transmission Limiters` -> `Virtual Torque Model` (polynomial coefficients analogous to VVE) -> `Desired Airflow` -> `ETC/Boost`.
- **Hitachi / Nissan (V36/370Z/R35 GT-R):** `Target Throttle` / `Target Torque` tables coordinated with `BFS` / `Load` and `TCU` torque-cut CAN messages.

## Calibration Procedure & Dependencies
1. Always log **Torque-Intervention / Limiting-Source Channels** on OEM ECUs during every pull (e.g., Bosch `rlsol_w` vs `LDRXN`, `zwist` vs `zwsol`, `mifa`/`misol`/`mimax`; Ford `Torque Source`; GM `Torque Management Spark/ETC`).
2. **Keep Forward and Inverse Tables Synchronized:** When increasing peak load/boost above stock `KFMIOP`/`Torque` axis limits:
   - Rescale the upper Load breakpoints of `KFMIOP` (and `KFZWOP` / `KFZW`) to cover the new peak `rl`.
   - Extend `KFMIRL` smoothly so `100%` pedal requests load cleanly above `LDRXN` without hitting a flat ceiling early, while maintaining exact monotonicity (`KFMIOP(KFMIRL(T)) ~= T`).
3. Keep `KFZWOP` (MBT spark) physically realistic: do not falsely flatten `KFZWOP` to match knock-retarded `KFZW`, or the ECU will miscalculate `eta_spark`, overheat the exhaust/catalyst model, and misjudge idle/shift torque cuts!
4. Raise explicit **Engine / Gear / Axle / Transmission Torque Limiters** only within verified mechanical hardware capacity (clutches, half-shafts, transmission gears).

## Failure Modes & Safety Limits
- **Hidden Torque Intervention ("Invisible Wall"):** Raising `LDRXN`/boost target without raising `KFMIRL` or rescaling `KFMIOP` causes the ECU to silently cap `rlsol` or slam DBW closed at `5000 RPM` despite `100%` pedal.
- **Level-2 Torque Monitor Fault (`P0606` / Limp Mode):** Corrupting `KFMIOP` or breaking `KFMIRL`/`KFMIOP` consistency trips Level-2 safety monitoring under WOT, cutting throttle instantaneously!
- **Under-Reported Torque Burning Automatic/DCT Clutches:** Faking lower reported engine torque (`T_brake`) so the TCU does not limit boost causes the TCU to command insufficient hydraulic clutch line pressure for the real torque -> immediate clutch slip and transmission destruction!
