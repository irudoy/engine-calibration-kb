+++
id = "flat_foot_shift_pit_limiter_map_switch"
title = "Flat-Foot Shift (FFS / NLS), Pit Speed Limiter, and Multi-Mode Map Switching"
domain = "13-motorsport-features"
kind = "control"
profiles = ["motorsport", "si"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru"]
keywords = ["flat foot shift", "no lift shift", "FFS", "NLS", "shift cut", "strain gauge", "dogbox", "pit limiter", "pit speed", "map switching", "multi-map", "cruise stalk"]
sources = ["link_pclink_help", "maxxecu_webhelp", "ecutek_manuals", "merpmod_subaru", "uprev_manuals", "emtron_manuals"]
updated = "2026-12-03"
summary_l0 = "Covers flat-foot / sequential gear-cut shifting (clutch switch & strain-gauge load cells), closed-loop pit speed limiters, and multi-mode calibration map switching."

[[edges]]
type = "depends_on"
target = "electronic_throttle_dbw_control"
note = "DBW enables smooth, catalyst-safe pit speed limiting and multi-mode pedal/torque map switching."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "FFS/NLS and pit limiters execute fast torque unloading via spark retard and ignition cut before smoothly re-ramping timing."

[[edges]]
type = "depends_on"
target = "wastegate_feedforward_pid_boost_control"
note = "Flat-foot shifting preserves open-throttle exhaust flow to keep the turbocharger spooled across manual gear changes."

[[edges]]
type = "related_to"
target = "transmission_esp_torque_intervention"
note = "Sequential dogbox gear-cut control mirrors DCT/AT upshift torque unloading using gear-lever strain gauges."

[[citations]]
source = "maxxecu_webhelp"
section = "settings-motorsport-shiftcut.html (Shift Cut, Flat-Foot Shift & Strain Gauge Setup)"
fact = "Shift-cut unloads transmission dog rings or holds clutch-in WOT RPM using timed or closed-loop gear-position ignition cuts, preventing over-rev and preserving turbo boost across shifts."

[[citations]]
source = "link_pclink_help"
section = "Gear Shift Control, Pit Speed Limiter & Dual/Multi-Table Switching"
fact = "Pit speed limiters regulate vehicle speed tightly via combined DBW/spark-retard/cut control, while multi-map switching interpolates or selects between distinct boost, fuel, spark, and pedal calibrations safely."

[[citations]]
source = "ecutek_manuals"
section = "RaceROM Map Switching, Flat-Foot Shift & Auto-Blip Guides"
fact = "OEM RaceROM map switching uses existing steering-wheel cruise buttons to toggle 4+ calibration slots (e.g., valet, pump gas, high boost, track) displaying the active slot on the tachometer."
+++

## L1: Core Invariants & Equations
- **Flat-Foot Shift (`FFS` / `No-Lift Shift` -- H-Pattern Synchro Gearbox):**
  - Driver keeps **`TPS > 80%`** (right foot planted!) and stabs the **clutch pedal** while shifting gears.
  - The instant **`Clutch Switch == Pressed`** above `RPM_min` (`e.g., 4500 RPM`) and `VSS > min`: ECU locks RPM to a fixed ceiling (`e.g., 5500-6000 RPM`) or **`RPM_at_clutch_press - dRPM`** (typically `-500 to -1000 RPM` to match next gear!), applying retarded spark (`-5 to -15 deg`) + ignition cut so the engine neither hits rev limiter nor drops turbo boost!
  - **Mandatory Max-Duration Timeout (`t_max ~= 0.6-1.2 s`):** Prevents a driver resting a foot on a misadjusted clutch switch from holding FFS cut indefinitely!
- **Sequential Dogbox / Load-Cell Gear Cut (Clutchless Upshift):**
  - A **shift-lever strain gauge** (`0-5 V` voltage proportional to pull/push force) triggers an instantaneous **`40-90 ms` ignition cut** (shorter in higher gears: e.g., `80 ms` 1->2, `65 ms` 2->3, `50 ms` 4->5!) the moment lever force exceeds threshold (`e.g., 15-25 kgf`), unloading the dog rings so the gear slides home clutchless in `< 70 ms`!
  - **Closed-Loop Gear-Barrel Position Termination (Gold Standard):** Uses a rotary **Gear Position Sensor** on the sequential drum to end the ignition cut the *exact millisecond* the new gear fully engages (preventing missed-shift dog chipping and eliminating wasted cut milliseconds!).
- **Pit Speed Limiter (`PSL`):**
  - Enforces strict pit-lane ceiling (`e.g., 60.0 km/h` or `80.0 km/h`, zero penalty margin!) regardless of driver pedal input.
  - **Best Practice (DBW Cars):** Close DBW smoothly onto a closed-loop **Speed PID** + gentle spark retard (`+/-10 deg`) with a hard cut backup `+1.5 km/h` above limit -> whisper-quiet, zero exhaust overheating, rock-steady `59.5 +/- 0.3 km/h`!
  - **Cable-Throttle Cars:** Uses progressive spark retard (`-10 to -20 deg`) + rotating ignition/fuel cut (`fuel cut` preferred if catalytic converter is installed or to avoid raw unburned fuel soaking hot brakes/pit lane!).
- **Multi-Mode Map Switching Safety Rules:**
  - Switching between calibration slots (e.g., `Slot 1: Low Boost / Rain`, `Slot 2: Street Pump Gas`, `Slot 3: Track / High Cooling`, `Slot 4: Valet 3500 RPM / 30% DBW`) MUST occur cleanly **without discontinuity spikes**: either gate switching to `TPS < 5%` / idle, or **blend smoothly over `200-500 ms`** across Fuel, Spark, Boost, and DBW maps simultaneously!

## Physical Principle & Equations

### 1. Why FFS Preserves Turbo Spool & Cuts Quarter-Mile ETs
During a conventional manual upshift (lift off gas -> BOV opens -> throttle closes -> clutch in -> shift -> clutch out -> throttle open), boost drops from `1.8 bar` to `-0.7 bar` vacuum and takes `300-600 ms` to rebuild after every single shift (`~1.0-1.5 s` wasted over 3 shifts!).
With FFS:
- Throttle stays `100%` open (BOV stays tightly shut!).
- Retarded spark + cut holds RPM right near the target next-gear engagement speed (`RPM_next = RPM_curr * (r_next / r_curr)`), keeping `1.2-1.8 bar` positive boost ready the millisecond the clutch re-engages!
- **Synchro-Life Warning:** Synchromesh rings still need the input shaft (clutch disc) decelerated smoothly -- if FFS holds RPM *too high* (above next-gear speed) or driver shifts violently before the clutch fully disengages, synchros grind and wear rapidly! Matching FFS target RPM slightly *below* shift RPM (`e.g., -800 to -1200 RPM`) improves both synchro smoothness and clutch engagement shock.

### 2. Strain-Gauge Deadband, Arming & Rearm Logic (Dogbox Protection)
A shift-lever strain gauge vibrates heavily over race-track kerbs. Preventing accidental mid-corner ignition cuts requires:
- **High Trigger Force Threshold:** Cleanly above hand-resting weight and kerb vibration (`e.g., resting = 2.50 V`, pull shift triggers `> 3.6 V`).
- **Minimum Cut Time & Maximum Cut Time:** `t_min ~= 30-40 ms` (guarantees full torque unload), `t_max ~= 120-150 ms` (restores power safely if driver aborts shift).
- **Mandatory Rearm Delay / Force Reset:** Force MUST drop back inside the neutral deadband (`2.3-2.7 V`) AND wait `t_rearm ~= 150-300 ms` before another shift cut can trigger (eliminating double-cut stutter!).
- **Torque Reintroduction Ramp (`15-35 ms`):** Ramping spark back across `1-3` cycles after gear engagement prevents snapping output shafts and stripping dog teeth!

## ECU Implementation Patterns
- **Standalone ECUs (`MoTeC M1`, `Link G4X/G5`, `Emtron`, `MaxxECU`, `Syvecs`, `ECUMaster`, `FuelTech`):** Built-in `Gear Shift Control` (supports H-pattern clutch switch, sequential strain gauge, pneumatic paddle shifters, and closed-loop gear barrel position), `Pit Speed Limiter` (dashboard toggle + non-driven wheel speed PID), and `Rotary Trim Switch` (`1-12` position CAN/analog dial) scaling boost, traction slip, and map slots live.
- **OEM Race Patches (`EcuTek RaceROM`, `UpRev ARC`, `MerpMod`, `COBB`):** Repurpose factory clutch switch and steering-wheel cruise buttons to drive FFS, Auto-Blip, and 4-slot live Map Switching (with tachometer needle visual slot feedback!).

## Calibration Procedure & Dependencies
1. **Verify Clutch Switch Travel Position FIRST (Critical for FFS!):** Confirm the clutch switch triggers right at the **top `5-10%`** of clutch pedal travel (where the clutch starts slipping, NOT the bottom floor safety starter switch!). Using a bottom-of-travel starter switch causes the engine to slam the rev limiter before FFS ever triggers!
2. Tune **FFS Target RPM / Offset** (`typically 800-1200 RPM` below shift RPM) and **Max Cut Timeout (`~0.8 s`)** during clean 2->3 and 3->4 pulls, checking `>= 100 Hz` logs for crisp boost retention, zero knock on re-engagement, and smooth clutch catch.
3. For **Sequential Dogbox**: calibrate per-gear cut durations starting conservatively long (`80-100 ms`), shortening in `5 ms` steps only while `Gear Barrel Position` logs confirm clean zero-hesitation engagement without dog-tooth chatter.
4. For **Pit Speed Limiter**: verify wheel-speed calibration matches GPS speed within `+/-0.3 km/h` (accounting for tire growth/wear!), then test full-throttle engagement in 1st and 2nd gear from `40 -> 60 km/h` to confirm zero speed overshoot past `60.0 km/h`!

## Failure Modes & Safety Limits
- **Clutch Switch Wired to Starter-Interlock (Bottom of Pedal):** FFS triggers `200 ms` too late after the clutch has already released load -> violent over-rev and missed shifts.
- **Driver Resting Hand on Sequential Shifter:** Triggers phantom mid-straight strain-gauge ignition cuts -> always educate drivers and set proper force thresholds.
- **Map Switching Mid-WOT Between Incompatible Fuel Maps (e.g., Pump Gas <-> E85):** Never allow instant manual toggling between E0 and E85 maps while fuel in the rail hasn't changed; use a real **Flex-Fuel sensor** for ethanol content and reserve manual map switching for Boost/Pedal/Traction/Track modes!
- **Pit Speed Limiter Calibrated on Driven Wheels:** Brief wheelspin entering pit lane fools speed sensor high -> erratic cut oscillation. Always reference **non-driven front/rear wheel speed** (or GPS-fused speed)!
