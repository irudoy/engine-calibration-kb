+++
id = "injector_characterization_spw"
title = "SI Injector Characterization: Flow, Differential Pressure, Dead-Time, and Low-Pulsewidth Nonlinearity"
domain = "04-fueling-si"
kind = "model"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["injector characterization", "dead time", "latency", "TVUB", "KRKTE", "IFR", "short pulse width", "SPW", "low slope", "breakpoint", "differential fuel pressure", "Bernoulli", "IDC", "duty cycle", "returnless"]
sources = ["injector_dynamics_library", "banish_engine_mgmt", "link_pclink_help", "bosch_gasoline_mgmt", "mxt_me7_med17_docs", "ms4x_wiki"]
updated = "2026-12-03"
summary_l0 = "Defines complete SI injector modeling: static mass flow, Bernoulli differential pressure compensation, voltage/pressure dead-time, nonlinear short-pulsewidth adders, and duty-cycle limits."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "Injector electrical drive type (saturated vs peak-and-hold vs GDI boost) and flyback clamp determine physical opening and closing latency."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "Accurate fuel rail pressure, MAP, and battery voltage measurements are required to compute differential pressure and dead-time."

[[edges]]
type = "affects"
target = "speed_density_ve_model"
note = "Any error in injector flow slope, dead-time, or SPW forces compensating distortions into the VE surface."

[[edges]]
type = "affects"
target = "maf_alpha_n_hybrid_load"
note = "Uncorrected injector latency or flow errors skew MAF transfer-curve scaling across low and high load."

[[edges]]
type = "causes_symptom"
target = "symptom_tip_in_lean_stumble"
note = "Wrong dead-time or ballistic SPW nonlinearity causes lean/rich stumbles stepping out of idle pulsewidths."

[[edges]]
type = "causes_symptom"
target = "symptom_high_load_lean_out"
note = "Uncompensated returnless differential pressure drop or IDC > 90% saturation starves high-load fueling."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "Inaccurate dead-time or low-pulsewidth slope destabilizes idle fueling across voltage and MAP swings."

[[edges]]
type = "implemented_by"
target = "platform_standalone_ecus"
note = "Standalone ECUs implement modeled flow(dP), 3D dead-time(V_bat, dP), and SPW adder tables."

[[edges]]
type = "implemented_by"
target = "platform_gm_vve_and_ford_hdfx"
note = "GM uses IFR(MANVAC)+Offset+SPA while Ford uses dual High/Low Slope + Breakpoint characterization."

[[citations]]
source = "injector_dynamics_library"
section = "Fuel Pressure Explained, Low Pulse Tech & GM/Ford Injector Characterization"
fact = "Actual injector delivery deviates sharply from linear slope at short pulsewidths (< 1.5-2.0 ms) due to ballistic pintle motion, requiring either a low-pulsewidth adder table (GM/Link/MoTeC) or dual-slope/breakpoint model (Ford)."

[[citations]]
source = "mxt_me7_med17_docs"
section = "ME7 Calibration Guide: Fueling (KRKTE & TVUB)"
fact = "Bosch Motronic converts relative air charge rl to effective injection time via KRKTE (ms/%) and adds battery-voltage dead-time TVUB (ms) plus minimum/short-pulsewidth linearization (TEMIN / FKKVS)."

[[citations]]
source = "banish_engine_mgmt"
section = "Injector Characterization & Calibration Workflow"
fact = "Entering dynamically characterized injector data (slope, voltage/pressure offset, and short-pulse behavior) is mandatory before calibrating airflow; modifying injectors without characterization destroys linearity."
+++

## L1: Core Invariants & Equations
- **Total Commanded Injector Pulse Width:**
  `PW_total = PW_eff + DeadTime(V_bat, dP_fuel) + SPW_adder(PW_eff, dP_fuel)`
  where `PW_eff [ms] = m_fuel [mg] / Q_mass(dP_fuel) [mg/ms]`.
- **Differential Fuel Pressure (`dP_fuel`) & Bernoulli Flow Scaling:**
  `dP_fuel = P_rail_abs - P_manifold_abs` (PFI) or `P_rail_abs - P_cyl_abs` (GDI)
  `Q_actual = Q_rated * sqrt(dP_actual / dP_rated)`
  - **1:1 Manifold-Referenced Return System:** Regulator keeps `dP_fuel` constant across vacuum and boost -> `Q_actual` stays constant (still verify with a fuel pressure sensor under WOT!).
  - **Fixed-Gauge Returnless System (Many OEMs):** `P_rail_gauge` stays constant (e.g., `4.0 bar`), so `dP_fuel = P_rail_gauge - P_map_gauge` **increases under vacuum** (`~4.7 bar` at idle -> `+8.4%` flow) and **decreases under boost** (`~2.5 bar` at `1.5 bar` boost -> `-21%` flow!). Must use a `dP`-indexed flow table (GM `IFR vs MANVAC`, Link/MoTeC/Emtron Differential Fuel Pressure Mode).
- **Dead-Time (Latency / Voltage Offset) Physics:**
  `DeadTime = t_open(V_bat, dP) - t_close(dP)`
  - Lower `V_bat` weakens coil current ramp -> **longer `t_open`** -> dead-time rises steeply below `12 V` (critical during cranking and cooling-fan/alternator voltage dips).
  - Higher `dP_fuel` pushes harder against the pintle -> **longer `t_open` AND faster `t_close`** -> dead-time **increases** with rising `dP_fuel`.
- **Short-Pulsewidth (SPW) Nonlinearity (Ballistic Region):**
  Below `~1.2-2.0 ms` total PW, the pintle begins closing before fully hitting its upper mechanical stop ("ballistic" operation). Delivery oscillates nonlinearly around the straight linear-slope line. Ignoring SPW on large injectors (`>= 800-2000 cc/min`) causes unstable idle, surging light cruise, and un-tunable VE tables.
- **Injector Duty Cycle (`IDC`) Hard Ceiling (4-Stroke Sequential):**
  `t_cycle [ms] = 120000 / RPM`
  `IDC [%] = (PW_total / t_cycle) * 100`
  Keep `IDC <= 85%` (`90%` absolute hard limit). Above `~90-95%`, injectors fail to close fully between events ("going static"), causing unpredictable cylinder-to-cylinder fueling loss and lean-out.

## Physical Principle & Equations

### 1. Volumetric vs Mass Flow Rate & Fuel Density
Injectors are commonly rated in `cc/min` using **n-heptane** (`rho ~= 0.684 g/cc`, lower viscosity than gasoline) at `3.0 bar` (`43.5 psi`) standard test pressure. Real fuel mass flow is:
`Q_mass [g/s] = (Q_vol [cc/min] * rho_fuel [g/cc]) / 60`
Typical densities at `20 C`:
- Pump Gasoline (E0): `~0.740-0.750 g/cc`
- E85: `~0.780-0.785 g/cc`
- Methanol (M100): `~0.792 g/cc`
- Fuel temperature also changes density (`~0.1%` per `1 C` for gasoline: hotter fuel is less dense; modern ECUs apply fuel-temp density trim when a flex/fuel-temp sensor is fitted).

### 2. Two Equivalent Representations of Low-Pulsewidth Behavior
1. **Linear Slope + Dead-Time + SPW Adder Table (GM, Bosch `FKKVS`, Link, MoTeC M1, Emtron, MaxxECU):**
   Extrapolates the linear high-PW flow slope down to zero flow to define `DeadTime(V_bat, dP)`, then stores the residual time correction `SPW_adder(PW_eff)` (typically between `0.2` and `2.5 ms`) to match true bench-measured flow at every pulsewidth.
2. **Dual-Slope + Breakpoint Model (Ford `High Slope`, `Low Slope`, `Breakpoint`):**
   Approximates the knee below `~2-3 ms` with a steeper/shallower second linear line (`Low Slope`) below a fuel-mass `Breakpoint`, plus `Voltage Offset`.

### 3. Why "Drilled / Decapped" Uncharacterized Injectors Destroy Calibrations
Modifying injector tips (drilling/decapping) destroys spray atomization, shifts pintle balance, and alters dead-time and SPW wildly from injector to injector (`+/-15-30%` spread at idle PW). Even if average WOT flow is measured, cylinder-to-cylinder balance at idle and cruise becomes impossible without dynamic flow-bench matching across the full pulsewidth and pressure sweep.

## ECU Implementation Patterns
- **Bosch Motronic (`KRKTE`, `TVUB`, `TEMIN`, `FKKVS`):**
  `KRKTE [ms/%] = (rho_air_0 * V_cyl) / (100 * AFR_stoich * Q_mass_inj)` (with `rho_air_0 * V_cyl` in `g` and `Q_mass_inj` in `g/ms`, scaled for `rl` in `%`). `TVUB` is battery-voltage dead-time; `TEMIN` clamps minimum reliable pulsewidth; `FKKVS` applies a 3D `RPM x PW` correction matrix for non-linear pulsewidth and rail-pulsation effects.
- **GM Gen IV / Gen V (`IFR`, `Voltage Offset`, `Short Pulse Adder`, `Min Injector Pulse`):** `IFR` is indexed by `MANVAC` (`dP`) to handle returnless systems natively; `Offset` is 2D (`V_bat x MANVAC`); `SPA` corrects ballistic low-PW flow.
- **Hitachi / Nissan (`K-Multiplier`, `Latency`, `Minimum Effective PW`):** Global `K` scales base pulsewidth `TP`; `Injector Latency` adds battery-voltage dead-time.
- **Standalone ECUs (Link Modelled, MoTeC M1, Emtron, MaxxECU, Haltech, ECUMaster):** Accept full 3D `DeadTime(V_bat, dP)`, `SPW_adder(PW_eff)`, rated `Flow @ Reference dP`, and live `Fuel Pressure Sensor` input for continuous Bernoulli `sqrt(dP / dP_ref)` and `DeadTime` compensation.

## Calibration Procedure & Dependencies
1. **Source Verified Dynamic Data:** Obtain manufacturer dynamic characterization (`Flow @ dP`, `DeadTime(V_bat, dP)`, and `SPW` table) measured with the exact fuel pressure and driver type (saturated vs P&H) used on the vehicle.
2. **Verify Static & Dynamic Fuel Pressure:** Measure rail pressure at KOEO, idle (vacuum), and WOT (boost). Confirm `dP_fuel` stays flat (referenced return) or tracks the exact modeled `dP` curve (returnless) with `< 3-5%` pressure drop at peak power.
3. **Field-Verify Dead-Time (If Data Is Uncertain):**
   - Warm engine to steady idle, lock timing and idle airflow, disable closed-loop trims.
   - Temporarily toggle heavy electrical loads (or alternator command) to shift `V_bat` by `~1.5-2.0 V` (`e.g., 14.2 V -> 12.4 V`): if lambda goes **lean** at lower voltage, dead-time at low `V_bat` is **too small**; if **rich**, it is **too large**.
   - Optionally step `Target Lambda` at steady idle (e.g., `1.00 -> 0.85`): if measured lambda tracks the step cleanly, static dead-time near operating `V_bat` is accurate; if measured lambda moves *less* than commanded (stays closer to old lambda), dead-time is **too large** (too small a fraction of total PW is `PW_eff`); if it **overshoots**, dead-time is **too small**.
4. **Verify Minimum Reliable PW:** Check minimum idle and light-decel `PW_eff` against the injector's minimum controllable pulsewidth (`~0.5-0.8 ms` for modern Bosch EV14 / ID1050x; `~1.0+ ms` for older large low-Z injectors). Oversizing injectors beyond need compromises idle stability unless staged injection is used.

## Failure Modes & Safety Limits
- **Fuel Pump / Filter Starvation Under High Load:** If `P_rail` drops `20%` under boost without a fuel-pressure sensor + safety cut, actual fuel flow drops `~11%` (even more on boosted `dP`), instantly leaning out WOT -> detonation and melted pistons. Always configure a **Differential Fuel Pressure Safety Cut** (`dP < target - threshold` for `> 100-300 ms` under load).
- **Injector Duty Cycle Saturation (`IDC > 90%`):** Prevents pintle closure, introduces unpredictable flow, and leaves zero headroom for cold ambient air density (`+10-15%`), E85 flex-fuel (`+38-43%` volume vs E10/E0), or knock/EGT enrichment.
- **Ignoring Returnless `dP` Scaling:** Tuning a returnless car with a fixed flow constant forces a tilted VE table that breaks whenever fuel pressure fluctuates or boost target changes.
