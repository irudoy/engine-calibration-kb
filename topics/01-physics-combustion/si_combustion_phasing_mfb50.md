+++
id = "si_combustion_phasing_mfb50"
title = "SI Combustion Phasing, Flame Propagation, and MFB50"
domain = "01-physics-combustion"
kind = "physics"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["MFB50", "CA50", "MBT", "flame propagation", "burn rate", "ignition delay", "Wiebe", "peak cylinder pressure", "COV_IMEP", "spark timing", "combustion phasing"]
sources = ["heywood_ice_fundamentals", "mit_261_ocw", "isermann_engine_control", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Explains SI flame kernel development, turbulent burn duration, Wiebe heat release, and why placing MFB50 near 7-10 deg ATDC achieves Minimum advance for Best Torque (MBT)."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Advancing combustion phasing raises peak unburned end-gas pressure and temperature, increasing autoignition tendency."

[[edges]]
type = "related_to"
target = "otto_atkinson_miller_cycles"
note = "Finite burn duration and phasing shift real indicated work away from the ideal constant-volume Otto limit."

[[edges]]
type = "related_to"
target = "gas_exchange_volumetric_efficiency"
note = "Intake port tumble/swirl and residual gas fraction directly govern turbulent flame speed and early kernel delay."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Ch. 9: Combustion in Spark-Ignition Engines (Sec. 9.2-9.4)"
fact = "SI combustion consists of flame development angle (0-10% MFB), rapid burning angle (10-90% MFB), and wall-quench tail; optimum phasing places 50% mass fraction burned near 8-10 deg ATDC."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 9: SI Engine Combustion"
fact = "Turbulent flame speed scales roughly linearly with engine speed via piston-driven turbulence intensity, keeping rapid burn duration in crank-angle degrees relatively bounded across RPM."

[[citations]]
source = "isermann_engine_control"
section = "Combustion Modeling & Pressure-Based Phasing"
fact = "Peak cylinder pressure location (LPP ~= 14-17 deg ATDC) and MFB50 (~= 8 deg ATDC) serve as robust indicators of MBT phasing across speed and load."
+++

## L1: Core Invariants & Equations
- **MBT Phasing Target:** Maximum Brake Torque (MBT) occurs when roughly half the charge energy is released just after TDC so negative compression work before TDC balances reduced effective expansion ratio after TDC:
  - `MFB50 (CA50) ~= 7-10 deg ATDC`
  - Location of Peak Cylinder Pressure (`LPP`): `~= 14-17 deg ATDC`
- **Three Phases of SI Combustion:**
  1. **Flame development (`0-10% MFB`, `dTheta_d`):** Spark breakdown, plasma kernel formation, transition from laminar (`S_L`) to turbulent (`S_T`) flame. Highly sensitive to lambda, EGR/residual fraction, charge temperature, and local flow at the spark gap.
  2. **Rapid burning (`10-90% MFB`, `dTheta_b`):** Turbulent flame front sweeps across the chamber (`~20-35 deg CA` at mid/high load). Turbulence intensity `u'` scales nearly linearly with mean piston speed (`RPM`), so burn duration in crank degrees increases only modestly with RPM.
  3. **Completion / Wall quench (`90-100% MFB`):** Flame reaches cylinder walls and crevices.
- **Wiebe Heat-Release Approximation:**
  `x_b(theta) = 1 - exp(-a * ((theta - theta_0) / dTheta)^(m + 1))`
  (typical shape parameters `a ~= 5` for 99.3% completion, `m ~= 2.0`).
- **Torque Sensitivity Near MBT:** The torque-vs-spark-advance curve is flat near MBT (often `< 1%` torque loss for `2-3 deg` retard from MBT), while peak cylinder pressure (`PCP`) and knock tendency rise steeply when advancing through and past MBT. Never advance spark beyond MBT.
- **Combustion Stability Limit:** Cycle-to-cycle variability measured by `COV_IMEP = sigma_IMEP / mean_IMEP`. Drivability degradation begins above `3-5%` (idle/cruise), and misfire onset occurs near `10%`.

## Physical Principle & Equations

### 1. Laminar vs Turbulent Flame Speed
Laminar burning velocity `S_L` peaks slightly rich of stoichiometry (`lambda ~= 0.88-0.92`, equivalence ratio `phi ~= 1.08-1.14`) and increases with unburned gas temperature `T_u` while decreasing sharply with burned-gas residual dilution `x_b_res`:
`S_L = S_L0 * (T_u / T_0)^alpha * (P / P_0)^beta * (1 - 2.06 * x_b_res^0.77)`
Because `S_L` is only `~0.3-0.8 m/s` at ambient conditions, SI engines rely on intake-generated tumble and squish turbulence (`u'`) to wrinkle the flame front so turbulent flame speed `S_T >> S_L`:
`S_T / S_L ~= 1 + C * (u' / S_L)^n`
As RPM rises, `u'` increases roughly proportionally to piston speed, which is why spark advance does not need to increase linearly with RPM at constant load -- only the early laminar/kernel phase (`0-10% MFB`) requires additional crank-angle lead at high RPM.

### 2. Why MBT Exists (Work Balance Around TDC)
- **Too Early (Over-Advanced):** Large fraction of heat release occurs before TDC -> piston does heavy compression work against rising combustion pressure, peak pressure and heat transfer spike, NOx and knock surge, and net indicated work falls.
- **Too Late (Retarded):** Peak pressure occurs well after TDC when cylinder volume is already expanding -> lower effective expansion ratio, lower indicated torque, and much higher exhaust gas temperature (`EGT`) because expansion cooling is truncated.
- **Torque Efficiency Curve (`eta_spark`):** OEM torque-based ECUs model indicated torque drop as a smooth quadratic/lookup function of retard from MBT (`dSpark = spark_MBT - spark_actual`), typically `~0.99` at `3 deg` retard, `~0.95` at `8 deg` retard, `~0.85` at `15 deg` retard, and `~0.50` at `30-35 deg` retard (used for idle torque reserve and fast torque intervention).

### 3. Impact of Load, Lambda, and Residuals on Required Advance
- **Low Load / High Vacuum:** High residual gas fraction (`x_b_res` up to `15-25%`) and low cylinder density slow `S_L` -> requires large spark advance (`30-45 deg BTDC`) to keep `MFB50` near `8 deg ATDC`.
- **High Load / Boost:** Low residual fraction and high charge density speed combustion -> MBT advance drops (`10-24 deg BTDC`), and knock limits often force phasing later than MBT (`MFB50 = 12-22 deg ATDC`).
- **Rich vs Lean Mixture:** Slightly rich (`lambda ~= 0.85-0.90`) burns fastest -> requires slightly less advance for MBT than stoich (`lambda = 1.0`) or lean (`lambda > 1.15`).
- **Alcohol Fuels (E85 / Methanol):** Faster laminar flame speed + higher octane -> can reach true MBT even under high boost, requiring less advance at MBT than gasoline if knock-free, yet often tolerating much more advance than knock-limited gasoline.

## ECU Implementation Patterns
- **OEM Torque-Based ECUs (Bosch `KFZWOP` vs `KFZW`, Ford MBT vs Borderline, GM High/Low Octane):** Maintain a dedicated **MBT optimum spark table** (`KFZWOP` / MBT table) representing physical `MFB50 ~= 8 deg ATDC` separately from the **actual / knock-limited spark table** (`KFZW` / Borderline). The difference (`spark_MBT - spark_actual`) drives the torque efficiency model (`eta_spark`) and exhaust gas temperature estimator.
- **Standalone ECUs (Link, MoTeC, Emtron, MaxxECU, Haltech):** Typically store a single primary ignition table plus compensations for `ECT`, `IAT`, `Lambda`, `Flex/Ethanol`, and `VVT` cam angle. When tuning without in-cylinder pressure sensors, MBT is identified on a steady-state load-bearing dyno by sweeping spark advance until torque plateaus (`< 0.5-1%` gain for `+2 deg`) while staying safely below knock onset.
- **In-Cylinder Pressure / Ion-Sense Systems:** Motorsport M1 packages and Saab Trionic ion-current feedback can estimate `LPP` or `MFB50` directly cycle-by-cycle to close the loop on combustion phasing.

## Calibration Procedure & Dependencies
1. Lock physical crank trigger offset with a timing light across RPM before trusting any spark angle value in the ECU.
2. Sweep ignition on a steady-state dyno only after steady-state lambda matches target and VVT targets are fixed.
3. Advance in `1-2 deg` steps while logging torque, knock audio/sensor level, and EGT. Stop immediately upon reaching **either**:
   - **MBT plateau** (torque stops rising meaningfully; back off `1-2 deg` to the lower edge of the flat top for lower PCP and heat load), OR
   - **Knock threshold** (back off `2-4 deg` safety margin depending on fuel quality and knock-control authority).
4. Always re-check ignition tables after modifying VVT overlap, boost target, compression ratio, or fuel type (e.g., E0 -> E85).

## Failure Modes & Safety Limits
- **Over-Advancing Past MBT (The E85 / High-Octane Trap):** On high-octane fuels that do not audibly knock, advancing past MBT produces zero extra power while driving peak cylinder pressure (`PCP`) into rod-bending, head-lifting, or head-gasket-blowing territory.
- **Excessive Retard Under High Load:** Running `MFB50 > 25-30 deg ATDC` at WOT drives pre-turbine `EGT` past `900-950 C`, threatening exhaust valves, turbocharger turbine wheels, and catalytic converters.
- **Cyclic Misfire at Lean/High-EGR Part Load:** Slow flame kernel development pushes `COV_IMEP > 5%`, felt as surge/hesitation and logged as misfire faults.
