# ECU Architecture Taxonomy & Cross-Platform Terminology

## 1. Major ECU Control Paradigms

| Class | Primary Control Axis | Representative Platforms | Core Calibration Mental Model |
|---|---|---|---|
| **Standalone Direct-Table** | Speed Density (MAP x RPM), Alpha-N (TPS x RPM), or MAF | MoTeC M1/M800, Link G4X/G5, MaxxECU, Haltech, ECUMaster, MS3, rusEFI, Speeduino | Explicit physical fuel equation (VE + target lambda + charge temp -> fuel mass -> injector PW). Direct spark, VVT, and boost tables; optional torque/DBW layer. |
| **OEM Torque-Based (European SI)** | Driver Wish Torque -> Indicated Torque -> Target Relative Air Charge (`rl_soll`) | Bosch Motronic ME7 / MED9 / MED17 / MG1, Siemens/Continental MS4x/MSD/SIMOS | Pedal requests torque (`Nm` or `%`). Torque limiters arbitrate requests; inverse efficiency cascade (`eta_spark`, `eta_lambda`, friction) converts torque into air path (slow: throttle/boost) and spark path (fast: timing retard). |
| **OEM MAF/Load-Primary (Japanese SI)** | Measured MAF (g/s) -> Engine Load (g/rev or base pulsewidth `TP`) | Hitachi (Nissan/Infiniti SH705x), Denso (Subaru, Toyota, Mazda), Keihin (Honda) | MAF transfer curve is the primary air truth (often blended with SD/alpha-N on transients). Load indexes fuel, spark, and VVT maps; modern variants wrap this inside a torque/DBW coordinator. |
| **OEM Coefficient / Multi-Point (US SI)** | Virtual VE coefficients or Cam-State Mapped Points (HDFX) | GM E38/E67/E92 (VVE), Ford Copperhead/MG1 (HDFX Mapped Points) | Handles high-DOF dual-VVT airflow without a single static VE grid: GM fits polynomial zone coefficients (`VVE`); Ford blends up to 16 discrete cam-angle `Mapped Points` for SD, borderline/MBT spark, and torque. |
| **OEM Air-Mass + Ionization** | Target Airmass (mg/comb) -> Torque & Boost | Saab Trionic T5 / T7 / T8 | Directly arbitrates airmass limiters (engine, gearbox, knock, EGT); T7/T8 use spark-plug ionization current for combustion phasing, misfire, and knock detection. |
| **OEM Diesel (CI / CRDI)** | Quantity-Based (`IQ`) or Torque-Based (`Nm -> IQ`) | Bosch EDC15 (IQ), EDC16/EDC17/MD1 (Torque), Denso/Delphi/Siemens CRDI | No throttle throttling for load; torque is set by injected fuel quantity (`IQ`, mg/str). Final IQ = `min(Driver Wish, Torque Limiter, Smoke/Lambda Limiter, Component Protections)` -> mapped to Rail Pressure, SOI, and Duration. |
| **Hybrid Supervisory (HEV / PHEV)** | System Wheel Torque -> ICE/EM Torque Split | Toyota THS (Power-Split), P0/P2/P3/P4 Parallel/Series-Parallel | High-level HCU/VCU splits wheel torque between ICE and electric machines using SOC window, battery power limits, catalyst light-off, and BSFC/ECMS optimal operating line. |

## 2. Cross-Platform Terminology Rosetta Stone

| Concept | Standalone (MS3/Link/Maxx/MoTeC) | Bosch Motronic (ME7/MED17) | Japanese OEM (Hitachi/Denso) | US OEM (GM/Ford) | Diesel (Bosch EDC16/17) |
|---|---|---|---|---|---|
| **Airflow / Load** | VE (%), MAP (kPa), MAF (g/s) | Relative load `rl` (%) | Engine Load (g/rev), `TP` (ms), MAF (g/s) | Cyl Air Mass (g/cyl), VVE / SD | MAF (mg/str), Boost (mbar abs) |
| **Injector Scaling** | Flow (cc/min) + Dead Time + SPW | `KRKTE`, `TVUB`, `TEMIN` | `K`-multiplier / Injector Scalar, Latency | IFR, Short Pulse Adder, Voltage Offset | Injector Duration (us / deg CA) vs Rail Press |
| **Target Mixture** | Target Lambda / AFR | `LAMFA`, `KFLBTS` (component prot.) | Primary Open Loop Fueling, Target AFR | EQ Ratio, Power Enrichment (PE) | Smoke Map (Lambda / MAF-to-IQ limit) |
| **Base / Optimal Spark** | Ignition Table (deg BTDC) | `KFZW` (base), `KFZWOP` (optimal/MBT) | Base Timing + Knock Correction Advance | High/Low Octane Spark, Borderline/MBT | SOI (Start of Injection, deg BTDC) |
| **Knock Adaptation** | Per-cyl Knock Trim / Retard | `KLR` / `wkra` / cylinder retard | `IAM` / `DAM` + `FBKC` + `FLKC` | Spark Knock Learn Factor (SKLF) | Combustion noise / piezo closed-loop SOI |
| **Torque Request** | Pedal -> DBW / Torque Table | `KFPED` -> `KFMIRL` / `KFMIOP` | Target Throttle / Torque Demand | Driver Demand / Virtual Torque | Driver Wish (`Nm`) -> `Nm2IQ` |
| **Boost Target** | Target Boost + WGDC FF + PID | `LDRXN` -> `rl_soll` -> `KFLDRL`/`KFLDIMX` | Target Boost + Initial/Max WGDC + TD | Desired Boost / Turbo Dynamics | Boost Target (mbar) + VGT/N75 Map |
| **Transient Fuel** | Wall-Wetting / EAE / Accel Enrich | `KFWK` / wall-film (`tau`, `X`) | Tip-in Enrichment / Async Injection | Transient Fuel Mass / Stomp Gain | Smoke Limiter / Boost-Delay IQ Cap |
