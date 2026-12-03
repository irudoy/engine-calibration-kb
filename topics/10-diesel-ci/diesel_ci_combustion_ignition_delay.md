+++
id = "diesel_ci_combustion_ignition_delay"
title = "Compression-Ignition (Diesel) Combustion Physics, Ignition Delay, and NOx-Soot Trade-Off"
domain = "10-diesel-ci"
kind = "physics"
profiles = ["diesel"]
ecu_families = ["bosch_edc", "all"]
keywords = ["diesel combustion", "compression ignition", "ignition delay", "cetane number", "premixed burn", "diffusion burn", "dP/dTheta", "PCP", "NOx soot trade-off", "smoke limit", "lambda diesel"]
sources = ["heywood_ice_fundamentals", "mit_261_ocw", "bosch_diesel_mgmt", "isermann_engine_control", "diesel_ci_encyclopedia"]
updated = "2026-12-03"
summary_l0 = "Covers four-stage CI diesel combustion (ignition delay, premixed spike, mixing-controlled diffusion burn, late burnout), cetane chemistry, PCP/noise limits, and the NOx-soot trade-off."

[[edges]]
type = "affects"
target = "diesel_soi_duration_eoi_calibration"
note = "Ignition delay duration directly governs where Start of Injection (SOI) must be placed to phase peak pressure safely near 10-15 deg ATDC."

[[edges]]
type = "tradeoff_with"
target = "diesel_vgt_egr_dpf_scr_aftertreatment"
note = "Raising flame temperature cuts soot/smoke and BSFC but exponentially increases thermal NOx; cooled EGR reverses the trade-off."

[[edges]]
type = "related_to"
target = "otto_atkinson_miller_cycles"
note = "Diesel engines operate unthrottled at high compression ratio (15-19:1) and overall lean lambda, giving superior part-load thermal efficiency."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Ch. 10: Combustion in Compression-Ignition Engines (Sec. 10.2-10.6)"
fact = "CI combustion progresses through ignition delay (physical atomization + chemical autoignition), rapid premixed burn spike, mixing-controlled diffusion combustion, and late soot oxidation tail."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Diesel Combustion Process, Ignition Delay & Pollutant Formation"
fact = "High local flame temperature (> 2000 K) with excess oxygen forms thermal NOx (Zeldovich mechanism), while locally rich spray cores (lambda_local < 0.6) form soot particulates unless oxidized during late expansion."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 15-16: CI Engine Combustion & Emissions"
fact = "Diesel torque is controlled purely by injected fuel quantity (IQ) across overall lean mixtures (lambda ~ 6.0 at idle down to ~1.15-1.25 smoke limit at full load), eliminating throttle pumping losses."
+++

## L1: Core Invariants & Equations
- **Unthrottled Quality-Governed Load Control (Opposite of SI!):**
  A diesel engine does NOT throttle intake air to control torque! Air mass stays high across all loads, and **Injected Fuel Quantity (`IQ`, `mg/stroke`)** directly controls torque:
  - Idle: overall `lambda ~= 4.0-8.0` (`AFR ~= 60-115:1`).
  - Part load: `lambda ~= 1.6-3.0`.
  - Full-load **Smoke Limit**: practical minimum `lambda ~= 1.15-1.25` (`AFR ~= 16.5-18.0:1`, where diesel `AFR_stoich ~= 14.5:1`). Below `lambda ~= 1.10-1.15`, locally rich spray pockets cannot find oxygen before exhaust opening -> dense **black smoke (soot)** and skyrocketing **EGT**!
- **Four Stages of CI Combustion:**
  1. **Ignition Delay (`tau_id`, physical breakup/vaporization + chemical autoignition):**
     `tau_id [ms] = A * P^(-n) * exp(E_a / (R_u * T_cyl))`
     Shortened by higher **Cetane Number** (`50-55` Euro diesel vs `40-45` US diesel -> *opposite* of gasoline Octane!), higher compression temp/pressure, higher rail pressure (finer droplets), and **pilot injection** (pre-heats cylinder before main injection).
  2. **Premixed Combustion Phase:** All fuel mixed during `tau_id` autoignites almost simultaneously -> sharp pressure-rise spike (`dP/dTheta`, source of characteristic "diesel knock/clatter" and peak NOx!).
  3. **Mixing-Controlled (Diffusion) Burn:** Remaining fuel burns as fast as fuel vapor mixes with entrained air around the spray plume -> governs peak torque and soot formation.
  4. **Late Combustion / Soot Oxidation Tail:** Continues into expansion stroke; late End of Injection (`EOI > 25-35 deg ATDC`) dumps unexpanded heat straight into the exhaust manifold -> runaway **EGT** and high `BSFC`!
- **Diesel Mechanical & Thermal Ceilings:**
  - **Peak Cylinder Pressure (`PCP`):** Typically `150-200 bar` (passenger CRDI); advancing `SOI` raises `PCP` steeply!
  - **Max Pressure Rise Rate (`dP/dTheta`):** Keep `<= 8-12 bar/deg` for NVH and bearing life.
  - **Pre-Turbine `EGT`:** Keep `<= 800-850 C` continuous (VGT nozzle vanes warp/stick above `~860-900 C`).

## Physical Principle & Equations

### 1. Why Higher Cetane = Quieter, Easier Starting (Opposite of Gasoline Octane)
- Gasoline SI needs **high autoignition resistance** (high Octane) so end-gas does NOT self-ignite before the spark flame arrives.
- Diesel CI needs **fast, predictable autoignition** (high Cetane) so injected spray ignites quickly (`tau_id` short -> small premixed mass -> low `dP/dTheta` combustion noise -> zero cold-start white smoke!).
- Running low-cetane fuel (`CN ~ 40`) on a tune calibrated for European `CN 55` lengthens `tau_id`, turning smooth diffusion burn into a violent premixed pressure-rise hammer (`dP/dTheta > 15 bar/deg`).

### 2. The Fundamental NOx vs Soot (Particulate) Trade-Off
In a diesel spray plume, combustion occurs across a wide spectrum of local equivalence ratios (`phi_local`):
- **Soot forms** in rich core zones (`phi_local > 2.0`, `T ~= 1600-2200 K`).
- **Thermal `NOx` forms** in near-stoichiometric outer flame sheaths (`phi_local ~= 0.9-1.1`, `T > 2100 K`).
- Advancing `SOI` raises peak temperature/pressure -> **less soot, better fuel economy, MUCH higher `NOx` and `PCP`**.
- Adding **cooled EGR** lowers oxygen concentration and peak flame temp -> **slashes `NOx` by 50-80%**, but increases soot if EGR is excessive (`lambda` falls too close to smoke limit).
- Raising **CRDI rail pressure** (`1600-2500 bar`) improves spray atomization and air entrainment -> **simultaneously reduces soot** and shortens injection duration (`EOI` earlier -> lower EGT), allowing more cooled EGR or cleaner high-power tuning!

### 3. Quick Diesel Torque / Power Sanity Check
From `BSFC ~= 200-230 g/(kW*h)` at clean full load (`lambda >= 1.18`):
- Total fuel mass rate: `m_dot_fuel [g/s] = IQ [mg/str] * (RPM / 120) * N_cyl / 1000`
- Rough flywheel power estimate: `P [kW] ~= (m_dot_fuel [g/s] * 3600) / BSFC`
- Example: 4-cyl TDI at `4000 RPM` injecting `70 mg/str` -> `m_dot_fuel = 9.33 g/s` -> `~150-165 kW` (`~200-220 hp`). If actual dyno power is far below this for a given `IQ`, check late `EOI`, excessive smoke (`lambda < 1.10`), clogged DPF, or boost leak!

## ECU Implementation Patterns
- **OEM CRDI ECUs (Bosch EDC15/16/17/MD1, Denso, Delphi, Siemens/Continental SID):** Model combustion via `IQ [mg/str]` (or `mm^3/str`, density `~0.835-0.845 g/cc`), scheduling `Pilot 1/2` (cuts `tau_id` and noise), `Main` (torque), and `Post 1/2` (soot oxidation or DPF regeneration heat) dynamically across `RPM`, `IQ`, `ECT`, and `Baro`.
- **In-Cylinder Glow-Plug Pressure Sensors (Beru PSG on modern Euro 6 EDC17/MD1):** Close the loop directly on `MFB50` and `PCP` cycle-by-cycle to compensate for injector aging and fuel cetane variations (`CN 40-55`).

## Calibration Procedure & Dependencies
1. Always log `IQ (mg/str)`, `MAF`, `MAP Target/Actual`, `Lambda (wideband)`, `Rail Pressure Target/Actual`, `SOI`, `Duration`, calculated `EOI`, and `Pre-Turbine EGT` together on every diesel pull.
2. Verify minimum full-load `lambda >= 1.15-1.20` (clean exhaust, zero visible black smoke!) before chasing peak power; adding unburned fuel below `lambda = 1.10` adds minimal torque while skyrocketing EGT and clogging DPF/VGT vanes.
3. Balance `Rail Pressure`, `SOI`, and `Duration` so combustion finishes cleanly (`EOI <= 20-28 deg ATDC` at WOT) without exceeding `PCP` or `dP/dTheta` limits.

## Failure Modes & Safety Limits
- **Running `lambda < 1.05-1.10` ("Rolling Coal"):** Produces massive soot, extreme pre-turbine EGT (`> 900 C`), warped VGT vanes, melted pistons, and rapid DPF plugging.
- **Over-Advanced `SOI` Under High Boost:** Drives `PCP > 200-220 bar` -> lifted cylinder heads, blown head gaskets, bent connecting rods, and cracked piston crowns.
- **Cold-Start White Smoke:** Low compression or failing glow plugs lengthen `tau_id` past TDC so vaporized fuel fails to autoignite and exits as unburned white diesel mist.
