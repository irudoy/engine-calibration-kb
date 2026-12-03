+++
id = "turbo_compressor_turbine_maps"
title = "Turbocharger Compressor & Turbine Maps, Intercooling, and Exhaust Energy"
domain = "08-forced-induction"
kind = "physics"
profiles = ["si", "diesel", "motorsport"]
ecu_families = ["all"]
keywords = ["compressor map", "turbine map", "pressure ratio", "corrected mass flow", "surge line", "choke line", "overspeed", "isentropic efficiency", "intercooler effectiveness", "EMP", "backpressure", "twin scroll", "VGT", "VNT", "e-turbo", "A/R"]
sources = ["heywood_ice_fundamentals", "isermann_engine_control", "mit_261_ocw", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Covers compressor and turbine map physics (corrected flow, PR, surge, choke, efficiency), isentropic charge heating, intercooler effectiveness, EMP/MAP power balance, and scroll/VGT/e-turbo architectures."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Turbine-induced exhaust manifold pressure (EMP/MAP ratio) and intercooled charge density directly govern residual gas fraction, pumping loss, and trapped cylinder mass."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Compressor outlet temperature, intercooler effectiveness, and EMP-driven residual trapping control pre-compression charge temperature and end-gas knock margin."

[[edges]]
type = "affects"
target = "wastegate_feedforward_pid_boost_control"
note = "Turbine A/R, swallowing capacity, and rotor inertia determine boost threshold, spool dynamics, and required wastegate bypass authority."

[[edges]]
type = "affects"
target = "bov_recirc_and_fi_thermal_protection"
note = "Compressor surge margin, choke boundary, and altitude pressure-ratio increase define the physical envelope enforced by BOV and overspeed protections."

[[edges]]
type = "tradeoff_with"
target = "supercharger_roots_twinscrew_centrifugal"
note = "Exhaust-driven turbochargers recover waste exhaust enthalpy without direct crank drag, trading higher peak efficiency against boost threshold, rotor lag, and EMP."

[[citations]]
source = "isermann_engine_control"
section = "Sec. 4.4.1-4.4.2, Eqs. (4.4.8)-(4.4.44), pp. 193-201"
fact = "Corrected mass flow, isentropic compressor outlet temperature T2/T1 = 1 + (1/eta_c,is)*((p2/p1)^((gamma-1)/gamma) - 1), steady-state turbine-compressor power balance, and rotor angular-momentum dynamics J_tc*d(omega_tc)/dt = eta_m,tc*M_t - M_c."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Ch. 6, Sec. 6.8.3-6.8.5 (Compressors, Turbines & Matching)"
fact = "Centrifugal compressor maps bound stable operation between the low-flow surge line and high-flow sonic choke line; radial turbine peak efficiency occurs at blade-speed ratio U/C_s = 0.5-0.8, and pulse turbocharging preserves exhaust blowdown kinetic energy for faster transient response."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 20: Engine Turbo/Super Charging, Slides 5-12"
fact = "Turbomachinery torque scales with RPM^2, power scales with RPM^3, centrifugal blade root stress scales with rho_m * omega^2 * R_t^2, and electric-assisted or decoupled e-turbos eliminate low-speed lag and wastegate throttling."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Cylinder-Charge Control Systems: Exhaust-Gas Turbocharging & Intercooling, pp. 44-47"
fact = "Intercooling raises charge density while simultaneously lowering compression temperature, knock tendency, piston thermal load, and NOx; VTG vanes adapt effective turbine throat area across speeds but face severe thermal stress in gasoline exhaust."
+++

## L1: Core Invariants & Equations
- **Compressor Pressure Ratio (`PR_c`):** Always computed in absolute pressure across the compressor housing, including intake filter depression and intercooler drop:
  `PR_c = P_2,abs / P_1,abs = (MAP + dP_ic + dP_throttle) / (P_baro - dP_filter)`
  At altitude (`P_baro` drops), holding the same `MAP` sharply raises `PR_c` and corrected flow.
- **Corrected Mass Flow & Corrected Shaft Speed:** Map coordinates normalize inlet density and speed of sound to reference conditions (`T_ref`, `P_ref`):
  `m_dot_cor = m_dot * sqrt(T_1 / T_ref) / (P_1 / P_ref)`
  `N_cor = N_tc / sqrt(T_1 / T_ref)`
- **Isentropic Compressor Outlet Temperature:**
  `T_2 = T_1 * (1 + (PR_c^((gamma_c - 1) / gamma_c) - 1) / eta_c)` (`T` in Kelvin, `gamma_c ~= 1.4` for dry air, `eta_c` typically `0.65-0.78` in the efficiency island, dropping below `0.55` near choke).
- **Intercooler Thermal Effectiveness (`epsilon_ic`):**
  `epsilon_ic = (T_2 - T_ic,out) / (T_2 - T_amb)` -> `T_ic,out = T_2 - epsilon_ic * (T_2 - T_amb)` (typical automotive air-to-air: `0.65-0.82`; high-grade air-to-water: `0.75-0.90`).
- **Steady-State Turbo Power Balance (`P_c = eta_m * P_t`):**
  `PR_c = [ 1 + (m_dot_t * c_pt * T_3) / (m_dot_c * c_pc * T_1) * eta_tc * (1 - (P_4 / P_3)^((gamma_t - 1) / gamma_t)) ]^(gamma_c / (gamma_c - 1))`
  where `eta_tc = eta_c * eta_t * eta_m` (`~0.35-0.55` overall) and `P_3 / P_4` is the turbine expansion ratio (`ER_t`).
- **Rotor Lag Dynamics:** `J_tc * (d omega_tc / dt) = eta_m * M_t - M_c`. Spool time scales directly with rotating inertia `J_tc` and inversely with excess exhaust enthalpy (`m_dot_t * c_pt * T_3`) above the compressor load curve.
- **Hard Operating Boundaries:**
  - **Left of surge line:** Boundary-layer separation and LRC-type flow reversal -> violent pressure oscillations and thrust-bearing/wheel failure.
  - **Right of choke / top overspeed line:** Sonic Mach choking in inducer/diffuser -> `eta_c` collapses, `T_2` skyrockets, and shaft speed exceeds centrifugal stress limits (`sigma ~ rho_m * omega^2 * R_t^2`).
  - **Excessive `EMP / MAP` (`P_3 / P_2 > 2.0-2.5`):** Exhaust gas backflow during valve overlap spikes residuals, destroys VE, forces heavy spark retard, and risks exhaust valve float.

## Physical Principle & Equations

### 1. Centrifugal Compressor Map Regions
A centrifugal compressor accelerates inlet air axially into a rotating bladed impeller (imparting angular momentum per Euler's turbomachinery equation) and converts exit kinetic energy into static pressure inside a vaneless or vaned diffuser and volute. Because Reynolds number dependence is weak at high flow, compressor performance collapses onto a 2D map of `PR_c` versus `m_dot_cor` with superposed contours of constant corrected speed `N_cor` and isentropic efficiency `eta_c`:
- **Surge Line (Left Limit):** At low mass flow for a given `PR_c`, the blade incidence angle (`V_theta / V_x`) becomes excessive, stalling the impeller or diffuser boundary layer. Once flow blocks, pressurized charge piping discharges backward through the compressor until plenum pressure drops, flow re-establishes, and the cycle repeats (LRC acoustic resonance).
- **Efficiency Islands (Center):** Peak efficiency (`eta_c ~= 0.72-0.80`) forms elongated concentric islands running roughly parallel to the surge line. Sizing a compressor so WOT acceleration tracks through the center of the peak island minimizes charge heating and shaft power demand.
- **Choke & Overspeed Line (Right & Top Limits):** As mass flow climbs, local Mach number approaches `1.0` at the inducer throat or diffuser. Constant-speed lines drop nearly vertically: large increases in shaft RPM yield negligible extra mass flow while compressor efficiency falls sharply (below `0.60`), turning extra shaft work directly into heat. Peak safe shaft speed is bounded by centrifugal tensile stress at the wheel root (`sigma_max ~= 0.5 * rho_m * omega^2 * R_t^2`) and tip Mach shock losses.

### 2. Compression Heating and Intercooler Effectiveness
Every drop in compressor efficiency penalizes charge density exponentially through the outlet temperature equation:
`T_2 = T_1 + T_1 * (PR_c^((gamma_c - 1) / gamma_c) - 1) / eta_c`
For example, at `T_1 = 300 K` (`27 C`) and `PR_c = 2.5` (`~150 kPa` gauge boost at sea level):
- At `eta_c = 0.75`: `T_2 = 300 + 300 * (2.5^0.2857 - 1) / 0.75 = 420 K` (`147 C`).
- Pushing past choke to `eta_c = 0.55`: `T_2 = 463 K` (`190 C`), raising required shaft power by `36%` for the same mass flow.

An intercooler rejects this heat to ambient air or a coolant loop. Its net density gain depends on both thermal effectiveness `epsilon_ic` and core pressure drop `dP_ic`:
`rho_ic,out / rho_2 = ((P_2 - dP_ic) / P_2) * (T_2 / T_ic,out)`
An overly restrictive intercooler with large `dP_ic` forces the compressor to run at a higher `PR_c` just to achieve the same intake `MAP`, pushing the compressor closer to choke and raising `T_2` before the core.

### 3. Turbine Swallowing Capacity, Expansion Ratio, and EMP/MAP
A radial-inflow exhaust turbine expands hot exhaust gas from turbine inlet stagnation state `(P_3, T_3)` to downpipe pressure `P_4` across expansion ratio `ER_t = P_3 / P_4`. On a turbine map, corrected mass flow `m_dot_t,cor = m_dot_t * sqrt(T_3 / T_ref) / (P_3 / P_ref)` rises steeply with `ER_t` and then asymptotically flattens as the turbine volute throat or exducer chokes.
- **Turbine Power:** `P_t = m_dot_t * c_pt * T_3 * eta_t * (1 - (1 / ER_t)^((gamma_t - 1) / gamma_t))` (with `gamma_t ~= 1.33-1.35` and `c_pt ~= 1.15 kJ/(kg*K)` for hot exhaust).
- **Blade Speed Ratio (`U / C_s`):** Radial turbine efficiency peaks at `U / C_s ~= 0.55-0.70`, where `U` is rotor tip speed and `C_s = sqrt(2 * c_pt * T_3 * (1 - ER_t^(-(gamma_t-1)/gamma_t)))` is the isentropic spouting velocity.
- **A/R Ratio & EMP/MAP Coupling:** `A` is the turbine housing throat cross-sectional area and `R` is the centroid radius to the shaft axis. Smaller `A/R` accelerates exhaust gas into the rotor at lower mass flow (lowering boost threshold and improving spool) but chokes earlier at high RPM, driving `P_3` (`EMP`) sharply upward. Once `EMP / MAP > 1.5-2.0`, pumping losses (`PMEP`) and hot residual gas trapping increase rapidly, creating an asymptotic power ceiling where adding boost adds more heat and knock than net torque.

### 4. Scroll Geometry, VGT/VNT, and E-Turbo Architectures
- **Single-Scroll vs Twin-Scroll (Pulse Separation):** In a single-scroll manifold, exhaust blowdown pulses from cylinders firing sequentially interfere with cylinders still in valve overlap. A divided twin-scroll manifold and housing pair non-overlapping firing cylinders (e.g., `1-4` and `2-3` on a `1-3-4-2` inline-4) into separate volute passages. Preserving high-velocity pulse energy improves low-RPM turbine work and lowers boost threshold by `~300-600 RPM` while keeping overlap scavenging cleaner at high RPM.
- **Variable Geometry / Variable Nozzle Turbine (VGT / VNT):** Pivoting guide vanes around the turbine rotor vary the effective nozzle throat area and entry incidence angle continuously: closed vanes accelerate flow at low RPM for rapid spool; open vanes maximize swallowing capacity at high RPM to curb `EMP`. Standard on modern diesels (`EGT <= 850 C`); gasoline VGT requires exotic high-temperature alloys (e.g., Inconel) due to `950-1050 C` exhaust temperatures.
- **Electric-Assisted Turbo & Decoupled E-Turbo:** Mounting a high-speed electric motor-generator on the turbocharger shaft (or using an electrically driven e-compressor ahead of/parallel to the turbo) supplies immediate shaft torque `M_elec` during low-RPM tip-in, eliminating turbo lag independently of exhaust enthalpy. At high load, the generator can harvest excess turbine power instead of venting energy through a wastegate, reducing EMP and improving overall brake thermal efficiency.

## ECU Implementation Patterns
- **OEM Turbo-Model ECUs (Bosch MED17/MG1, BMW B58, VW EA855/EA888):** Embed compressor flow maps (`m_dot_cor`, `PR_c`), turbine swallowing models, estimated turbo shaft speed `n_tc_est`, and charge-air cooler temperature models directly in firmware. Desired torque converts to desired air mass, which maps to pre-throttle target pressure `plsol_w`, while modeled `n_tc` and `PR_max` cap target boost dynamically with altitude and IAT.
- **Pre-Throttle Boost Sensor (`pvdks` / TIP) vs Plenum `MAP`:** OEM turbo ECUs typically place a dedicated pressure/temperature sensor upstream of the throttle plate (post-intercooler) to measure true compressor discharge pressure even at part throttle, enabling closed-loop boost regulation and surge prediction independent of throttle restriction.
- **Standalone ECUs (Link, Emtron, MoTeC, MaxxECU, ECUMaster):** Typically map boost directly from `MAP` (or selectable pre-throttle `Boost Pressure`), optionally integrating a hall-effect turbo speed sensor (`Turbo Speed RPM`), `EMP` sensor, and pre/post-intercooler temperature sensors for datalogging, compressor-map plotting, and protective target clamps.

## Calibration Procedure & Dependencies
1. **Plot Engine Airflow on the Compressor Map Before Tuning Boost:** Calculate engine mass flow across RPM at target `MAP` and `IAT` (`m_dot_air = (MAP / (R * T_charge)) * V_disp * VE * RPM / 120`), add estimated intake/intercooler pressure drops (`dP_filter`, `dP_ic`) to obtain true `PR_c`, and verify the full-load operating line stays comfortably right of the surge line at peak torque and left of choke/overspeed at redline (including at maximum expected driving altitude).
2. **Instrument Intercooler Delta-T and Delta-P:** Log compressor outlet vs post-intercooler `IAT` and pre- vs post-intercooler pressure during back-to-back WOT pulls. A rapid rise in `IAT` across a single gear pull indicates either compressor operation past choke (`eta_c < 0.60`) or an undersized/heat-soaked intercooler core.
3. **Measure `EMP` on High-Output Builds:** Plumb an exhaust manifold pressure tap (with a coiled stainless cooling line to protect the transducer) on modified turbo setups. Track `EMP / MAP` across RPM; if `EMP / MAP` exceeds `2.0:1` and WOT VE rolls off while knock activity rises, the turbine housing or exhaust system is the physical bottleneck -- not fuel or spark calibration.
4. **Coordinate VVT Overlap with `EMP / MAP`:** Advance intake cam / add valve overlap only in regions where `MAP >= EMP` (or on twin-scroll setups during pulse troughs) to gain low-RPM spool scavenging; strip overlap rapidly at high RPM once `EMP` surpasses `MAP` so hot exhaust does not backflow into the cylinder.

## Failure Modes & Safety Limits
- **Compressor Surge Under Load (Low-RPM High-Boost Lug):** Requesting high `PR_c` at low engine mass flow (e.g., high gear WOT at `2000-3000 RPM` with an oversized compressor) drives the operating line across the surge boundary. Audible "chuffing" and sawtooth `MAP`/`MAF` oscillation rapidly destroy thrust bearings and fracture compressor blades; fix by lowering low-RPM boost target or adding ported-shroud / anti-surge hardware.
- **Choke & High-Altitude Overspeed:** Driving past the compressor choke line spikes `T_2` above `180-220 C`, causes severe knock, and accelerates the rotor beyond burst speed. At `2000 m` elevation (`P_baro ~= 80 kPa`), targeting the same `250 kPa` absolute `MAP` raises `PR_c` from `2.5` to `3.125` (+25%) and increases corrected flow by `+25%` -- requiring barometric target derating.
- **Turbine Over-Temperature & Thermal Cracking:** Sustained `EGT` above `~950 C` (standard cast iron / K418 housings) or `~1050 C` (Ni-Resist / Mar-M-247 / Inconel housings) cracks turbine scrolls, warps wastegate seats, and binds VGT vane rings.
- **Excessive `EMP` Valve Float & Head-Gasket Lift:** When `EMP` approaches `350-500+ kPa` gauge on high-boost small-turbine setups, exhaust pressure acting under the exhaust valve head can overcome seat spring pressure, causing valve float, loss of compression, and catastrophic piston-to-valve contact.
