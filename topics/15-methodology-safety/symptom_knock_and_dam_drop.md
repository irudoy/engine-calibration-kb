+++
id = "symptom_knock_and_dam_drop"
title = "Symptom: Persistent Knock Retard, Detonation, and Dropping Octane Multiplier (DAM/IAM/OAR)"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["knock retard", "DAM drop", "IAM drop", "OAR positive", "FLKC", "FBKC", "detonation", "false knock", "heat soak", "bad fuel", "oil ingestion", "PCV"]
sources = ["heywood_ice_fundamentals", "ecutek_manuals", "romraider_docs", "bosch_gasoline_mgmt", "link_pclink_help"]
updated = "2026-12-03"
summary_l0 = "Diagnostic triage for repeated knock retard and dropping IAM/DAM/OAR multipliers, cleanly separating real end-gas knock, oil/PCV contamination, hot IAT, and mechanical false knock."

[[edges]]
type = "related_to"
target = "knock_detonation_lspi_physics"
note = "End-gas autoignition kinetics explain why fuel octane, IAT, lean lambda, high EMP, and oil ingestion trigger real knock."

[[edges]]
type = "related_to"
target = "closed_loop_knock_octane_learning"
note = "Dropping DAM/IAM or rising OAR signals sustained knock crossing ECU thresholds."

[[citations]]
source = "ecutek_manuals"
section = "Subaru/Ford Knock Diagnostics (DAM/IAM/OAR & Real vs False Knock Isolation)"
fact = "Reducing ignition timing by 4-6 deg in the suspect RPM/load cell cleanly separates true combustion knock (retards/counts vanish immediately) from mechanical false knock (signal persists unchanged)."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Knock Control Diagnostics & Per-Cylinder Fault Localization"
fact = "Comparing knock activity across individual cylinders isolates single-cylinder injector/cooling/spark-plug defects from global fuel-octane, IAT, or boost-overshoot causes."
+++

## L1: Core Invariants & Equations
- **The 5-Second Real-vs-False Knock Isolation Test:**
  Temporarily pull **`4-6 deg` of ignition advance** in the exact `(RPM, Load)` zone where knock triggers (verify with det-cans if available!):
  - **Knock counts vanish immediately -> REAL DETONATION!** (Find and fix physical/calibration root cause!)
  - **Knock counts remain identical at the exact same RPM -> MECHANICAL FALSE KNOCK** (rattling heat shield, loose downpipe, forged piston slap, noisy valvetrain, failing bearing, or bad knock-sensor mount/torque!).
- **Global vs Single-Cylinder Knock Triage:**
  - **All Cylinders Knocking Equally:** Suspect **bad/low-octane fuel**, **high `IAT` / heat-soaked intercooler**, **overboost spike**, **global lean mixture**, **excessive base spark advance**, **over-advanced intake VVT**, or **oil vapor ingestion via PCV/crankcase breather** (oil lowers effective fuel octane by `5-10+ RON`!).
  - **One Specific Cylinder Knocking Chronically (e.g., Cyl #4):** Suspect **clogged/lean injector on that cylinder**, **uneven intake runner air distribution**, **localized cooling hot spot**, **wrong/damaged spark plug**, or **oil leaking past valve-stem seal / ring into that cylinder**!
- **Never Reset `DAM`/`IAM` or Raise Knock Thresholds Blindly:** Doing so removes protection without removing the cause of detonation.

## Observable Datalog Signatures
- **Real Thermal / Octane Knock:** Knock events cluster at **peak torque RPM (`3000-4800 RPM`)** and high load/boost, worsening on consecutive pulls as `IAT` climbs (`> 50 C`) and `ECT` rises; `FBKC`/`wkr` spikes `-2 to -6 deg`, `FLKC` builds persistent negative cells, and `DAM`/`IAM` drops (`1.00 -> 0.75 -> 0.50`) or Ford `OAR` drifts positive (`-1.0 -> -0.2 -> +0.4`).
- **Tip-In Transient Knock:** Single `-2 to -4 deg` knock hit strictly on rapid throttle stab / boost onset -> coincides with a `150-300 ms` **lean tip-in spike** or an overly advanced mid-load (`70-95 kPa`) ignition shelf!
- **False Mechanical Knock:** Repeatable knock hits at light/no load (`30-60 kPa`), clutch engagement, specific exhaust resonance RPM (e.g., `2800 RPM` steady cruise), or unaffected by `-5 deg` spark retard!

## Ranked Root Causes & Isolation Checks
1. **Verify Fuel Quality & Ethanol Content:** Sample/drain suspect pump gas or add `2-3` gallons of verified race/E85 blend (on flex-capable car) -- if knock disappears instantly, the station tank was sub-octane or degraded!
2. **Check `Lambda`, `dP_fuel`, and `IAT`/`ECT`:** Confirm WOT lambda hits target (`0.76-0.82` boosted pump gas), `dP_fuel` is flat, and `IAT < 50-55 C` (check air-to-water intercooler pump flow, blocked radiator/FMIC airflow!).
3. **Check PCV / Oil Ingestion:** Pull the charge pipe or intake manifold -- heavy liquid oil film coats combustion chambers with low-octane hydrocarbon mist (`RON < 30`!) and triggers severe knock & LSPI! Fit a proper baffled AOS / catch can and check turbo oil seals/ring blowby!
4. **Check Boost Overshoot & VVT Tracking:** Confirm `MAP_actual` isn't overshooting target (`+20-30 kPa` spool spike!) and both VVT banks track target without over-advancing intake cam!
5. **Inspect Spark Plugs & Compression:** Look for peppered black/silver specks on porcelain (detonation!), blistered electrodes (too hot plug heat range -> step 1 range colder!), or oily threads (ring/seal oil leak).
6. **Check Mechanical Rattles & Knock Sensor Torque:** Inspect loose downpipe brackets, clutch chatter, heat shields, solid engine mounts, and verify knock sensor boss is clean and torqued to exact spec (`~20 Nm`).

## Corrective Actions & Safety Checks
- Once physical causes (fuel, oil, IAT, boost overshoot, lean cylinder) are eliminated, trim base spark `-2 to -3 deg` in the knocking `(RPM, Load)` band and strengthen load-gated `IAT Spark Retard` (`-1 deg` per `8 C` above `45-50 C`).
- If one cylinder still leads knock on healthy hardware, apply targeted per-cylinder fuel (`+2-4%`) and spark (`-1 to -2 deg`) trims.
- Confirm `DAM`/`IAM` climbs cleanly back to `1.00` (or `OAR -> -1.0`) with zero `FLKC`/`FBKC` across three back-to-back 3rd/4th gear heat-soaked pulls!
