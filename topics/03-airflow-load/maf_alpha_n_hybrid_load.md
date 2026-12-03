+++
id = "maf_alpha_n_hybrid_load"
title = "MAF, Alpha-N, and Hybrid Airflow Load Estimation"
domain = "03-airflow-load"
kind = "model"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "siemens_ms4x", "hitachi_nissan", "denso_subaru", "gm_vve", "ford_hdfx"]
keywords = ["MAF scaling", "MAF transfer function", "Alpha-N", "ITB", "hybrid load", "TPS load", "MAF SD blend", "load axis", "g/rev", "plausibility", "BOV recirc"]
sources = ["bosch_gasoline_mgmt", "uprev_manuals", "ecutek_manuals", "link_pclink_help", "banish_engine_mgmt", "romraider_docs"]
updated = "2026-12-03"
summary_l0 = "Covers direct MAF mass-flow scaling, Alpha-N throttle-based load for ITBs and radical cams, and OEM/standalone MAF-plus-Speed-Density hybrid blending and plausibility strategies."

[[edges]]
type = "depends_on"
target = "airflow_pressure_temp_sensors"
note = "MAF transfer curve accuracy and clean TPS/Baro/IAT signals are prerequisites for MAF and Alpha-N load modeling."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Scaling a MAF curve on uncharacterized injectors bakes injector nonlinearity errors into airflow."

[[edges]]
type = "related_to"
target = "speed_density_ve_model"
note = "Hybrid OEM and motorsport ECUs combine steady-state MAF precision with Speed Density transient prediction and high-boost headroom."

[[edges]]
type = "tradeoff_with"
target = "speed_density_ve_model"
note = "MAF self-compensates for mechanical VE changes and altitude but is vulnerable to intake leaks, turbulence, and voltage saturation."

[[edges]]
type = "causes_symptom"
target = "symptom_high_load_lean_out"
note = "MAF voltage saturation (~4.8-5.0 V) caps metered airflow while actual engine air mass continues rising."

[[edges]]
type = "causes_symptom"
target = "symptom_idle_hunting_and_stall"
note = "Unmetered intake leaks or VTA BOV venting downstream of draw-through MAF cause idle surge and lift-off stalls."

[[edges]]
type = "implemented_by"
target = "platform_hitachi_nissan_and_denso_subaru"
note = "Hitachi/Nissan (MAF -> BFS/TP) and Denso/Subaru (MAF -> g/rev + SD blend) anchor load on hot-film MAF scaling."

[[edges]]
type = "implemented_by"
target = "platform_siemens_ms4x_and_trionic"
note = "Siemens MS41-MS45 pair HFM MAF primary load with a secondary Alpha-N throttle substitute model."

[[citations]]
source = "uprev_manuals"
section = "UpRev Nissan Tuning Guide Rev2 (MAF Table & K-Fuel Multiplier, pp. 9-14)"
fact = "Hitachi/Nissan OEM ECUs convert MAF voltage via a 64-point transfer curve into base injection pulsewidth (TP) scaled by the K-multiplier; any intake diameter change requires MAF curve recalibration rather than skewing target AFR."

[[citations]]
source = "banish_engine_mgmt"
section = "Engine Management: Advanced Tuning (MAF, Speed Density & Alpha-N)"
fact = "Alpha-N indexes fuel and ignition by TPS and RPM when manifold vacuum signal loses resolution (individual throttle bodies or extreme overlap cams), requiring barometric and IAT density corrections."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Air-Mass Determination: HFM + Secondary Load Model (Throttle/MAP)"
fact = "Bosch Motronic runs a primary HFM airflow measurement cross-checked continuously against a secondary throttle-angle/MAP model for transient manifold filling prediction and OBD plausibility monitoring."
+++

## L1: Core Invariants & Equations
- **MAF to Per-Cylinder Air Mass (4-Stroke):**
  `m_air [g/cyl] = (MAF [g/s] * 120) / (RPM * N_cyl)`
  **Normalized Load (`g/rev`):** `Load [g/rev] = (MAF [g/s] * 60) / RPM` (standard Subaru/Denso/RomRaider load axis; `Load_rel [%]` in Bosch Motronic normalizes `m_air` against standard sea-level cylinder displacement mass).
- **MAF Scaling Physics (Intake Pipe Diameter Change):**
  When moving a stock MAF element into a larger tube of inner diameter `D_new`, mass flow at a given sensor voltage scales roughly with cross-sectional area (minus boundary-layer differences):
  `MAF_new(V) ~= MAF_old(V) * (D_new / D_old)^2`
  Always treat the area-ratio scaling as a **starting estimate only**, then trim cell-by-cell against wideband O2 across the entire voltage/frequency curve.
- **Alpha-N (`TPS x RPM`) Load Model:**
  Used on engines with **Individual Throttle Bodies (ITBs)** or **extreme overlap camshafts** where `MAP` stays near `90-100 kPa` already at `25-30% TPS`, giving unusable MAP resolution. Because throttle area is highly nonlinear near idle, Alpha-N requires dense low-TPS breakpoints (`0, 1, 2, 4, 6, 9, 13, 18, 25, 35, 50, 70, 100%`) plus mandatory **Barometric Pressure** and **IAT/Charge-Temp** multipliers (`m_air ~ P_baro / T_charge`).
- **ITB Hybrid Load Mode (Best Practice for ITBs / Boosted ITBs):**
  Uses **Speed Density (`MAP`)** at low throttle/high vacuum (where `MAP` is clean and sensitive to idle/cruise airflow) and smoothly blends into **Alpha-N (`TPS`)** above a switchover curve (typically `~85-90 kPa MAP` or `15-25% TPS`), multiplied by `MAP / Baro` if turbocharged!
- **OEM MAF + SD Hybrid Architecture:** Steady-state airflow is anchored to `MAF` (auto-adapting to intake/head/cam variations and altitude), while rapid throttle transients and high-load failover use a **Speed Density / Throttle-Flow model** because MAF sits upstream of the intake plenum and measures *plenum filling flow* rather than instantaneous *cylinder entry flow*.

## Physical Principle & Equations

### 1. Why MAF Leads Cylinder Flow During Transients
A MAF sensor mounted upstream of the throttle body measures `m_dot_maf = m_dot_cyl + dm_plenum/dt`. When the throttle snaps open:
- Air rushes past the MAF to pressurize the intercooler piping and intake plenum (`dm_plenum/dt > 0`).
- Consequently, raw `m_dot_maf` temporarily *over-predicts* air actually entering the cylinders until plenum pressure stabilizes (and *under-predicts* during sudden throttle close).
- OEM ECUs (Bosch Motronic, GM, Ford, Hitachi, Denso) pass `MAF` through a **manifold filling model** (or blend with `SD` during high `dTPS/dt`) to compute true cylinder intake charge `m_dot_cyl`.

### 2. MAF Advantages vs Vulnerabilities
- **Strengths:** Directly measures true mass flow (automatically compensating for ambient baro, IAT, mild VE mods, and cam wear within linear range); smooth, crisp low-load drivability.
- **Weaknesses:**
  - **Pre-MAF / Post-MAF Leaks:** Any leak between MAF and cylinder head admits unmetered air (lean at idle/vacuum) or vents metered boost air (rich under boost, black smoke, bogging).
  - **Vent-to-Atmosphere (VTA) BOV on Draw-Through MAF:** Venting already-metered boost air to atmosphere on throttle lift causes massive momentary rich spikes (`lambda < 0.65`) and stalling. Always recirculate BOV downstream of MAF, relocate MAF to blow-through (if sensor supports it), or convert to Speed Density.
  - **Flow Turbulence & Reversion:** Sharp elbows right before the MAF or strong cam overlap back-pulses distort hot-wire readings; keep `>= 4-6` pipe diameters of straight section + honeycomb flow straightener upstream of the MAF sensor.

### 3. Alpha-N & Boosted Alpha-N Equation
For NA Alpha-N, `m_air_est = f_alphaN(RPM, TPS) * (P_baro / 101.325) * (293.15 / T_charge)`.
On turbocharged engines with ITBs (e.g., Nissan RB26DETT, BMW S54 turbo), multiply the Alpha-N base airflow by manifold pressure ratio (`P_map / P_baro`, or run `TPS` as VE load axis with `MAP` multiplying directly in the fuel equation) so boost pressure scales fuel linearly while TPS retains high-resolution throttle control.

## ECU Implementation Patterns
- **Hitachi / Nissan (UpRev, EcuTek):** Uses MAF voltage transfer table + `K-Fuel Multiplier` (global injector/displacement constant) + `Fuel Compensation` 3D trim map + `Throttle Flow Potential (TP)` secondary model for transient/plausibility cross-checking.
- **Denso / Subaru (RomRaider, COBB, MerpMod, EcuTek):** Primary MAF scaling curve (`V -> g/s`) at idle/cruise/mid-load; MerpMod and EcuTek RaceROM add `MAF / SD Blending` (e.g., 100% MAF at low load for OEM drivability, smoothly blending to 100% Speed Density above a set MAP/RPM/MAF-voltage threshold to eliminate MAF saturation on big turbos).
- **GM Gen III/IV/V:** Runs `Dynamic Airflow` -- uses pure SD/VVE below a configurable RPM threshold (default `~4000 RPM`) for transient tracking combined with MAF steady-state filtering, and pure MAF above that threshold (unless failed over to SD-only).
- **Siemens MS4x (BMW M52/M54):** Uses HFM MAF primary + secondary `Alpha-N` throttle model (`KF_MS_TPS` / `c_tpa`) used for limp-home and ITB conversions.
- **Standalone ECUs (Link, MoTeC, Emtron, MaxxECU, Speeduino):** Offer dedicated `ITB Mode` / `Dual Load Axis` (MAP at low load, TPS at high load) or `4D Overlay` (VE indexed by `RPM x MAP` with secondary `RPM x TPS` trim).

## Calibration Procedure & Dependencies
1. **MAF Scaling Workflow (Keep Fuel & Air Separate):**
   - Enter verified injector data first; never compensate wrong injector size by distorting the MAF curve.
   - Lock open-loop or log `STFT + LTFT` in closed-loop (`lambda = 1.00`) across low-to-mid MAF voltages (`idle` through `~3.0-3.5 V`), holding steady RPM/load for `>= 3 s` per voltage bin.
   - At high load/WOT (open-loop), log wideband `lambda_meas / lambda_target` vs exact `MAF Voltage` (or `Hz`) and apply smooth monotonic corrections: `MAF_new(V) = MAF_old(V) * (lambda_meas / lambda_target)`.
   - Verify the final curve is smooth and strictly monotonically increasing (`dMAF/dV > 0` everywhere, matching King's Law curvature).
2. **Alpha-N / ITB Workflow:**
   - Mechanically balance all individual throttle bodies with a flow synchrometer at idle and off-idle (`~2000 RPM`) BEFORE touching the ECU map!
   - Populate tightly spaced TPS breakpoints below `25% TPS`.
   - Verify `Baro` and `Charge Temp` compensations are active; test at a different ambient temperature or elevation to confirm compensation accuracy.

## Failure Modes & Safety Limits
- **MAF Voltage Clipping (`~4.8-5.0 V`):** Any airflow beyond max MAF table entry goes unmetered -> lean-out under rising boost/RPM. Always log peak MAF voltage (`< 4.6-4.7 V` safe ceiling) on cold-air pulls (air density rises `~10%` from `30 C` to `0 C`!).
- **MAF / Secondary Model Plausibility Trip (OEM ECUs):** Scaling a MAF curve substantially without updating OEM throttle-flow plausibility limits (`P0101` / `P0068` / Bosch `rlmax` / `mshfm` limits) triggers limp-home DBW closure.
- **Unbalanced ITBs on Alpha-N:** Cylinder-to-cylinder airflow imbalance makes cylinder 1 run rich while cylinder 4 runs lean even when collector wideband reads `1.00`, causing rough idle and uneven EGT/knock under load.
