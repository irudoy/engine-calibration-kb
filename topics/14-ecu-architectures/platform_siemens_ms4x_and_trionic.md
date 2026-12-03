+++
id = "platform_siemens_ms4x_and_trionic"
title = "European OEM Platforms: Siemens/Continental BMW MS4x (MS41-MS45) and Saab Trionic (T5, T7, T8)"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["siemens_ms4x", "saab_trionic"]
keywords = ["Siemens MS41", "MS42", "MS43", "MS45", "BMW DME", "VANOS", "Alpha-N MS43", "Saab Trionic", "T5", "T7", "T8", "T7Suite", "BioPower", "airmass", "ion sense", "Direct Ignition Cassette"]
sources = ["ms4x_wiki", "trionic_t7_doc", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Summarizes Siemens/Continental BMW MS41-MS45 (MAF/load, VANOS cam maps, torque structure, custom patches) and Saab Trionic T5/T7/T8 (airmass torque control, BioPower flex, spark-plug ionization)."

[[edges]]
type = "related_to"
target = "maf_alpha_n_hybrid_load"
note = "Siemens MS41-45 use HFM MAF primary load with a secondary throttle Alpha-N substitute model used for plausibility and ITB/FI conversions."

[[edges]]
type = "related_to"
target = "vvt_cam_phasing_overlap_iegr"
note = "MS42/MS43/MS45 coordinate dual-VANOS intake and exhaust cam phasing tightly with load and ignition maps."

[[edges]]
type = "related_to"
target = "ion_sense_and_cylinder_pressure_feedback"
note = "Saab Trionic uniquely integrates spark-plug ionization sensing inside the Direct Ignition Cassette for cam-less sync, knock, and misfire."

[[citations]]
source = "ms4x_wiki"
section = "Siemens MS41, MS42, MS43 & MS45 Technical Wiki Documentation"
fact = "BMW MS41/42/43/45 use MAF load (mg/stroke) with secondary Alpha-N fallback (maf_sub), VANOS setpoint and fuel/spark deviation maps, and torque-based DBW coordination on MS43/MS45."

[[citations]]
source = "trionic_t7_doc"
section = "TuningSuites / Analyzing Trionic 7 (Airmass Control, Torque Limiters & BioPower)"
fact = "Saab Trionic 7/8 regulates turbocharged engines directly in requested airmass per combustion (mReq, mg/c) converted from pedal torque limiters, using ion-current feedback and BioPower ethanol adaptation."
+++

## L1: Core Invariants & Equations
- **Siemens / Continental BMW DME Family (`MS41` -> `MS42` -> `MS43` -> `MS45`, M52/M54 Inline-6):**
  - **Load Currency:** Cylinder air mass per intake stroke **`MAF_load [mg/stroke]`** (derived directly from HFM5 MAF sensor, with an internal **Secondary Alpha-N Substitute Table `ip_maf_sub`** for OBD plausibility and limp-home!).
  - **Evolution Across Generations:**
    - `MS41` (M52 single-VANOS, cable throttle): Basic 2-state VANOS (`on/off` solenoid with separate `ip_ti_ivvt` fuel deviation map).
    - `MS42` (M52TU dual-VANOS, hybrid cable/DBW): Full continuous intake & exhaust VANOS PID + dual-bank O2 + torque model intro.
    - `MS43` (M54 dual-VANOS, full DBW, huge open-source community patch ecosystem!): Full torque-based DBW (`ip_tqi_ref`, `ip_tqi_av`), native MAF ceiling (`~1024 mg/str`, extendable via open-source `MS43 Community Patchlist` for boost/MAP/flex/launch/ALS!).
    - `MS45` (late M54/M56): Expanded 32-bit torque monitoring, wideband LSU O2, stricter checksums.
  - **Key MS4x Tuning Nuance:** Modifying intake/cams/forced induction shifts true airflow away from `maf_sub_ivvt` (secondary throttle diagnosis table) -> update BOTH the primary HFM transfer curve AND `maf_sub` diagnosis/VANOS-load tables so VANOS load filtering and `P0101`/`P0068` plausibility stay clean!
- **Saab Trionic Family (`T5` -> `T7` -> `T8`, B204/B234/B205/B235/B207 Turbo):**
  - **Unique Architecture:** Combines **In-Cylinder Spark-Plug Ionization Sensing (`DIC`)** (zero cam sensor needed on T5/T7; direct per-cylinder knock, misfire, and combustion sync!) with an **Airmass-Based Torque Controller** (`T7`/`T8`):
    - **T5 (Speed Density MAP-native):** Direct `MAP x RPM` VE/boost/ignition control -- simple, legendary tuner-friendly turbo platform.
    - **T7 & T8 (Airmass `mg/c` Torque-Native):** Pedal -> `Torque Request [Nm]` -> `Gear / Engine / Manual / Auto Torque Limiters` -> `Airmass-to-Torque Conversion` -> **`Requested Airmass (`mReq`, `mg/combustion`)`** -> DBW throttle + `APC` boost valve PID closes the loop directly on **measured `mAir [mg/c]`**!
    - **BioPower Flex-Fuel (`T7`/`T8`):** Native factory sensorless ethanol adaptation (`E0-E85`) triggered on fuel-level refuel events via closed-loop lambda drift, scaling fuel, spark, boost, and ion-knock sensitivity automatically!

## Physical Principle & Equations

### 1. Why Trionic `T7`/`T8` Airmass Control Is Naturally Self-Compensating
Because `T7`/`T8` commands `mReq [mg/c]` (mass of air per combustion event, e.g., `1100-1400 mg/c`) rather than raw `MAP [kPa]`, the turbo boost PID automatically raises boost slightly on a hot summer day or high mountain pass (within compressor overspeed/knock limits) to deliver the **exact same physical torque** year-round!
- Rough Trionic torque sanity rule: **`Torque [Nm] ~= mAir [mg/c] / 3.1`** (on 2.3L B235 -> `1240 mg/c ~= 400 Nm`; `~3.4` divisor on 2.0L B205).

### 2. MS4x `VANOS Load` Filtering & Forced-Induction Patching
In `MS42`/`MS43`, the ECU intentionally blends live HFM MAF with `maf_sub_ivvt` (a throttle-angle/RPM table) to create a feedback-free `maf_ivvt` load signal for VANOS cam targets so cam movement does not create an oscillating feedback loop through MAF! On forced-induction MS43 builds (using the open-source `MS43 Community Patchlist` or `Alpha-N` mode), load indexing converts cleanly to `MAP` (Speed Density) with boost control, flex-fuel, and flat-foot shift integrated into the stock `512 KB` flash.

## ECU Implementation Patterns
- **MS4x Open Tooling (`MS4X Flasher`, `TunerPro` + open `MS4X` XDFs, `MS43 Community Patchlist`):** Full open documentation of memory maps, checksums, EWS immobilizer, SAP/rear-O2 configuration, and forced-induction Speed Density patches.
- **Trionic Open Tooling (`T5Suite`, `T7Suite`, `T8Suite`, `TrionicCANFlasher`):** Real-time CAN flashing/logging, built-in Airmass Result Viewer (predicting torque/power/limiting-source across RPM before flashing!), and open BioPower flex-fuel conversion workflows.

## Calibration Procedure & Dependencies
1. **Siemens MS4x:** Verify intake boot/DISA/CCV vacuum leaks (notorious M54 lean codes!) and healthy VANOS seals before tuning; calibrate `MAF` + `maf_sub` + `Fuel` + `Ignition` + `Dual-VANOS` together; always verify `MS4x` flash checksums.
2. **Saab Trionic `T7`/`T8`:**
   - Install **ONLY genuine OEM NGK resistor spark plugs** (`BCPR7ES-11` / `PFR6H-10` per spec) and a genuine healthy **Direct Ignition Cassette (`DIC`)** -- aftermarket plugs/coils blind ion-sense knock detection!
   - Inspect `Airmass Result Viewer` (`ECMStat.ST_ActiveAirDem` active limiting code: e.g., `10 = Pedal`, `20 = Max Engine Torque`, `25 = Special Mode`, `50 = Knock Airmass Limit`, `51 = Max Engine Speed`) in logs to confirm which limiter governs `mReq` at every RPM!
   - Keep `Torque-to-Airmass` conversion honest on automatic transmission Saabs so the TCU receives true torque values!

## Failure Modes & Safety Limits
- **Aftermarket Spark Plugs / Clone DIC on Saab Trionic:** Destroys ion-current knock detection -> silent detonation and cracked cast pistons (`B205/B235` weak stock pistons above `~300 hp`!).
- **M54 Vacuum / CCV / DISA Leaks on MS43:** Corrupts MAF load and LTFT; tuning around a leaky intake boot causes lean WOT once the leak worsens.
- **Faking `Airmass-to-Torque` Map on Trionic Automatic:** Tricks `T7` past torque limiters while starving the automatic transmission of clutch clamping pressure.
