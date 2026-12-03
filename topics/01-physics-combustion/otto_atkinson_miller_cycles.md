+++
id = "otto_atkinson_miller_cycles"
title = "Otto, Atkinson, and Miller Thermodynamic Cycles"
domain = "01-physics-combustion"
kind = "physics"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["otto cycle", "atkinson cycle", "miller cycle", "compression ratio", "expansion ratio", "thermal efficiency", "effective compression ratio", "IVC", "EIVC", "LIVC", "pumping loss"]
sources = ["heywood_ice_fundamentals", "mit_261_ocw", "bosch_fundamentals_reif", "hev_control_encyclopedia"]
updated = "2026-12-03"
summary_l0 = "Relates geometric vs effective compression and expansion ratios across Otto, Atkinson, and Miller cycles to thermal efficiency, pumping losses, and knock margin."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Early or late intake valve closing (EIVC/LIVC) reduces trapped cylinder mass and alters pumping work."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Higher effective compression ratio raises end-gas compression temperature and pressure, reducing knock margin."

[[edges]]
type = "tradeoff_with"
target = "si_combustion_phasing_mfb50"
note = "High geometric compression improves ideal thermal efficiency but can force knock-limited spark retard past MBT."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 5.3 & 5.6 (pp. 180-193)"
fact = "Ideal Otto efficiency depends on compression ratio r_c and gamma, whereas over-expanded Atkinson/Miller cycles decouple expansion ratio r_e > r_c to recover additional exhaust blowdown work."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 3-4: Ideal Models of Engine Cycles"
fact = "Real-cycle indicated efficiency is reduced relative to ideal constant-volume Otto by finite burn duration, heat transfer, blowby, incomplete combustion, and gas-exchange pumping."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Standard Drives & Hybrid Drives"
fact = "Modern SI and HEV engines realize Atkinson/Miller operation dynamically via variable intake valve closing (LIVC or EIVC) rather than complex multi-link crank mechanisms."
+++

## L1: Core Invariants & Equations
- **Ideal Constant-Volume Otto Thermal Efficiency:**
  `eta_otto = 1 - 1 / (r_c^(gamma - 1))`
  where `r_c = V_bdc / V_tdc` is the geometric compression ratio and `gamma = c_p / c_v` (`~= 1.30-1.35` for real fuel-air/burned gas vs `1.40` for cold air-standard).
- **Over-Expanded (Atkinson / Miller) Cycle Efficiency:** When effective expansion ratio `r_e` exceeds effective compression ratio `r_c_eff` (`r_e > r_c_eff`), expansion continues closer to atmospheric pressure, raising thermal efficiency for the same knock-limited compression temperature.
- **Effective Compression Ratio (ECR):** Governed by cylinder volume at Intake Valve Closing (`V_ivc`), not BDC:
  `r_c_eff = V_ivc / V_tdc`
  Late IVC (LIVC, e.g., 60-100 deg ABDC) pushes part of the charge back into the intake manifold; Early IVC (EIVC, before BDC) cuts off induction early and expands the trapped gas to BDC before re-compressing it.
- **Calibration Consequence:** Switching between Otto and Atkinson/Miller modes via VVT/VVL fundamentally changes both volumetric efficiency (trapped mass per kPa MAP) and knock sensitivity at identical RPM and manifold pressure.
- **Real-Cycle Loss Hierarchy:** Moving from ideal air-standard Otto (`~60%` at `r_c = 10`) to real brake thermal efficiency (`35-42%` modern SI/HEV): real-gas `gamma` and dissociation (`-10 to -12%`), heat loss to walls (`-8 to -10%`), finite burn/phasing (`-2 to -3%`), pumping losses at part load (`-3 to -8%`), and mechanical friction (`-3 to -6%`).

## Physical Principle & Equations

### 1. Constant-Volume (Otto) vs Over-Expanded Cycles
In an ideal 4-stroke Otto cycle, compression (`1->2`) and expansion (`3->4`) are isentropic over equal volume ratios (`r_c = r_e`), while heat addition (`2->3`) occurs instantaneously at TDC. Because end-of-expansion pressure `P_4` remains well above ambient `P_1`, significant available energy is lost during exhaust blowdown.

An over-expanded cycle increases `r_e / r_c_eff` by either:
- **LIVC (Late Intake Valve Closing):** Intake valve remains open well into the compression stroke. Part of the inducted charge returns into the intake runner/plenum at near-manifold pressure. This reduces pumping losses at part load (throttle can open wider for the same trapped mass) while lowering `T_2` (end-of-compression temperature):
  `T_2 = T_ivc * (r_c_eff)^(gamma - 1)`
- **EIVC (Early Intake Valve Closing):** Intake valve closes before BDC (typically via variable valve lift/duration such as Valvetronic, VVEL, or MultiAir). This further reduces pumping work and intake backflow heating, though it can reduce in-cylinder tumble/turbulence if lift is very small.
- **Boosted Miller Cycle:** Combines EIVC/LIVC with turbocharging/supercharging and intercooling. Boost restores trapped air mass while `r_c_eff < r_e` keeps end-of-compression temperature low enough to run higher boost or geometric `r_e = 11.5-13.0:1` without detonation.

### 2. Specific Heat Ratio (`gamma`) and Mixture Effects
The effective polytropic exponent during compression (`n_c ~= 1.32-1.37`) and expansion (`n_e ~= 1.25-1.32`) drops with increasing temperature and fuel enrichment because triatomic combustion products (`CO2`, `H2O`) and fuel vapor have higher molar heat capacities than diatomic air (`N2`, `O2`). Lean mixtures and cooled EGR increase `gamma`, raising ideal cycle efficiency and lowering wall heat transfer, provided burn stability (`COV_IMEP`) remains acceptable.

### 3. Indicated, Pumping, and Brake Mean Effective Pressure
Engine output normalized by displacement `V_d`:
- `IMEP_gross = (1 / V_d) * integral(P dV)` over compression + expansion strokes.
- `PMEP = (1 / V_d) * integral(P dV)` over exhaust + intake strokes (negative on throttled NA engines, can become slightly positive on well-matched turbocharged engines when `P_intake > P_exhaust`).
- `IMEP_net = IMEP_gross + PMEP`
- `BMEP = IMEP_net - FMEP` (where `FMEP` is mechanical + auxiliary friction).
- Torque relation (4-stroke): `T [Nm] = (BMEP [Pa] * V_d [m^3]) / (4 * pi)`.

## ECU Implementation Patterns
- **HEV / High-Efficiency NA OEM ECUs (Toyota/Denso, Honda, Hyundai, Mazda Skyactiv):** Wide-authority intake VVT (`60-100 deg CA`) runs deep LIVC (`r_e = 13-14:1`, `r_c_eff ~= 9.5-10.5:1`) across part load and cruise, then advances IVC toward BDC for maximum torque demand (or transitions dynamically using multi-table VVT-indexed VE/air-charge models).
- **Miller-Cycle Turbo GDI (VW/Audi Budack/EA888 Gen3B, Bosch MED17/MG1):** Switches intake cam lobe profile (AVS / VVL) between a short-duration EIVC Miller lobe at low/mid load and a full-lift Otto lobe at high load. Separate volumetric efficiency, residual-gas, and ignition base maps are active per cam lift state.
- **Standalone ECUs (Link, MoTeC, Emtron, MaxxECU):** When controlling long-authority intake VVT or VVL, a single 2D `MAP x RPM` VE table cannot accurately track trapped mass across large IVC shifts; use 4D VE overlays or secondary VE/ignition tables indexed by cam phase or lift state.

## Calibration Procedure & Dependencies
1. Verify geometric compression ratio, cam timing marks, and intake VVT home/park position before building airflow or spark maps.
2. Separate Miller/Atkinson (large IVC retard or EIVC low-lift) operating zones from full-load Otto zones in both airflow (VE/VVE/Mapped Points) and base ignition tables.
3. Evaluate trade-offs on brake specific fuel consumption (`BSFC`) and combustion stability (`COV_IMEP < 3-5%`): excessive LIVC at very low RPM/load increases residual dilution and reduces effective compression temperature enough to cause misfire or sluggish burn.
4. When increasing boost on a Miller-cycle engine, verify intercooler outlet temperature (`IAT`) and exhaust backpressure (`EMP`): if `P_exhaust >> P_intake`, positive scavenging fails and hot residual gas erases the Miller knock-margin benefit.

## Failure Modes & Safety Limits
- **Hidden High Geometric CR in Spark Maps:** Advancing IVC from an Atkinson/Miller park angle toward BDC without proportionally retarding ignition abruptly raises `r_c_eff` and causes severe detonation.
- **Airflow Model Breakdown During Mode Switch:** Failing to switch VE/air-charge tables cleanly during EIVC/Otto cam-lobe transitions causes large transient lambda spikes (`+/-15-25%`) and torque steps.
- **Cold-Start Compression Deficit:** Deep LIVC during cranking/cold start reduces compression temperature below vaporization/ignition thresholds; ECUs must lock intake VVT at maximum-ECR park position until oil pressure and ECT permit Miller phasing.
