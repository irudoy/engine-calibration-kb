+++
id = "steady_state_lambda_targeting"
title = "Steady-State Lambda Targeting, Component Protection, and Per-Cylinder Trim"
domain = "04-fueling-si"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["target lambda", "AFR", "stoichiometric", "WOT enrichment", "LAMFA", "KFLBTS", "component protection", "EGT enrichment", "per-cylinder fuel trim", "LBT", "lean burn"]
sources = ["banish_engine_mgmt", "link_pclink_help", "motec_manuals", "emtron_manuals", "bosch_funktionsrahmen", "mxt_me7_med17_docs", "maxxecu_webhelp"]
updated = "2026-12-03"
summary_l0 = "Establishes physics-based steady-state lambda targets across idle, stoichiometric cruise, NA/boosted WOT, EGT component protection, and per-cylinder fueling trim."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Commanded target lambda only delivers actual desired mixture when the airflow model accurately predicts cylinder air mass."

[[edges]]
type = "depends_on"
target = "maf_alpha_n_hybrid_load"
note = "MAF-based ECUs depend on an accurate MAF transfer curve to hit commanded target lambda."

[[edges]]
type = "depends_on"
target = "lambda_o2_egt_knock_flex_sensors"
note = "Accurate wideband O2 (and EGT sensors for thermal protection) are required to verify and bound lambda targets."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Injectors must accurately translate target fuel mass into pulse width without biasing lambda error."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Mixture lambda shifts laminar flame speed and required MBT spark advance."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Controlled fuel enrichment under high load provides latent heat charge cooling and lowers burned-gas temperatures to expand knock and EGT margins."

[[citations]]
source = "bosch_funktionsrahmen"
section = "LAMKO / LAMFA / LAMBTS (Lambda Coordination & Component Protection, VAG MED9.1)"
fact = "Bosch Motronic arbitrates multiple lambda requests (driver request LAMFA, component protection LAMBTS/KFLBTS, catalytic heating, knock enrichment) by selecting the richest (minimum lambda) safe target."

[[citations]]
source = "motec_manuals"
section = "GPRP Pro Setup and Tuning Guide (Fuel Mixture Aim & Cylinder Trim)"
fact = "Target lambda tables are defined in lambda (fuel-agnostic), with typical NA full-load targets near 0.85-0.88 and boosted gasoline targets tapering from 0.82 down to 0.75-0.78 as boost and EGT rise."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-fuel-egt_correction.html & settings-fuel-cylinder_adjustment.html"
fact = "Individual cylinder fuel trims correct runner-to-runner airflow variation measured via individual EGT or per-cylinder wideband probes, while EGT fuel enrichment adds safety margin above thermal thresholds."
+++

## L1: Core Invariants & Equations
- **Always Calibrate in Lambda (`lambda`), Never Fuel-Specific AFR:**
  `lambda = AFR_actual / AFR_stoich = 1 / phi`
  `m_fuel = m_air / (AFR_stoich * lambda_target)`
  Using `lambda` makes target maps physically consistent across E0 (`14.7`), E10 (`14.1`), E85 (`9.8`), and LPG (`15.5`).
- **Typical Physics-Based Steady-State Target Lambda Envelopes (Gasoline SI):**
  - **Idle & Catalyst-Equipped Cruise:** `lambda = 1.00` (mandatory narrow window `+/-0.005` around stoich for 3-way catalyst conversion of `CO`, `HC`, and `NOx`).
  - **Non-Catalyst Lean Cruise (if stable, `COV_IMEP < 3-5%`):** `lambda = 1.03-1.10` (lowers fuel consumption and pumping work; raises `NOx` peak near `lambda ~= 1.05-1.10` and requires extra spark advance).
  - **NA Full Load (WOT, Best Power / LBT):** `lambda = 0.85-0.90` (gasoline peaks in flame speed and indicated torque near `lambda ~= 0.86-0.88`).
  - **Turbocharged / Supercharged Moderate Boost (`0.5-1.2 bar`):** `lambda = 0.78-0.84` (extra fuel provides evaporative charge cooling, lowers peak burned-gas temp, slows end-gas knock chemistry, and protects exhaust valves/turbine).
  - **High Boost / Sustained Track Load (`> 1.3-2.0 bar` on Pump Gasoline):** `lambda = 0.74-0.80`, supplemented by active **EGT/Component-Protection Enrichment**.
  - **E85 / High-Ethanol Boosted WOT:** Because ethanol has `~2.4x` higher latent heat of vaporization and much higher octane, optimal power and thermal control occur slightly leaner in lambda than gasoline (`lambda ~= 0.80-0.86` at moderate-to-high boost; richer `0.76-0.80` only at extreme cylinder pressure/heat).
- **Rich-Side Diminishing Returns & Bore-Wash Ceiling:** Below `lambda ~= 0.70-0.72` on gasoline (or `~0.68` on E85), flame speed slows sharply, torque drops, carbon fouling and rich misfire begin, and excess liquid fuel washes lubricating oil off cylinder walls (accelerated ring/bore wear and crankcase oil dilution).
- **Arbitration Principle (OEM & Motorsport):** When multiple lambda targets compete (base table, driver demand, EGT protection, knock enrichment, IAT enrichment), the ECU must select the **richest (minimum `lambda`)** request under high load.

## Physical Principle & Equations

### 1. Why Peak Torque Occurs Rich of Stoichiometry (`lambda ~= 0.86-0.88`)
At `lambda = 1.00`, incomplete microscopic mixing leaves pockets of excess oxygen and fuel, while high combustion temperatures dissociate `CO2` and `H2O` back into `CO`, `O2`, `H2`, and `OH`. Enriching to `lambda ~= 0.86-0.88` ensures virtually every oxygen molecule finds fuel, increases total product moles (raising expansion pressure), maximizes laminar flame speed `S_L`, and cools the intake charge slightly via extra fuel vaporization. Because `S_L` falls off on *both* sides of `lambda ~= 0.86-0.90`, leaning an overly rich high-RPM map (e.g. `0.78 -> 0.82-0.86`) speeds up combustion and reduces fuel cooling at the same time -- always re-verify MBT and knock-limited spark advance downward/on-dyno rather than adding advance blindly.

### 2. Thermal Cooling Effect of Enrichment (EGT & Knock)
Every `0.05` decrease in `lambda` below `0.90` on gasoline reduces peak burned-gas temperature and pre-turbine EGT by roughly `40-70 C` via two mechanisms:
1. Higher heat capacity of unburned/partially oxidized fuel molecules (`CO`, `H2`, `HC`) absorbing combustion enthalpy.
2. Increased latent heat of vaporization cooling the incoming charge (`dT_evap`).
However, if combustion is severely retarded (`MFB50 > 25 deg ATDC`) or misfiring, excess fuel can burn inside the exhaust manifold/catalytic converter, driving **catalyst temperature up** even while cylinder temperature drops!

### 3. Per-Cylinder Airflow & Fueling Imbalance
Intake plenum acoustics, runner geometry, and firing-order scavenging waves rarely distribute air equally across all cylinders (`+/-3-8%` spread is common on factory cast manifolds, up to `10-15%` on modified plenums). A single collector wideband O2 reads only the **average** across all cylinders:
- If Cylinder 3 receives `+6%` more air than average while the collector reads `lambda = 0.82`, Cylinder 3 actually runs at `lambda = 0.87` -- becoming the first cylinder to knock or burn an exhaust valve.
- **Individual Cylinder Fuel Trims** (calibrated via per-cylinder EGTs, per-cylinder widebands, or spark-plug reading + individual knock counts) equalize cylinder lambdas so the whole engine is no longer held back by its single leanest/hottest cylinder.

## ECU Implementation Patterns
- **Bosch Motronic (`LAMFA`, `KFLBTS`, `TABGSS`):**
  - `LAMFA`: driver-requested enrichment vs RPM and requested torque/pedal (often delayed or disabled on modern EU6 calibrations until catalyst/turbine temp approaches limits).
  - `KFLBTS` (Component Protection / Bauteileschutz): activates automatically when modeled exhaust/catalyst temperature (`tabgm` / `tcat`) exceeds threshold (`TABGSS`, typically `~850-920 C`), blending toward rich protection lambda (`0.72-0.78`) scaled by `KFFDLBTS` (extra enrichment proportional to knock retard).
- **Standalone ECUs (Link, MoTeC M1, Emtron, MaxxECU, Haltech, FuelTech):**
  - Primary 3D `Target Lambda (RPM x Load)` table + additive/multiplicative trims for `ECT`, `IAT`, `EGT`, `Knock`, and `Flex-Fuel` (e.g., interpolating between Gasoline Target Lambda and E85 Target Lambda).
  - Dedicated `Individual Cylinder Fuel Trim` 2D/3D tables (`+/-10-15%` typical authority).
- **Hitachi / Nissan & Denso / Subaru:** Store `Open-Loop Target AFR/Lambda` maps plus `Minimum/Safety Enrichment` ceilings and `Open-Loop Delay` timers (which calibrators shorten or zero for responsive boosted WOT transitions).

## Calibration Procedure & Dependencies
1. Define clean, monotonic `Target Lambda` transitions from cruise (`1.00`) into load (`0.95 -> 0.88 -> 0.82 -> 0.78`) -- avoid cliff-edge steps in the table that cause abrupt torque/lambda shocks at part-throttle highway passing.
2. On OEM ECUs with Open-Loop enrichment delays (e.g., Subaru CL-to-OL delay or Bosch `TLAFA` delay), remove excessive delays on boosted tunes so the engine enriches promptly as boost builds.
3. Verify `EGT / Component Protection` triggers during sustained high-gear pulls (`4th/5th gear` or simulated track laps): confirm modeled or measured EGT stays safely under component limits (`<= 900-950 C` pre-turbine gasoline; `<= 850 C` close-coupled ceramic catalyst).
4. When calibrating per-cylinder trims on a dyno: use matched per-cylinder widebands first (gold standard), or steady-state per-cylinder EGTs (note: slight EGT spread of `20-40 C` can reflect unequal exhaust runner heat transfer or cooling jacket flow, not only lambda -- verify with spark plugs and per-cylinder knock).

## Failure Modes & Safety Limits
- **Running `lambda = 1.00` Under Sustained Boost (OEM Emissions Strategy Pushed Beyond Stock Power):** Many factory TGDI ECUs hold `lambda = 1.00` to moderate/high load for WLTP/emissions compliance relying on stock low boost and high-temp turbine alloys. Raising boost without enriching `Target Lambda` rapidly melts pistons, exhaust valves, and catalytic converters.
- **Over-Enriching to Mask Knock (`lambda < 0.70`):** Causes rich misfire (which reads *lean* on wideband O2, tempting the tuner to add even more fuel!), washes oil off cylinder walls, dilutes crankcase oil with gasoline, and destroys rod/main bearings.
- **Ignoring Per-Cylinder Outliers:** Trusting a single collector wideband while one cylinder shows persistent knock or `+80-100 C` higher EGT leads to isolated piston failure on that cylinder.
