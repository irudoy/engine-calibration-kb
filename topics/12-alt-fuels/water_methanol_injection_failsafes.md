+++
id = "water_methanol_injection_failsafes"
title = "Water-Methanol Injection (WMI): Mix Ratios, Nozzle Physics, and Mandatory Failsafe Integration"
domain = "12-alt-fuels"
kind = "safety"
profiles = ["alt-fuel", "si", "diesel", "motorsport"]
ecu_families = ["all"]
keywords = ["water methanol injection", "WMI", "meth kit", "50/50", "water injection", "charge cooling", "IAT drop", "flow sensor", "failsafe", "boost cut", "map switch", "hydrolock", "check valve"]
sources = ["alt_fuels_encyclopedia", "maxxecu_webhelp", "link_pclink_help", "emtron_manuals", "heywood_ice_fundamentals"]
updated = "2026-12-03"
summary_l0 = "Covers water-methanol injection ratios (50/50 vs 100% water/meth), charge cooling vs fueling offset, nozzle atomization, and non-negotiable flow-sensor ECU failsafes to prevent instant detonation on pump failure."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "MAP/MAF load tracking and post-nozzle IAT behavior govern WMI activation and thermal monitoring."

[[edges]]
type = "depends_on"
target = "wastegate_feedforward_pid_boost_control"
note = "WMI failsafe must immediately drop boost target to safe pump-gas levels upon any flow loss."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Extra spark advance gained from WMI must live in a dedicated WMI-active trim table that drops instantaneously to 0 deg if WMI flow fails."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Water's massive 2260 kJ/kg latent heat and steam inert dilution suppress end-gas autoignition and lower peak cylinder temperatures."

[[edges]]
type = "affects"
target = "steady_state_lambda_targeting"
note = "Methanol in a WMI mix contributes real combustible fuel mass (~10-25% of WOT fuel), shifting delivered lambda richly unless accounted for."

[[citations]]
source = "maxxecu_webhelp"
section = "output_functions-water_methanol_injection.html (Water/Methanol Injection Control & Failsafes)"
fact = "ECU-controlled WMI maps PWM solenoid/pump duty across RPM and MAP, applying optional ignition/boost trim ONLY when verified flow/pressure confirms active injection and immediately triggering boost/spark failsafe on fault."

[[citations]]
source = "alt_fuels_encyclopedia"
section = "Water Injection (Engine) Technical Overview"
fact = "Liquid water absorbs ~2260 kJ/kg during vaporization (~6.5x gasoline) and expands as inert steam inside the cylinder, suppressing knock and lowering NOx and EGT without displacing charge air when finely atomized."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Charge Dilution & Evaporative Knock Suppression"
fact = "In-cylinder vaporization of water/alcohol droplets reduces unburned end-gas temperature exponentially slowing Livengood-Wu autoignition kinetics, permitting higher boost or spark advance."
+++

## L1: Core Invariants & Equations
- **The Non-Negotiable WMI Safety Law (Never Tune "Meth-Dependent" Without Hard ECU Failsafe!):**
  If a calibration adds `+4-8 deg` of spark, `+0.4 bar` of boost, OR leans out primary injectors relying on methanol's fuel contribution, **a single blown pump fuse, empty tank, clogged nozzle, or popped hose kills the engine in `< 0.5 seconds`!**
  Therefore, **EVERY WMI-dependent calibration MUST wire a real-time Flow Sensor / Pressure Failsafe directly into the ECU** so that within **`< 100-200 ms`** of flow dropping outside expected target band (`Flow_actual < Flow_min(duty)` or `Low Tank` or `Broken Line / Over-Flow`):
  1. Immediately remove all WMI **Ignition Advance Trim** (`-> 0 deg` safe pump-gas spark),
  2. Immediately force **Wastegate Boost Target -> Safe Pump-Gas / Spring Level (`0%` WGDC)**, AND
  3. Restore **Primary Fuel Trim** (if methanol was offsetting primary fuel) or invoke safe RPM/load cut!
- **Mixture Ratio Physics (Water vs Methanol Trade-Off):**
  - **Pure Water (`100% H2O`):** Maximum latent heat (`2260 kJ/kg`!), zero fire hazard, **zero fueling disturbance** (does NOT alter lambda or risk lean-out if pump fails!), strongest EGT and in-cylinder knock suppression. Freezes at `0 C`, evaporates slower in intake piping.
  - **`50/50` Water/Methanol (By Volume or Weight -- Street/Track Gold Standard):** Combines huge evaporative cooling (`~1650-1750 kJ/kg`), freeze protection (`~-40 C`), faster pre-throttle atomization, modest octane/fueling boost, and **non-flammable** liquid handling (`<= 50%` vol methanol).
  - **`70/30` to `100%` Methanol:** Acts primarily as an auxiliary **octane + chemical fuel injector** (flammable, requires strict primary-fuel + flow-sensor integration, higher fire risk in trunk/engine bay tanks!).
- **Recommended WMI Total Flow Sizing (Gasoline SI):**
  Typical WMI flow rate = **`~10-20%` of primary fuel flow at peak power** (e.g., for `500 hp` gasoline using `~2500 cc/min` fuel, WMI total nozzle flow `~300-500 cc/min` at `10-15 bar` WMI pump pressure). Exceeding `~25-30%` water-to-fuel ratio begins quenching flame speed and losing torque!
- **Mandatory Mechanical Anti-Siphon Solenoid:** Always install a **fast-acting 12V shutoff solenoid** (or high-crack-pressure check valve `>= 1.5-2.0 bar`) right before the nozzle so engine vacuum at idle/decel can NEVER siphon fluid out of the tank into the intake manifold (**instant catastrophic hydrolock!**).

## Physical Principle & Equations

### 1. Nozzle Placement Trade-Off (Pre-Throttle vs Direct-Port)
- **Single/Dual Nozzle Post-Intercooler, Pre-Throttle (`15-30 cm` upstream of throttle plate):**
  - *Pros:* Simple plumbing, maximum residence time for droplets to evaporate and cool charge air (`IAT` drops `20-50 C`!).
  - *Cons:* Uneven cylinder-to-cylinder distribution on curved plenums (wet droplets centrifuge to outer runners -> some cylinders get rich/wet while inner cylinders get lean/dry!), and droplets can pool on a closed throttle blade or wet an IAT sensor directly (causing fake `-20 C` readings!).
  - *Rule:* Never inject WMI **upstream of a MAF sensor** or **upstream of an intercooler** (droplets pool inside the intercooler end tanks -> hydrolock hazard!).
- **Direct-Port Multi-Nozzle (One Micro-Nozzle Per Intake Runner):**
  - *Pros:* Equal cylinder-to-cylinder distribution, zero plenum pooling, ideal for high-boost (`> 2.0 bar`) or methanol-dependent builds.
  - *Cons:* Complex plumbing, requires fast PWM distribution solenoid + flow sensor + anti-siphon check valves per port.

### 2. Why Relying on `IAT` Sensor Drop as a "Failsafe" Is Flawed
Some tuners mount the `IAT` sensor directly downstream of the WMI nozzle and rely on `IAT` rising to pull spark when WMI fails. **Danger:**
1. Liquid droplets splashing directly onto the thermistor bead cause erratic wet-bulb readings (`-10 C` fake drops) that corrupt Speed Density air-density math!
2. Even open-element thermistors have a **`1-3 second` thermal lag** -- far too slow to prevent detonation during a `2.0 bar` pull when a WMI pump dies!
Use a **real inline turbine/hall flow sensor** (`< 100 ms` detection of BOTH clogged nozzle/dead pump AND burst line!) for the ECU failsafe, and mount `IAT` where it measures true vaporized charge temperature without direct liquid impingement.

### 3. Diesel WMI Application
On diesel engines, pure water or light water-methanol (`20-30%` meth max -- NEVER high methanol %!) dramatically lowers pre-turbine EGT (`-100 to -150 C`) and NOx under heavy towing or competition loads. Warning: excessive methanol in a compression-ignition diesel autoignites **early during compression** before main diesel SOI, causing violent pre-ignition knock (`PCP` spikes) and shattered pistons! Keep diesel WMI `>= 70-80%` water and activate only above `~1.0+ bar` boost!

## ECU Implementation Patterns
- **Direct ECU Control (Preferred Over Standalone External WMI Box):** Modern standalones (`Link`, `MaxxECU`, `MoTeC M1`, `Emtron`, `Haltech`, `ECUMaster`) drive the WMI pump + fast PWM shutoff solenoid directly from a `RPM x MAP` duty table, read the WMI Flow Sensor & Level Switch natively, and gate a dedicated **`WMI Active` overlay** (`+Spark`, `+Boost`, `-Primary Fuel` if used) strictly on `Flow_within_bounds == TRUE`!
- **OEM ECU + External WMI Controller (`Aquamist`, `Snow`, `AEM`):** Wire the WMI controller's failsafe output relay directly into an ECU digital input (e.g., EcuTek RaceROM Map Switch / Flex input, or boost solenoid ground interrupt so failsafe physically cuts power to the wastegate solenoid -> drops instantly to spring pressure!).

## Calibration Procedure & Dependencies
1. Calibrate the engine **100% cleanly and safely on pure pump fuel (WMI OFF)** first -- this becomes your rock-solid **Failsafe Base Map**!
2. Bench-test WMI pump pressure (`10-15 bar`), spray cone atomization (fine fog mist, zero dripping stream!), shutoff solenoid seal (zero drip under vacuum), and flow sensor calibration (`cc/min` vs frequency/voltage).
3. Activate WMI progressively with load/boost (`e.g., start at 130-150 kPa MAP`, ramp to `100%` by peak boost; never spray at idle/light cruise!).
4. Log WMI-ON pulls: measure exact lambda enrichment from the methanol fraction (trim primary fuel conservatively only if desired -- keeping base gasoline fueling rich enough to survive a `200 ms` failsafe transition!) and add **WMI-Active Spark/Boost Trim** cautiously on the dyno.
5. **Mandatory Live Failsafe Test:** With engine under moderate boost on the dyno, intentionally trigger the WMI fault (unplug pump or simulate low flow) and verify on `>= 50 Hz` logs that spark trim zeroes and boost drops cleanly within `< 150-200 ms` with **zero knock events**!

## Failure Modes & Safety Limits
- **Hydrolock From Missing Anti-Siphon Solenoid:** Engine vacuum sucks WMI tank fluid overnight or during coasting into cylinders -> bent connecting rods on next crank!
- **Detonation From Unmonitored Clogged Nozzle / Empty Tank:** Relying on WMI for `+6 deg` spark or `+0.5 bar` boost without an instant flow-sensor ECU failsafe destroys pistons on the very first pass the tank runs dry.
- **Popped Hose Fooling Pressure-Only Switches:** A split WMI line after the pump can still spin the pump happily (and pressure switch may or may not catch small leaks); a **Flow Sensor measuring BOTH min AND max flow bounds** catches clogged nozzles (low flow) AND burst hoses (excessive flow)!
