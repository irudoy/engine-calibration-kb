+++
id = "anti_lag_als_state_machine_thermal"
title = "Anti-Lag System (ALS): State Machine, Air Bypass, Retard/Cut Phasing, and Thermal Ceilings"
domain = "13-motorsport-features"
kind = "control"
profiles = ["motorsport", "si"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru"]
keywords = ["anti-lag", "ALS", "rally ALS", "cyclic idle", "jacked open throttle", "JOT", "DBW ALS", "spark retard", "exhaust combustion", "EGT limit", "turbo spool", "timeout"]
sources = ["link_pclink_help", "maxxecu_webhelp", "vems_als_docs", "motec_manuals", "emtron_manuals", "syvecs_manuals"]
updated = "2026-12-03"
summary_l0 = "Covers turbo anti-lag state machines (air bypass/DBW opening, extreme spark retard 20 to 40 deg ATDC, cyclic ignition cut, enrichment) and strict EGT, ECT, and timeout hardware limits."

[[edges]]
type = "depends_on"
target = "electronic_throttle_dbw_control"
note = "DBW throttle cracking (or dedicated mechanical bypass valve) supplies the air mass needed to sustain turbine flow on closed pedal."

[[edges]]
type = "depends_on"
target = "wastegate_feedforward_pid_boost_control"
note = "ALS coordinates wastegate duty alongside air bypass to hold target off-throttle boost without over-spinning the turbine."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "ALS commands extreme spark retard (15 to 45 deg ATDC, i.e., -15 to -45 deg BTDC) relative to verified base crank timing to shift combustion into the exhaust manifold."

[[edges]]
type = "depends_on"
target = "bov_recirc_and_fi_thermal_protection"
note = "Hard pre-turbine EGT, ECT, and time-active limits are mandatory to prevent rapid turbine wheel and exhaust-valve destruction."

[[edges]]
type = "affects"
target = "turbo_compressor_turbine_maps"
note = "Exhaust-manifold combustion sustains high turbine enthalpy and shaft speed during closed-pedal braking and cornering."

[[citations]]
source = "link_pclink_help"
section = "Anti-Lag Setup & Settings (antilag.txt, antilag_settings.txt)"
fact = "Anti-lag bypasses air past the closed throttle, retards ignition far ATDC, adds cooling enrichment, and uses alternating cylinder ignition cuts so unburned fuel combusts inside the hot exhaust manifold, creating severe EGT stress."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-motorsport-anti_lag.html (Anti-Lag State Machine & Safety Limits)"
fact = "ALS engages only when armed, TPS is closed below threshold, RPM exceeds minimum activation speed, and ECT/EGT remain inside strict temperature and max-active-time windows."

[[citations]]
source = "vems_als_docs"
section = "Anti-Lag System Technical Documentation (Air Bypass, Retard, Cut & EGT Limits)"
fact = "Continuous ALS rapidly pushes turbine inlet temperatures past 950-1050 C; mandatory EGT cutoff, coolant ceiling, and deactivation timeout protect turbochargers, exhaust valves, and manifolds."
+++

## L1: Core Invariants & Equations
- **Physical Mechanism of Rally / Motorsport ALS (Four Simultaneous Actions on Off-Throttle):**
  1. **Air Supply (Bypass):** Open DBW throttle **`15-35%`** (or open a dedicated mechanical bypass solenoid / jacked-open throttle `JOT` stop) while driver pedal `APS == 0%` so high airflow keeps spinning the turbine!
  2. **Extreme Ignition Retard:** Retard spark to **`15 to 40 deg ATDC`** (`-15 to -40 deg BTDC`, firing *after* TDC!) so the mixture produces **near-zero crankshaft torque** (preserving engine braking!) while still burning intensely as the exhaust valve opens into the exhaust manifold!
  3. **Cyclic / Rotating Ignition Cut (`30-75%` cut, NEVER Fuel Cut!):** Cuts spark on rotating cylinders while keeping fuel spraying -> unburned fuel-air charge pumps into the glowing exhaust manifold and ignites off adjacent firing pulses, exploding directly ahead of the turbine wheel to hold `0.5-1.5+ bar` positive boost off-throttle!
  4. **Thermal Enrichment (`+10-30%` fuel, `lambda ~= 0.72-0.80`):** Adds cooling fuel mass to moderate exhaust-valve and piston-crown heat flux (though note: excessive unburned fuel + air in the manifold can *increase* post-port exhaust manifold heat!).
- **Strict State-Machine Activation & Deactivation Gates:**
  - **Engage ONLY when ALL hold:** `ALS Arm Switch == ON`, `APS < 2-3%` (driver lifted off throttle), `RPM > RPM_min` (e.g., `2500-3500 RPM`, above idle!), `ECT` inside safe window (`65-98 C`), `EGT < EGT_max` (`~900-980 C`), and `Vehicle Speed > min` (optional, or use separate **Cyclic Idle** strategy at standstill).
  - **Deactivate IMMEDIATELY when ANY triggers:** `APS > 5%` (instant smooth ramp back to normal spark/cut within `50-150 ms`!), `EGT > EGT_cut`, `ECT > 102-105 C`, `Active Timer > t_max` (`typically 3-8 seconds` continuous!), or `Clutch/Neutral` override.
- **Hardware Reality Warning (No Free Lunch):** Aggressive rally ALS (`> 1.0 bar` off-throttle) requires **Inconel exhaust valves**, **Inconel/Mar-M turbine wheel**, **thick-wall tubular/cast stainless manifold**, **NO catalytic converter** (melts in seconds!), and **vac-assisted brake booster check/electric vacuum pump** (because cracking the throttle destroys intake manifold vacuum needed for power brakes!).

## Physical Principle & Equations

### 1. Severity Tiers of Anti-Lag
- **Mild / Street-Track "Soft ALS" (`DBW +10-15%`, `10 to 20 deg ATDC` / `-10 to -20 deg BTDC`, `0-25%` cut):** Holds `~0 to +0.3 bar` off-throttle; eliminates deep vacuum lag and keeps turbo spinning `~60,000+ RPM` with survivable `EGT <= 850-900 C` on OEM hardware (still requires catless exhaust!).
- **Full Rally / Competition ALS (`DBW +20-35%`, `25 to 45 deg ATDC` / `-25 to -45 deg BTDC`, `40-70%` cyclic cut):** Holds `0.8-1.5+ bar` positive boost on corner entry; delivers instant hair-trigger throttle exit at the cost of `950-1050 C` pre-turbine EGT and dramatically shortened turbo/manifold life (`500-2000 stage km` rebuild intervals).
- **Fresh-Air Bypass ALS (WRC Style):** Routes pressurized compressor air directly into the exhaust manifold ahead of the turbine via a high-temp check valve, burning residual rich exhaust outside the cylinder -> vastly lowers piston/exhaust-valve thermal load compared to in-cylinder throttle-bypass ALS!

### 2. Brake-Booster Vacuum Loss Hazard (CRITICAL SAFETY CHECK!)
Standard road/track cars use engine intake manifold vacuum (`30 kPa abs`) to power the brake servo. When ALS opens DBW to `25%` off-throttle, intake pressure rises to **`100-200 kPa abs` -> ZERO brake vacuum!** After `1-2` brake applications on corner entry, the brake pedal goes rock-hard! Always install an **electric vacuum pump**, vacuum reservoir with dual check valves, or manual/hydraulic brake booster on any ALS-equipped car!

## ECU Implementation Patterns
- **Motorsport Standalones (`Link G4X/G5`, `MoTeC M1`, `Emtron`, `MaxxECU`, `Syvecs`, `ECUMaster`, `FuelTech`):** Full `ALS State Machine` with `DBW ALS Opening Table (RPM)`, `ALS Ignition Table (RPM)`, `ALS Cut % Table (RPM)`, `ALS Fuel Enrichment Table`, `Cyclic Idle` (maintains `1500-2000 RPM` idle with `20%` DBW open via alternating ignition cuts without stalling!), and mandatory `EGT / ECT / Max-Time` lockout timers.

## Calibration Procedure & Dependencies
1. Verify hardware readiness: **no catalytic converter**, fast exposed-tip **pre-turbine Type-K EGT thermocouple**, brake-booster vacuum independence verified, and solid mechanical exhaust mounting.
2. Configure **hard safety lockouts FIRST**: `EGT Cutoff <= 920-950 C` (OEM turbine) or `<= 1000-1030 C` (Inconel/Mar-M), `ECT Cutoff <= 102 C`, `Max Continuous Active Time = 4-6 s`, `Cooldown Delay = 5-10 s`.
3. Start conservatively with **Mild ALS**: `DBW Opening = 10-12%`, `Ignition = 10 deg ATDC` (`-10 deg BTDC`), `Cut = 0-20%`, `Fuel = +10%`. Test brief `2-second` lifts from `5000 RPM` while logging `MAP`, `EGT`, `Brake Pedal Feel`, and `Engine Braking Feel` (confirm car does NOT push forward unexpectedly on corner entry!).
4. Gradually increase `DBW %`, retard (`15 -> 30 deg ATDC`, i.e., `-15 -> -30 deg BTDC`), and `Cut %` until desired off-throttle boost (`0.3-1.0 bar`) is achieved while engine braking remains natural and peak EGT stays safely below ceiling.
5. Tune smooth **Exit Ramp (`50-150 ms`)** back to normal spark/fuel when driver reapplies throttle so power comes on smoothly without violent driveline shock or tip-in knock!

## Failure Modes & Safety Limits
- **Uncontrolled Forward Push ("Runaway ALS"):** Cracking DBW too wide without enough spark retard (`e.g., 0 deg` instead of `25 deg ATDC` / `-25 deg BTDC`) generates positive engine torque while the driver's foot is OFF the gas -> car accelerates into a corner! Always verify net negative deceleration torque on every ALS test!
- **Loss of Power Brakes:** Pressing the brake twice with positive manifold pressure depletes the vacuum booster -> rock-hard pedal mid-braking zone.
- **Melted Turbine Wheel / Cracked Exhaust Valves:** Running ALS without a live pre-turbine EGT sensor cutoff or running continuous ALS longer than `5-8 s` pushes EGT past `1050-1100 C`.
- **Destroyed Catalytic Converter:** Running ALS even briefly on a cat-equipped vehicle melts the monolith into a solid blockage.
