+++
id = "oem_vve_and_mapped_points"
title = "OEM Airflow Models: Bosch Relative Charge (rl), GM Virtual VE (VVE), and Ford HDFX Mapped Points"
domain = "03-airflow-load"
kind = "model"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["bosch_motronic", "gm_vve", "ford_hdfx", "hitachi_nissan"]
keywords = ["Virtual VE", "VVE", "GM Gen IV", "GM Gen V", "Ford HDFX", "Mapped Points", "OP", "Bosch rl", "fupsrl", "pirg", "relative air charge", "cam blending", "VCT"]
sources = ["bosch_funktionsrahmen", "bosch_gasoline_mgmt", "mxt_me7_med17_docs", "ecutek_manuals", "injector_dynamics_library", "universal_patcher_docs"]
updated = "2026-12-03"
summary_l0 = "Explains modern OEM multi-dimensional cylinder-charging architectures: Bosch relative load (rl) with internal residual offset, GM polynomial Virtual VE (VVE), and Ford HDFX cam-angle Mapped Points."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "All three OEM airflow structures are structured extensions of Speed Density cylinder-charging physics."

[[edges]]
type = "depends_on"
target = "maf_alpha_n_hybrid_load"
note = "OEM ECUs cross-check these internal cylinder-charging models against MAF sensors for steady-state adaptation and OBD plausibility."

[[edges]]
type = "related_to"
target = "gas_exchange_volumetric_efficiency"
note = "Explicitly parameterize slope (fresh-air pumping) and intercept (residual gas) across cam phasing and exhaust backpressure."

[[edges]]
type = "implemented_by"
target = "platform_bosch_motronic_and_edc"
note = "Bosch Motronic realizes linear cylinder charging via relative load rl = (p_br - pirg) * fupsrl."

[[edges]]
type = "implemented_by"
target = "platform_gm_vve_and_ford_hdfx"
note = "GM Gen IV/V use polynomial Virtual VE zones while Ford HDFX blends cam-pair Mapped Points."

[[citations]]
source = "bosch_funktionsrahmen"
section = "BGSRM / BGMSZS / BGSRM_RL (Relative Air Charge rl Calculation, VAG MED9.1)"
fact = "Bosch Motronic computes relative cylinder air charge rl = (p_br - pirg) * fupsrl, where fupsrl converts combustion-chamber pressure (p_br, derived from manifold pressure ps) minus internal residual partial pressure (pirg / pbrint) into normalized % cylinder fill."

[[citations]]
source = "ecutek_manuals"
section = "Ford Focus ST / RS & EcoBoost Tuning Guides (Mapped Points)"
fact = "Ford HDFX ECUs evaluate airflow, MBT/borderline spark, and torque across discrete cam-phase Mapped Points (OP0-OP14+) and weight-blend active points dynamically by live intake/exhaust VCT angles."

[[citations]]
source = "injector_dynamics_library"
section = "GM Gen IV Calibration Scaling & Injector Characterization"
fact = "GM Gen IV/V ECMs replace traditional lookup VE tables with piecewise 2nd-order polynomial zone coefficients (Virtual VE) representing air mass vs RPM and MAP across zone boundaries."
+++

## L1: Core Invariants & Equations
- **Why OEMs Left Simple 2D `VE(RPM, MAP)` Tables Behind:** Adding dual independent VVT (`60+ deg` intake and exhaust authority), variable intake runners (VLIM), turbo backpressure (`EMP`), and torque-based safety monitoring turns a 2D `VE(RPM, MAP)` table into a 5-6 dimensional surface that exceeds flash memory and calibration time unless factored physically.
- **1. Bosch Motronic Relative Air Charge (`rl` [%], ME7 / MED9 / MED17 / MG1):**
  `rl = (p_br - pirg) * fupsrl`
  - `p_br`: modeled combustion-chamber pressure (`hPa`), derived from intake manifold pressure `p_s` via `KFPBRK` / `KFPBRKNW`.
  - `pirg` (or `pbrint` in MED9): partial pressure of internal residual burned gas (`hPa`), governed by valve overlap (`KFPRG` / cam angles) and exhaust pressure.
  - `fupsrl`: pressure-to-relative-charge slope (`% / hPa`), incorporating charge temperature (`T_ans`/`T_mot` blend) and cylinder VE (`KFURL`).
  - `rl = 100%` represents a cylinder completely filled with standard dry air at `1013 hPa`, `273 K` (`~1.29 kg/m^3`); boosted engines routinely reach `rl = 180-280%+`.
- **2. GM Virtual Volumetric Efficiency (`VVE`, Gen IV E38/E67 & Gen V E92):**
  Instead of storing a large 2D lookup table, the ECM divides the `RPM x MAP` plane into rectangular **Zones** (defined by RPM/MAP zone boundaries) and stores a 6-term quadratic surface polynomial per zone:
  `AirMass_norm(MAP, RPM) = c_0 + c_1*MAP + c_2*MAP^2 + c_3*RPM + c_4*RPM^2 + c_5*MAP*RPM`
  plus separate VVT cam-angle offset/multiplier zones. Tuning tools convert the coefficients into a human-editable 2D table, then least-squares re-fit the polynomial coefficients (`Generate Coeffs`) before flashing.
- **3. Ford High Degree of Freedom Executive (`HDFX` / Mapped Points, EcoBoost & Coyote):**
  Defines `10-25` discrete **Mapped Points** (`OP0`, `OP1`, ..., `OPn`), each representing a fixed `(Intake Cam Angle, Exhaust Cam Angle)` pair (e.g., `OP0 = optimal stability`, `OP1 = max economy/overlap`, `OP2 = max WOT torque`). Every Mapped Point has its own `Speed Density Slope + Offset` (`SD Slope` = fresh air per kPa, `SD Offset` = residual intercept), `Borderline Spark`, `MBT Spark`, and `Inverse Torque` tables. At runtime, the ECU computes interpolation weights `w_i` (`sum(w_i) = 1`) from live cam angles and blends all active Mapped Points continuously.

## Physical Principle & Equations

### 1. The Slope-and-Intercept Cylinder Charging Law (Common Thread)
Across Bosch (`fupsrl`, `pbr`), Ford (`SD Slope`, `SD Offset`), and modern Hitachi/Denso/BMW Valvetronic ECUs, cylinder air mass at fixed RPM and cam angle is strikingly **linear** in manifold pressure `P_map` (the **Willans / linear charging approximation**):
`m_air(P_map) = Slope(RPM, Cam) * P_map - Offset(RPM, Cam, P_exh)`
- Physically, `Slope` represents intake port/valve breathing capacity and charge temperature density, while `Offset` represents the exhaust residual gas trapped in the clearance volume and drawn back during valve overlap.
- Because the function is nearly linear in `MAP`, parameterizing `Slope` and `Offset` requires far fewer calibration points than a dense `RPM x MAP` grid and extrapolates much more safely into high boost or deep vacuum.

### 2. GM VVE Zone Continuity & Boundary Physics
In GM E38/E67/E92 ECMs:
- Each zone covers a bounded `(RPM_min..RPM_max, MAP_min..MAP_max)` patch (plus separate manifold-switch / DOD / VVT modes).
- Because each zone's quadratic polynomial is fitted independently, abrupt calibration edits inside one zone create **step discontinuities across zone borders**, felt as sudden AFR jumps or torque glitches when crossing e.g. `2400 RPM` or `80 kPa`.
- Proper VVE calibration smooths the rendered VE grid across zone seams and checks maximum residual error after coefficient regeneration.

### 3. Ford HDFX Weighting & Cam-Schedule Coupling
In Ford Coyote / EcoBoost (Copperhead / MG1):
- The VCT scheduler selects optimal cam-angle targets via weighted blending of Mapped Points based on mode (`Stability`, `Economy`, `WOT`, `Cat Warmup`, `Optimal Torque`).
- If a calibrator modifies only `OP0` without checking which Mapped Points carry non-zero weight (`OP_weight_i > 0`) during the logged pull, the edit has little or unexpected effect! Always log active Mapped Point weights (`MP_Weight_0..N`) alongside `Intake/Exhaust VCT` and `Load`.

### 4. Bosch Motronic `rl` <-> Torque Cascade Coupling
In Bosch ME7/MED9/MED17/MG1:
- `rl` is the universal currency connecting **Torque Request** (`KFMIRL`: requested torque -> desired load `rlsol`), **Throttle/Boost Actuation** (`rlsol` -> `pssol` -> throttle angle & boost pressure), **Fueling** (`rk = rl * KRKTE * ...`), and **Ignition** (`KFZW(RPM, rl)`).
- Lying to the load model (e.g., intentionally under-scaling MAF or `KFURL` to bypass `rlmax` boost limits) breaks torque estimation (`KFMIOP`), transmission shift pressure, ESP intervention, and EGT/catalyst thermal protection!

## ECU Implementation Patterns
- **Bosch ME7 / MED9 / MED17 / MG1:**
  - `KFURL`: volumetric efficiency conversion factor (`fupsrl`) vs RPM and cam state.
  - `KFPRG`: internal residual gas partial pressure (`pirg`) vs RPM and cam overlap.
  - `BGSRM` / `BGMSZS`: reconciles HFM MAF measurement against modeled throttle flow (`msdk`) and cylinder fill (`rl`), updating multiplicative/additive airflow adaptations (`fra`/`ora`).
- **GM Gen IV / Gen V:**
  - `VVE` polynomial coefficients (`RPM x MAP` zones) + `Dynamic Airflow` high-RPM MAF transition + `Open/Closed Baro` & `VVT` modifiers.
  - Note: Gen IV/V ECMs enforce internal airflow-limit caps (`512 g/s` or `1024 g/s` depending on OS) requiring consistent **scaling** (e.g., 50% scaled MAF + VVE + IFR + torque tables together) on extreme forced-induction builds, as documented by Injector Dynamics.
- **Ford HDFX (EcoBoost / Coyote):**
  - `Mapped Point SD Slope` and `SD Offset` per `OP`, `VCT Cam Schedules`, `Cylinder Pressure` / `LSPI` limits, and `Torque Inverse` tables tied directly to the same Mapped Points.

## Calibration Procedure & Dependencies
1. **Never Bypass OEM Airflow Models -- Calibrate Them Honestly:** Keep physical `MAF`, `VVE`/`KFURL`/`SD Slope`, and injector data physically true so the downstream torque model, automatic transmission line pressure, and traction control remain accurate.
2. **Isolate SD/VVE From MAF During Calibration:**
   - On GM: temporarily fail MAF (or raise dynamic airflow RPM threshold) to calibrate VVE cleanly in open-loop/STFT mode; restore MAF and calibrate MAF transfer curve afterward so both models agree within `+/-2-3%`.
   - On Bosch: verify HFM (`MLHFM`) matches physical intake housing first, then adjust `KFURL` / `KFPRG` / `KFPBRK` only when cams, intake manifold, or exhaust backpressure change so `rl_actual` matches `rl_model` (`ps_w` vs `pvdkds_w` plausibility stays green).
   - On Ford HDFX: log `MP_Weight` channels; isolate or lock specific cam-angle pairs on a dyno to tune each active Mapped Point's `SD Slope` and `SD Offset`, then verify smooth blending during live VCT transitions.
3. **Verify Plausibility Monitors After Any Airflow Edit:** Confirm zero `P0068` (MAP/TPS correlation), `P0101` (MAF range/performance), or Bosch torque-monitor interventions during rapid tip-in, high-gear WOT, and decel.

## Failure Modes & Safety Limits
- **VVE Zone Boundary Discontinuity:** Poor polynomial fit creates sudden `5-15%` fuel step when crossing a GM VVE RPM/MAP zone line, causing stumble or knock spike.
- **Tuning Unweighted Ford Mapped Points:** Editing spark or SD tables on an `OP` with `0%` live weight produces zero change at the dyno until a different ambient/VCT mode activates that `OP` later on the street, causing unexpected knock or lean-out!
- **Under-Scaled Bosch `rl` Hack:** Deliberately corrupting `MAF` or `KFURL` to raise boost without raising `LDRXN`/`KFMIRL` causes the transmission to slip under underestimated torque and blinds EGT/component protection.
