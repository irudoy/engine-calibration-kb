# Profile Overlay: Hybrid Powertrains (HEV / PHEV)

## Architectural Context
- **Topologies:** `P0` (belt starter-generator), `P1` (crank-mounted), `P2` (motor between ICE and transmission via disconnect clutch), `P3` (transmission output), `P4` (dedicated e-axle), and **Power-Split** (planetary e-CVT decoupling ICE RPM from wheel speed).
- **Two-Layer Control Hierarchy:**
  1. **Energy Management (slow, seconds-minutes):** Manages battery State of Charge (`SOC`, typically `40-80%` window in HEV; charge-depleting -> charge-sustaining in PHEV) using rule-based maps, ECMS (Equivalent Consumption Minimization Strategy), or MPC.
  2. **Torque Coordination (fast, 1-10 ms):** Splits total wheel torque demand between ICE and electric machines (`T_wheel = T_ice_eff + T_em`), handles ICE crank/sync/clutch engagement, and uses e-motor fast torque response for driveline damping and transient torque fill.

## Calibration Priorities & Traps
- **ICE Operating Line (OOL):** In power-split and series-parallel hybrids, calibrate ICE load/RPM along the minimum-BSFC (Brake Specific Fuel Consumption) ridge rather than optimizing low-load throttled efficiency everywhere; Atkinson/Miller cam timing (late IVC) is central here.
- **Moving Start-Stop & Cold Catalyst:** Frequent ICE restarts at road speed require crisp crank-to-run transitions, low torque shock during clutch lockup, and dedicated catalyst light-off / re-light strategies (retarded spark + split/lean-controlled warm-up) before allowing pure-EV shutdowns.
- **E-Motor Torque Fill vs ICE Transients:** Because the electric motor fills fast tip-in torque, ICE airflow/boost transients can be calibrated more conservatively (lower smoke/enrichment/knock spikes) if HCU coordination is preserved.
- **Thermal & Power Envelopes:** Battery discharge/charge power caps collapse at extreme cold/hot cell temperatures or near SOC limits; ICE torque limits and idle-generation maps must degrade gracefully without sudden power loss.
- **Regenerative Braking Blending:** Engine braking (DFCO / compression drag) must coordinate cleanly with regen torque ceilings and ABS/ESP intervention.
