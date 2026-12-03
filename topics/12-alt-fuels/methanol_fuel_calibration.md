+++
id = "methanol_fuel_calibration"
title = "Pure Methanol (M100) Fuel Calibration: Extreme Latent Heat, Fuel Volume, and Safety"
domain = "12-alt-fuels"
kind = "fuel"
profiles = ["alt-fuel", "motorsport"]
ecu_families = ["standalone", "all"]
keywords = ["methanol", "M100", "CH3OH", "stoichiometry 6.45", "latent heat", "charge cooling", "methanol lambda", "mechanical fuel pump", "oil dilution", "corrosion", "invisible flame", "Alcohol-O2"]
sources = ["alt_fuels_encyclopedia", "fueltech_manuals", "injector_dynamics_library", "link_pclink_help", "heywood_ice_fundamentals"]
updated = "2026-12-03"
summary_l0 = "Covers pure methanol (M100) stoichiometry (6.45), massive 1100 kJ/kg latent heat cooling, 2.2-2.5x fuel flow sizing, rich torque-curve width, crankcase dilution, and corrosion/fire safety."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "M100 demands ~2.2-2.5x gasoline fuel mass flow, typically requiring staged dual-rail injectors or mechanical pumps with strict flow characterization."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Always calibrate M100 in lambda (wideband native); M100 delivers strong torque across a wide rich lambda window (0.65-0.80) for extreme cooling."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Very high octane (~109+ RON) and charge cooling let boosted M100 engines reach true MBT; dyno torque verification is mandatory to avoid over-advance."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Methanol's ~1100 kJ/kg latent heat of vaporization (~3x gasoline) plus 2.3x injected mass produces massive charge cooling, often eliminating the need for an intercooler in drag racing."

[[citations]]
source = "alt_fuels_encyclopedia"
section = "Methanol Fuel Technical Properties & Combustion Behavior"
fact = "Pure methanol (CH3OH) has stoichiometric AFR 6.45:1, LHV ~19.9 MJ/kg, density ~0.792 g/cc, and latent heat of vaporization ~1100 kJ/kg (~3.1x gasoline), yielding > 6x total evaporative cooling energy per unit of air mass."

[[citations]]
source = "fueltech_manuals"
section = "Alcohol-O2 & FT700 Manual (Methanol / Alcohol Wideband Tuning & Staged Injection)"
fact = "Methanol racing setups require staged secondary/tertiary injector banks or high-flow billet injectors, dedicated wideband calibration in lambda, and strict post-run purge/oil-change discipline due to alcohol hygroscopicity and dilution."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 3.3 & Ch. 9: Alcohol Fuel Thermochemistry & Flame Speed"
fact = "Methanol burns with higher laminar flame speed and wider rich flammability limits than gasoline, increasing net moles of combustion products and boosting volumetric efficiency via strong evaporative air cooling."
+++

## L1: Core Invariants & Equations
- **Reference Properties of Pure Methanol (`M100`, `CH3OH`):**
  - **Stoichiometric AFR:** **`6.45:1`** (vs `14.7:1` E0 gasoline -> **`2.28x` fuel mass** per unit air at equal lambda!).
  - **Density:** `~0.792 g/cc` (volumetric flow is **`~2.14x`** gasoline at equal lambda, and up to **`2.5-3.0x`** when running ultra-rich drag targets!).
  - **Lower Heating Value (`LHV`):** `~19.9 MJ/kg` (note: energy *per kg of stoichiometric air* is `19.9 / 6.45 = 3.09 MJ/kg_air`, actually **`+4.5%` HIGHER** than gasoline `43.4 / 14.7 = 2.95 MJ/kg_air`!).
  - **Latent Heat of Vaporization (`h_fg`):** **`~1100 kJ/kg`** (`3.1x` gasoline!). Multiplied by `2.3x` higher fuel mass -> **`~7x` greater total evaporative charge-cooling energy per cylinder cycle than gasoline!**
  - **Octane & Flammability:** `~109 RON` (`~130+` effective boosting octane due to cooling); wide rich burning window down to `lambda ~= 0.55-0.60` (far richer than gasoline's `~0.70` rich-misfire wall!).
- **Wideband `Lambda` Paradigm Is Non-Negotiable:**
  - Idle / Staging: `lambda ~= 0.85-0.95` (gasoline-scale display `12.5-14.0`, true AFR `5.5-6.1` -> NEVER mix scales!).
  - NA / Moderate Boost WOT: `lambda ~= 0.72-0.80`.
  - High Boost (`2.5-4.5+ bar`) / Non-Intercooled Drag: `lambda ~= 0.60-0.72` (excess liquid methanol acts as internal chemical intercooling inside the cylinder!).
- **The Methanol Pre-Ignition Hazard (Unlike Gasoline!):**
  While M100 almost never suffers ordinary end-gas spark knock, methanol has a **low surface-ignition (pre-ignition) threshold**! An overheated spark-plug ground strap or sharp combustion-chamber edge can ignite M100 silently **before TDC** -> instantly melts pistons/torches heads! Always run **cold non-projected-tip racing spark plugs** (typically `2-4` heat ranges colder than gasoline!).
- **Mandatory Hardware & Safety Invariants:**
  - **Invisible Flame Fire Hazard:** Pure methanol burns with a **nearly invisible pale-blue daylight flame**! Water extinguishes methanol fires (miscible in water), whereas standard dry foam can fail; use alcohol-resistant (`AR-AFFF`) extinguishers or water mist.
  - **Severe Corrosion & Oil Dilution:** Methanol aggressively corrodes bare aluminum, magnesium, zinc, and non-PTFE elastomers, absorbs atmospheric water rapidly, and washes past cold rings into engine oil (milky white emulsion!). Flush fuel rails with gasoline/top-lube after events and change oil frequently!

## Physical Principle & Equations

### 1. Why Methanol Builds Massive Torque Without an Intercooler
In a `3.0 bar` boosted drag engine without an intercooler, compressor discharge `IAT` can hit `180-220 C`. Injecting massive M100 fuel mass upstream (or via staged plenum/port rails) absorbs `~1100 kJ/kg` of latent heat directly from the compressed charge:
`dT_evap ~= (m_fuel * h_fg) / (m_air * c_p_air)`
At `lambda = 0.65` (`AFR = 4.2:1`, `m_fuel / m_air = 0.238`):
Theoretical `dT_evap` exceeds **`250 C`** (real partial vaporization before IVC cools charge by **`80-140 C`**!), dropping cylinder charge temperature right back to ambient while raising trapped air density and net product moles!

### 2. Staged Injection & Mechanical Fuel Pumps
Because a `1200 hp` M100 engine consumes **`~16-20 L/min`** of fuel at WOT (`> 12000 cc/min` total injector flow!):
- Single-bank giant injectors (`5000+ cc/min` per cyl) struggle to idle cleanly in ballistic low-PW zones -> use **Staged Dual/Triple Injector Banks** (e.g., `1000-2000 cc` Primary bank for crisp idle/burnout/staging + `2200-5000 cc` Secondary/Tertiary banks blending in smoothly above `120-160 kPa MAP`!).
- Electric pumps often draw `> 60-80 A` at high flow/pressure -> high-output M100 builds use **belt/cam-driven mechanical gear pumps** (whose flow rises linearly with RPM!) paired with high-flow bypass regulators and **live Fuel Pressure sensors** (`dP` compensation active!).

## ECU Implementation Patterns
- **Motorsport Standalone ECUs (`FuelTech FT550/FT600/FT700`, `MoTeC M1`, `Emtron`, `Link G4X/G5`, `MaxxECU`, `Haltech Nexus`):** Native `Methanol` fuel profile (`Stoich = 6.45`, `Density = 0.792`), multi-stage injector staging (`Primary/Secondary/Tertiary` with `Stage Split %`, `Staging Delay`, and separate dead-time/flow tables per bank), per-cylinder EGT + wideband closed-loop safety, and mandatory **Top-End Lean/Fuel-Pressure Cut**!

## Calibration Procedure & Dependencies
1. Verify 100% methanol-compatible fuel system (anodized/stainless fittings, PTFE hoses, stainless filter elements, M100-rated injectors such as ID2600-XDS / Billet Atomizer) and install cold non-projected racing spark plugs.
2. Set ECU fuel stoich to `6.45` (modeled mode) and display all wideband gauges/logs strictly in **`Lambda`**.
3. Warm engine thoroughly (`ECT >= 60-75 C`, `Oil Temp >= 60 C`) BEFORE making full pulls (cold methanol dumps enormous liquid volume into crankcase oil!).
4. Tune **Primary Bank** idle/cruise/staging cleanly (`lambda ~= 0.88-0.95`), then calibrate **Secondary/Tertiary Bank Staging Transition** smoothly under load (verify zero lean spike at the staging onset cell!).
5. **Dyno Spark Sweep:** Advance cautiously in `1 deg` steps watching wheel torque AND per-cylinder EGTs + spark plug porcelain/ground-strap heat mark (stop immediately at MBT plateau; never chase knock!).
6. Verify **Oil Condition** and **Plug Strap Reading** after every few passes; flush fuel system with gasoline or methanol stabilizer lubricant before storage.

## Failure Modes & Safety Limits
- **Silent Surface Pre-Ignition (Too-Hot Spark Plugs):** No warning knock -> instant burned piston top or torch-cut head gasket. Always inspect plug heat-range marks on the ground strap (`annealing line` should sit at the bend, never back near the threads!).
- **Hydro-Locking / Crankcase Milky Oil Emulsion:** Excessive cranking/idling cold on M100 fills cylinders and oil pan with unburned methanol -> destroys main/rod bearings from loss of oil viscosity!
- **Fuel Filter Corrosion / Gel Plugging:** Bare aluminum or paper filters corrode rapidly in M100, plugging filters mid-pass and causing instant catastrophic lean-out under `3+ bar` boost.
