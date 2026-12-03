+++
id = "symptom_vvt_tracking_and_bank_skew"
title = "Symptom: VVT Cam Tracking Error, Bank-to-Bank Skew, Opposite STFT Split, and P0011/P0016/P0021 Faults"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["VVT error", "cam skew", "bank to bank", "P0011", "P0012", "P0016", "P0021", "P0022", "OCV stuck", "VANOS", "AVCS", "VTC", "oil pressure VVT", "opposite STFT"]
sources = ["link_pclink_help", "maxxecu_webhelp", "bosch_gasoline_mgmt", "ms4x_wiki", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for VVT cam-phaser lag, stuck phasers, and Bank 1 vs Bank 2 angular skew on V/Boxer engines causing opposing fuel trims, uneven knock, and P0011/P0016/P0021 faults."

[[edges]]
type = "related_to"
target = "cam_phaser_ocv_pid_control"
note = "Oil pressure, OCV spool stiction, hold-duty drift, and PID clamping directly control phaser tracking accuracy."

[[edges]]
type = "related_to"
target = "vvt_cam_phasing_overlap_iegr"
note = "Even 5-10 deg cam-angle skew between banks shifts VE and effective compression ratio unequally, creating split fuel trims and single-bank knock."

[[citations]]
source = "link_pclink_help"
section = "VVT Cam Control Diagnostics, Offset Verification & Tracking Faults"
fact = "Measuring actual cam angle vs target across all banks simultaneously immediately isolates mechanical cam-timing skips (constant offset at 0% OCV) from hydraulic oil-pressure or OCV solenoid lag."

[[citations]]
source = "uprev_manuals"
section = "VQ35/VQ37 VTC Bank Diagnostics & Dual-Bank Fuel Trim Balancing"
fact = "On dual-bank V6 engines (VQ35HR/VQ37VHR), clogged VTC oil galleries, failing gallery gaskets, or sticky OCVs cause one bank to lag target VTC angle, producing immediate bank-to-bank A/F split and P0011/P0021 codes."
+++

## L1: Core Invariants & Equations
- **Two Completely Different Physical Causes (Separate Immediately at `0%` OCV Duty!):**
  1. **Constant Angular Error Even at `0%` OCV Duty (Idle Park Position):** `Actual != 0 deg` (e.g., stuck at `+8 deg` or `-12 deg` -> **`P0016` / `P0017` Crank-Cam Correlation**): **MECHANICAL TIMING ERROR!** (Stretched timing chain, slipped belt/sprocket tooth, broken phaser locking pin, or wrong `Cam Angle Offset` in standalone ECU!). Software PID CANNOT fix a jumped tooth!
  2. **`0.0 deg` Clean at Park, Yet Cam Lags Target (`|Target - Actual| > 4-8 deg`) When Active -> `P0011` / `P0021` (Over-Retarded / Slow Response):** **HYDRAULIC / OCV / PID FAULT!** (Low hot oil pressure, clogged OCV mesh filter screen, worn phaser vane seals, blown gallery gasket, wrong `Duty_hold`, or wrong OCV polarity!).
- **Bank-to-Bank Skew Signature on V6 / V8 / Boxer Engines:**
  When Bank 1 tracks `30 deg` intake advance while Bank 2 lags at `10 deg` during mid-RPM load:
  - Bank 1 traps `+10-15%` more air than Bank 2 -> **Bank 1 runs LEAN (`STFT1 = +10%`) and knocks**, while **Bank 2 runs RICH (`STFT2 = -10%`)** (especially on single-MAF or common-plenum engines)!
  - Healthy dual-bank symmetry invariant: **`|Cam_Bank1 - Cam_Bank2| <= 1-2 deg CA`** across steady state and transients!

## Observable Datalog Signatures
- **Low Hot Oil Pressure / Gallery Gasket Leak (Notorious on VQ35HR / VQ37VHR / Subaru EJ):** Cold engine (`ECT = 40 C`, thick oil `3.5 bar`) tracks VVT targets cleanly (`0 deg` error); once oil reaches `100 C` (`P_oil` sags below `1.0 bar` at low RPM), Bank 1 or both banks fail to advance past `10-15 deg` while `OCV Duty` pegs at `90-100%`!
- **Clogged OCV Screen / Sticky Spool:** One bank trails target sluggishly by `0.5-1.5 s`, then suddenly snaps past target with `8-15 deg` overshoot (stiction breakaway!), triggering `P0011`/`P0021`.
- **PID Integrator Windup at Mechanical Stop:** Target table requests `48 deg` on a `42 deg` mechanical phaser -> `OCV Duty` winds up to `100%` -> when lifting throttle (`Target -> 0 deg`), cam stays stuck at `42 deg` for `1-2 seconds`, causing violent idle stumble and stalling!

## Ranked Root Causes & Isolation Checks
1. **Verify Mechanical Oil Pressure With a Calibrated Gauge (Hot Idle + `3000 RPM`):** On hydraulic VVT engines, low hot oil pressure (worn pump, blown VQ rear paper gallery gaskets, sheared oil viscosity, low oil level) is the #1 root cause of sluggish VVT!
2. **Compare `Cam_Actual` at `0%` OCV Duty Across All Banks:** Must read `0.0 +/- 1.0 deg` steady on every cam; any static offset indicates stretched chain/jumped timing mark or wrong standalone cam offset calibration.
3. **Swap Bank 1 and Bank 2 OCV Solenoids (Fastest Hardware Isolation!):** Inspect and clean fine mesh oil screens; swap OCVs left-to-right -> if tracking lag follows the solenoid, replace the OCV; if lag stays on the same bank, suspect the cam phaser seals, oil gallery pressure, or cam sensor!
4. **Inspect `Duty_hold` & Standalone PID Clamps:** Check `OCV Duty` required to hold `20 deg` steady at hot `2500 RPM` on Bank 1 vs Bank 2 separately (they often differ by `2-5%`!). Ensure target VVT tables stay `2-3 deg` inside physical mechanical stops so the integrator never winds up!
5. **Check Opposite-Bank Fuel Trims (`STFT1` vs `STFT2`):** If trims diverge symmetrically while VVT angles match identically, shift diagnosis to intake/exhaust leaks, dual-MAF imbalance, or bank O2 sensors instead of VVT.

## Corrective Actions & Safety Checks
- Repair low oil pressure / gallery gaskets / sticky OCV hardware BEFORE tuning VVT PID or fuel maps!
- Configure a **VVT Tracking Error Failsafe** (`|Target - Actual| > 8-10 deg` for `> 1.0 s` under load -> clamp boost target to spring pressure and drop spark to conservative low-advance map!) so a stuck-advanced cam never causes single-bank detonation.
- Never tune WOT VE or ignition while one bank's VVT is lagging target -- fixing the phaser later will instantly shift that bank's VE by `10-20%` and knock margin by `3-5 deg`!
