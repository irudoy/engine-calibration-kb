+++
id = "symptom_tip_in_lean_stumble"
title = "Symptom: Tip-In Lean Spike, Throttle Hesitation, and Transient Stumble"
domain = "15-methodology-safety"
kind = "symptom"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["tip-in stumble", "lean spike", "hesitation", "throttle bog", "acceleration enrichment", "wall wetting", "X-tau", "transient lean", "backfire intake", "async injection"]
sources = ["guzzella_onder_ice", "injector_dynamics_library", "link_pclink_help", "maxxecu_webhelp", "banish_engine_mgmt"]
updated = "2026-12-03"
summary_l0 = "Diagnostic playbook for throttle tip-in hesitation, transient lean spikes, and intake pops, separating steady-state VE/injector errors from wall-wetting (X-tau), async dTPS, and rich-misfire traps."

[[edges]]
type = "related_to"
target = "wall_wetting_transient_fuel"
note = "Insufficient wall-film deposition compensation (X) or asynchronous dTPS enrichment is the primary transient mechanism."

[[edges]]
type = "related_to"
target = "doe_and_datalog_triage_methodology"
note = "High-rate (>= 50 Hz) logging and exhaust transport-delay alignment are required to time-align tip-in lambda spikes."

[[citations]]
source = "injector_dynamics_library"
section = "X-Tau Transient Fueling Compensation (Tip-In Lean Spike Diagnostics)"
fact = "Rapid MAP increase raises fuel boiling point and equilibrium wall-film mass, starving the cylinder briefly unless transient deposition compensation supplies extra fuel immediately."

[[citations]]
source = "link_pclink_help"
section = "Accel Fuel & Async Injection Troubleshooting"
fact = "Distinguishing true lean tip-in from over-enriched rich-misfire bog (which also reads lean on wideband O2) requires checking PW jump size and testing a controlled reduction if adding fuel worsens hesitation."
+++

## L1: Core Invariants & Equations
- **Immediate Triage Gate (Do Not Touch Transient Adders First!):**
  1. **Check Steady-State Endpoints First:** Does measured lambda match target within `+/-2%` when held steady at BOTH the start load (`35 kPa`) and destination load (`90 kPa`)? If destination VE/MAF is lean, fix steady-state airflow first!
  2. **Check for the Rich-Misfire Wideband Trap:** Excessive async fuel (`PW` tripling on a light stab -> `lambda < 0.65`) quenches the flame -> misfire dumps raw `O2` -> **wideband reads LEAN (`1.15+`)**! If adding more AE makes the stumble WORSE, immediately test **cutting AE by 50%**!
  3. **Align Wideband Transport Delay:** Shift `Measured Lambda` backward `100-350 ms` relative to `TPS`/`MAP` so you see whether the error happens at `t = 0` (needs `X` / async `dTPS`) or `t = +300-800 ms` (needs `tau` / decay or steady VE).
- **Top Ranked Root Causes:**
  1. Insufficient wall-wetting deposition (`X` / Impact Factor) or missing/delayed asynchronous `dTPS` pulse (`deadband` too high).
  2. Cold-engine `ECT` multiplier on `X`/`tau` too low (especially severe on E85 below `40 C`!).
  3. Wrong injector dead-time / short-pulsewidth nonlinearity (`SPW`) causing large error stepping out of ballistic idle PW into mid-load PW.
  4. Slow manifold-pressure (`MAP`) filtering lag or weak TPS signal (`dTPS/dt` filtered too heavily).
  5. Fuel pressure sag on rapid tip-in (lazy regulator reference hose or weak fuel pump) or intake vacuum leak (MAF).

## Observable Datalog Signatures
- **True Lean Tip-In (`>= 50 Hz` log):** `TPS` steps `5% -> 45%`, `MAP` jumps `35 -> 90 kPa`, `PW` rises smoothly without an immediate async spike (or small spike), and time-aligned `Lambda` spikes from `1.00 -> 1.15-1.30` for `150-500 ms` while `RPM` momentarily hesitates or triggers a single knock count.
- **Rich-Misfire Tip-In Bog:** `PW` spikes violently (`+150-300%`), `RPM` stumbles hard with dark exhaust/fuel odor, and `Lambda` jumps sharply lean (`1.20-1.50`) right during the stumble despite massive `PW`!
- **Cold-Only Tip-In Stumble:** Hot (`90 C`) tip-in stays within `+/-0.03` lambda, while cold (`20-40 C`) tip-in spikes to `1.25+` and pops through intake -> `ECT` scaling of `X`/`tau` (or WUE) is under-calibrated.

## Ranked Root Causes & Isolation Checks
1. **Steady-State VE/MAF Mismatch:** Hold steady `35 kPa` and steady `90 kPa` for `3 s` each -> confirm `|Lambda_err| <= 2%`.
2. **Injector Dead-Time / SPW Error:** If steady idle VE looks abnormally low/high (`< 40%` or `> 85%` at `30 kPa`) or voltage swings shift lambda, fix injector characterization before tuning AE.
3. **Too-High `dTPS` Deadband / Slow `MAP` Filter:** Check `Accel Fuel` channel on log -> if it reads `0 ms` during a crisp `5% -> 40%` stab, `dTPS` threshold is too high or TPS smoothing is too heavy.
4. **Wall-Wetting (`X` vs `tau`) Imbalance:**
   - Immediate sharp lean spike returning quickly to target -> increase **`X` (Impact Factor)** / **Async `dTPS`**.
   - Crisp start followed by a secondary lean dip `0.3-1.0 s` later -> lengthen **`tau` (Decay / Boiling Time)**.
   - Immediate rich dip followed by stumble -> reduce Async `dTPS` / `X`!
5. **Differential Fuel Pressure Dip:** Check `dP_fuel = P_rail - P_map` right at tip-in -> if `dP` drops `> 20-30 kPa` for `200 ms`, inspect fuel regulator vacuum line, fuel damper, or pump wiring.

## Corrective Actions & Safety Checks
- Disable closed-loop lambda (`STFT = 0`) while dialing in `X`/`tau`/Async across `1500`, `2500`, `3500 RPM` hot first, then scale cold `ECT` multiplier on morning warm-ups.
- Verify **tip-in knock** stays zero during rapid transitions into turbo boost (`60 -> 160 kPa` ramp), keeping transient lambda `<= 0.90-0.95` before positive boost arrives!
- Verify crisp **tip-out** (throttle lift) does not plunge below `lambda = 0.78-0.82` (adjust decel wall-film subtraction if rich on lift).
