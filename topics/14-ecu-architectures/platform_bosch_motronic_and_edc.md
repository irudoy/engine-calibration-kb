+++
id = "platform_bosch_motronic_and_edc"
title = "Bosch OEM Architectures: Motronic (ME7, MED9, MED17, MG1) and Diesel EDC (EDC15, EDC16, EDC17, MD1)"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["bosch_motronic", "bosch_edc"]
keywords = ["Bosch Motronic", "ME7", "MED9", "MED17", "MG1", "Bosch EDC", "EDC15", "EDC16", "EDC17", "MD1", "Funktionsrahmen", "KFMIRL", "KFMIOP", "LDRXN", "KRKTE", "TVUB", "KFZW", "KFZWOP", "KFLBTS", "SVBL"]
sources = ["bosch_funktionsrahmen", "bosch_gasoline_mgmt", "bosch_diesel_mgmt", "mxt_me7_med17_docs", "me7_tuner_helper", "zedsuite_edc_docs", "edc_mapdetection_docs"]
updated = "2026-12-03"
summary_l0 = "Maps Bosch gasoline Motronic (ME7 -> MED9 -> MED17 -> MG1) and diesel EDC (EDC15 -> EDC16 -> EDC17 -> MD1) functional modules, German map mnemonics, torque pipelines, and safety monitors."

[[edges]]
type = "related_to"
target = "oem_vve_and_mapped_points"
note = "Bosch Motronic computes relative cylinder air charge rl = (p_br - pirg) * fupsrl as the universal load axis across fueling, spark, and torque."

[[edges]]
type = "related_to"
target = "oem_torque_structure_coordination"
note = "Bosch pioneered the canonical three-level torque-based architecture (KFMIRL/KFMIOP/KFZWOP) used across modern OEMs."

[[edges]]
type = "related_to"
target = "bosch_edc_torque_smoke_iq_chain"
note = "Bosch EDC diesel ECUs enforce the Driver Wish -> Torque -> Smoke/Lambda -> IQ -> Duration/SOI limiting cascade."

[[citations]]
source = "bosch_funktionsrahmen"
section = "VAG MED9.1 EA827 TSI Funktionsrahmen (BGSRM, MDFAW, MDKOL, LAMKO, KLR, LDR)"
fact = "Bosch Funktionsrahmen documents every software module using standardized German mnemonics (KF = 3D map, KL = 2D curve, CW = codeword switch, rl = relative charge, zw = ignition angle, md = torque)."

[[citations]]
source = "mxt_me7_med17_docs"
section = "ME7 & MED17 Calibration Guides (Cross-Generation Map Mapping)"
fact = "Across ME7 (PFI), MED9/MED17 (GDI/Dual), and MG1 (TriCore/SPC5), the core torque-to-load-to-actuator physics remains consistent while adding GDI KRKATE/HPFP rail pressure, dual-VVT, and stricter Level-2 torque monitoring."

[[citations]]
source = "zedsuite_edc_docs"
section = "Bosch EDC15 & EDC16 Calibration Map Taxonomy"
fact = "EDC15 operates primarily in injected fuel quantity (IQ mg/str), while EDC16/EDC17/MD1 unify control in engine torque (Nm) converted via Nm-to-IQ maps and lambda-based smoke limiters."
+++

## L1: Core Invariants & Equations
- **Bosch German Mnemonic Decoder (Reads Any Funktionsrahmen Instantly!):**
  - Prefix: `KF` = 3D map (`Kennfeld`), `KL` = 2D curve (`Kennlinie`), `CW` = Codeword/config bitmask, `K` or `C` = scalar constant, `SV` = Single-Value limit.
  - Physical roots: `rl` = relative air charge (`%`), `rk` = relative fuel mass, `ps`/`pvdk` = manifold/boost pressure, `zw` = ignition angle (`Zuendwinkel`), `md`/`mi` = torque (`Moment`), `lam`/`la` = lambda, `kr` = knock control (`Klopfregelung`), `ld` = boost control (`Ladedruck`), `abg`/`cat` = exhaust/catalyst temp, `ti`/`te` = injection time.
- **Bosch Motronic Gasoline Core Map Dictionary (`ME7` -> `MED9` -> `MED17` -> `MG1`):**
  - **Airflow / Load:** `MLHFM` (HFM MAF curve), `KFURL` (pressure-to-rl slope `fupsrl`), `KFPRG` (internal residual gas partial pressure `pirg`), `BGSRM` (manifold filling model).
  - **Torque Structure:** `KFPED` (Driver Wish), `KFMIRL` (Desired Torque -> Target `rlsol`), `KFMIOP` (Actual `rl` -> Optimum Torque `miopt` & monitor ceiling!), `KFMIZUFIL` / `Level 2` torque monitor.
  - **Fueling:** `KRKTE` (PFI `ms/%`), `KRKATE` (GDI pressure-compensated `ms/%`), `TVUB` (dead-time vs `V_bat`), `TEMIN` (min PW), `FKKVS` (non-linear PW trim), `LAMFA` (driver lambda request), `KFLBTS` + `TABGSS` + `KFFDLBTS` (EGT/knock component protection enrichment).
  - **Ignition & Knock:** `KFZWOP` / `KFZWOP2` (MBT optimum spark for torque/EGT model!), `KFZW` / `KFZW2` (active knock-limited spark per VVT state), `KLR` / `WKRA` (knock retard + adaptive table).
  - **Boost (`LDR`):** `LDRXN` / `LDRXNZK` (max target `rl` normal / under knock), `KFLDHBN` (altitude compressor PR ceiling!), `KFLDIMX` (PID integrator clamp), `KFLDRL` (N75 solenoid linearization), `KFDLULS` (overboost deviation monitor).
- **Bosch Diesel `EDC` Evolution (`EDC15` -> `EDC16` -> `EDC17` -> `MD1`):**
  - **EDC15 (16-bit C167, VP37/PD/early CR):** Native `IQ [mg/str]` maps: `Driver Wish`, `Torque Limiter (RPM x Baro)`, `Smoke Limiter (RPM x MAF/MAP)`, `SOI (10 ECT maps)`, `Duration`, `Boost Target`, `N75`, `SVBL`.
  - **EDC16 (32-bit MPC5xx) & EDC17 (TriCore TC17xx):** Native **`Torque [Nm]`** architecture (`Driver Wish Nm -> Torque Limiters Nm -> Nm-to-IQ -> Lambda Smoke Limiter -> Duration(IQ, P_rail) + SOI + Rail Target + VGT/Boost`), adding DPF regen, piezo multi-pulse, and strict RSA/checksum tuning protection (`TPROT`).
  - **MD1 / MG1 (Modern TriCore Aurix / SPC5, 2018+):** Same physical torque/load core with expanded multi-injection GDI/CRDI, integrated 48V/PHEV hybrid torque coordinators, GPF/SCR emissions, and hardware HSM cryptographic lockouts.

## Physical Principle & Equations

### 1. The Golden Bosch Tuning Rule: Keep Physics Intact Across All Modules
Because Bosch Funktionsrahmen links **every** module (`Air -> Torque -> Spark -> EGT -> Boost -> TCU -> OBD`) through shared physical variables (`rl`, `miopt`, `etazwbm`, `tabgm`), breaking one model cascades errors everywhere:
- **Never** under-scale `MLHFM` or `KRKTE` to cheat boost/load ceilings.
- **Always** keep `KFMIOP` synchronized with `KFMIRL` when raising `LDRXN` past stock `rl` axis limits.
- **Always** preserve `KFLDHBN` (altitude pressure-ratio turbo overspeed guard) and `KFLBTS`/`TABGSS` (EGT component protection).
- **Always** verify **checksums** (and RSA signatures where applicable) before flashing -- a bad Bosch checksum bricks the ECU or refuses cranking (`P0601`).

## ECU Implementation Patterns
- **Dual-Injection `MED17` / `MG1` (e.g., VAG EA888 Gen 3, Audi 2.5 TFSI):** Runs both `KRKTE` (PFI) and `KRKATE` (GDI) with independent `TVUB` tables and a load/RPM-indexed PFI/GDI split-ratio coordinator.
- **Multi-Fuel / Octane Variants:** Many MED9/MED17 binaries include variant-coded spark sets (`KFZW`/`KFZW2` + `VKKRAQU`) and knock-adaptive enrichment (`KFFDLBTS`).

## Calibration Procedure & Dependencies
1. Always identify exact Bosch **Software Version / Calibration ID** and use a verified **A2L / DAMOS / XDF** definition matching exact byte addresses and scaling factors (never guess map factors across software versions!).
2. On every Bosch log, capture the diagnostic truth variables: `rl_w` (actual load), `rlsol_w` (requested load), `rlmax_w` (limited max load), `plsol_w` vs `pvdkds_w` (target vs actual pre-throttle boost), `ps_w` (modeled manifold pressure), `zwist` vs `zwsol` (actual vs requested spark), `wkrm`/`wkr[0..n]` (knock retard), `lamsbg_w` vs `lamsoni_w` (target vs actual lambda), `tabgm` (modeled EGT), and `nmot` (RPM).
3. Verify zero hidden torque intervention (`rlsol_w` tracks `LDRXN` cleanly, `wped_w = 100%` yields `wdkba = 100%` throttle with zero mid-pull DBW closure!).

## Failure Modes & Safety Limits
- **Hidden Torque Monitor Intervention (`rlsol < LDRXN` or DBW Snapping Shut):** Caused by mismatched `KFMIOP`/`KFMIRL` axes or unraised torque limiters (`KFMIZUFIL` / `MDMAXNMOT`).
- **Disabling `KFLBTS` or `KFLDHBN`:** Removes thermal protection on high-speed pulls and removes altitude overspeed protection on mountain passes.
- **Wrong Checksum / Bootloader Lock (`TPROT`):** Flashing an unsigned/bad-checksum binary over OBD bricks MED17/EDC17/MG1 requiring bench/boot recovery.
