+++
id = "platform_hitachi_nissan_and_denso_subaru"
title = "Japanese OEM Platforms: Hitachi/Nissan (VQ/VR/QR) and Denso/Subaru (EJ/FA)"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["hitachi_nissan", "denso_subaru"]
keywords = ["Hitachi Nissan", "SH7058", "SH7059", "VQ35HR", "VQ37VHR", "VR30", "UpRev", "EcuTek", "K-multiplier", "BFS", "TP", "VTC", "VVEL", "Denso Subaru", "RomRaider", "MerpMod", "IAM", "DAM", "FLKC", "AVCS", "CL OL delay"]
sources = ["uprev_manuals", "ecutek_manuals", "romraider_docs", "merpmod_subaru"]
updated = "2026-12-03"
summary_l0 = "Contrasts Hitachi/Nissan (SH7058/SH7059, MAF -> TP/BFS, K-multiplier, VTC/VVEL, High/Low Det) and Denso/Subaru (g/rev load, IAM/DAM/FLKC knock, AVCS, MAF/SD blending) architectures."

[[edges]]
type = "related_to"
target = "maf_alpha_n_hybrid_load"
note = "Both Hitachi and Denso rely primarily on hot-film MAF scaling with secondary throttle/MAP models and RaceROM/MerpMod Speed Density extensions."

[[edges]]
type = "related_to"
target = "closed_loop_knock_octane_learning"
note = "Denso/Subaru IAM/DAM + FLKC/FBKC and Hitachi Main/High-Det interpolation are archetype OEM adaptive knock systems."

[[edges]]
type = "related_to"
target = "vvl_vvel_valvetronic_lift_control"
note = "Hitachi SH7059 (VQ37VHR) integrates continuous VVEL intake valve lift alongside VTC cam phasing."

[[citations]]
source = "uprev_manuals"
section = "UpRev Nissan Tuning Guide Rev2 & Resets Guide (MAF, K-Multiplier, Fuel Comp, Timing, IAVL)"
fact = "Hitachi/Nissan ECUs convert MAF voltage via a 64-point table and global K-Fuel Multiplier into theoretical base pulsewidth (TP / BFS) used as the primary load axis for Target AFR, Fuel Compensation, Main/High-Det Ignition, and VTC maps."

[[citations]]
source = "romraider_docs"
section = "RomRaider Tuning Wiki (MAF Scaling, Open/Closed Loop, IAM/FLKC & AVCS)"
fact = "Denso/Subaru ECUs index fuel, spark, and AVCS tables by engine load in g/rev = (MAF [g/s] * 60) / RPM, computing spark as Base + (IAM * Knock Correction Advance) + FBKC + FLKC."

[[citations]]
source = "merpmod_subaru"
section = "MerpMod Documentation (Speed Density Blending, Flex-Fuel, Launch & FFS)"
fact = "Open-source MerpMod and EcuTek RaceROM extend stock Denso/Hitachi SH7058/SH7059 binaries with MAF-to-SD blending, live Continental flex-fuel interpolation, map switching, launch control, and flat-foot shift."
+++

## L1: Core Invariants & Equations
- **1. Hitachi / Nissan Platform (`SH7055` / `SH7058` / `SH7059` / `RH850`, VQ25HR, VQ35DE/HR, VQ37VHR, VR30DDTT, VR38DETT):**
  - **Primary Load Currency -- Base Fuel Schedule (`BFS` / `TP` [ms]):**
    `BFS [ms] ~= (MAF [g/s] * K_multiplier) / RPM`
    Notice the architectural elegance (and critical trap!): **`BFS`/`TP` is simultaneously the base stoichiometric fuel pulsewidth AND the Load axis of Fuel Target, Fuel Compensation, Ignition Timing, and VTC tables!**
  - **Consequence of Changing `K-Multiplier` vs `MAF` Table:**
    - When changing **injectors**, scale `K-Multiplier` inversely with injector flow (`K_new = K_old * (Q_old / Q_new)`) + update `Injector Latency` + `Min Effective PW`! Because `BFS` scales down proportionally with bigger injectors, **rescale the Load (`BFS`) axes** of Timing, Fuel Target, and VTC tables OR use the platform's dedicated injector-flow constant (on newer VQ37/VR30 ROMs where `K` is decoupled from load)!
    - When changing **intake diameter** (dual cold-air intakes on VQ35HR/VQ37VHR!), rescale the **64-point `MAF` Voltage table** ONLY (keeping `BFS` physically true!).
  - **Key Hitachi Subsystems:**
    - **Fueling:** `Target AFR` + `Fuel Compensation (RPM x BFS)` (fine VE/trim matrix, keep near `100%` when MAF is right!) + dual-bank closed-loop wideband O2 (`A/F Sensor 1 B1/B2`).
    - **Ignition:** `Main Timing` vs `High-Detonation Timing` (blended via knock learning) + per-cylinder knock retard.
    - **Valvetrain & Idle:** `VTC` (intake hydraulic VTC + exhaust electromagnetic `eVTC` on VQ25HR/VQ35HR; intake VTC + continuous `VVEL` intake lift with fixed exhaust cam on VQ37VHR; intake electric `eVTC` on VR30) + mandatory **Idle Air Volume Learning (`IAVL`)** after throttle/battery service!
    - **Dual MAF / Dual Throttle (VQ25HR / VQ35HR / VQ37VHR / VR38):** Averages/sums Bank 1 and Bank 2 MAFs and coordinates synchronized dual DBW throttle bodies (check bank-to-bank MAF & STFT symmetry!).
- **2. Denso / Subaru Platform (`SH7055` / `SH7058` / `SH7059` / `RH850`, EJ20/EJ25, FA20/FA24):**
  - **Primary Load Currency -- Engine Load (`g/rev`):**
    `Load [g/rev] = (MAF [g/s] * 60) / RPM`
    (Independent of injector size! Changing injectors updates `Injector Flow Scaling [cc/min]` and `Latency` without shifting the `g/rev` load axis!)
  - **Key Denso Ignition Equation:**
    `Spark = Base_Timing(RPM, Load) + (IAM * KCA_Max(RPM, Load)) + FBKC + FLKC + IAT/ECT_Trims`
    - `IAM` (`DAM` on 32-bit/COBB, `0.0-1.0`): global octane multiplier; ANY drop below `1.0` (e.g., `0.75` or `0.50`) pulls `KCA_Max` across the ENTIRE map AND disables/reduces boost target!
    - `FBKC` (fast reactive retard) + `FLKC` (cell-learned persistent retard).
  - **Classic Denso CL-to-OL Transition Delay:** Stock Subaru ROMs enforce a `CL -> OL Fueling Delay` (`~0.5-1.5 s`) at moderate load for emissions, holding `lambda = 1.00` briefly while boost climbs -> calibrators zero `CL-to-OL Delay` and lower `OL Load Threshold` so rich protection arrives promptly as boost builds!

## Physical Principle & Equations

### 1. Why Hitachi `BFS` Load Shifting Trips Up Unprepared Calibrators
On older Hitachi SH7055/SH7058 ROMs (e.g., 350Z/G35 VQ35DE/HR): if you double injector size (`330 cc -> 660 cc`) and halve `K-Multiplier` without rescaling the `BFS` load axes, WOT `BFS` drops from `16 ms` to `8 ms` -> the ECU looks up **mid-load cruise ignition timing (`32 deg` instead of `18 deg`) at WOT** -> instant catastrophic detonation! Always check whether the target ROM indexes timing by `BFS` (raw `TP`) or an unscaled `Load` variable, and rescale `BFS` axes accordingly!

### 2. Denso / Hitachi Dual-Bank & Boxer Runner Imbalance
- On Subaru Boxer `EJ25`, Cylinder #4 sits beside the hot up-pipe/turbo exhaust collector and has the shortest/hottest path -> chronically knocks first! Use **Per-Cylinder Fuel/Spark Trims** (`+2-4%` fuel / `-1 to -2 deg` spark on Cyl #4 if needed) and verify equal-length header/cooling mods.
- On VQ35HR/VQ37VHR dual-intake engines, unequal intake filter restriction or dirty MAF on Bank 1 vs Bank 2 causes opposing Bank 1 / Bank 2 STFTs (`+8%` vs `-8%`) -> always log **both** banks separately!

## ECU Implementation Patterns
- **OEM Flashing Ecosystems:**
  - **Hitachi / Nissan:** `UpRev` (`Osiris`, `ARC` Launch/FFS/Rolling Launch/Map Switch), `EcuTek` (`ProECU` + `RaceROM`: Speed Density, Flex Fuel, Per-Gear Boost, Auto-Blip, Custom Maps), plus open-source `RomRaider` / custom SH7058/SH7059 ROM patches (CAN telemetry, map switching, rolling launch).
  - **Denso / Subaru:** `RomRaider` + `EcuFlash` + `MerpMod` (100% open-source SD/Flex/Launch/FFS/Map-Switch!), `COBB AccessTUNER`, and `EcuTek RaceROM` (dominant on FA20/FA24 D-4S dual-injection BRZ/WRX).

## Calibration Procedure & Dependencies
1. **Hitachi / Nissan:** Log Bank 1 & Bank 2 `MAF V`, `A/F Lambda`, `STFT/LTFT`, `BFS/TP`, `Ignition`, `Knock`, `VTC Int/Exh`, and `VVEL Lift` -> verify MAF balance -> scale MAF curve cleanly (`Fuel Comp` near `100%`) -> optimize `VTC` (and `VVEL` on VQ37) -> sweep `Main Timing` while keeping `High-Det` `4-6 deg` safer -> verify `IAVL` hot idle!
2. **Denso / Subaru:** Zero excessive `CL-to-OL Delay` -> verify `MAF` scaling (`STFT+LTFT <= +/-3%` cruise, wideband tracks `Primary Open Loop Fueling` WOT) -> tune `AVCS` -> calibrate `Base Timing` + `KCA_Max` (keeping `IAM = 1.00` with zero `FLKC`/`FBKC` across repeated pulls!) -> calibrate `Initial/Max WGDC` + `Turbo Dynamics` -> blend to `Speed Density` above `~4.4 V` MAF if approaching `~4.8 V` MAF ceiling!

## Failure Modes & Safety Limits
- **Unrescaled `BFS` Timing Axis After Injector Swap (Hitachi):** Commands high cruise spark advance at WOT -> instant severe detonation!
- **Ignoring Dropping `IAM`/`DAM` (`< 1.0`) on Denso/Subaru:** Signals real knock, bad gas, or mechanical rattle; never disable `IAM` learning to hide knock!
- **MAF Voltage Saturation (`> 4.75-4.90 V`) on Big-Turbo Subaru/Nissan:** Causes silent WOT lean-out above peak flow -> transition to larger MAF housing or `MAF/SD Blending`!
- **Forgetting `IAVL` Reset on Nissan After Intake/Throttle Work:** Leaves idle hung at `1300-1800 RPM` or stalling until Idle Air Volume Learn completes.
