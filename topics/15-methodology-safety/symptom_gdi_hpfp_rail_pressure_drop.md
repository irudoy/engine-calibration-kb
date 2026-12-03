+++
id = "symptom_gdi_hpfp_rail_pressure_drop"
title = "Symptom: GDI / CRDI High-Pressure Fuel Rail Drop, Injection Window Overrun, and P0087/P0088 Faults"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "diesel", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["HPFP", "rail pressure drop", "P0087", "P0088", "GDI lean", "EOI overrun", "spill valve", "MSV", "PRV", "E85 GDI", "LPFP drop", "CRDI rail sag", "CP4"]
sources = ["bosch_gasoline_mgmt", "bosch_diesel_mgmt", "ecumaster_manuals", "ecutek_manuals", "mxt_me7_med17_docs"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for GDI and CRDI high-pressure rail collapse (P0087/P0088), cam-lobe HPFP volume ceilings on E85/boost, LPFP feed starvation, and GDI crank-angle window overrun."

[[edges]]
type = "related_to"
target = "gdi_dual_injection_timing"
note = "GDI rail pressure collapse and crank-angle window overrun directly starve high-RPM direct-injected SI engines."

[[edges]]
type = "related_to"
target = "crdi_rail_pressure_multi_injection"
note = "Diesel CRDI rail pressure sag indicates HPFP flow ceiling, IMV/DRV fault, lift-pump starvation, or leaking injector return."

[[citations]]
source = "ecutek_manuals"
section = "Direct Injection HPFP Limits & E85 Rail Pressure Diagnostics"
fact = "When cam-driven GDI HPFP stroke volume saturates under high boost or high ethanol content, rail pressure falls sharply below target (P0087) even with spill-valve command pegged at 100%, requiring lower ethanol blend, upgraded HPFP, or auxiliary PFI."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Common-Rail High-Pressure Circuit Diagnostics (P0087 Low / P0088 High Rail Pressure)"
fact = "Rail pressure control deviations distinguish low-pressure feed starvation, IMV/DRV valve sticking, mechanical PRV opening, and excessive injector back-leakage."
+++

## L1: Core Invariants & Equations
- **Immediate Triage Distinction (Hardware Ceiling vs Control/Feed Fault):**
  Compare **`P_rail_target`**, **`P_rail_actual`**, **`HPFP Spill / IMV Duty`**, and **`LPFP (Low-Pressure) Feed Pressure`** on `>= 50 Hz` logs:
  1. **`P_rail_actual` sags `> 10-15%` below target while `Spill/IMV Duty` pegs at `100%` AND `LPFP` stays steady (`4-6 bar`):** **HPFP Mechanical Volume Ceiling Reached!** (Classic when pushing stock GDI pump on `E50-E85` or big turbo, or worn cam follower!).
  2. **`P_rail_actual` drops simultaneously as `LPFP` feed pressure drops below `3.0-3.5 bar`:** **In-Tank Lift Pump / Filter / Fuel-Pump-Controller Starvation!** HPFP cavitates instantly without positive inlet feed pressure!
  3. **`P_rail_actual` spikes ABOVE target (`P0088`) then crashes to `400-800 bar` limp:** Mechanical **Pressure Relief Valve (`PRV`)** popped open from rail pressure overshoot or sticking spill/DRV valve!
  4. **`P_rail_actual` stays flat on target, yet car blows black smoke / misfires / goes lean above `6000 RPM` on GDI:** **GDI Crank-Angle Injection Window Overrun (`EOI` pushing past `~90 deg BTDC` firing)** -> injector flow size (not pump pressure!) is too small for the available `~210 deg` intake/early-compression window!
- **Physical Scaling Reminder:** Because `Q ~ sqrt(P_rail)`, losing `30%` of rail pressure (`200 -> 140 bar`) drops instantaneous injector flow by **`16.3%`** (`1 - sqrt(0.70)`), forcing `PW` wider by `+19.5%` straight into the crank-angle window limit!

## Observable Datalog Signatures
- **GDI HPFP Saturation (e.g., EA888 / BMW B58 / LT1 / Subaru FA20 on E50+):** Between `3500` and `5000 RPM` at WOT (peak torque + high fuel demand while cam pump speed is moderate!), `P_rail_actual` peels away from `200 bar` target down to `120-150 bar`, `HPFP Demand` hits `100%`, `STFT` pegs `+20%`, and `Lambda` creeps lean (`0.80 -> 0.92`) -> triggers `P0087` limp!
- **CRDI Diesel Return-Leak / CP4 Wear:** Rail pressure tracks cleanly at idle/cruise (`300-900 bar`) but sags `200-400 bar` under 4th-gear WOT while `IMV` opens fully -> high injector back-leakage or worn HPFP plungers.
- **Mis-Phased Standalone GDI Spill Valve:** Rail pressure oscillates violently (`+/-30-60 bar` sawtooth) at every load because `Pump Cam Lobe Angle` is offset from true plunger stroke TDC.

## Ranked Root Causes & Isolation Checks
1. **Log Low-Pressure Feed (`LPFP`) Under Full Load First:** Never buy an expensive HPFP upgrade before confirming the in-tank LPFP holds `>= 4.0-5.0 bar` steady to redline (check fuel filter, pump voltage, and OEM PWM fuel pump controller duty!).
2. **Inspect HPFP Mechanical Cam Follower / Tappet & Lobe:** On cam-driven GDI pumps (especially VAG FSI/TSI EA113/EA888), a worn flat-tappet cam follower cuts plunger stroke and starves rail pressure progressively while risking cam-lobe destruction!
3. **Check Total Fuel Demand vs Ethanol Content:** Calculate required fuel volume (`E85` needs `+42-43%` more volume than `E0`!). On stock GDI HPFPs, verify whether reducing blend from `E85` to **`E30-E40`** restores flat rail pressure across the entire RPM band!
4. **Calculate GDI `EOI` Angle (`EOI_BTDC = SOI_BTDC - PW_ms * 0.006 * RPM`):** Confirm `EOI` finishes before `~90-120 deg BTDC` firing at peak RPM; if `PW_ms` exceeds `~5.0-6.0 ms` at `7000 RPM`, raise `P_rail_target` (only if HPFP has spare headroom!), shift fuel share to **PFI** (on dual-injection engines), or upgrade GDI injectors.
5. **CRDI Injector Leak-Off Test (Diesels):** Measure individual injector return-line volumes over `60 s` idle/crank -> any single injector returning `> 2-3x` the others bleeds rail pressure down under load and must be replaced (remember to program new **IMA code**!).

## Corrective Actions & Safety Checks
- **Never** ignore `P0087` or raise `P_rail_target` higher when the HPFP is already pegged at `100%` demand (commanding higher target pressure actually reduces mechanical efficiency and worsens collapse!).
- Arm a hard **Rail Pressure Deviation Safety Cut** (`P_rail_actual < P_rail_target - 15%` for `> 200-300 ms` under load -> drop boost to `0%` WGDC and clamp RPM/torque!).
- For stock GDI hardware pushed with ethanol, cap target blend (`E30-E50`), add an upgraded HPFP piston/cam lobe, or add ECU-integrated supplementary **Port Fuel Injection (PFI)** with full dual-stage modeling.
