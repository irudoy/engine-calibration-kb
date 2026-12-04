+++
id = "mbt_vs_knock_limited_spark"
title = "Ignition Timing Calibration: MBT vs Knock-Limited Spark, Compensations, and Per-Cylinder Trim"
domain = "05-ignition-knock"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["ignition timing", "spark advance", "MBT", "knock limit", "KFZW", "KFZWOP", "borderline spark", "IAT spark retard", "ECT spark trim", "per-cylinder ignition", "dwell"]
sources = ["heywood_ice_fundamentals", "banish_engine_mgmt", "bosch_funktionsrahmen", "mxt_me7_med17_docs", "link_pclink_help", "maxxecu_webhelp", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Guides ignition advance mapping between MBT and borderline knock limits, IAT/ECT/lambda/VVT spark compensations, high-RPM dwell boundaries, and per-cylinder timing trim."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Verified physical base timing offset and zero hardware latency drift across RPM are mandatory before tuning spark tables."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "Ignition coil dwell vs battery voltage and high-RPM charge time limits govern reliable spark delivery."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Mixture lambda strongly shifts flame speed and knock threshold, requiring clean fueling before optimizing spark."

[[edges]]
type = "depends_on"
target = "vvt_cam_phasing_overlap_iegr"
note = "Cam phasing alters effective compression ratio and residuals, shifting both MBT and knock limits."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Spark advance directly sets MFB50 and peak cylinder pressure location."

[[edges]]
type = "constrained_by"
target = "knock_detonation_lspi_physics"
note = "High-load spark advance on pump gasoline is normally bounded by end-gas knock onset rather than MBT."

[[edges]]
type = "causes_symptom"
target = "symptom_knock_and_dam_drop"
note = "Excessive base spark advance, unsmoothed part-throttle timing shelves, or weak IAT retard trigger detonation."

[[citations]]
source = "banish_engine_mgmt"
section = "Ignition Timing Calibration & Dyno MBT Sweeps"
fact = "Advancing spark on a steady-state dyno increases torque up to the flat MBT plateau; advancing further yields zero torque gain while steeply escalating peak cylinder pressure and knock risk."

[[citations]]
source = "mxt_me7_med17_docs"
section = "ME7 Calibration Guide: Ignition (KFZW, KFZW2, KFZWOP)"
fact = "Bosch Motronic stores physical MBT optimum timing in KFZWOP (driving the torque model) and actual knock-limited base timing in KFZW/KFZW2 (per VVT state), applying additive IAT, ECT, and knock retard trims."

[[citations]]
source = "uprev_manuals"
section = "UpRev Nissan Tuning Guide Rev2 (Ignition Timing & High-Detonation Tables)"
fact = "Hitachi/Nissan ECUs interpolate ignition timing between a Main (premium) timing map and a High-Detonation safety map based on knock sensor feedback and octane learning."
+++

## L1: Core Invariants & Equations
- **Total Commanded Ignition Advance Equation:**
  `Spark_cmd = Spark_base(RPM, Load, VVT) + Trim_IAT(IAT, Load) + Trim_ECT(ECT, Load) + Trim_Flex(Ethanol) + Trim_Lambda + Trim_Cyl(i) - Knock_Retard(i) - Torque_Intervention`
- **Two Physical Ceilings -- Stop at Whichever Comes First:**
  1. **MBT Ceiling (Low/Mid Load NA, E85/Methanol Boosted):** Torque plateaus (`< 0.5-1%` gain for `+2 deg`). Back off `1-2 deg` onto the conservative knee of the plateau to slash peak cylinder pressure (`PCP`) and thermal stress for virtually zero power loss.
  2. **Knock Limit (High-Load Pump Gasoline, Boosted SI):** Borderline knock onset occurs *before* MBT (`MFB50 = 12-22 deg ATDC`). Back off **`2-4 deg` safety margin** below trace knock on dyno (using realistic street IAT and fuel octane).
- **Mandatory Thermal Compensations (Non-Negotiable for Street/Track):**
  - **IAT Spark Retard (Load-Gated!):** Pull `~1 deg` per `6-10 C` rise above `45-50 C` IAT **only under high load** (`MAP > 90-100 kPa`), keeping `0 deg` trim at light cruise so hot intake air does not hurt cruise economy or raise cruise EGT.
  - **ECT Spark Retard:** Pull `2-6 deg` progressively above `100-105 C` ECT to prevent runaway overheat-induced detonation; add modest advance (`+2-4 deg`) at cold light-load (`ECT < 40 C`) to offset slow cold flame speed (never under heavy load!).
- **High-RPM Ignition Trend Shape:** Across WOT RPM at constant boost, base timing dips to a **minimum right at peak volumetric efficiency / peak torque RPM** (highest cylinder filling + moderate burn time), then **ramps steadily upward** toward redline (`+0.5-1.5 deg` per `500 RPM`) as `VE` tapers and shorter millisecond crank period requires earlier kernel initiation.
- **Lambda-to-MBT Spark Coupling (Do Not Lean and Blindly Add Timing Together):** Laminar flame speed `S_L` peaks near `lambda ~= 0.86-0.90` (`phi ~= 1.11-1.16`). Therefore, leaning a rich WOT mixture from `lambda ~= 0.76-0.78` toward `0.81-0.86` **accelerates combustion** (lowering the advance required for `MFB50 ~= 7-10 deg ATDC`) while simultaneously reducing evaporative fuel cooling and knock margin. Expect MBT/safe spark advance to **stay flat or decrease**, never assume leaning allows extra timing without dyno torque and knock verification.
- **Per-Cylinder Spark Trim:** On engines with uneven cooling (e.g., rear cylinders #4/#6 running hotter coolant/air) or uneven intake runners, pulling `1-2 deg` selectively on the chronically knock-prone cylinder lets the remaining cylinders run closer to optimal phasing safely.

## Physical Principle & Equations

### 1. Coupling Between Spark, Torque, and Exhaust Gas Temperature (EGT)
- **Retarding spark by `5 deg` from MBT** at WOT typically costs only `~2-4%` torque while lowering peak cylinder pressure by `~15-20%` and raising pre-turbine `EGT` by **`~35-60 C`**.
- Conversely, **retarding spark excessively** (`15-25+ deg` late under high boost) can raise EGT so high (`> 950 C`) that exhaust valves and spark plug tips overheat, paradoxically triggering **hot-spot pre-ignition**! When pump-gas boost requires `> 12-15 deg` retard below MBT just to avoid knock, the correct engineering move is **less boost, better intercooling, or higher-octane fuel**, NOT endless spark retard!

### 2. Why Load-Gating IAT/ECT Trims Matters
Applying a 2D `IAT -> Spark Trim` table across all loads retards timing at highway cruise (`50 kPa`) during summer heat, raising cruise EGT and fuel consumption needlessly. Always use a **3D `IAT x Load` (or `MAP`-gated) spark compensation table** so thermal retard acts progressively only as cylinder pressure rises into knock territory.

### 3. Coil Dwell & High-RPM Energy Margin
Because breakdown voltage climbs linearly with cylinder gas density at ignition (`P_cyl`), high-boost WOT requires maximum safe coil charge (`E = 0.5 * L * I_p^2`). At high RPM, verify `Dwell_ms + Burn_time_ms < t_cycle_ms` (`120000 / RPM` for COP; `60000 / RPM` for wasted spark). If dwell gets clipped at `7500+ RPM`, ignition energy drops sharply right at peak boost -> misfire.

## ECU Implementation Patterns
- **Dual-Table / MBT-Separated OEM ECUs:**
  - **Bosch Motronic (`KFZWOP` + `KFZW` / `KFZW2`):** `KFZWOP` = MBT optimum (must stay physically accurate for torque model!), `KFZW`/`KFZW2` = active knock-limited base tables per VVT state, plus `KFZWWLNM` (warm-up) and `WK` (knock retard).
  - **Ford (`MBT Spark` + `Borderline Knock Spark` per Mapped Point):** ECU computes `min(MBT, Borderline + Modifiers)` at every cycle.
  - **GM (`High Octane` + `Low Octane` Spark Tables):** Scalar (`0..1`) interpolates smoothly between tables as knock occurs.
  - **Hitachi / Nissan (`Main` + `High Detonation`):** Blends toward High-Det map when knock is detected.
- **Standalone ECUs (Link, MaxxECU, Emtron, MoTeC M1, Haltech, ECUMaster):** Primary 3D `Ignition Table (RPM x Load)` + 3D `IAT Trim`, `ECT Trim`, `Flex/Ethanol Advance`, `VVT Trim`, `Per-Cylinder Trim`, and `Closed-Loop Knock Retard`.

## Calibration Procedure & Dependencies
1. Verify timing light sync (static + `5000 RPM` latency check), clean steady-state lambda, finalized VVT targets, and calibrated knock detection (`det-cans` + ECU knock channel).
2. **Start Safe:** Begin `4-6 deg` conservative in high-load cells; ensure smooth transitions from high-advance vacuum cruise (`32-42 deg`) down into WOT (`10-24 deg` NA / `6-18 deg` boosted) so part-throttle tip-in transitions never cross a high-advance shelf while MAP rises!
3. **Steady-State Dyno Sweep:** Hold each `(RPM, Load)` cell steady; advance `1-2 deg` per step while watching **Torque**, **Det-Cans/Knock Sensor**, and **EGT**:
   - Stop at MBT plateau (back off `1-2 deg`) OR trace knock (back off `2-4 deg`).
   - Smooth adjacent cells monotonically across RPM and Load (`dSpark/dLoad <= 0` as load rises; smooth dip at peak torque RPM).
4. **Verify Street/Track Heat Soak:** Perform repeated high-gear pulls back-to-back to elevate IAT (`+20-30 C`) and ECT, verifying `IAT Spark Trim` prevents late-pull detonation without killing drivability.

## Failure Modes & Safety Limits
- **Part-Throttle Tip-In Timing Shelf:** Leaving `35 deg` advance at `70-85 kPa` right beside `18 deg` at `100 kPa` creates a harsh knock zone during mid-throttle acceleration on turbo cars transitioning into boost. Smooth the `60-110 kPa` transition ramp!
- **Advancing Past MBT on E85 / Race Gas:** Zero power gained, `+25-40%` peak cylinder pressure spike -> bent connecting rods, lifted cylinder heads, and hammered rod bearings without a single audible knock event.
- **Excessive WOT Retard (`MFB50 > 25 deg ATDC`):** Rapidly pushes EGT `> 950 C`, burning exhaust valves, cracking turbine housings, and melting catalytic converters.
