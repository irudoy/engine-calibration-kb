# Engine Calibration Formulas Quick Reference

All equations use explicit SI or standard automotive units. Always check unit conversions (`kPa` vs `bar` vs `psi`, `K` vs `C`, `g/s` vs `mg/stroke`, `lambda` vs `AFR`).

## 1. Airflow, Density & Volumetric Efficiency
- **Ideal Gas Air Mass per Cylinder Cycle (4-stroke SI):**
  `m_air = (P_map * V_cyl * VE) / (R_air * T_charge)`
  where `P_map` in Pa (abs), `V_cyl` in m^3 (`V_disp / N_cyl`), `VE` dimensionless (0..1.3+), `R_air = 287.05 J/(kg*K)`, `T_charge` in K (`C + 273.15`).
- **Charge Temperature Approximation (blending IAT and ECT at low airflow):**
  `T_charge = T_iat + c_blend(RPM, Load) * (T_ect - T_iat)`
  where `c_blend` is larger at low airflow/idle (heat soak from runners/head) and approaches 0 at high WOT airflow.
- **MAF to Air Mass per Cylinder Combustion Event (4-stroke):**
  `m_air [g/cyl] = (MAF [g/s] * 120) / (RPM * N_cyl)`
- **Stoichiometric / Target Fuel Mass:**
  `m_fuel = m_air / (AFR_stoich * lambda_target)`
  Equivalence ratio: `phi = 1 / lambda`. Rich: `lambda < 1.0`; Lean: `lambda > 1.0`.

## 2. Injector Pulse Width & Flow Scaling (SI)
- **Effective Pulse Width & Total Pulse Width:**
  `PW_total = PW_eff + DeadTime(V_bat, dP_fuel) + SPW_adder(PW_eff)`
  `PW_eff [ms] = (m_fuel [mg] / Q_mass [mg/ms])`
- **Differential Fuel Pressure Flow Scaling (Bernoulli):**
  `Q_actual = Q_rated * sqrt(dP_actual / dP_rated)`
  where `dP = P_rail_abs - P_manifold_abs` (PFI) or `P_rail_abs - P_cyl_abs` (GDI).
  For a manifold-referenced 1:1 regulator on PFI, `dP` stays constant across vacuum/boost; for a returnless (fixed gauge) system, `dP` varies with MAP and must be compensated in the ECU.
- **Injector Duty Cycle (4-stroke sequential, 720 deg per cycle):**
  `t_cycle [ms] = 120000 / RPM`
  `IDC [%] = (PW_total [ms] / t_cycle [ms]) * 100`
  Practical ceiling: keep `IDC <= 85%` (90% absolute max) so injectors fully close between events.
- **Volumetric to Mass Flow (gasoline ~0.74-0.75 g/cc, E85 ~0.785 g/cc):**
  `Q_mass [g/s] = (Q_vol [cc/min] * rho_fuel [g/cc]) / 60`

## 3. Transient Wall-Wetting (Aquino / tau-X Fuel Film Model)
- **Film Mass Balance (per cycle or continuous time):**
  `dm_film/dt = X * m_dot_inj - (1 / tau) * m_film`
  `m_dot_cyl = (1 - X) * m_dot_inj + (1 / tau) * m_film`
  where `X` (0..1) is the fraction of injected fuel hitting the port/valve walls, and `tau` (s) is the evaporation time constant. Both `X` and `tau` increase strongly at low ECT and high MAP.

## 4. Combustion, Ignition & Knock
- **Optimal Combustion Phasing:** Target `MFB50 ~= 7-10 deg ATDC` -> peak cylinder pressure around `14-17 deg ATDC` (MBT).
- **Primary Cylinder Bore Knock Frequency (Draper approximation, 1st circumferential mode):**
  `f_knock [kHz] ~= 1.841 * c_sound / (pi * B) ~= 1800 / (pi * B_mm) ~= 573 / B_mm`
  (typical `c_sound ~= 950-1050 m/s` at burned-gas temp -> `560-615 / B_mm` kHz, e.g., `~6.7-7.1 kHz` for an `85 mm` bore; refine via FFT on actual knock sensor logs; higher modes appear at `~1.66x`, `~2.08x`, `~2.28x` fundamental).
- **Torque Efficiency Cascade (OEM Torque-Based SI):**
  `T_ind = T_opt(RPM, Load) * eta_spark(dSpark_from_MBT) * eta_lambda(lambda)`
  `T_brake = T_ind - T_friction(RPM, ECT) - T_pumping - T_aux`

## 5. Forced Induction
- **Compressor Pressure Ratio:** `PR = P_out_abs / P_in_abs` (note: intake filter/piping drop lowers `P_in_abs` below ambient `P_baro`).
- **Compressor Outlet Temperature (isentropic + efficiency):**
  `T_out = T_in * (1 + (PR^((gamma - 1) / gamma) - 1) / eta_comp)` with `gamma = 1.4` (`(gamma-1)/gamma = 0.2857`).
- **Intercooler Effectiveness:** `eps_ic = (T_comp_out - T_ic_out) / (T_comp_out - T_ambient)`.

## 6. Diesel (CI) & Alternative Fuels Key Numbers
- **Diesel Air-to-Fuel Ratio (Smoke Limit):** Stoich `~= 14.5:1`, practical full-load smoke limit `AFR >= 16.5-18.0:1` (`lambda >= 1.15-1.25`) to limit soot and EGT.
- **Diesel Brake Torque Estimate:** `P [kW] = T [Nm] * RPM / 9549`; rough specific fuel consumption `BSFC ~= 200-230 g/(kW*h)` -> quick sanity check on `IQ [mg/str]` vs expected torque (`m_fuel_total [g/s] = IQ [mg/str] * RPM * N_cyl / 120000000`).
- **Reference Fuel Properties (approximate):**
  - Gasoline (E0): Stoich `14.7`, LHV `~43.4 MJ/kg`, Latent heat `~350 kJ/kg`.
  - Ethanol (E100): Stoich `9.0`, LHV `~26.8 MJ/kg`, Latent heat `~840 kJ/kg`.
  - E85 (nominal 85% vol ethanol): Stoich `~9.8`, requires `~50%` more fuel mass (`~42-43%` more volume) than E0 at equal lambda (`~32-44%` mass / `~28-38%` volume across seasonal E70-E85 vs E10 pump gas).
  - Methanol (M100): Stoich `6.45`, LHV `~19.9 MJ/kg`, Latent heat `~1100 kJ/kg`.
  - Propane (LPG): Stoich `~15.5`, LHV `~46.3 MJ/kg`. Methane (CNG): Stoich `~17.2`, LHV `~50.0 MJ/kg`.
