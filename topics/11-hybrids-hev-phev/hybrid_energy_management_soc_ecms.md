+++
id = "hybrid_energy_management_soc_ecms"
title = "Hybrid Energy Management: Two-Layer Control, SOC Windows (CD/CS), OOL, and ECMS"
domain = "11-hybrids-hev-phev"
kind = "control"
profiles = ["hev"]
ecu_families = ["hev_supervisor", "all"]
keywords = ["energy management", "SOC", "charge depleting", "charge sustaining", "ECMS", "equivalent fuel consumption", "OOL", "optimal operating line", "load-point shifting", "torque split", "PHEV", "BMS limits"]
sources = ["bosch_fundamentals_reif", "nrel_fastsim_docs", "series_hybrid_model_docs", "hev_control_encyclopedia", "isermann_engine_control"]
updated = "2026-12-03"
summary_l0 = "Explains two-layer hybrid energy management combining slow SOC-window scheduling (CD/CS, ECMS equivalence factor, OOL) with fast 5-10 ms ICE/e-motor torque-split execution."

[[edges]]
type = "depends_on"
target = "hybrid_topologies_p0_p4_powersplit"
note = "Energy management degrees of freedom depend on whether the topology allows ICE speed decoupling and mechanical disconnect."

[[edges]]
type = "depends_on"
target = "oem_torque_structure_coordination"
note = "Fast torque split dispatches synchronized torque commands to the ICE torque coordinator and electric inverter."

[[edges]]
type = "affects"
target = "hybrid_ice_start_stop_catalyst_thermal"
note = "Energy management ICE-on/ICE-off power thresholds and hysteresis govern engine start-stop frequency."

[[edges]]
type = "affects"
target = "regenerative_braking_torque_blending"
note = "Target SOC headroom and BMS charge-power limits bound maximum allowable regenerative braking energy."

[[edges]]
type = "implemented_by"
target = "platform_bosch_mg1_md1_modern"
note = "Bosch MG1/MD1 integrate 48V P0/P1 mild-hybrid and P2 PHEV torque arbitration directly into the powertrain ECU."

[[citations]]
source = "nrel_fastsim_docs"
section = "FASTSim Powertrain Energy Management (CD/CS SOC Control & Engine-On Thresholds)"
fact = "PHEVs operate in Charge-Depleting (CD) mode down to a target SOC floor before transitioning into Charge-Sustaining (CS) mode, where ICE-on thresholds and load-point shifting hold SOC inside a bounded window."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Operation of Hybrid Vehicles & Hybrid Control Strategies (pp. 231-238)"
fact = "Hybrid supervisory control coordinates slow battery state-of-charge (SOC) balancing and operating-point shifting with fast electric torque assist during acceleration transients."

[[citations]]
source = "series_hybrid_model_docs"
section = "SOC Boundary Control & Optimal Operating Line (OOL)"
fact = "Restricting ICE operation to high-efficiency BSFC points while buffering power surpluses and deficits in the HV battery maximizes cycle fuel economy within battery C-rate and SOC life limits."
+++

## L1: Core Invariants & Equations
- **Two-Layer Supervisory Control Separation:**
  1. **Slow Energy Layer (`0.1-1 Hz`, Seconds to Minutes):** Manages HV Battery **State of Charge (`SOC`)**, thermal budgets, and mode transitions (`EV`, `Charge-Depleting CD`, `Charge-Sustaining CS`, `Charge/Hold`).
  2. **Fast Torque-Split Layer (`100-200 Hz`, `5-10 ms`):** Splits instantaneous driver wheel torque `T_req = T_ice_wheel + T_em_wheel`, using the fast electric motor (`< 10 ms`) to fill ICE air-path/turbo/start-up lag (`150-500 ms`) so driver feel is seamless!
- **ECMS (Equivalent Consumption Minimization Strategy) Core Equation:**
  At every time step, pick the split `(P_ice, P_batt)` minimizing instantaneous equivalent fuel rate:
  `m_dot_eq = m_dot_fuel(P_ice) + s(SOC) * (P_batt / LHV_fuel)`
  where `s(SOC)` is the **equivalence factor (co-state)** converting electrical energy into equivalent grams of fuel:
  - When `SOC` drops below target (`SOC < SOC_ref`), `s(SOC)` **increases** -> makes battery energy "expensive" -> encourages ICE to run harder (load-point charging) and raise `SOC`.
  - When `SOC` rises above target (`SOC > SOC_ref`), `s(SOC)` **decreases** -> makes battery energy "cheap" -> favors EV propulsion and electric assist.
  *(Feedback-adapted `A-ECMS` updates `s(SOC)` continuously via a PI law on `SOC_ref - SOC` -> achieves near-Dynamic-Programming global optimality online!)*
- **Battery `SOC` Usable Windows (Lithium-Ion Longevity & Regen Headroom):**
  - **Full HEV (small `1-2 kWh` pack):** Tight CS window **`~45-65%` real SOC** (preserves huge cycle life `> 200k km`, keeps discharge power ready for launch AND empty headroom ready to absorb steep downhill braking regen!).
  - **PHEV (large `10-25+ kWh` pack):** `CD` mode drains smoothly from **`~85-90%` down to `~15-20%` real SOC**, then switches automatically into `CS` mode oscillating around `~18-22%` SOC.
- **Anti-Busyness Hysteresis Rule:** ICE start-up consumes fuel, wears mounts/bearings, and feels intrusive. Always enforce strict **hysteresis** between `P_ice_on` and `P_ice_off` (`e.g., ICE starts at > 25 kW, stops below < 12 kW`) PLUS minimum **on-time / off-time timers (`>= 5-15 s`)**!

## Physical Principle & Equations

### 1. Load-Point Shifting Efficiency Math
Suppose driver requests `10 kW` at low speed:
- Running a `2.0L` ICE alone at `10 kW` operates at poor efficiency (`eta_ice ~= 20%`, heavy throttling/friction).
- Running the ICE instead at `25 kW` (`eta_ice ~= 36%`) delivers `10 kW` to the wheels and sends `15 kW` through generator -> battery -> later EV discharge (round-trip electrical efficiency `eta_elec_rt ~= 0.85 * 0.90 * 0.85 ~= 0.65-0.75`).
- Net effective efficiency of the stored `15 kW` is `0.36 * 0.72 ~= 26%` -- **still dramatically better than `20%`**! Once the battery tops out its CS window, the ICE shuts off and the car glides purely on EV (`eta = 100%` local fuel).
- **Important Limit:** Load-point shifting ONLY wins when `eta_ice(P_high) * eta_elec_rt > eta_ice(P_low)`! At moderate-to-high highway cruise (`25-40 kW`), the ICE is already near peak efficiency, so routing energy through the battery actually *loses* fuel to electrical conversion losses!

### 2. Hard BMS Power Envelope Constraints
Every `5-10 ms`, the Battery Management System (`BMS`) broadcasts strict instantaneous ceilings:
- `P_dis_max(SOC, T_batt)` (max discharge power): collapses sharply below `0 C` cold battery or `SOC < 15%` or `T_batt > 45-50 C`.
- `P_chg_max(SOC, T_batt)` (max charge/regen power): collapses sharply near `SOC > 85-90%` or cold `T_batt < 0 C` (lithium plating risk!).
The `HCU` MUST saturate `P_em` strictly inside `[-P_chg_max, +P_dis_max]` and smoothly route any deficit to the ICE (on acceleration) or friction brakes (on deceleration).

## ECU Implementation Patterns
- **Rule-Based + ECMS Hybrid Supervisors (OEM Production Standard):** Combine deterministic state machines (for cold catalyst light-off, defrost cabin heat demand, Sport/EV/Mountain modes, BMS thermal limits, and anti-busyness timers) with continuous ECMS cost-function optimization for normal `CD`/`CS` torque split and `OOL` selection.
- **Predictive / Route-Aware PHEV Energy Management:** Modern navigation-linked PHEVs use route elevation and urban-zone lookahead to hold `SOC` on highways (`CS`) so EV range is preserved for low-speed city driving or steep downhill regen harvesting!

## Calibration Procedure & Dependencies
1. Establish verified **ICE BSFC map (`RPM x Torque`)** and **Electric Machine + Inverter efficiency map (`RPM x Torque`)** across DC bus voltages.
2. Define hard `BMS` `SOC` min/max floors, `T_batt` derate curves, and `EV` max speed/power ceilings per drive mode (`Eco`, `Normal`, `Sport`, `EV-Only`).
3. Tune `ECMS` equivalence factor `s_0` and `SOC` feedback slope (`k_soc`) on standardized drive cycles (WLTP / EPA UDDS & HWFET / real urban+highway loops) until `SOC` ends charge-neutral (`dSOC ~= 0`) in `CS` mode with minimum fuel consumption and zero excessive ICE cycling (`<= 1-2` starts/min in stop-and-go traffic).
4. Tune **Transient Torque Fill (`T_em_assist`)** on step pedal launches: confirm `T_em` fills the `100-400 ms` ICE intake/turbo lag cleanly so wheel acceleration has zero stumble or step when ICE torque catches up!

## Failure Modes & Safety Limits
- **SOC Depletion ("Turtle Mode") Under Sustained Mountain Climbs:** Aggressive electric assist without raising `s(SOC)` fast enough drains the battery to its hard floor mid-climb -> `P_dis_max -> 0`, total power plunges abruptly to ICE-only! Fix via progressive `s(SOC)` steepening below `CS` floor and mountain/grade detection.
- **ICE Start-Stop "Busyness" (Hunting On/Off Every 3 Seconds):** Narrow `P_ice_on` vs `P_ice_off` hysteresis or missing minimum run-time timers ruin NVH and wear cranking hardware.
- **Ignoring Cold Battery Lithium-Plating Limits:** Commanding high regen or load-point charging into a `-10 C` lithium-ion pack without honoring `BMS P_chg_max` permanently degrades cell capacity and risks internal short circuits.
