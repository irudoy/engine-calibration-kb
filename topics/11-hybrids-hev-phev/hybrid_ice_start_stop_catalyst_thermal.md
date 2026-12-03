+++
id = "hybrid_ice_start_stop_catalyst_thermal"
title = "Hybrid Moving ICE Start-Stop, Driveline NVH Matching, and Catalyst/Battery Thermal Control"
domain = "11-hybrids-hev-phev"
kind = "control"
profiles = ["hev"]
ecu_families = ["hev_supervisor", "all"]
keywords = ["moving start-stop", "ICE restart", "K0 clutch", "compression pulse", "catalyst light-off", "catalyst cooldown", "PHEV cold start", "battery thermal", "HV heater", "NVH"]
sources = ["bosch_fundamentals_reif", "hev_control_encyclopedia", "nrel_fastsim_docs", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Covers seamless high-speed ICE start-stop via high-power e-motors (MG1/P2 K0), compression-pulse damping, cold catalyst light-off enforcement, and battery/cabin thermal constraints."

[[edges]]
type = "depends_on"
target = "hybrid_energy_management_soc_ecms"
note = "Energy management triggers ICE start/stop transitions while thermal states override EV-only requests."

[[edges]]
type = "depends_on"
target = "cranking_ase_wue_dfco"
note = "Rapid hybrid ICE cranking relies on synchronized high-speed fuel/spark initiation with minimal flare or misfire."

[[edges]]
type = "depends_on"
target = "catalyst_egt_thermal_models"
note = "Hybrid engines cool off rapidly during EV gliding, requiring thermal models to trigger catalyst light-off and protect against cold WOT emissions."

[[edges]]
type = "related_to"
target = "transmission_esp_torque_intervention"
note = "Coordinating K0 clutch slip, traction motor torque compensation, and ICE first-fire torque eliminates launch/restart jerk."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Hybrid Vehicle Operation: Start-Stop, Slip-Start & Thermal Management"
fact = "Hybrid high-voltage motors spin the ICE past resonant body frequencies (300-600 RPM) in < 200-350 ms before first combustion, using traction-motor torque compensation to mask K0 clutch cranking drag."

[[citations]]
source = "nrel_fastsim_docs"
section = "Thermal Warm-Up & Cold-Start Engine-On Overrides in HEV/PHEV"
fact = "Catalyst warm-up, cabin heating, and cold-battery thermal constraints override normal EV-mode thresholds until minimum temperature targets are met."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Catalyst Heating Strategy & Start-Stop Emissions Control"
fact = "Stopping the ICE during extended EV driving cools the three-way catalyst below light-off (~300 C), requiring controlled low-load catalyst re-heating before permitting high-load ICE operation."
+++

## L1: Core Invariants & Equations
- **Why Hybrid Moving Start-Stop Is Fundamentally Harder Than 12V Idle Start-Stop:**
  A PHEV cruising silently at `90 km/h` in EV mode may suddenly receive a `100%` kickdown pedal request (`T_req` jumps in `50 ms`) with a **stone-cold ICE (`ECT = 10 C`)** and a **cold catalyst (`T_cat = 20 C`)**! The controller must:
  1. Spin the ICE from `0` to `1000-2000+ RPM` in **`< 250-400 ms`** with zero cabin shudder,
  2. Compensate every Nm of ICE cranking drag (`T_crank ~= 40-80 Nm` peak compression pulses) instantaneously using the traction motor so wheel acceleration never dips ("crank-drag sag"),
  3. Match `omega_ice == omega_trans` before locking the `K0` clutch (P2) or ramping combustion torque cleanly (power-split), AND
  4. Prevent full-load ICE firing until oil pressure builds and catalyst/combustion are stable!
- **Resonance-Avoidance Spin-Up Law:**
  Engine mounts resonate violently near `250-450 RPM` (the exact speed a weak 12V starter crawls through!). High-voltage `MG1` / `P0-48V` / `P2` motors blast the ICE straight through `0 -> 900-1200 RPM` in **`< 200 ms`** *before* injecting fuel/spark (and often park the crankshaft at a known angle + hold intake VVT in deep LIVC Atkinson to cut cranking compression torque by `~40%`!).
- **Mandatory Catalyst Light-Off & Re-Heat Override:**
  - Every cold ICE start (and after long EV glides where modeled `T_cat` drops below `~300-350 C`), the supervisor **locks the ICE ON** in a controlled low-load catalyst-heating state (`~1200-1500 RPM`, mild load, retarded spark `5 to 15 deg ATDC`, i.e., `-5 to -15 deg BTDC`) for `15-45 s` while the electric motor absorbs vehicle acceleration changes -- keeping emissions compliant without sluggish throttle feel!
- **Cold PHEV Kickdown Protection:** Never fire a `0 C` cold-soaked PHEV engine straight to `6000 RPM` WOT! Cap ICE max RPM/torque by `ECT` and `Oil Temp` (`e.g., max 3500-4000 RPM` until `ECT > 40 C` / oil pressure stabilized) while letting the electric motor carry peak immediate power.

## Physical Principle & Equations

### 1. Torque Compensation Equation During P2 `K0` Impulse Start
During a moving P2 start while driving in EV mode:
`T_em_cmd = T_wheel_req / i_trans + T_k0_slip_drag(t)`
- As the `K0` clutch kisses closed to crank the stationary ICE, it absorbs `T_k0_slip_drag` (`~30-60 Nm`) from the P2 electric motor shaft.
- Adding an exact feedforward `+T_k0_slip_drag` to `T_em_cmd` (requires holding **`T_em_reserve >= 60 Nm` headroom** below `P_dis_max` whenever EV mode approaches the ICE-on threshold!) cancels the cranking jerk completely before it ever reaches the wheels!
- **Reserving Start Headroom Invariant:** If the driver is allowed to use `100%` of electric motor power in EV mode with zero reserve, there is **no spare torque left** to crank the ICE when kickdown occurs -> creates an ugly momentary deceleration bog during ICE start! Always reserve `10-15%` electric torque headroom above the EV-to-HEV transition point.

### 2. Catalyst Cooldown During EV Gliding & DFCO Oxygen Saturation
During a 5-minute `70 km/h` EV cruise after highway driving, ambient airflow cools the exhaust and catalyst core rapidly toward `< 250-300 C`. Even worse, stopping the ICE with open exhaust valves or spinning it unfueled pumps raw `O2` into the three-way catalyst, saturating its oxygen storage (`OSC = 100%`) so the very first restart emits a spike of `NOx` unless the ECU runs a brief `1-2 s` rich purge (`lambda ~= 0.90-0.94`) immediately on restart!

### 3. HV Battery & Cabin Thermal Priority
- Lithium-ion cells require `~15-40 C` for full power and longevity: below `0 C`, BMS restricts regen/assist heavily and activates coolant PTC/heat-pump battery pre-heating; above `40-45 C`, chiller/active cooling activates and `P_chg`/`P_dis` derate sharply.
- In winter (`T_amb < 0 C`) on HEVs without an electric HV cabin heater, the supervisor forces ICE ON solely to keep `ECT >= 60-70 C` for windshield defrost safety!

## ECU Implementation Patterns
- **Power-Split (`THS`):** `MG1` acts as a `30+ kW` starter spinning the ICE directly to `1000+ RPM` in `~180 ms` while `MG2` applies exact opposite reaction torque (`+rho / (1 + rho)` cancellation) to the ring gear so passengers feel zero driveline disturbance.
- **P2 `K0` Clutch Start (ZF 8HP PHEV / Hyundai / VW):** Pre-fills `K0` hydraulic line to kiss-point, applies calibrated slip-torque ramp while adding feedforward torque to P2 motor, fires ICE cleanly at `~800-1000 RPM`, synchronizes speed (`|omega_ice - omega_em| < 30 RPM`), locks `K0`, and hands off torque smoothly over `200-300 ms`.
- **Active Stop-Position Control:** On ICE shutdown, the motor brakes the crankshaft gently to a quiet TDC-balanced stop angle (avoiding compression bounce rock-back) with throttle closed to prevent intake shudder.

## Calibration Procedure & Dependencies
1. Verify crank-angle quick-sync (4-edge cam wheel -> sync within `< 180 deg` crank rotation!) so fuel and spark fire on the exact target revolution after spin-up.
2. Calibrate `K0` clutch kiss-point and slip-drag feedforward (`T_k0_drag` vs `ECT`/`Oil Temp`) on `>= 100 Hz` logs: tune `T_em` feedforward timing until longitudinal vehicle acceleration (`a_x`) shows `< 0.02-0.03 g` ripple during `50 km/h` and `100 km/h` moving restarts!
3. Verify cold-start catalyst heating override (`T_cat_model` vs real thermocouple) and restart rich `OSC` purge pulse (`0.5-1.5 s`) on emissions/lambda logs.
4. Confirm cold-ICE RPM/load protection caps during cold-soaked `0 C` PHEV kickdown pulls.

## Failure Modes & Safety Limits
- **Zero EV Torque Reserve Before ICE Start:** Causes palpable deceleration sag ("rubber-band bog") right when the driver mashes the pedal to pass!
- **Cold-Soaked PHEV Oil Starvation on Sudden High-RPM Kickdown:** Firing a `-10 C` engine directly to `5500 RPM` on thick oil risks bearing scuffing -> enforce strict `ECT`/`Oil-Temp` torque and RPM ramps after cold PHEV starts.
- **Catalyst Thermal Shock / Over-Enrichment on Restart:** Repeated short `3-second` ICE bursts never reach catalyst light-off and dump raw hydrocarbons/condensation into exhaust -> enforce minimum ICE run-time (`>= 20-30 s` on cold start) once fired.
