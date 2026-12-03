+++
id = "launch_and_rolling_launch_control"
title = "Static Launch Control (2-Step) and Rolling Launch (Boost-Building) Control"
domain = "13-motorsport-features"
kind = "control"
profiles = ["motorsport", "si"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru"]
keywords = ["launch control", "2-step", "rolling launch", "boost building", "transbrake", "clutch switch", "wheel speed", "spark retard launch", "ramp out", "staging", "drag launch"]
sources = ["motec_manuals", "link_pclink_help", "maxxecu_webhelp", "fueltech_manuals", "ecutek_manuals", "merpmod_subaru"]
updated = "2026-12-03"
summary_l0 = "Covers static 2-step launch and rolling launch control: clutch/transbrake/speed arming, retarded-spark boost building, soft/hard cut bands, and post-launch torque/boost ramp-out."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Accurate RPM and non-driven wheel speed sensors govern launch engagement, RPM hold stability, and launch-exit release."

[[edges]]
type = "depends_on"
target = "wastegate_feedforward_pid_boost_control"
note = "Launch boost targets and post-launch boost-vs-time/speed ramps hand off directly into main boost control."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Controlled spark retard (typically 0 to 20 deg ATDC, i.e., 0 to -20 deg BTDC) builds turbo spool energy on the limiter without over-revving."

[[edges]]
type = "affects"
target = "bov_recirc_and_fi_thermal_protection"
note = "Retarded-spark boost building elevates pre-turbine EGT rapidly, requiring strict launch-hold duration timeouts."

[[citations]]
source = "motec_manuals"
section = "M1 Launch Control User Guide (Arming, Boost Target, Retard, Cut & Ramp Out)"
fact = "Launch control holds engine speed at a selectable target RPM via progressive spark retard and cylinder ignition cut while vehicle speed is below threshold, transitioning smoothly via time- or slip-based ramp-out upon launch."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-motorsport-launch_control.html & settings-motorsport-rolling_launch_control.html"
fact = "Rolling launch engages via a steering-wheel button while cruising at highway speed, holding instantaneous RPM with spark retard and ignition cut while WOT builds full boost before releasing instantaneously on button lift."

[[citations]]
source = "fueltech_manuals"
section = "FT700 / FT600 Manual (2-Step, 3-Step Transbrake, Bump Box & Launch Boost Ramp)"
fact = "Drag launch integrates 3-step staging/transbrake logic, target launch boost control, and post-release boost/timing-vs-time curves to manage tire traction across the first 60 feet."
+++

## L1: Core Invariants & Equations
- **Two Launch Paradigms (Same Core Physics, Different Trigger Gates):**
  1. **Static Launch Control (`2-Step` / `3-Step`):** Armed when **`Vehicle Speed < v_min`** (`e.g., < 5-8 km/h`), **`Clutch Switch == Pressed`** (or Transbrake / Brake+Pedal on AT/DCT), and **`TPS > 50-70%`**. Holds target `Launch RPM` (`e.g., 3500-5500 RPM`) using **progressive spark retard (`0 to 20 deg ATDC`, i.e., `0 to -20 deg BTDC`)** + **rotating ignition cut** (keeping fuel active -> exhaust enthalpy spools the turbo to target `Launch Boost`, e.g., `0.4-1.2 bar`!).
  2. **Rolling Launch Control (Roll Racing / Highway Passing):** Driver holds a dedicated **Rolling Launch Button** at speed (`e.g., 60-100 km/h` in 2nd/3rd gear) and floors the pedal (`TPS > 80%`). ECU latches **current RPM** (or `RPM_latch + 100`), applies retarded spark (`5 to 20 deg ATDC`, i.e., `-5 to -20 deg BTDC`) + rotating ignition cut so the turbo spools to full target boost (`e.g., 1.2-1.8 bar`) while vehicle speed stays steady; **releasing the button** instantly restores full spark/zero cut for zero-lag acceleration!
- **Ignition Cut vs Fuel Cut on Launch (Mandatory Distinction):**
  - **Boosted Launch (Catless):** Use **Ignition Cut + Retarded Spark + Modest Fuel Enrichment (`+5-15%`)** to pump hot burning charge into the turbine and build boost rapidly! *(Never use lean fuel cut while building launch boost!)*
  - **NA / Catalyst-Equipped Launch:** Use **Fuel Cut** (or DBW torque hold + very mild spark retard `>= 0 deg BTDC`) so unburned fuel does NOT detonate inside the catalytic converter!
- **Closed-Loop Launch Boost Control (Modern Best Practice):** Instead of blindly retarding spark to `25 deg ATDC` (`-25 deg BTDC`) and over-boosting on the line (spinning tires violently!), let the ECU modulate **Launch Retard** and **Cut %** dynamically to hold an exact **Target Launch Boost** (e.g., `0.6 bar` on street tires, `1.5 bar` on drag slicks) cleanly!
- **Post-Launch Ramp-Out (Eliminates Wheelspin & Bog):** When clutch/transbrake releases (`v_veh` rises or switch releases), ramp spark and boost smoothly over **`0.3-1.5 seconds`** (or via `Time-Since-Launch` boost/timing tables) rather than slamming `100%` torque in `10 ms`!

## Physical Principle & Equations

### 1. How Retard + Cut Controls Both RPM AND Boost Simultaneously
On a stationary rev limiter (`load = 0 Nm` friction only), normal MBT spark needs barely `10%` throttle to hit `5000 RPM` -> leaving zero exhaust mass flow to spool the turbo!
- By holding **WOT (`100%` throttle)** while retarding spark to **`10 to 20 deg ATDC`** (`-10 to -20 deg BTDC`), combustion efficiency `eta_spark` drops below `0.20` -> engine makes just enough crankshaft torque to hold `5000 RPM`, while **huge air+fuel mass flow** burns straight into the exhaust manifold, spooling a big turbo to `1.0+ bar` in `1-2 seconds`!
- **Fine Balance:**
  - *More retard / less cut:* Smoother exhaust flow, higher boost, higher EGT, slightly slower RPM catch.
  - *Less retard / more ignition cut:* Sharper bangs ("2-step pops"), tighter RPM ceiling, harder shock pulses on turbine blades and valvetrain.

### 2. Why Non-Driven Wheel Speed Is Critical for Static Launch Exit
On a manual RWD/FWD car, if you exit Launch Control based purely on **driven wheel speed**, initial clutch slip can spin the driven wheels instantly to `30 km/h` while the car is still stationary -> exiting launch early and causing uncontrolled wheelspin! Use **Clutch Switch + Non-Driven Wheel Speed** (or `Latch -> Release` timer) so launch stays active until the clutch actually engages and the chassis accelerates!

## ECU Implementation Patterns
- **Standalone ECUs (`MoTeC M1`, `Link`, `MaxxECU`, `FuelTech`, `Emtron`, `Haltech`, `Syvecs`):**
  - Multi-stage **Launch RPM** (adjustable via trim pot/CAN switch for track surface grip!), **Launch Boost Target**, **Launch Retard & Fuel Trim**, **Rolling Launch** latch mode, **3-Step Transbrake + Bump Box** (pulses transbrake solenoid `10-30 ms` to creep millimeter-by-millimeter into drag staging beams!), and **Post-Launch `Time-After-Launch` Boost/Timing/Traction Ramps**.
- **OEM Race Patches (`EcuTek RaceROM`, `MerpMod`, `UpRev ARC`, `Bosch MED17/MG1`):** Integrate Launch Control and Rolling Launch directly using OEM cruise-control stalks (set launch RPM with `SET+/RES-` buttons on the steering wheel!) and clutch/brake switches.

## Calibration Procedure & Dependencies
1. Verify clean **Clutch / Brake / Transbrake / Rolling-Launch Switch** inputs and accurate **Wheel Speed Sensors** before enabling launch logic.
2. **Set Hard Safety Timeouts FIRST:** Limit max continuous launch-hold duration to **`3-5 seconds`** (or `EGT <= 900-950 C`) so a driver sitting on a `2-step` at a car meet or staged too long cannot melt the turbine wheel or exhaust valves!
3. **Static Launch Tuning:**
   - Start with `Launch RPM` modest (`3500-4000 RPM`), mild retard (`0 to 5 deg ATDC`, i.e., `0 to -5 deg BTDC`), `Soft Cut Range = 200-300 RPM`.
   - Test stationary hold briefly (`1-2 s`): verify rock-steady RPM hold (`+/-100 RPM`), check actual launch boost achieved, then add retard (`5 -> 15 deg ATDC`, i.e., `-5 -> -15 deg BTDC`) only until target launch boost builds in `~1.0-1.5 s`.
   - Dial in **Launch RPM** and **Launch Boost** on the actual tire/surface: if tires spin immediately -> lower launch boost/RPM or soften post-launch ramp; if engine bogs below turbo spool -> raise launch RPM by `300-500 RPM`.
4. **Rolling Launch Tuning:** Test at safe speed in 3rd gear (`~3500-4000 RPM`); confirm clean RPM hold (`+/-100 RPM`), smooth boost build within `1-2 s`, zero knock on button release (add `50-100 ms` gentle spark ramp-in and verify fuel stays rich `lambda <= 0.80` during hold and release!).

## Failure Modes & Safety Limits
- **Sitting on Retarded-Spark 2-Step Too Long (`> 6-10 s`):** Rapidly pushes EGT `> 1000 C`, melting turbine blades, cracking manifolds, and overheating cylinder heads/valves. Enforce hard **Max Hold Timer + EGT Lockout**!
- **Rolling Launch Knock on Button Release:** If launch hold runs lean or slams spark from `-15 deg` to `+18 deg` in `1` cycle right as full boost (`1.8 bar`) is sitting in the plenum with hot combustion chambers, cylinder 1 catches instant detonation! Keep launch hold rich (`lambda ~= 0.75-0.80`) and ramp spark back smoothly over `50-120 ms`!
- **Drivetrain Shock (Broken Axles / Differentials / Input Shafts):** Launching AWD/drag cars with high boost and a harsh clutch dump without driveline preload (`handbrake/transbrake preload`) snaps half-shafts immediately.
- **Catalyst Meltdown:** Running ignition-cut / retarded-spark launch on a catalyst-equipped street car destroys the catalytic converter rapidly.
