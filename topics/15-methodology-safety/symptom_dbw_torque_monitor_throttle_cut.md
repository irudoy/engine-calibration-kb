+++
id = "symptom_dbw_torque_monitor_throttle_cut"
title = "Symptom: Unexpected DBW Throttle Closure Under WOT, Torque-Monitor Cut, and Limp-Home (P0606/P0068/P2101)"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["throttle closure", "DBW cut", "torque monitor", "Level 2", "P0606", "P0068", "P0101", "P2101", "P2135", "KFMIRL", "KFMIOP", "Torque Source", "IPC", "invisible wall", "limp home"]
sources = ["bosch_funktionsrahmen", "bosch_gasoline_mgmt", "mxt_me7_med17_docs", "me7_tuner_helper", "ecutek_manuals", "link_pclink_help"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for mid-WOT electronic throttle closure ('invisible wall') and DBW limp modes, isolating torque-model mismatches (KFMIRL/KFMIOP/IPC), MAF/MAP plausibility faults, and dual-track sensor drops."

[[edges]]
type = "related_to"
target = "oem_torque_structure_coordination"
note = "Forward/inverse torque model inconsistency or unraised torque limiters force OEM coordinators to close DBW under WOT."

[[edges]]
type = "related_to"
target = "electronic_throttle_dbw_control"
note = "Dual-track APS/TPS correlation faults or H-bridge tracking errors trigger instant DBW motor shutdown to mechanical limp crack."

[[citations]]
source = "me7_tuner_helper"
section = "KFMIRL, KFMIOP, KFZWOP & Level-2 Torque Intervention Triage"
fact = "When actual load rl exceeds KFMIOP's scaled axis or calculated torque exceeds Level-2 permitted limits (KFMIZUFIL), Bosch Motronic silently closes throttle angle (wdkba) or cuts spark even at 100% pedal."

[[citations]]
source = "ecutek_manuals"
section = "Ford/Nissan/Subaru Torque Source & DBW Plausibility Diagnostics"
fact = "Logging the ECU's native Torque Limiting Source flag alongside APS, TPS, Load, and Boost immediately identifies whether throttle closure originates from torque limits, traction/TCU requests, overheat, or plausibility faults."
+++

## L1: Core Invariants & Equations
- **First 10-Second Log Check (`APS` vs `TPS_target` vs `TPS_actual`):**
  1. **`APS == 100%`, `TPS_target` drops to `40-60%`, and `TPS_actual` follows `TPS_target` cleanly:** **INTENTIONAL ECU TORQUE / LOAD / SAFETY LIMITER!** (NOT a broken throttle body! Inspect `Torque Source`, `rlsol` vs `LDRXN`, `KFMIOP`, `TCU`/`ESP` CAN request, overboost protection, or thermal derate!)
  2. **`APS == 100%`, `TPS_target == 100%`, yet `TPS_actual` fails to track (`|Target - Actual| > 5-8%`) and suddenly drops to `~6-8%` mechanical limp:** **DBW ACTUATOR / WIRING / H-BRIDGE / CARBON BINDING FAULT!** (`P2101`/`P2119` -- motor cannot hold blade open against high boost airflow or H-bridge overcurrent tripped!)
  3. **`TPS` snaps abruptly to limp (`~6%`) and RPM clamps to `2000 RPM` with `P2135` / `P2122` / `P0606`:** **Dual-Track APS/TPS Voltage Correlation Fault** or **OEM Level-2 Torque Monitor Trip**!
- **Golden OEM Rule (Never Fight the Torque Model):** Closing DBW mid-pull on Bosch/Ford/GM/Hitachi/BMW ECUs almost always means the calibrator raised boost/airflow without aligning the **Torque Coordinator** (`KFMIRL`/`KFMIOP`/`KFZWOP`, Ford `Inverse/Forward Torque`, GM `Virtual Torque`) or **Secondary Airflow Plausibility (`P0068`/`P0101`)**!

## Observable Datalog Signatures
- **Bosch `KFMIOP`/`LDRXN` "Invisible Wall":** Driver holds `wped_w = 100%`; `rl_w` climbs smoothly to `195%` -> suddenly `rlsol_w` plateaus or `wdkba` closes from `100% -> 58%` while `zwist` pulls `-8 deg` -> `KFMIOP` max load axis stopped at `191%` or `KFMIRL` did not request enough `rlsol`!
- **Overboost Throttle-Intervention Bounce:** On modern MED17/MG1/EcoBoost/Subaru ECUs, when `MAP_actual` overshoots `MAP_target` by `+15-25 kPa` during spool, the ECU intentionally **closes DBW throttle to `50-70%`** to arrest the boost spike -> feels like a sudden mid-range power sag! (Root cause is boost feedforward overshoot, NOT the throttle!)
- **MAF/MAP Plausibility Trip (`P0068` / `P0101`):** Raised boost/intake flow pushes measured `MAF` `> 25%` above the stock `Max Expected Airflow vs TPS/RPM` plausibility table -> instant Tier-2 limp mode at `4500 RPM` WOT!
- **High-Boost Blade Blow-Shut (Mechanical):** Weak or worn DBW spring/motor stalls under `2.5+ bar` charge-pipe pressure differential, triggering `TPS Tracking Error` right at peak boost.

## Ranked Root Causes & Isolation Checks
1. **Log Native Limiting-Source Channels Immediately:**
   - *Bosch:* `wped_w`, `wdkba`, `rl_w`, `rlsol_w`, `rlmax_w`, `mifa`, `misol`, `mimax`, `plsol_w` vs `pvdkds_w`, `zwist` vs `zwsol`.
   - *Ford:* `Torque Source` enum, `IPC Torque Error`, `ETC Desired vs Actual`, `MAP Desired vs Actual`.
   - *GM:* `Torque Management Source`, `ETC Position`, `Airflow Plausibility`, `Trans Torque Req`.
   - *Standalone:* `E-Throttle Target vs Actual`, `Motor DC %`, `APS/TPS Sub-Main Error %`, `Active Limit Flags` (Traction, Boost Cut, EGT/ECT Limp).
2. **Check Boost Overshoot First:** If `TPS_target` closes right at peak spool while `MAP_actual > MAP_target`, fix **Base WGDC / Spool Offset** so boost tracks cleanly without tripping OEM overboost throttle closure!
3. **Check Forward/Inverse Torque Table Alignment:** Verify peak calibrated load (`rl` / `g/cyl`) sits strictly INSIDE the upper axis breakpoints of `KFMIOP` / `Forward Torque` / `Virtual Torque`, and verify `KFMIOP(KFMIRL(T)) ~= T` monotonically!
4. **Check External CAN Requesters (`TCU` / `ESP` / `Brake Switch`):** Confirm a sticking brake-light switch isn't activating **Brake-Override Throttle Cut**, ESP/TCS isn't intervening on mismatched tire diameters, and the automatic TCU isn't requesting torque limitation because transmission torque ceiling was hit!
5. **Check Physical DBW Hardware & Dual-Track Voltages:** Inspect TPS/APS connectors for pin fretting (notorious cause of intermittent `P2135`), verify `|Main - Sub| < 2%` across full engine-off sweep, and check H-bridge duty stays `< 70-80%` under steady WOT.

## Corrective Actions & Safety Checks
- Align forward/inverse torque models and secondary airflow plausibility tables truthfully to match the engine's actual modified breathing envelope -- **never** disable Level-2 torque monitoring or widen dual-track APS/TPS fault tolerances past safe limits (`3-5%`)!
- On standalone ECUs, always confirm that unplugging one TPS sensor still triggers instant H-bridge cutoff and limp rev limit after any DBW calibration edit.
