+++
id = "symptom_high_load_lean_out"
title = "Symptom: Unexpected High-Load / WOT Lean-Out Under Power"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["WOT lean", "high load lean", "fuel starvation", "IDC 100%", "rail pressure drop", "MAF saturation", "MAP clipping", "fuel pump", "returnless dP", "HPFP drop"]
sources = ["injector_dynamics_library", "banish_engine_mgmt", "link_pclink_help", "bosch_gasoline_mgmt", "ecutek_manuals"]
updated = "2026-12-03"
summary_l0 = "Emergency diagnostic playbook for unexpected high-load/WOT lean-out, prioritizing fuel-pressure/HPFP collapse, injector duty saturation, MAF/MAP clipping, and unmetered air leaks."

[[edges]]
type = "related_to"
target = "hard_safety_limits_and_validation_gates"
note = "Unexpected WOT lean-out is an immediate red-flag stop condition capable of melting pistons within one pull."

[[edges]]
type = "related_to"
target = "injector_characterization_spw"
note = "Fuel pump pressure drop, uncompensated returnless dP, and IDC > 85-90% saturation directly starve WOT fuel delivery."

[[citations]]
source = "injector_dynamics_library"
section = "Fuel Pressure Explained & Returnless Differential Pressure Drop"
fact = "Under boost, a failing fuel pump, clogged filter, or uncompensated returnless fuel system reduces differential pressure across the injector (Q ~ sqrt(dP)), leaning out high-load fueling progressively as boost and RPM rise."

[[citations]]
source = "link_pclink_help"
section = "Fuel Pressure Safety, IDC Limits & MAP/MAF Sensor Range Clamping"
fact = "Hitting MAF voltage saturation (~4.8-5.0 V), MAP sensor ceiling, or 90-100% injector duty cycle caps calculated or physical fuel delivery while airflow continues climbing."
+++

## L1: Core Invariants & Equations
- **HARD SAFETY RULE: STOP FULL-LOAD PULLS IMMEDIATELY!** Never "keep pulling to see if it clears up" when measured WOT lambda drifts `> +0.05` leaner than target (e.g., `0.90+` when targeting `0.80` under boost)!
- **Five Primary Physical Causes (Check in Exact Log Order Before Editing VE!):**
  1. **Fuel Pressure / HPFP Collapse (`dP_fuel` drops as RPM/boost climbs):** Weak in-tank pump, clogged sock/filter, voltage drop at pump (`< 12 V`), unreferenced returnless pressure drop under boost, or GDI HPFP volume ceiling on E85!
  2. **Injector Duty Cycle Saturation (`IDC >= 90-100%`) or GDI Angle Window Overrun:** Injectors go static or run out of crank-angle window (`EOI` hitting late compression) -> adding more VE in software does **ZERO**!
  3. **Sensor Ceiling Saturation (`MAF >= 4.8 V` or `MAP >= Sensor Max`):** ECU stops seeing additional airflow/boost above sensor limit -> stops adding fuel while true air mass keeps climbing!
  4. **Ignition Misfire / Spark Blowout (False-Lean Wideband Artifact!):** Check if `Lambda` spikes sharply lean *synchronously with power break-up/stumble* while `dP_fuel`, `IDC`, and `PW` look normal -> dead coil/wide plug gap dumps raw `O2` into exhaust!
  5. **Uncompensated Ethanol / Fuel Change or Failed WMI Flow:** Running `E40-E85` on an `E0` tune (or a dead WMI methanol pump) leans mixture by `15-35%`!

## Observable Datalog Signatures
- **Fuel Pump / HPFP Starvation:** `PW` and `IDC` look normal (or CLL pushes `STFT` straight to `+15%` max clamp!), while **`dP_fuel` (or `P_rail_actual`) sags steadily** above `4500-5500 RPM` and `Lambda` creeps progressively leaner (`0.80 -> 0.86 -> 0.94`) right toward redline.
- **MAF / MAP Clipping:** `MAF_V` flatlines rigidly at **`4.85-5.00 V`** (or `MAP` flatlines at **`255 kPa`** on a 2.5-bar sensor) while `RPM` and true boost keep rising -> `PW` freezes or drops, `Lambda` climbs rapidly!
- **Injector Saturation (`IDC > 90%`):** `PW` hits `t_cycle` (`120000 / RPM`, e.g., `17.1 ms` at `7000 RPM`), `IDC` hits `95-105%`, `Lambda` climbs steeply near redline.
- **Spark Blowout / Misfire:** Sudden ragged lean spikes (`0.80 -> 1.05 -> 0.82`) accompanied by audible breakup/popping while `dP_fuel` is rock-solid and `IDC < 70%`.

## Ranked Root Causes & Isolation Checks
1. **Inspect `dP_fuel` / `P_rail_actual` vs `Target`:** Measure pump voltage directly at the fuel pump connector under load (`>= 13.0-13.5 V`; thin factory wiring drops `2-3 V` under high-current aftermarket pumps -> loses `25-35%` flow!). Replace clogged filter; verify 1:1 regulator vacuum/boost hose is intact!
2. **Inspect `IDC` & GDI `EOI`:** Compute `IDC = PW_total / (120000 / RPM) * 100`. If `IDC > 85%` (or GDI `EOI` late past `100 deg BTDC`), hardware is undersized -> lower boost/ethanol % or upgrade injectors/HPFP/add PFI!
3. **Inspect `MAF_V` & `MAP` Headroom:** Confirm peak `MAF_V <= 4.65 V` and peak `MAP <= Sensor_Max - 20 kPa` (remember cold winter air raises mass flow `+10%`!).
4. **Inspect `Ethanol %`, `WMI Flow`, and `Target Lambda`:** Confirm actual fuel in tank matches tune stoich, WMI flow sensor matches target, and OEM `CL-to-OL Delay` or `PE Delay` isn't holding `lambda = 1.00` during early WOT!
5. **Check Ignition & Exhaust Leaks:** Pull and inspect spark plugs (check gap `0.55-0.70 mm` on high boost, porcelain tracking, white/peppered overheat signs) and check pre-O2 exhaust flange leaks.

## Corrective Actions & Safety Checks
- **Never** compensate a dropping fuel pump or clipped MAF by cranking up VE cells to `150%`! Fix the physical fuel delivery or sensor range limitation first!
- Arm **`Differential Fuel Pressure Cut`** (`dP < target - 50-70 kPa`) and **`Boost-Gated Lean Protection`** (`lambda > target + 0.08` above `140 kPa`) so any future pump/filter failure cuts boost/RPM automatically before engine damage occurs.
- Inspect spark plugs and run a compression check if severe WOT lean-out (`lambda > 0.95` under `> 1.0 bar` boost) occurred with heavy knock.
