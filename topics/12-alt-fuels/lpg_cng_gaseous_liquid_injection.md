+++
id = "lpg_cng_gaseous_liquid_injection"
title = "LPG (Autogas) and CNG (Methane) Gaseous vs Liquid Injection Calibration"
domain = "12-alt-fuels"
kind = "fuel"
profiles = ["alt-fuel", "si"]
ecu_families = ["all"]
keywords = ["LPG", "Autogas", "propane", "butane", "CNG", "methane", "natural gas", "vaporizer", "reducer pressure", "gas temperature", "gaseous injection", "liquid LPG", "wall wetting zero", "valve seat recession"]
sources = ["alt_fuels_encyclopedia", "guzzella_onder_ice", "bosch_gasoline_mgmt", "heywood_ice_fundamentals", "link_pclink_help"]
updated = "2026-12-03"
summary_l0 = "Covers LPG (propane/butane) and CNG (methane) fuel chemistry, ideal-gas reducer pressure/temperature compensation, zero wall-wetting dynamics, slower burn speed spark advance, and valve-seat thermal limits."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Gaseous injectors require larger orifices, slower dead-times (2-4 ms typical), and continuous reducer differential-pressure and gas-temperature density compensation."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Gaseous fuel displaces 4-10% of intake port air volume, reducing effective air VE compared to liquid gasoline."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Higher octane (105-120+ RON) and slower laminar flame speed of LPG/CNG allow and require extra low/mid-RPM spark advance."

[[edges]]
type = "related_to"
target = "wall_wetting_transient_fuel"
note = "Pure gaseous injection produces zero intake-port liquid fuel film, drastically reducing transient tip-in enrichment needs."

[[citations]]
source = "alt_fuels_encyclopedia"
section = "Autogas (LPG) & Compressed Natural Gas (CNG) Technical Reference"
fact = "Propane (stoich ~15.5, ~105-112 RON) and CNG/methane (stoich ~17.2, ~120-130 RON) offer very high knock resistance, but gaseous port induction displaces intake air volume (cutting NA peak power ~5-12% on CNG) and lacks evaporative charge cooling."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 2.4.2: Wall-Wetting Dynamics (Gaseous Fuels Exception, p. 54)"
fact = "Gaseous fuels such as compressed natural gas and vapor-phase LPG exhibit virtually zero intake-port wall-wetting film dynamics compared to liquid gasoline."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Bi-Fuel Natural Gas / LPG Engine Management Systems"
fact = "Gaseous fuel metering must continuously compensate gas density for both rail pressure and gas temperature (rho_gas = P_gas / (R_gas * T_gas)) plus differential rail-to-manifold pressure across the gas injector."
+++

## L1: Core Invariants & Equations
- **Reference Fuel Properties (Gasoline vs LPG vs CNG):**
  - **LPG (Autogas, propane/butane mix `60/40` to `100/0`):** `AFR_stoich ~= 15.5-15.6`, `LHV ~= 46.0 MJ/kg`, `RON ~= 103-112`, liquid density `~0.51-0.55 g/cc` (requires `~25-33%` more liquid volume than gasoline at equal lambda, while mass consumption is slightly lower!).
  - **CNG (Compressed Natural Gas, `> 85-95%` methane `CH4`):** `AFR_stoich ~= 17.2`, `LHV ~= 48-50 MJ/kg`, `RON ~= 120-130`!
- **Gaseous Injector Density & Flow Equation (Mandatory `P_gas` & `T_gas` Compensation!):**
  Unlike incompressible liquids (`rho ~= const`), gaseous fuel density inside the gas rail varies strongly with both **rail absolute pressure `P_gas`** and **gas temperature `T_gas [K]`**:
  `rho_gas = P_gas_abs / (R_gas * T_gas)`
  `m_dot_gas ~ A_eff * sqrt(2 * rho_gas * (P_gas_abs - P_map_abs))` (subsonic) or `~ P_gas_abs / sqrt(T_gas)` (choked sonic flow when `P_map / P_gas < ~0.55`!).
  **Failure to compensate `P_gas` droop (reducer pressure sag at WOT) and `T_gas` swings (`-10 C` to `+70 C`) causes `10-25%` WOT lean-out!**
- **Air Displacement Power Loss (Vapor vs Liquid Injection):**
  - **Vapor-Phase Port Injection:** Gaseous LPG displaces `~4%` of intake runner air volume (`~2-5%` NA torque loss); gaseous CNG displaces **`~9-10%`** of air volume (`~8-12%` NA torque loss!), with **zero** evaporative charge cooling!
  - **Liquid-Phase LPG Injection (`LPI` / `LPdi`):** Injects pressurized liquid LPG directly into intake ports or cylinders (GDI) -> regains **massive evaporative cooling** (`~420 kJ/kg`, boiling at `-42 C`!) and zero air displacement -> often makes **more** torque than gasoline!
- **Zero Wall-Wetting Advantage:** Vapor-phase LPG/CNG enters the port already gaseous -> virtually **zero liquid fuel film (`X ~= 0`)**! Requires minimal or zero tip-in acceleration enrichment and eliminates cold-start bore washdown, though engine typically starts on gasoline until coolant heats the LPG reducer/vaporizer (`ECT >= 35-45 C`) so liquid LPG does not freeze the regulator!
- **Ignition Timing & Exhaust Valve Thermal Rule:**
  LPG and especially CNG have **slower laminar flame speed** than gasoline AND much higher octane (`105-130 RON`). Running stock gasoline timing on LPG/CNG burns late into the exhaust stroke, overheating exhaust valves and causing **Exhaust Valve Seat Recession (VSR)**! Advance spark **`+3 to +8 deg`** at low/mid RPM (especially on CNG, validated on dyno for MBT) and avoid lean high-load operation (`lambda > 1.00`)!

## Physical Principle & Equations

### 1. Why Vaporizer / Reducer Pressure Droop Kills High-Load LPG Engines
An LPG vaporizer uses hot engine coolant (`ECT`) to boil liquid propane (`5-10 bar` tank pressure) into vapor at regulated `~1.0-1.5 bar` gauge above `MAP` (manifold-referenced).
- Under sustained WOT on a turbocharged engine, high mass flow cools the vaporizer body rapidly (`endothermic boiling`) -> gas temperature drops and **reducer pressure sags** (`dP` falls from `1.2 bar` down to `0.6 bar`)!
- If the ECU does not read live **`P_gas`** and **`T_gas`** sensors to widen `PW_gas` immediately (and trigger automatic **switchover back to gasoline** when `P_gas < P_min`!), the engine leans out violently under boost!

### 2. Exhaust Valve Seat Recession (VSR) Mechanism
Dry gaseous fuels lack gasoline's micro-lubricating liquid film on intake/exhaust valve seats and burn slightly hotter/slower at the exhaust valve if timing is un-optimized. On sensitive aluminum heads with soft valve seats:
- Keep high-load mixture safely rich (`lambda ~= 0.85-0.90` on NA, `0.80-0.84` on boosted LPG -- never run `lambda = 1.00` at sustained high-RPM WOT!).
- Advance low/mid-RPM spark to keep `MFB50` near `8 deg ATDC` (cutting exhaust valve temp by `50-100 C`!).
- On bi-fuel piggyback/OEM setups, optionally inject a small `10-20%` supplementary gasoline split above `4000-4500 RPM` high load for valve cooling and reducer headroom.

## ECU Implementation Patterns
- **Dedicated Bi-Fuel Standalone / OEM Multi-Fuel (`Link`, `MaxxECU`, `MoTeC`, `Bosch ME7/MED17 Bi-Fuel`):** Dual complete fuel/ignition/transient map sets (`Gasoline` vs `LPG/CNG`) with clean cylinder-by-cylinder sequential switchover (`1` cylinder per cycle -> imperceptible switchover!), live `P_gas` & `T_gas` ideal-gas density compensation, and automatic safety fallback to gasoline on low `P_gas` or empty tank.
- **Piggyback LPG ECUs (Sequential Vapor Conversion):** Intercept OEM gasoline injector pulsewidths (`PW_petrol`), convert via a `2D/3D Multiplier(RPM, PW)` map + `P_gas`/`T_gas` trims into `PW_gas`, while emulating gasoline injector load so OEM OBD does not throw open-circuit codes. Limitation: cannot advance OEM spark timing unless paired with a dedicated timing advance processor or OEM flash dual-map!

## Calibration Procedure & Dependencies
1. Size LPG reducer (`kW` rating >= `1.3x` peak engine power) and gas injector nozzle bore so full-load `PW_gas` stays cleanly below `80-85%` duty cycle (`t_cycle`) without idling below gas-injector linear minimum (`~2.5-3.5 ms` for standard solenoid gas rails; `~1.5 ms` for fast Keihin/Hana/Barracuda injectors).
2. Always match gasoline **STFT/LTFT within `+/-2-3%`** at identical RPM/load points when switching between Gasoline and LPG/CNG (so the OEM ECU's LTFT never drifts apart between fuels!).
3. Verify `P_gas` and `T_gas` stability during sustained 4th-gear WOT pulls: if `dP_gas` drops `> 20-30%`, upgrade reducer/lines or lower automatic petrol-switchover threshold (`RPM`/`Load`/`P_gas_min`).
4. On dyno (if ECU controls ignition): advance low/mid-RPM spark (`+2 to +6 deg` LPG, `+4 to +10 deg` CNG) strictly up to **MBT plateau** (same MBT safety discipline as E85!), cutting EGT and improving economy.

## Failure Modes & Safety Limits
- **Frozen LPG Vaporizer (Cold Switchover or Air-Locked Coolant Lines):** Switching to vapor LPG before `ECT >= 35-45 C` dumps liquid propane into vapor injectors -> wild rich flooding, frozen diaphragm, and engine stall.
- **Uncompensated Reducer Pressure Sag at WOT:** Causes silent high-RPM lean-out and burnt exhaust valves; always enforce hard **`Low P_gas -> Instant Switch to Gasoline`** protection!
- **Seasonal Propane/Butane Composition Drift (`Summer 40/60` vs `Winter 90/10`):** Shifts stoichiometric density and vapor pressure by `~5-10%`; keep closed-loop lambda (`STFT/LTFT`) active at cruise and verify conservative WOT lambda margin.
