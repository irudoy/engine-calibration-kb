+++
id = "gas_exchange_volumetric_efficiency"
title = "Gas Exchange, Wave Tuning, Residuals, and Volumetric Efficiency"
domain = "01-physics-combustion"
kind = "physics"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["volumetric efficiency", "VE", "gas exchange", "wave tuning", "Helmholtz", "residual gas", "scavenging", "pumping loss", "PMEP", "backpressure", "EMP", "valve overlap"]
sources = ["heywood_ice_fundamentals", "mit_261_ocw", "isermann_engine_control", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Defines volumetric efficiency, intake/exhaust acoustic wave tuning, scavenging, residual gas fraction, and exhaust-to-intake pressure ratio effects on trapped cylinder air mass."

[[edges]]
type = "affects"
target = "otto_atkinson_miller_cycles"
note = "Pumping work (PMEP) and effective intake valve closing mass directly determine net indicated cycle efficiency."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Trapped residual gas fraction and intake tumble govern early flame kernel delay and burn speed."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "High exhaust backpressure traps hot residual gas, raising end-gas temperature and degrading knock resistance."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 2.10 & Ch. 6 (Gas Exchange Processes, Sec. 6.2-6.5)"
fact = "Volumetric efficiency compares actual inducted fresh air mass per cycle to the mass that would fill displaced volume at reference density, governed by quasi-steady flow losses, heat transfer, wave dynamics, and residual gas."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 7-8: Gas Exchange Processes & Flow Through Valves"
fact = "Intake runner ram/acoustic tuning and valve overlap scavenging can raise volumetric efficiency above 100% relative to intake plenum density in tuned RPM bands."

[[citations]]
source = "isermann_engine_control"
section = "Gas Exchange & Cylinder Charging Models"
fact = "Residual gas fraction increases sharply with exhaust-to-intake pressure ratio (p_exh / p_int) and valve overlap, reducing fresh air trapping and altering manifold-to-cylinder airflow curves."
+++

## L1: Core Invariants & Equations
- **Volumetric Efficiency (`VE` / `eta_v`) Definition:**
  `VE = m_air_actual / (rho_ref * V_cyl)`
  **Critical ECU Distinction:** Always check which reference density `rho_ref` an ECU uses!
  - **Ambient-referenced VE (textbook/dyno convention):** `rho_ref = P_atm / (R_air * T_atm)` -> turbocharged engines exceed `150-300%` VE.
  - **Manifold-referenced VE (Speed Density ECU convention):** `rho_ref = P_map / (R_air * T_charge)` -> captures true cylinder pumping efficiency (`~40-65%` at idle due to residuals, `~85-115%` near peak torque via intake wave ramming, falling above peak torque as valve flow chokes).
- **Trapped Mass Flow Rate (4-Stroke):**
  `m_dot_air = (rho_ref * V_disp * VE * RPM) / 120`
- **Acoustic Wave Tuning (Organ-Pipe / Helmholtz):** Intake valve opening launches a rarefaction wave up the runner; it reflects at the plenum open end as a positive pressure wave. When the positive wave returns just before IVC, cylinder pressure exceeds plenum `P_map`, pushing manifold-referenced `VE > 100%`. Shorter runners tune at higher RPM; longer runners tune at lower RPM.
- **Exhaust-to-Intake Pressure Ratio (`EMP / MAP`):**
  - When `P_exh > P_int` (throttled part load or small restrictive turbine at high RPM): exhaust backflows into the cylinder during valve overlap, raising residual gas fraction `x_r`, cutting fresh `VE`, and elevating end-gas temperature.
  - When `P_int > P_exh` (well-matched turbo or tuned NA exhaust header trough): positive scavenging flushes residuals out and can short-circuit fresh air/fuel into the exhaust (affecting wideband O2 readings and catalyst heating on PFI engines).
- **Choked Valve Flow Limit:** Peak gas velocity through the intake valve curtain area approaches sonic Mach limit (`Z` index `~= 0.5-0.6` mean Mach index) at high RPM, capping `VE` regardless of runner resonance.

## Physical Principle & Equations

### 1. Components Controlling Volumetric Efficiency
Starting from an ideal induction process, real manifold-referenced `VE` is modified by five competing physical effects:
1. **Charge Heating (Thermal Density Loss):** Heat transfer from hot intake ports, valves, and cylinder walls heats the incoming air above plenum `IAT`. Effect is largest at low mass flow (idle/cruise), modeled in ECUs by Charge Temperature Blending (`IAT <-> ECT`).
2. **Fuel Vaporization Cooling (PFI vs GDI):** Evaporating liquid fuel in the intake port absorbs latent heat, cooling the air (`dT ~= 15-25 C` for gasoline, `~40-60 C` for E85/methanol) while displacing some gas volume (`~1.5-2%` gasoline, `~4-6%` E85). In GDI, fuel evaporates inside the closed cylinder after IVC, giving net `VE` gains (`+3-8%`) with zero port air displacement.
3. **Residual Burned Gas (`x_r`):** Burned gas trapped in the clearance volume plus exhaust backflow during valve overlap occupies cylinder volume and heats fresh air:
   `VE_ideal_with_residuals ~= 1 - (1 / (r_c - 1)) * ((P_exh / P_int)^(1 / gamma) - 1)` (simplified zero-overlap estimate).
   At high vacuum (`P_int = 30 kPa`, `P_exh = 105 kPa`), `x_r` can exceed `15-25%`, which is why Speed Density VE tables always slope sharply downward at low MAP.
4. **Ram & Acoustic Resonance:** Organ-pipe runner resonance frequency scales with runner length `L` and speed of sound `c`:
   `f_runner = c / (4 * L_eff)` (quarter-wave fundamental).
   Variable-length intake manifolds (VLIM / DISA / VIS) switch runner lengths to align wave crests across two RPM bands, creating a distinct step in the VE table at the switchover RPM.
5. **Valve Curtain Friction & Choking:** At high RPM, pressure drop across the throttle, intake runner, and intake valve scales with `RPM^2`, causing `VE` to roll off past the engine's peak torque RPM.

### 2. Scavenging and Wideband O2 Distortion
During large valve overlap (high-duration cams or aggressive dual VVT advance/retard) when `P_int > P_exh` (or during an exhaust header low-pressure trough):
- On **PFI engines**, fresh air-fuel mixture can blow straight into the exhaust. Unburned oxygen and fuel enter the exhaust; because wideband sensors respond faster to free `O2` than unburned hydrocarbons, measured lambda can read **artificially lean** while cylinders actually run rich, and unburned fuel burns in the exhaust/catalyst (spiking EGT).
- On **GDI engines**, injecting after EVC allows **pure-air scavenging** to flush hot residuals without wasting fuel -- increasing low-RPM turbo spool torque by `15-30%` while requiring dedicated scavenging airflow models so the ECU does not over-fuel for bypassed air.

### 3. Exhaust Manifold Pressure (EMP) on Turbocharged Engines
In turbocharged engines, turbine inlet pressure (`EMP`, `P_3`) typically exceeds intake boost (`MAP`, `P_2`) at high RPM/load (`EMP/MAP` ratio `1.2:1` to `2.5:1+`). As `EMP/MAP` rises:
- Pumping work (`PMEP`) becomes increasingly negative.
- Exhaust backflow during overlap spikes residual gas temperature and fraction, collapsing `VE` and forcing heavy spark retard.
- Measuring `EMP` directly (or modeling it from turbo speed/mass flow) prevents chasing phantom VE drops or mysterious high-RPM knock.

## ECU Implementation Patterns
- **Speed Density VE Surface (`RPM x MAP`):** Directly encodes all five physical effects above into a single empirical efficiency table (`VE%`), supplemented by a Charge Temperature table (`IAT/ECT` blend) and VVT/VLIM compensation overlays.
- **OEM Cylinder-Charging Models (Bosch `rl` / `pbr` internal residual model, Ford Mapped Points, GM VVE):** Explicitly separate fresh-air slope (`fupsrl`) and residual-gas offset (`pirg` / `of_rl`) as functions of `RPM`, `P_exh / P_int`, and intake/exhaust cam phase, allowing accurate air-charge prediction even across rapid VVT or turbo backpressure transients.
- **Variable Intake Runner (VLIM / Tumbler Flaps) Switching:** OEM and advanced standalone ECUs switch or blend between two VE/spark tables (or apply a 3D multiplier) when intake runner length or swirl/tumble flaps actuate.

## Calibration Procedure & Dependencies
1. Always know the exact physical state of intake runner flaps (VLIM), tumble/swirl valves, EGR valve, and VVT cam angles before mapping VE; an unlogged flap actuation creates unexplainable "shelves" or bumps in the VE table.
2. Expect the calibrated Speed Density VE surface to mirror the engine's physical torque curve at WOT: peaking at peak torque RPM (`~95-115%` on modern 4-valve heads) and tapering at low RPM/low MAP (`~45-65%`) and near redline.
3. If WOT VE shows a sudden cliff at high RPM on a turbocharged engine, check exhaust backpressure (`EMP`), turbine choke, intake restriction, or cam timing before blindly flattening fuel tables.
4. Any physical change to cams, intake manifold, headers, exhaust restriction, or turbo turbine housing changes gas-exchange `VE` and requires full airflow re-calibration.

## Failure Modes & Safety Limits
- **Uncompensated VLIM / Cam-Switch Step:** Changing runner length or cam lobe without matching airflow model compensation causes abrupt lean/rich spikes right at switchover RPM.
- **Excessive Turbo Backpressure (`EMP / MAP > 2.0-2.5`):** Causes severe residual-gas trapping, runaway EGT, knock-limited power ceiling, and float of exhaust valves if exhaust pressure overcomes valve seat spring force.
- **Intake/Exhaust Leaks:** Unmetered air leaks corrupt MAF models, while pre-O2 exhaust leaks draw ambient air during pressure troughs, fooling closed-loop lambda into adding excessive fuel.
