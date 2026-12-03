+++
id = "platform_gm_vve_and_ford_hdfx"
title = "North American OEM Platforms: GM Gen III/IV/V (VVE & Dynamic Airflow) and Ford Copperhead/MG1 (HDFX Mapped Points)"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["gm_vve", "ford_hdfx"]
keywords = ["GM Gen IV", "GM Gen V", "E38", "E67", "E92", "Virtual VE", "VVE", "Dynamic Airflow", "IFR vs MANVAC", "512 g/s limit", "Ford HDFX", "Copperhead", "Mapped Points", "OP", "Coyote", "EcoBoost", "LSPI limit", "Borderline spark"]
sources = ["injector_dynamics_library", "ecutek_manuals", "universal_patcher_docs", "pcmhammer_gm_docs", "banish_engine_mgmt"]
updated = "2026-12-03"
summary_l0 = "Details GM Gen III/IV/V (Dynamic Airflow, polynomial VVE zones, returnless IFR vs MANVAC, airflow scaling) and Ford Copperhead/EcoBoost/MG1 (HDFX cam-blended Mapped Points, MBT/Borderline spark)."

[[edges]]
type = "related_to"
target = "oem_vve_and_mapped_points"
note = "GM polynomial VVE zones and Ford cam-pair Mapped Points are the defining airflow/torque abstractions of these two OEM families."

[[edges]]
type = "related_to"
target = "injector_characterization_spw"
note = "GM uses IFR(MANVAC) + Voltage Offset + Short Pulse Adder, while Ford uses High Slope + Low Slope + Breakpoint + Voltage Offset."

[[edges]]
type = "related_to"
target = "oem_torque_structure_coordination"
note = "Both platforms enforce strict forward/inverse torque models coupled to 6/8/10-speed automatic TCUs and Level-2 safety monitors."

[[citations]]
source = "injector_dynamics_library"
section = "GM Gen IV Calibration Scaling, GM Injector Characterization & Ford Injector Characterization"
fact = "GM Gen IV/V ECMs enforce internal airflow/cylinder-airmass numeric ceilings (e.g., 512 g/s or 1.36 g/cyl on E38/E67), requiring coordinated fractional scaling of MAF, VVE, IFR, and torque tables when exceeded, while Ford uses dual-slope + breakpoint injector modeling."

[[citations]]
source = "ecutek_manuals"
section = "Ford Focus ST / RS & EcoBoost Tuning Guides (Mapped Points & Cylinder Pressure Limits)"
fact = "Ford HDFX blends active cam-angle Mapped Points dynamically across SD Slope/Offset, MBT Spark, Borderline Spark, and Inverse Torque, bounded by explicit LSPI and peak cylinder pressure limits."

[[citations]]
source = "universal_patcher_docs"
section = "UniversalPatcher GM PCM & Virtual VE Documentation"
fact = "Open-source GM tooling edits Virtual VE zone polynomials by rendering 2D RPM x MAP tables, adjusting cells against wideband error, and regenerating piecewise quadratic coefficients."
+++

## L1: Core Invariants & Equations
- **1. GM Gen III / IV / V Architecture (`P01`/`P59`, `E38`/`E67`, `E92`/`E90`/`E99`, LS/LT Engines):**
  - **Airflow Architecture (`Dynamic Airflow`):**
    - Below `High RPM Disable` (stock `~4000 RPM`): uses **Hybrid MAF + Speed Density (`VE` on Gen III, polynomial **`VVE`** on Gen IV/V)** -- VVE handles crisp throttle transients while MAF anchors steady state.
    - Above `High RPM Disable`: transitions to **100% MAF** (unless MAF is intentionally failed over for boosted SD operation, though retaining high-range frequency MAF + calibrated VVE gives OEM smoothness!).
  - **Injector Characterization (Returnless-Native):**
    - `IFR (Flow Rate vs MANVAC)` natively handles fixed-pressure returnless fuel rails (`dP = P_rail - P_map`)!
    - `Injector Voltage Offset (V_bat x MANVAC)` + `Short Pulse Adder (SPA)` + `Minimum Injector Pulse`.
    - `Transient Fuel`: physical `X-tau` (`Impact Factor` + `Boiling Time`).
  - **Ignition & Octane:** Dual `High Octane` and `Low Octane` spark tables blended continuously by `Octane Scaler (0..1)` based on knock retard; `Power Enrichment (PE)` enriches fuel cleanly above TPS/MAP/RPM thresholds (zero out stock `PE Delay` timers on performance tunes!).
  - **Coordinated Scaling Rule (Gen IV `512 g/s` / `1.36 g/cyl` Hard Numeric Cap):** On high-boost `E38`/`E67` builds exceeding internal 16-bit airflow ceilings, **scale ALL coupled tables by the EXACT same fraction** (e.g., `0.50x` on `MAF`, `VVE`, `IFR`, and `Torque` axes/values together so `PW = Air / IFR` stays invariant and transmission torque/shift tables stay mathematically aligned!).
- **2. Ford Copperhead / EcoBoost / MG1 Architecture (`HDFX` -- High Degree of Freedom Executive, Coyote V8, EcoBoost I4/V6):**
  - **Mapped Points (`OP0`..`OPn`) Paradigm:**
    Every major model (`SD Slope`, `SD Offset`, `MBT Spark`, `Borderline Spark`, `Forward Torque`, `Inverse Torque`) exists as a bank of **`10-25` discrete tables**, one per `(Intake Cam, Exhaust Cam)` angle pair (`OP`). Runtime outputs are continuous weighted sums `sum(w_i * Table_OP_i)` controlled by the live VCT cam scheduler!
  - **Injector Characterization (Dual-Slope Paradigm):**
    - `High Slope` (`lb/s`, linear upper flow), `Low Slope` (`lb/s`, steeper low-PW knee), `Breakpoint` (`lb/event`, transition mass between slopes), and `Battery Voltage Offset (ms)`.
    - Modern Gen 3 Coyote / EcoBoost dual-injection adds independent PFI and GDI injector banks + HPFP rail target + `DI/PI Split` maps!
  - **Spark Arbitration (`min(MBT, Borderline + Modifiers)`):**
    - `MBT Table` drives the torque model and EGT estimator (never corrupt it!).
    - `Borderline Knock Table` + `Octane Adjust Ratio (OAR, -1.0 to +1.0)` sets real knock-limited spark! Note: on Ford EcoBoost, **`OAR = -1.0`** = best premium fuel (adds maximum advance!), **`OAR = +1.0`** = worst regular fuel (retards advance!) -- **opposite sign convention** from Subaru `IAM`!
  - **Torque & Cylinder-Pressure Safety Guards:** Explicit `Torque Source` flag identifies the active limiter at every instant (Pedal, Turbo Overspeed, LSPI, Cylinder Pressure, Cat Over-Temp, Transmission, IPC Torque Monitor!).

## Physical Principle & Equations

### 1. GM Gen V (`E92` LT1/LT4/LT5) GDI + `VVE` Differences vs Gen IV
GM Gen V adds high-pressure GDI (`150-200 bar` cam-driven HPFP with `EOI`/`SOI` angle limits!), continuous dual-equal VVT, and **Virtual Torque Coefficients** (polynomial torque surfaces analogous to VVE). Because Gen V HPFP lobe flow is strictly bounded, E85 conversions on stock LT1/LT4 hardware rapidly hit **rail pressure drop** unless upgraded cam fuel lobe (`+32%`), larger HPFP/injectors, or auxiliary port injection is fitted!

### 2. Why Ford `OAR` & `Torque Source` Are Essential Datalog Channels
On Ford EcoBoost/Coyote, never guess why boost or spark is capped:
- Log **`Torque Source`** (exact integer enum telling you whether `LSPI`, `IPC Monitor`, `Cat Temp`, `Peak Cylinder Pressure`, `Turbo Speed`, or `Trans` is capping power!).
- Log **`OAR` (`Octane Adjust Ratio`)** alongside `Knock Retard` and `Mapped Point Weights (MP_Weight_0..N)`: if `OAR` drifts from `-1.0` toward `0.0` or `+0.5`, the ECU is detecting poor fuel or knock and globally pulling timing/boost!

## ECU Implementation Patterns
- **GM Tooling:** `HP Tuners`, `EFILive`, and open-source `PCM Hammer` + `UniversalPatcher` (full Gen III/IV open flashing and VVE coefficient editing).
- **Ford Tooling:** `HP Tuners`, `EcuTek ProECU / RaceROM` (EcoBoost/Focus ST/RS/Mustang), `COBB AccessTUNER` (EcoBoost), and `SCT / PCMTec` (deep Australian/global Ford Falcon/Mustang/EcoBoost calibration).

## Calibration Procedure & Dependencies
1. **GM Calibration Order:** Enter verified `IFR`/`Offset`/`SPA` -> disable `MAF` briefly to calibrate `VVE` cleanly across zones (smooth zone seams -> `Generate Coeffs`!) -> restore `MAF` and calibrate `MAF` curve so `VVE` and `MAF` agree within `+/-2%` -> zero `PE Delay` and set safe `PE` target lambda (`0.82-0.86` NA, `0.76-0.80` boosted) -> calibrate `High/Low Octane` spark -> verify `Virtual Torque` & `6L80/8L90/10L80` TCU shift pressures!
2. **Ford HDFX Calibration Order:** Enter exact Ford `High/Low Slope/Breakpoint/Offset` -> log `MP_Weight` and `Torque Source` -> calibrate `MAF` + active `Mapped Point SD Slope/Offset` -> verify `VCT` cam schedules -> tune `Borderline Spark` ONLY on active weighted `OP`s while leaving `MBT` physically accurate -> adjust `LSPI` / `Cylinder Pressure` / `Torque` limiters conservatively within mechanical rod/piston limits!

## Failure Modes & Safety Limits
- **Uncoordinated GM Airflow Scaling:** Scaling `MAF` by `0.5x` without scaling `VVE`, `IFR`, and `Torque` breaks transient fuel, stalls idle, and burns automatic clutches!
- **Editing Unweighted Ford Mapped Points:** Produces zero change on the dyno until a different weather/VCT state activates that `OP` on the street, causing surprise detonation!
- **Misreading Ford `OAR` Sign Convention:** Treating `OAR = -1.0` as "bad" (confusing it with negative knock retard) when `-1.0` actually means **maximum premium-octane advance**!
- **Forgetting GM `Power Enrichment (PE)` Delay:** Stock `E38`/`E92` ECUs hold `lambda = 1.00` for several seconds of WOT until `PE` delay expires -> lethal on supercharged/turbocharged builds!
