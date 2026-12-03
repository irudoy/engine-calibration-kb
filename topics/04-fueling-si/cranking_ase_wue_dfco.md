+++
id = "cranking_ase_wue_dfco"
title = "Cranking, Afterstart Enrichment (ASE), Warm-Up Enrichment (WUE), and DFCO"
domain = "04-fueling-si"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["cranking fuel", "prime pulse", "ASE", "afterstart enrichment", "WUE", "warm-up enrichment", "DFCO", "overrun fuel cut", "decel fuel cut", "cold start", "flood clear"]
sources = ["link_pclink_help", "maxxecu_webhelp", "megamanual", "giryavets_engine_control", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Covers engine startability state transitions (Prime -> Cranking -> ASE -> WUE) across coolant temperature and Deceleration Fuel Cut-Off (DFCO) entry/exit hysteresis for smooth drivability."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Fast, reliable crank/cam sync at 150-250 RPM cranking speed is mandatory before tuning cranking fuel."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "ECT and IAT accuracy directly drive cranking, ASE, and WUE tables; TPS zero determines DFCO entry."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Low-voltage dead-time (9-11 V during starter draw) strongly impacts actual fuel delivered during cranking."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Hot steady-state idle VE and Charge Temperature Blending must be calibrated before dialing in cold WUE and ASE."

[[edges]]
type = "related_to"
target = "wall_wetting_transient_fuel"
note = "Cold-start cranking and ASE physically compensate for initial formation of the cold intake-port fuel film."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "DFCO resume RPM set too close to idle or missing resume wall-wetting prime causes clutch-in coasting stalls."

[[edges]]
type = "causes_symptom"
target = "symptom_cold_start_stall_and_flooding"
note = "Miscalibrated cranking fuel, ASE decay, or WUE across ECT causes hard starting, cylinder flooding, or 3-10 s post-start stalls."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-fuel-fuel_start_warmup_ase.html & settings-fuel-overrun_fuel_cut.html"
fact = "Cold starting progresses sequentially through Key-On Prime, Cranking enrichment (below crank-to-run RPM threshold), Afterstart Enrichment (ASE decaying over engine cycles/seconds), and Warm-Up Enrichment (WUE tapering to 0% at operating ECT)."

[[citations]]
source = "link_pclink_help"
section = "Cold Start (Pre-Crank Prime, Cranking, Post-Start, Warmup) & Overrun Fuel Cut"
fact = "Overrun fuel cut (DFCO) disables injectors during closed-throttle deceleration above an RPM/ECT threshold and smoothly re-introduces fuel with hysteresis and ignition retard ramp to avoid driveline jerk."

[[citations]]
source = "giryavets_engine_control"
section = "Starting, Afterstart & Warm-Up Fuel Film Compensation"
fact = "Because only light fuel fractions evaporate at sub-zero temperatures, cranking fuel mass must exceed stoichiometric vapor mass by 3-8x to create an ignitable vapor mixture inside the cold cylinder while wetting dry port walls."
+++

## L1: Core Invariants & Equations
- **Cold-Start Four-Stage Fueling Sequence:**
  1. **Pre-Crank Prime Pulse (KOEO, `ECT`-indexed):** Fires all injectors once before/at crank onset to pre-wet dry intake ports and purge vapor bubbles on hot restarts.
  2. **Cranking Fuel (`RPM < RPM_crank_exit`, typically `400-500 RPM`):** Uses `ECT`-indexed pulsewidth or enrichment multiplier (`+20-50%` hot; `+200-600%+` at `-20 C` gasoline; even higher on E85) while starter draw pulls `V_bat` down to `9.5-11.0 V`. Always configure **Flood Clear** (`TPS > 80-90%` during cranking = `0%` fuel) to clear flooded cylinders!
  3. **Afterstart Enrichment (`ASE`, `ECT`-indexed):** Short-term extra fuel (`~15-60%` cold, `~5-15%` hot) immediately after `RPM` crosses `RPM_crank_exit`, decaying linearly/exponentially over **`5-30 seconds` (or `50-400` engine cycles)** to bridge the transition until intake valve temperatures stabilize and wall-film reaches equilibrium.
  4. **Warm-Up Enrichment (`WUE`, `ECT`-indexed):** Sustained enrichment multiplier tapering smoothly from cold (`+20-50%` at `0 C`, `+10-20%` at `20 C`) strictly to **`0%` (multiplier `1.00`)** at normal operating thermostat temperature (`~80-85 C`).
- **One Cold Start Per Day Rule:** True cold-start (`ECT = ambient`) calibration only occurs once per full thermal soak (`8+ hours`). Log every single cold start (`RPM`, `V_bat`, `ECT`, `IAT`, `MAP`, `PW`, `ASE`, `WUE`, `Lambda`, `IAC/DBW`) so every cold start yields actionable adjustments without guessing.
- **DFCO (Deceleration / Overrun Fuel Cut-Off) Invariant:** Cuts fuel completely during closed-throttle engine braking to save fuel, cool cylinders/catalyst, and increase engine braking. Requires **strict RPM hysteresis** (`Cut RPM > Resume RPM` by `300-600 RPM`, e.g., cut above `1800 RPM`, resume at `1300-1400 RPM`) and an **activation delay (`0.5-1.5 s`)** so gear shifts do not trigger harsh driveline lash.

## Physical Principle & Equations

### 1. Cold Vaporization & Cranking Physics
Only **vaporized** fuel burns; liquid droplets do not ignite. At `-10 C`, only the lightest `~10-20%` of gasoline hydrocarbons (butane/pentane) vaporize during intake/compression, and a dry aluminum intake port absorbs a massive initial wall puddle.
- Therefore, cranking commands `3-6x` stoichiometric fuel mass so the *vaporized fraction* lands inside the ignitable window (`lambda_vapor ~= 0.7-1.2`).
- **Hot Restart (`ECT = 90-100 C`, Heat-Soaked `IAT = 55-70 C`):** Fuel vaporizes readily, but heat-soaked fuel rails can contain partial vapor pockets and high IAT leans density calculations. Hot cranking typically requires modest fuel + `5-15%` short ASE (`5-10 s`) to keep idle rock-solid after heat soak.
- **E85 / Alcohol Cold-Start Caveat:** Pure ethanol boils at `78 C` and has almost zero low-temperature volatility below `~10-15 C`. Below `10 C`, E85 requires dramatic cranking enrichment (`+50-150%` over gasoline cranking) plus higher cranking airflow and sometimes double priming pulses; below `-10 C`, winter blend (`E70` with `30%` gasoline light ends) is physically required for reliable cranking.

### 2. Separating `ASE` vs `WUE` vs `Charge Temp Blend`
A common calibration mistake is overlapping `WUE` and `Charge Temp Blend` or confusing `ASE` decay with `WUE`:
- **If engine fires cleanly, catches, then leans out and dies `3-8 seconds` later:** `ASE` magnitude is too low or `ASE` decay time is too short.
- **If engine runs stably for `20 seconds`, then runs consistently lean/rich across `ECT = 30-70 C` while warming up:** `WUE` curve needs adjustment at those exact `ECT` breakpoints.
- **If engine runs fine cold and hot when ambient is `20 C`, but goes lean on hot restarts (`IAT = 60 C`):** `Charge Temp Blend` (or hot-restart ASE) is under-compensating for heat soak.
- **Note on Wideband Readiness During Cold Start:** Wideband O2 heaters take `10-25 seconds` after key-on/start to reach `780 C` and output valid lambda! Never trust wideband numbers during the first `15 s` of a cold start; judge initial catch and early ASE by RPM flare smoothness, exhaust odor/smoke, and whether adding/removing `10%` fuel improves catch crispness.

### 3. DFCO Entry, Exit, and Driveline Smoothness
To prevent bucking/clunking in manual and automatic drivetrains:
- **Entry conditions (all must hold for `t_delay ~= 0.5-1.5 s`):** `TPS < 1-2%` (closed throttle), `RPM > RPM_cut_entry` (e.g., `1600-2000 RPM`, higher when cold `ECT < 50 C` or disable DFCO below `40-50 C`), `MAP < threshold` (e.g., `30-40 kPa`), vehicle speed `> min` (optional), clutch engaged.
- **Smooth Torque Ramp-Out / Ramp-In:** OEM and advanced standalone ECUs retard ignition (`-10 to -20 deg`) over `100-300 ms` *before* cutting fuel (reducing torque smoothly to zero so fuel cut has no jerk), cut cylinders sequentially or all at once, and upon **Resume** (`RPM < RPM_resume` or `TPS > resume_thresh`), add a small **DFCO Resume Wall-Wetting Prime** (to rebuild the intake port film that evaporated during dry overrun!) while ramping spark back smoothly.

## ECU Implementation Patterns
- **Crank-to-Run Transition:** Defined by `Cranking RPM Threshold` (typically `350-450 RPM`, set safely above starter crank speed `180-250 RPM` and below lowest catch RPM). Below threshold, the ECU runs fixed **Cranking Ignition Advance** (`5-12 deg BTDC` -- never high advance that causes starter kickback!) and `Cranking Fuel`.
- **OEM Catalyst Heating Mode:** Immediately after cold start (`ECT = 10-40 C`), OEM ECUs intentionally run elevated idle RPM (`1100-1500 RPM`), slightly lean or stoich lambda (`1.00-1.03`), and heavily retarded spark (`5 to 15 deg ATDC`, i.e., `-5 to -15 deg BTDC`, with split GDI injection) for `20-45 s` to light off the three-way catalyst rapidly. Standalone street/motorsport builds usually omit severe cat-heating retard unless emissions compliance is required.

## Calibration Procedure & Dependencies
1. Verify cranking `V_bat` dead-time (`8-11 V` cells) and confirm trigger sync locks within `1-2` crank revolutions with zero sync errors.
2. Dial in hot idle VE, idle airflow (IAC/DBW), and hot restart first (`WUE = 0%` at `>= 80 C`).
3. Set `Cranking Ignition Timing` to `8-10 deg BTDC` (verify with strobe while cranking if possible; no kickback).
4. Tune cold `Cranking` -> `ASE` -> `WUE` sequentially over morning cold starts:
   - Adjust `Cranking Fuel` so engine catches crisply within `1-2 s` without coughing (lean) or dark smoke/sluggish firing (rich).
   - Once wideband comes online (`~15-20 s`), set cold idle `WUE` target around `lambda = 0.88-0.95` at `0-20 C`, tapering cleanly to `1.00` by `70-80 C`.
   - Adjust `ASE` taper so transition from catch flare (`~1400-1600 RPM`) down into `WUE` idle shows no RPM sag or lean dip.
5. Configure DFCO after steady-state and idle are completely stable: verify clutch-in coasting from `3500 RPM` down to idle resumes fuel early enough (`>= 400-600 RPM` above idle target) that the engine never stalls!

## Failure Modes & Safety Limits
- **Excessive Cranking Advance (`> 15-20 deg BTDC`):** Causes violent starter kickback, broken starter teeth/bendix, and stalled cranking speed.
- **Flooding & Cylinder Bore Wash During Cold Tuning:** Repeated failed cold cranks dump raw gasoline into cylinders, washing oil off rings (dropping compression so the engine refuses to fire even more!) and contaminating engine oil. Use **Flood Clear** (`100% TPS`) to air out flooded cylinders, and change oil if fuel odor is strong on the dipstick.
- **DFCO Resume RPM Set Too Close to Idle:** Pushing the clutch in while coasting in DFCO allows RPM to drop faster than injectors can re-wet dry port walls -> engine stalls approaching stops. Raise `DFCO Resume RPM` (`idle + 500-700 RPM`) and enable DFCO resume prime/enrichment.
- **Overrun Pops & Bangs ("Crackle Maps") Thermal Hazard:** Disabling DFCO while retarding spark to `20 to 30 deg ATDC` (`-20 to -30 deg BTDC`) burns fuel inside the exhaust manifold and catalytic converter, rapidly melting ceramic catalysts (`> 1000 C`) and cracking turbo turbine housings. Never run exhaust crackle fuel on catalyst-equipped cars.
