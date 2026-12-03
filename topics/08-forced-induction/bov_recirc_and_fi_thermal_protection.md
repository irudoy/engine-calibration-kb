+++
id = "bov_recirc_and_fi_thermal_protection"
title = "Blow-Off/Recirculation Valves, Surge Mitigation, and Forced-Induction Thermal/Overspeed Protection"
domain = "08-forced-induction"
kind = "safety"
profiles = ["si", "diesel", "motorsport"]
ecu_families = ["all"]
keywords = ["BOV", "blow-off valve", "recirculation valve", "diverter valve", "compressor surge", "overboost cut", "turbo overspeed", "altitude boost", "IAT protection", "EGT protection", "EMP limit", "boost creep"]
sources = ["bosch_gasoline_mgmt", "link_pclink_help", "maxxecu_webhelp", "mxt_me7_med17_docs", "emtron_manuals", "isermann_engine_control"]
updated = "2026-12-03"
summary_l0 = "Defines BOV vs recirculation valve operation for surge protection and MAF integrity, alongside layered overboost, turbo overspeed, IAT, EGT, and EMP failsafe strategies."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Reliable MAP, Baro, IAT, and optional turbo-speed/EMP sensors drive forced-induction safety cutoffs."

[[edges]]
type = "depends_on"
target = "wastegate_feedforward_pid_boost_control"
note = "Thermal and overspeed protections act first by reducing boost target/WGDC before invoking hard cylinder cuts."

[[edges]]
type = "constrained_by"
target = "turbo_compressor_turbine_maps"
note = "Compressor surge line, choke/shaft-speed ceiling, and turbine inlet temperature define physical safety boundaries."

[[edges]]
type = "related_to"
target = "maf_alpha_n_hybrid_load"
note = "Vent-to-atmosphere BOVs downstream of a draw-through MAF sensor vent metered air and cause severe lift-off rich stalls."

[[edges]]
type = "causes_symptom"
target = "symptom_boost_oscillation_overboost"
note = "Boost leaks, stuck wastegates, or missing overboost/deviation guards cause uncontrolled creep or surge."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "Vent-to-atmosphere BOVs on draw-through MAF or soft leaking BOV springs cause lift-off rich stalls."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Turbocharger Overrun Air Recirculation Valve & Thermal Protection"
fact = "An electric or pneumatic overrun recirculation valve opens immediately on throttle closure to vent high-pressure charge air back upstream of the compressor (downstream of MAF), preventing compressor surge and shaft deceleration."

[[citations]]
source = "link_pclink_help"
section = "MAP Limit / Boost Cut & Engine Protection (IAT / ECT / Fuel Pressure)"
fact = "Progressive engine protection scales down boost target and RPM limits before invoking hard fuel/ignition cut when MAP exceeds overboost threshold or IAT/EGT/ECT breach safety ceilings."

[[citations]]
source = "mxt_me7_med17_docs"
section = "ME7/MED17 Overboost & Altitude / Component Protection"
fact = "OEM boost monitors compare actual vs target boost (positive/negative deviation) to detect stuck wastegates or popped hoses, triggering limp-home 0% WGDC and throttle cap, while altitude maps cap PR to prevent turbo overspeed."
+++

## L1: Core Invariants & Equations
- **BOV / Diverter Valve Physics (Throttle-Close Surge Prevention):**
  When the throttle snaps closed under boost, airflow drops instantly to near zero while the spinning compressor still pushes high pressure ratio -> operating point slams left across the **compressor surge line**, reversing flow violently through the wheel ("flutter/bark"), hammering thrust bearings and decelerating the shaft. A Blow-Off Valve (BOV) or Recirculation/Diverter Valve (DV) opens immediately (`P_charge - P_manifold > P_spring`, or ECU-commanded electric DV) to bleed charge pressure and keep the compressor spinning smoothly.
- **MAF vs Speed Density Valve Rule (Hard Invariant):**
  - **Draw-Through MAF System:** MUST use a **Recirculation / Diverter Valve** routing vented air back *between* the MAF sensor and the compressor inlet. A Vent-to-Atmosphere (VTA) BOV dumps already-measured air outside, causing extreme lift-off rich spikes (`lambda < 0.65`), exhaust backfires, catalyst damage, and clutch-in stalling.
  - **Speed Density / Blow-Through MAF:** Safely supports either VTA BOV or Recirculation DV.
- **Layered Forced-Induction Protection Hierarchy (Graceful -> Hard Cut):**
  1. **Layer 1 (Continuous Derate):** `Baro`, `IAT`, `ECT`, `EGT`, and `Knock` trims progressively lower `Target Boost` (`-20 to -60%`) and enrich fuel (`lambda` down `0.03-0.06`) while keeping drivability smooth.
  2. **Layer 2 (Soft Limp / Boost Drop):** Persistent positive boost deviation (`MAP > Target + 15-20 kPa` for `> 0.5-1.0 s`) or sensor fault forces `0%` WGDC (spring pressure) and caps DBW/RPM.
  3. **Layer 3 (Hard Overboost Cut):** Immediate fuel/ignition cut at **`MAP_cut = min(MAP_target_max + 20-30 kPa, MAP_sensor_max - 15 kPa)`** with `10-20 kPa` hysteresis to protect rods and pistons against popped wastegate lines.
- **Altitude Turbo Overspeed Equation:**
  `PR = P_map_abs / (P_baro - dP_filter)`
  At `2000 m` altitude (`P_baro ~= 79.5 kPa`), holding the same sea-level `250 kPa abs` MAP raises compressor `PR` from `2.47` to **`3.14`** -- pushing a closely matched turbo past its maximum shaft RPM (`choke/overspeed` destruction!). Mandatory `Baro -> Max Target Boost` derate prevents altitude overspeed.

## Physical Principle & Equations

### 1. BOV Spring Preload & Vacuum Reference Tuning
A pneumatic BOV/DV senses manifold pressure via a dedicated vacuum line connected **downstream of the throttle body**:
- Under boost (`P_charge ~= P_map`), boost pressure acts on *both* sides of the piston/diaphragm, keeping the valve sealed tightly shut by spring force.
- On throttle closure, `P_map` drops to `30 kPa` while `P_charge` remains `200+ kPa`; the `170 kPa` pressure differential easily overcomes the spring and snaps the valve open.
- **Spring Too Stiff:** Valve fails to open on part-throttle lifts -> compressor surge flutter.
- **Spring Too Soft:** Valve cracks open at idle vacuum (`-70 kPa` gauge), drawing unmetered unfiltered air into the charge pipe (or stalling a MAF car).

### 2. Thermal Envelope Limits (Gasoline vs Diesel Turbo Systems)
- **Intercooler Outlet `IAT`:** Keep street/track boosted `IAT <= 50-60 C` (pull ignition `~1 deg` per `8-10 C` above `45-50 C` and taper boost above `60-70 C`). Above `75-85 C` on pump gasoline, end-gas knock risk escalates exponentially.
- **Pre-Turbine `EGT` (Gasoline):**
  - Cast iron / OEM Ni-Resist turbine housings: `<= 900-950 C` continuous (`980 C` brief peak on modern VTG/inconel OEM designs; verify hardware spec).
  - Ceramic catalytic converters: `<= 850-900 C` substrate ceiling.
- **Pre-Turbine `EGT` (Diesel):** `<= 800-850 C` continuous (VGT nozzle vanes bind/warp above `850-880 C`).
- **Exhaust Manifold Pressure (`EMP`):** Monitor `EMP / MAP` ratio: keep `EMP <= 2.0 * MAP` (or turbine/valve-spring mechanical limit, typically `< 3.5-4.5 bar abs` on street engines) to avoid exhaust-valve float, severe residual knock, and blown manifold gaskets.

### 3. Positive vs Negative Boost Deviation Diagnostics
- **Positive Deviation (`Actual >> Target`):** Popped/melted wastegate line, seized wastegate flapper, mis-plumbed solenoid, or mechanical boost creep -> force `0%` WGDC and hard MAP cut.
- **Negative Deviation (`Actual << Target`):** Blown intercooler coupler/boost leak (turbo overspeeds dangerously trying to hit target while leaking air!), torn BOV diaphragm, or clogged catalytic converter -> **cap Max WGDC and disable boost control** (limp mode) so the ECU does not drive the turbo to `100%` duty and shatter the compressor wheel trying to fill a giant boost leak!

## ECU Implementation Patterns
- **OEM Electric Diverter Valves (Bosch MED9/MED17/MG1 `N249`):** ECU opens the electric DV proactively on throttle lift, traction cut, or gear shift (and even slightly during low-RPM surge boundary crossings) without waiting for vacuum hose lag.
- **Turbo Shaft Speed Sensor Integration (Motorsport & Modern OEM Diesel/TGDI):** Direct Hall/eddy-current speed sensor on compressor housing feeds `N_turbo` (`80,000-220,000 RPM`) into ECU; closing a high-priority ceiling limiter on `N_turbo` automatically protects against altitude overspeed AND boost-leak overspeed.
- **Standalone Multi-Condition Safety Engine (Link, MoTeC M1, Emtron, MaxxECU, FuelTech):** Allows independent programmable limits: `MAP Limit (RPM/Baro-indexed)`, `Max IAT Boost Taper`, `Max EGT Enrichment + Boost Drop`, `Max Boost Error Cut`, and `Differential Fuel Pressure Cut` (critical on boosted engines!).

## Calibration Procedure & Dependencies
1. Pressure-test the entire intake tract from turbo inlet to throttle body (`1.5-2.0 bar` static shop air) before tuning; even small coupler leaks force excessive shaft speed and corrupt MAF/WGDC maps.
2. Verify BOV/DV opens crisply on both light-boost (`0.3 bar`) and high-boost throttle lifts without compressor flutter, and stays sealed tightly at idle and WOT.
3. Configure **Overboost Cut** (`MAP Limit`) BEFORE raising boost above spring pressure, and **intentionally test it once** at a low temporary threshold (e.g., set cut at `140 kPa` and verify clean cut engagement and recovery!) so you never discover a misconfigured safety cut during a real hose failure.
4. Populate **Barometric Boost Derate**, **IAT Spark/Boost Derate**, and **Negative-Deviation Boost-Leak Guard** (cap integral windup and WGDC ceiling if boost trails target by `> 40-50 kPa` for `> 1.5 s` at WOT).

## Failure Modes & Safety Limits
- **Unprotected Boost Leak -> Turbo Overspeed Destruction:** A split intercooler hose drops MAP while closed-loop boost PID slams WGDC to `100%`, spinning the unloaded turbo far past its burst speed within seconds.
- **No Altitude Derate -> High-Elevation Turbo Failure:** Driving a sea-level calibrated car over a `2500 m` mountain pass (`P_baro = 75 kPa`) without Baro boost derate drives compressor `PR` off the right edge of the map.
- **Hard Fuel Cut Only vs Ignition Cut on Overboost:** On high-boost engines, sudden partial fuel cut without clean cylinder cut can briefly create a lean combustion event; prefer clean full-cylinder sequential cut (or fuel+spark cut with rapid recovery hysteresis) strictly inside mechanical limits.
