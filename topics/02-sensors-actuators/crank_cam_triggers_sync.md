+++
id = "crank_cam_triggers_sync"
title = "Crank/Cam Position Triggers, Decoding, and Base Timing Sync"
domain = "02-sensors-actuators"
kind = "sensor"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["crank trigger", "cam sync", "VR sensor", "Hall sensor", "60-2", "36-1", "trigger offset", "base timing", "timing light", "lost sync", "arming threshold", "phase sync"]
sources = ["link_pclink_help", "maxxecu_webhelp", "emtron_manuals", "fueltech_manuals", "bosch_gasoline_mgmt"]
updated = "2026-12-03"
summary_l0 = "Covers VR vs Hall crank/cam sensors, missing-tooth and OEM trigger wheel decoding, arming thresholds, phase synchronization, and mandatory timing-light base offset verification."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Any error in crank trigger offset shifts all commanded ignition advance and combustion phasing by an identical degree error."

[[edges]]
type = "related_to"
target = "airflow_pressure_temp_sensors"
note = "Accurate instantaneous RPM and engine cycle phase from the trigger decoder clock all cylinder airflow and sensor sampling tasks."

[[edges]]
type = "causes_symptom"
target = "symptom_cold_start_stall_and_flooding"
note = "Weak cold-cranking VR amplitude, wrong arming threshold, or low-voltage sync drops prevent cranking ignition/injection."

[[citations]]
source = "link_pclink_help"
section = "Trigger Setup, Arming Thresholds & Trigger Calibration"
fact = "Trigger offset must be verified with ignition locked to a fixed angle using a timing light across idle and elevated RPM to confirm both static offset and hardware latency compensation."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-inputs-triggers.html (Trigger Inputs & Home Sensor)"
fact = "VR sensors generate AC voltage proportional to tooth velocity and require correct polarity (falling-edge zero crossing) and RPM-dependent arming thresholds, whereas Hall sensors output clean digital square waves."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Engine Speed & Phase Sensors (60-2 Inductive / Hall)"
fact = "A 60-2 crank wheel provides 6 deg CA resolution and a 12 deg missing-tooth gap for TDC identification, paired with a cam phase sensor to distinguish compression vs exhaust stroke in 720 deg 4-stroke cycles."
+++

## L1: Core Invariants & Equations
- **Non-Negotiable Rule #1:** Never calibrate fuel or ignition until crank/cam trigger sync shows **zero lost-sync / trigger error counts** from cranking to redline AND physical base timing is confirmed with a timing light (SI) or mechanical TDC reference (CI).
- **720-Degree Cycle Synchronization:**
  - **Crank Wheel (360 deg):** Provides high-resolution angular position and instantaneous RPM (e.g., `60-2` = `6 deg/tooth`, `36-1` = `10 deg/tooth`, `36-2`). Alone, a crank wheel only supports wasted-spark and semi-sequential injection.
  - **Cam / Home Sensor (720 deg):** Distinguishes firing stroke vs exhaust stroke on 4-stroke engines to enable full sequential injection, coil-on-plug (COP), per-cylinder knock windowing, and VVT closed-loop phasing.
- **VR (Variable Reluctance / Inductive) vs Hall / Optical Sensors:**
  - **VR (2-wire passive):** Outputs AC sine wave whose peak voltage scales with RPM (`~0.3-1 V` cranking, `20-100+ V` high RPM). The true mechanical tooth edge is the steep **zero-crossing** (typically falling edge). **Polarity matters:** reversed VR wires shift the missing-tooth zero-crossing and cause unstable timing drift or high-RPM sync loss.
  - **Hall / Magnetoresistive (3-wire active):** Outputs clean `0-5 V` or `0-12 V` digital square wave from `0 RPM` (static detection). Usually requires an internal or external pull-up resistor (`1-4.7 kOhm` to `5 V` or `12 V`).
- **Timing Offset & Hardware Delay Verification:** Lock ECU timing to a fixed angle (e.g., `10 deg BTDC`), verify the crank pulley mark with a non-dial-back timing light at idle, then rev smoothly to `4000-6000 RPM`. If the mark drifts retarded as RPM increases, adjust trigger/ignition hardware delay (microseconds) -- drift is linear with RPM (`dTheta [deg] = 6 * RPM * dt [s]`).

## Physical Principle & Equations

### 1. Angular Interpolation & Acceleration Errors
Between physical teeth spaced `dTheta_tooth` apart, the ECU predicts spark and injection timing using elapsed time from the previous tooth (`dt_prev`). During rapid angular acceleration (cranking compression strokes, misfires, hard rev-limiter bounce, or low-tooth-count distributors like 4-tooth wheels), tooth-to-tooth velocity changes significantly:
`dTheta_error ~= 0.5 * alpha_crank * dt_tooth^2`
High-tooth-count crank wheels (`36-1`, `36-2`, `60-2`) cut `dt_tooth` drastically, reducing angular prediction error by `10-100x` compared to low-tooth cam-driven optical discs (e.g., Nissan CAS / Mitsu 4G63) that also suffer from timing-belt/chain lash.

### 2. VR Sensor Arming Threshold & Polarity Physics
A VR sensor induces voltage `V = -N * dPhi/dt`. As a steel tooth approaches and departs the pole piece:
- Correct wiring produces a clean positive rise followed by a sharp negative-going zero-crossing centered precisely on the tooth face, then a negative valley.
- Reversing polarity swaps the sharp center zero-crossing for two shallower outer transitions and turns a single missing-tooth gap into two ambiguous half-gaps, causing the ECU missing-tooth ratio detector (typically `dt_gap > 1.5 * dt_prev`) to lose sync at cranking or high RPM.
- **Arming Threshold Voltage (`V_arm`):** Must sit above electrical/ignition noise floor across all RPM while staying below minimum VR signal amplitude at cold cranking (`~0.2-0.5 V` at `200 RPM`, ramping to `~2.5-5.0 V` at `6000+ RPM`).

### 3. VVT Cam Sync Window Constraint
On engines with Variable Valve Timing (VVT), the cam sync tooth rotates by up to `40-70 deg CA` relative to the crank wheel as the cam phaser advances or retards. If the cam sync edge crosses over the crank missing-tooth gap (or the ECU's sync reference window), the ECU loses phase sync under VVT actuation. Modern ECUs solve this with multi-tooth asymmetric cam wheels (e.g., `4-1`, Nissan `3+2+1`, BMW `half-moon`, Bosch `4-edge` quick-start wheels) decoded by tooth-count or edge-pattern inside each 360-deg crank revolution.

## ECU Implementation Patterns
- **Standalone ECUs (Link G4X/G5, MaxxECU, Emtron, MoTeC M1, FuelTech, Haltech, rusEFI):** Provide built-in **Trigger Scope** (oscilloscope capture of raw Crank + Cam waveforms), configurable `Trigger Offset` (deg), `Ignition Delay` (us), selectable rising/falling edge, software pull-up enable, and RPM-indexed VR arming tables.
- **OEM ECUs (Bosch `60-2` + quick-start cam, Hitachi/Nissan `36-2` + VTC cam, Denso `36-2`):** Hardcode wheel geometry and phase-sync state machines, plus dedicated crank-to-cam correlation diagnostics (`P0016`/`P0017` jumped timing chain/belt detection) and limp-home crank-only wasted-spark fallback if a cam sensor fails.
- **Shielding & Grounding:** VR sensors require twisted-pair shielded cable with the shield grounded at **one end only** (ECU sensor ground) and routed away from ignition coil primaries, alternator charge cables, and starter leads.

## Calibration Procedure & Dependencies
1. **Capture Trigger Scope While Cranking (Spark Plugs Removed or Injectors Disabled):** Confirm clean signal amplitudes, sharp VR zero-crossing polarity, correct tooth count per 360 deg, and clean cam tooth placement relative to the crank gap.
2. **Verify Zero Sync Errors:** Monitor `Trigger Error Counter` / `Lost Sync Count` during cranking, idle, quick throttle blips, and high RPM. Any non-zero count is a hard stop.
3. **Check Static Base Timing Offset:** Disable injectors (or run at steady idle), lock ignition timing in software (e.g., `10 deg BTDC`), and check Cylinder 1 TDC mark with a basic (non-dial-back) strobe light. Adjust `Trigger Offset` until physical mark matches locked software angle exactly.
4. **Check Dynamic Timing Drift (Hardware Latency):** Hold locked timing and rev to `4000-5000 RPM`. If timing visibly retards by `2-3 deg` at `5000 RPM`, add `~70-100 us` of `Ignition/Trigger Delay` compensation until the strobe mark stays rock-solid across RPM.
5. **Test VVT Full Sweep (if equipped):** Command intake/exhaust cams through full mechanical authority and verify zero cam-sync drops.

## Failure Modes & Safety Limits
- **Reversed VR Sensor Polarity:** Causes erratic cranking sync, timing jumping by one tooth (`6-10 deg`), or sudden rev-limit-like misfire at a repeatable mid/high RPM.
- **360-Degree Out-of-Phase Sync:** Engine fires on exhaust stroke (backfiring through intake/exhaust, refusal to start). Fix by adding/subtracting `360 deg` to `Trigger Offset`.
- **Excessive Sensor Air Gap or Bent Trigger Wheel:** Weak VR signal during cold cranking or high-RPM runout causes intermittent sync loss and violent cylinder cuts.
- **Using a Dial-Back Timing Light on Wasted-Spark / Multi-Strike Ignitions:** Dial-back lights miscalculate period on wasted-spark or multi-spark systems, inducing dangerous `10-20 deg` base-timing errors. Always use a dumb (zero-advance) strobe light or confirm on direct-fire single-strike COP.
