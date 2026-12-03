+++
id = "regenerative_braking_torque_blending"
title = "Regenerative Braking Torque Blending, Battery Charge Limits, and Stability Integration"
domain = "11-hybrids-hev-phev"
kind = "control"
profiles = ["hev"]
ecu_families = ["hev_supervisor", "all"]
keywords = ["regenerative braking", "brake blending", "friction brake", "BMS charge limit", "ABS", "ESP", "pedal feel", "one-pedal", "fade-out speed", "series blending", "parallel blending"]
sources = ["bosch_fundamentals_reif", "hev_control_encyclopedia", "nrel_fastsim_docs", "kiencke_nielsen_acs"]
updated = "2026-12-03"
summary_l0 = "Explains series vs parallel regenerative brake blending with hydraulic friction brakes, BMS charge-power/SOC/temperature derating, low-speed fade-out, and instant ABS/ESP regen cutoff."

[[edges]]
type = "depends_on"
target = "hybrid_energy_management_soc_ecms"
note = "Battery SOC headroom and BMS charge-power limits bound maximum permissible regenerative braking torque."

[[edges]]
type = "related_to"
target = "transmission_esp_torque_intervention"
note = "ABS/ESP stability controllers coordinate instantaneous regenerative torque cutoff during wheel lockup or yaw events."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Brakes, Regenerative Braking & Brake-by-Wire Blending (iBooster / ESP hev)"
fact = "Cooperative (series) regenerative braking uses a decoupled brake-by-wire actuator to apply maximum electric motor regen first and seamlessly add hydraulic friction torque only when demand exceeds motor/BMS limits."

[[citations]]
source = "hev_control_encyclopedia"
section = "Regenerative Braking: Efficiency Limits, Low-Speed Fade-Out & Stability"
fact = "Electric motor back-EMF drops linearly to zero at low wheel speed, requiring smooth transition from regenerative torque to hydraulic friction brakes below ~5-15 km/h to hold a full stop."

[[citations]]
source = "nrel_fastsim_docs"
section = "Regenerative Braking Fraction & Battery Power Cap"
fact = "Recoverable braking energy is simultaneously bounded by motor/inverter generator torque, BMS max charge power (SOC and temperature dependent), and driven-axle tire adhesion."
+++

## L1: Core Invariants & Equations
- **Total Deceleration Torque Balance (Seamless Pedal Feel Invariant):**
  `T_brake_total(pedal) = T_regen_axle + T_friction_front + T_friction_rear`
  The driver must experience identical, smooth, monotonic deceleration for a given brake pedal travel regardless of whether `100%` comes from electric regen or `100%` comes from hydraulic pads!
- **Four Simultaneous Physical Ceilings Bounding `T_regen`:**
  `T_regen_max = min(T_motor_gen_limit(omega), P_batt_chg_max(SOC, T_batt) / (omega * eta_gen), T_axle_traction_limit(mu), T_low_speed_ramp(v_veh))`
  1. **BMS Charge Power Cap (`P_chg_max`):** Drops sharply when **`SOC > 85-95%`** (full PHEV pack right after unplugging at the top of a hill!) or **`T_batt < 0-5 C`** (cold lithium-ion plating limit) or **`T_batt > 45 C`**.
  2. **Motor / Inverter Continuous & Peak Limits:** High speed is power-limited (`T ~ P / omega`); thermal saturation tapers regen on long mountain descents.
  3. **Low-Speed Back-EMF Fade-Out (`~5-15 km/h -> 0 km/h`):** As wheel speed nears zero, motor braking torque vanishes (or consumes battery energy for active hold) -> blend smoothly from electric regen onto hydraulic friction brakes over `12 -> 4 km/h` with zero surge/release feel!
  4. **Driven-Axle Traction & Stability Limit (2WD vs AWD):** Applying heavy regen exclusively to the front or rear axle on snow/ice destabilizes brake bias (`front lockup = understeer`; `rear lockup = spin!`).
- **Hard ABS / ESP Instantaneous Override Rule:**
  The instant ABS/ESP detects wheel slip or yaw instability (`dt < 10-20 ms`), regenerative torque MUST ramp rapidly toward **`0 Nm`** (or to an ESP-commanded safe floor) while hydraulic ABS takes full 4-wheel modulation control! Slow regen inertia fighting rapid hydraulic ABS pulses destroys icy stopping distance!

## Physical Principle & Equations

### 1. Parallel vs Cooperative (Series) Brake Blending
- **Parallel Blending (Simple / Legacy):** Mechanical hydraulic brakes always apply proportional to pedal pressure; a fixed gentle electric regen simply adds on top -> wastes huge recoverable braking energy into brake heat (`~30-50%` recovery) and changes pedal feel when SOC is full.
- **Cooperative / Series Blending (Modern HEV/PHEV Standard, e.g., Bosch `iBooster + ESP hev`):** Decouples brake pedal feel via a pedal simulator; the first `0.15-0.30 g` of deceleration is delivered **`100%` by electric regen** (`0` hydraulic pressure!) and hydraulic friction pressure only blends in smoothly above `T_regen_max`, during low-speed fade-out, or during ABS events -> recovers `65-80%+` of urban kinetic energy while keeping pedal feel rock-steady!

### 2. Full-Battery Downhill Grade Strategy (Engine Braking Fallback)
When descending a long mountain pass and the HV battery reaches `SOC_max` (`P_chg_max -> 0`):
- Electric regen must drop to zero to prevent HV overcharge/fire!
- To save friction brakes from thermal fade, the hybrid supervisor automatically engages **Engine Braking (`B` Mode / Hill Descent)**: spins the unfueled ICE (`DFCO`, zero fuel injected!) using `MG1` / `P2` / transmission downshifts to dissipate kinetic energy as pumping and friction heat through the cooling system!

### 3. Brake Rotor Rust Cleaning Cycle
Because cooperative regen handles `80-90%` of gentle daily braking, cast-iron brake discs can glaze or corrode in wet/salted climates. OEM controllers periodically execute a subtle **disc-wiping cycle** (briefly substituting friction braking for regen on the first gentle stops of a drive cycle) to keep pads and rotors dry and crisp.

## ECU Implementation Patterns
- **Brake Control Unit (`EBCM / ESP hev`) <-> `HCU` <-> `MCU` CAN Loop (`5-10 ms`):**
  - `EBCM` reads brake pedal stroke/pressure, calculates `T_brake_total_req`, checks wheel-slip/ABS/yaw limits, sends `T_regen_allowed_req` to `HCU`, and receives `T_regen_actual` back every `10 ms`.
  - `EBCM` continuously drives `T_friction = T_brake_total_req - T_regen_actual` -> any sudden drop in `T_regen_actual` (e.g., hitting a bump that triggers brief ABS, or crossing `SOC = 95%`, or gear downshift in P2) is instantaneously filled by hydraulic pressure!

## Calibration Procedure & Dependencies
1. Verify accurate `HCU <-> EBCM` CAN torque scaling (`Nm` at wheel vs motor shaft across active gear ratio for P2!) and measure exact hydraulic-vs-electric latency matching (`~10-25 ms`).
2. Calibrate **Low-Speed Fade-Out Ramp (`15 -> 3 km/h`)** and **Lift-Off Coast Regen (`0.05-0.12 g` typical normal; up to `0.20-0.25 g` one-pedal mode)** while logging longitudinal deceleration `a_x` (`>= 100 Hz`): smooth monotonic `a_x` with zero "lurch" at `8 km/h`!
3. Validate **Transition Under BMS Cap**: test repeated braking starting at `SOC = 92%` and cold `T_batt = 0 C` -> confirm hydraulic friction seamlessly replaces capped regen with identical pedal force and deceleration!
4. Validate **Low-Mu (Wet/Ice) ABS Intervention**: confirm `T_regen` drops cleanly within `<= 20-30 ms` of ABS wheel-slip onset with zero rear-axle lockup or yaw pull.

## Failure Modes & Safety Limits
- **Uncompensated Regen Drop-Out on Bumps/Potholes ("Brake Loss" Sensation):** When a wheel momentarily unloads over a bump and ABS cancels regen, slow hydraulic pressure fill (`> 100 ms`) makes the car feel like the brakes briefly let go! Tune rapid hydraulic pressure pre-fill during regen-to-friction handoff.
- **P2 Downshift Torque Disturbance During Regen:** Shifting a P2 automatic transmission down a gear during heavy regen briefly interrupts electric braking torque -> EBCM must transiently fill hydraulic pressure across the `200 ms` shift so braking deceleration stays completely flat!
- **Rear-Axle Over-Regen on Low-Mu Surfaces (P4 / RWD Hybrids):** Excessive rear-axle regen without dynamic rear-slip limiting induces immediate oversteer spin during curved wet braking.
