+++
id = "knock_detection_windowing_filtering"
title = "Knock Detection: Acoustic Bandpass Filtering, Crank Windowing, and Noise Floor"
domain = "05-ignition-knock"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["knock detection", "bandpass filter", "knock window", "noise floor", "per-cylinder gain", "Draper frequency", "det cans", "DSP", "false knock", "knock threshold"]
sources = ["bosch_gasoline_mgmt", "kiencke_nielsen_acs", "link_pclink_help", "maxxecu_webhelp", "emtron_manuals", "uprev_manuals"]
updated = "2026-12-03"
summary_l0 = "Details DSP bandpass frequency tuning, per-cylinder crank-angle listening windows, background noise-floor characterization, and det-cans verification for reliable knock detection."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Accurate 720-deg crank/cam phase sync is required to open the knock listening window over each specific cylinder's combustion stroke."

[[edges]]
type = "depends_on"
target = "lambda_o2_egt_knock_flex_sensors"
note = "Properly torqued wideband piezoelectric knock sensors with clean shielded wiring supply the raw acoustic signal."

[[edges]]
type = "related_to"
target = "knock_detonation_lspi_physics"
note = "Bandpass filter center frequency and harmonics are derived from cylinder bore acoustic cavity modes (Draper equation)."

[[citations]]
source = "kiencke_nielsen_acs"
section = "Knock Detection & Signal Processing (Bandpass Filtering & Crank Windowing)"
fact = "Combustion knock detection isolates the resonant cavity signal by applying a crank-synchronous measurement window (~5-65 deg ATDC) and a narrow bandpass filter tuned to cylinder bore modes, normalized against a running background reference."

[[citations]]
source = "link_pclink_help"
section = "Knock Control Setup: Frequency Channel, Window Start/Length & Per-Cylinder Gains"
fact = "Each cylinder requires an individual gain trim to equalize structural attenuation between cylinders far from and close to the block-mounted knock sensor before setting the RPM-indexed knock threshold."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-ignition-knock_sensing.html (Knock Sensing, Bandpass & Integrator)"
fact = "Knock sensing integrates rectified bandpass energy strictly inside the active firing window and compares the signal against an RPM/load threshold table calibrated above baseline mechanical noise."
+++

## L1: Core Invariants & Equations
- **Four Pillars of Digital Knock Detection:**
  1. **Bandpass Center Frequency (`f_center`):** Start from the Draper 1st circumferential mode (`f_1,0 [kHz] ~= 1800 / (pi * B_mm) ~= 573 / B_mm`, range `560-615 / B_mm` -> e.g., `~6.7-7.1 kHz` for `85 mm` bore; `~6.0-6.3 kHz` for `96 mm` bore). If valvetrain or piston slap pollutes `f_1,0`, use the **2nd circumferential mode (`f_2,0 ~= 1.66 * f_1,0`, e.g., `10-12 kHz`)** or **1st radial mode (`f_0,1 ~= 2.08 * f_1,0`, e.g., `12.5-15 kHz`)** where signal-to-noise ratio (SNR) is often cleaner!
  2. **Crank-Angle Knock Window:** Listen **only** when end-gas autoignition physically occurs -- typically **`Window Start ~= 5-15 deg ATDC`**, **`Window Width ~= 40-55 deg CA`** (closing before exhaust valve opening/valve closing mechanical impacts).
  3. **Per-Cylinder Gain Normalization:** A cylinder bolted directly beside the knock sensor reads `1.5-2.5x` louder than the farthest cylinder on an inline-4/6 or opposite bank. Equalize steady-state knock-free baseline noise across all cylinders (`Cyl 1..N Gain`) so one threshold table protects every cylinder equally.
  4. **Dynamic Noise Floor (`RPM x Load` Threshold):** Mechanical engine noise rises roughly with `RPM^2` (valvetrain, chain, piston slap). Knock threshold MUST sit cleanly above the knock-free noise curve (`~1.5-2.0x` baseline or `+30-50%` SNR margin) while remaining low enough to trigger cleanly on light audible knock verified with **audio det-cans**.
- **Calibration Order Invariant:** Never rely on unverified default knock gains or thresholds! Uncalibrated knock control either **blinds** the ECU to real detonation (threshold too high / wrong frequency) or causes phantom **false-knock** timing retard (threshold too low / noisy window).

## Physical Principle & Equations

### 1. Why Crank-Angle Windowing Eliminates Most Mechanical Noise
An engine block rings continuously with injector clicks, intake/exhaust valve seating slams, timing-chain whip, and piston skirt slap across the 720-deg cycle. End-gas autoignition occurs **only** near peak cylinder pressure (`~10-55 deg ATDC` of the firing cylinder). Gating the analog-to-digital integrator strictly inside that `~45 deg` window rejects `> 85%` of non-combustion mechanical noise AND automatically identifies **which exact cylinder** knocked!

### 2. Signal-to-Noise Ratio (`SNR`) & Multi-Sensor Block Placement
- On inline-4 engines, one centrally mounted wideband sensor (between cyl 2 & 3) is standard, though dual sensors improve SNR on aluminum blocks.
- On inline-6, V6, and V8 engines, **two sensors** (one per bank or front/rear trio) are mandatory because acoustic energy attenuates heavily across cylinder walls, main bearing webs, and V-block valleys. Assign each cylinder explicitly to its physically closest sensor channel.
- **Forged Pistons & Stiff Valvetrains:** Larger cold piston-to-wall clearance (`2618` alloy forged pistons) creates loud piston slap at low ECT (`< 65 C`) and low load -> gate knock retard active only above **`ECT >= 60-65 C`** and above minimum load (`MAP >= 65-80 kPa`) so cold piston slap never corrupts knock tables.

## ECU Implementation Patterns
- **OEM Knock DSP ASICs (Bosch `CC195` / `KNK`, Denso, Hitachi, Siemens):** Sample piezo input at `50-200 kHz`, run selectable narrowband/multi-band digital bandpass filters (often switching between fundamental `f_1,0` at low RPM and 2nd harmonic `f_2,0` at high RPM where valvetrain noise dominates), maintain an exponentially smoothed **per-cylinder running noise reference (`rkrn_w` in Bosch)**, and flag knock whenever `Integral / Reference > Factor (KEF)`.
- **Standalone ECUs (Link G4X/G5, MaxxECU, Emtron, MoTeC M1, ECUMaster EMU PRO, Syvecs):** Offer programmable bandpass frequency (`3-20 kHz` or dual-band), per-cylinder window start/duration, per-cylinder gain trims, RPM-vs-Load threshold tables, and live per-cylinder knock-level histograms/bar graphs for rapid dyno normalization.

## Calibration Procedure & Dependencies
1. Verify sensor mounting: clean flat block boss, dry threads, no washers, torqued to `~20 Nm`, shielded twisted pair grounded at ECU sensor ground.
2. **Baseline Knock-Free Pass (Retarded Spark):** Retard ignition `6-8 deg` below knock limit across the load/RPM sweep (`1500-7000 RPM`). Log raw per-cylinder knock integrals (`Cyl 1..N`) across RPM at steady cruise and WOT.
3. **Equalize Cylinder Gains:** Adjust `Cyl 1..N Gain` so all cylinders report identical average noise levels across RPM during the knock-free baseline run.
4. **Verify Frequency & Window Using Audio Det-Cans:**
   - Listen with calibrated acoustic or electronic det-cans while cautiously advancing timing `1-2 deg` at a mid-RPM moderate-load dyno cell until **trace single-event borderline knock** occurs.
   - Verify the ECU knock bar spikes cleanly (`>= 2-3x` baseline noise) on the exact cylinder and combustion event heard in the det-cans. If SNR is weak (`< 1.5x`), sweep bandpass frequency (`+/-1-2 kHz` or try `f_2,0`) and tighten window start/width until SNR is unmistakable.
5. **Set Threshold Table:** Place `Knock Threshold (RPM)` cleanly above the knock-free baseline curve (typically `1.4-1.8x` baseline) and safely below trace knock spikes. Re-verify across full RPM sweep and gear shifts (confirm hard shifts and rev limiters do not trigger false knock).

## Failure Modes & Safety Limits
- **Deaf Knock System (Threshold Too High or Wrong Frequency):** Logs show flat zero knock counts while pistons quietly hammer themselves apart on poor fuel or heat soak. Always validate positive detection on real trace knock before finishing a calibration!
- **False Knock (Mechanical Rattle / Exhaust Contact):** Loose heat shields, rattling downpipe, worn rod bearings, or stiff polyurethane engine mounts spike the knock sensor at a repeatable RPM regardless of spark retard. Diagnostic test: **pull `4-6 deg` of spark** in the suspect zone -- real detonation drops immediately; mechanical noise stays identical!
- **Cylinder-to-Sensor Assignment Mistake:** Assigning Cylinder 1 to Sensor B (far bank) leaves Cylinder 1 completely unprotected while false-triggering on neighboring cylinders.
