+++
id = "supercharger_roots_twinscrew_centrifugal"
title = "Mechanical Superchargers: Roots/TVS, Twin-Screw, and Centrifugal Physics"
domain = "08-forced-induction"
kind = "physics"
profiles = ["si", "motorsport"]
ecu_families = ["all"]
keywords = ["supercharger", "Roots", "TVS", "twin-screw", "Lysholm", "centrifugal", "positive displacement", "bypass valve", "parasitic loss", "pulley ratio", "belt slip", "IAT heat soak"]
sources = ["heywood_ice_fundamentals", "isermann_engine_control", "mit_261_ocw", "bosch_gasoline_mgmt", "ecutek_manuals"]
updated = "2026-12-03"
summary_l0 = "Contrasts Roots/TVS, Twin-Screw, and centrifugal superchargers across compression physics, bypass valves, parasitic crank loss, IAT heat management, and calibration vs turbochargers."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Crank-driven charging provides immediate manifold pressure with near-atmospheric exhaust backpressure (low EMP), suppressing exhaust residual trapping."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Discharge heating from external compression in Roots blowers and high-RPM boost climb in centrifugal units directly reduce knock margin."

[[edges]]
type = "affects"
target = "mbt_vs_knock_limited_spark"
note = "Rising boost pressure toward redline on centrifugal superchargers forces ignition timing to retard at high RPM, opposite to naturally aspirated spark curves."

[[edges]]
type = "affects"
target = "oem_torque_structure_coordination"
note = "Supercharger crankshaft drive power acts as an engine-speed and pressure-ratio dependent parasitic torque load that shifts brake-to-indicated torque models."

[[edges]]
type = "tradeoff_with"
target = "turbo_compressor_turbine_maps"
note = "Mechanical superchargers deliver instant zero-lag boost and low EMP at the expense of direct crankshaft parasitic power loss and pulley-bound boost curves."

[[edges]]
type = "related_to"
target = "bov_recirc_and_fi_thermal_protection"
note = "Part-load supercharger bypass/recirculation valves unload rotors during vacuum cruise and can induce intake reversion pulses on upstream MAF sensors."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Ch. 6, Sec. 6.8.3 (Compressors: Roots, Screw & Centrifugal)"
fact = "Roots blowers transport trapped air without internal volume change so compression occurs by backflow at the delivery port (no surge/choke limit, lower efficiency at high PR), whereas screw/Lysholm compressors compress internally for higher isentropic efficiency."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Cylinder-Charge Control Systems: Mechanical Supercharging, p. 42"
fact = "Direct crankshaft coupling eliminates spool delay for superior transient torque, while parasitic drive power increases fuel consumption unless mitigated by a part-load bypass valve or magnetic disconnect clutch."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 20: Engine Turbo/Super Charging, Slides 2 & 6-7"
fact = "Centrifugal aerodynamic compressor torque scales with RPM^2 and shaft power with RPM^3; mechanical supercharging avoids turbo-lag and exhaust-aftertreatment thermal impact at lower overall fuel efficiency than turbocharging."

[[citations]]
source = "ecutek_manuals"
section = "BRZ/FRS/GT86 RaceROM Boost Control & Forced Induction; RaceROM Speed Density Setup"
fact = "With a centrifugal (Vortech) supercharger, ignition timing must retard at high RPM as boost climbs continuously with engine speed, and supercharger recirculation valves can send pressure reverberations upstream to corrupt MAF readings."
+++

## L1: Core Invariants & Equations
- **Positive Displacement (PD) vs Dynamic Centrifugal Taxonomy:**
  - **Roots / TVS (External Compression):** Counter-rotating multi-lobe rotors transfer fixed pockets of air from inlet to outlet with no internal volume reduction; compression occurs abruptly via backflow from the higher-pressure manifold at port opening. No surge or choke line; nearly flat boost curve from idle to redline; peak efficiency (`eta_c ~= 0.55-0.70` on modern 4-lobe twisted TVS) degrades rapidly above `PR ~= 1.8-2.0`.
  - **Twin-Screw / Lysholm (Internal Compression):** Meshing helical male/female rotors shrink cavity volume continuously before discharge (built-in internal pressure ratio). Maintains higher isentropic efficiency (`eta_c ~= 0.65-0.78`) up to `PR ~= 2.2-2.8` with lower discharge temperatures than Roots, at higher rotor cost and tighter clearances.
  - **Centrifugal (Aerodynamic):** Belt-driven radial impeller stepped up via internal gear/traction drive (`~3.5:1` to `12:1`). Follows turbomachinery affinity laws: boost gauge pressure scales approximately as `RPM^2` (low boost at low RPM, peak boost at redline), drive power scales as `RPM^3`, and operation is bounded by surge and choke lines like a turbo compressor.
- **Supercharger Shaft Speed & Pulley Ratio:** `N_sc = N_eng * (D_crank / D_sc_pulley) * i_internal`. Changing boost requires changing pulley ratio (or bleeding pressure via bypass/wastegate).
- **Parasitic Crankshaft Drive Power (`P_sc`):**
  `P_sc = (m_dot_air * c_p * T_1) / (eta_c * eta_mech) * (PR_c^((gamma - 1) / gamma) - 1)`
  Subtracted directly from crankshaft output (`P_brake = P_indicated - P_friction - P_sc`). At high boost on a large V8, `P_sc` commonly consumes `40-100+ kW` (`55-135+ hp`) of crank power, requiring proportionally more fuel and airflow per net brake horsepower than a turbocharger.
- **Part-Load Bypass Valve Invariant:** Under closed/part throttle (`MAP < P_atm`), a vacuum- or ECU-actuated bypass valve opens a loop from supercharger discharge back to inlet so the blower circulates air at near-zero pressure differential (`PR ~= 1.0`), slashing parasitic cruise drag and preventing runaway recirculation heating.
- **Key Calibration Contrast vs Turbocharging:** Near-atmospheric `EMP` (`EMP / MAP < 1.0` at full boost -> minimal hot exhaust residual trapping and strong scavenging), zero spool lag (instant `dMAP/dt` on throttle snap), and fixed mechanical `PR` ceiling set by max rotor RPM and belt traction.

## Physical Principle & Equations

### 1. Positive-Displacement Flow and Compression Thermodynamics
Positive-displacement blowers deliver a fixed geometric displacement volume `V_sc` per rotor revolution. Actual volumetric mass flow scales linearly with shaft speed minus internal rotor-to-housing leakage (slip flow `m_dot_leak`, which increases with `PR_c` and rotor clearance):
`m_dot_sc = rho_1 * V_sc * (N_sc / 60) * eta_vol(N_sc, PR_c)`
Because both the engine and the PD blower pump air approximately proportional to engine RPM, the boost pressure ratio `PR_c` depends primarily on the ratio of blower displacement rate to engine displacement rate (`(V_sc * i_pulley) / (0.5 * V_disp * VE_eng)`). Consequently:
- Full boost is available almost immediately above idle once the bypass valve closes, producing a broad, flat torque plateau.
- **External Compression Penalty (Roots):** In a classic Roots blower, air enters the discharge plenum at `P_1` and is instantaneously compressed by backflow from `P_2`. Ideal constant-volume backflow work exceeds isentropic compression work, creating a thermodynamic efficiency ceiling that drops steadily as `PR_c` increases:
  `eta_Roots,ideal = ((gamma / (gamma - 1)) * (PR_c^((gamma - 1) / gamma) - 1)) / (PR_c - 1)` (only `~77%` ideal at `PR_c = 2.0` and `~65%` at `PR_c = 3.0`, before mechanical/leakage losses). Modern 4-lobe high-helix TVS designs smooth discharge pulsations and reduce backflow losses, raising real `eta_c` to `~65-70%` at moderate `PR`, but discharge temperature still climbs steeply at high boost.
- **Internal Compression (Twin-Screw):** Compressing gas inside converging helical pockets matches ideal isentropic compression near the rotor's built-in volume ratio (`V_in / V_out`), dramatically lowering outlet temperature `T_2` at `PR > 1.8`. At very low `PR` (below built-in ratio), over-compression inside the rotors causes slight efficiency loss unless bypassed.

### 2. Centrifugal Supercharger Affinity Laws
A centrifugal supercharger uses an aerodynamic impeller identical in principle to a turbocharger compressor, but mechanically locked to crankshaft RPM via belt and internal step-up drive. Because impeller tip speed `U_2` is strictly proportional to engine RPM:
- Pressure rise scales roughly with tip speed squared: `dP_boost ~ U_2^2 ~ RPM^2`.
- Aerodynamic torque scales with `RPM^2` and shaft drive power scales with `RPM^3`.
- At `2500 RPM` (half of a `5000 RPM` peak or one-third of a `7500 RPM` redline), boost is minimal (`15-25%` of peak gauge boost), yielding NA-like drivability and traction in lower gears and surging power near redline.
- Because the blower is mechanically coupled, a centrifugal unit can be over-pulleyed for stronger mid-range torque and then clipped at high RPM with an intake-side restrictor or a boost-bleed wastegate/bypass valve (accepting extra parasitic load when bleeding compressed air).

### 3. Parasitic Crank Drive Loss and Fuel Flow Impact
Unlike a turbocharger powered mainly by exhaust blowdown energy that would otherwise expand to atmosphere, every kilowatt required to compress air in a supercharger comes directly off the crankshaft:
- Total indicated cylinder power must supply `P_ind = P_brake + P_fric + P_sc`.
- Because `P_sc` rises nonlinearly with both mass flow and `PR_c` (and inversely with `eta_c`), a supercharged engine making `500 wheel hp` requires significantly higher cylinder mass airflow, injector flow capacity, and cooling-system heat rejection than a turbocharged engine at the same wheel horsepower.
- At high boost and low compressor efficiency, raising pulley ratio eventually hits diminishing returns where incremental `P_sc` plus knock-induced spark retard offset the added air density.

### 4. Intercooling & Heat Soak Management
- **PD Top-Mount / Valley Units:** Roots and twin-screw blowers bolt directly atop the intake plenum, leaving no room for an external front-mount air-to-air core. They rely on compact integrated **air-to-water intercooler (AWIC)** bricks mounted between the rotor discharge and intake runners, fed by an electric water pump and front heat exchanger.
- **Thermal Mass & Heat Soak:** Because compressed air exits the rotors directly into the manifold brick (often `130-190 C` at high `PR`), coolant loop flow rate, heat-exchanger sizing, and thermal soak after idle or back-to-back pulls dominate real-world `IAT`. A sensor mounted *upstream* of the blower (at the MAF) completely misses compression heating; accurate fueling and knock protection require a post-intercooler manifold air temperature (`MAT` / `IAT2`) sensor positioned after the IC brick.

## ECU Implementation Patterns
- **OEM PD Supercharged Platforms (GM LSA/LT4, Ford GT500/Terminator, Audi 3.0 TFSI, Jaguar/Land Rover AJ-V8 SC):**
  - Place the electronic throttle body **upstream** of the supercharger rotors (so the rotors spin in low-density vacuum at cruise, cutting parasitic drag) and mount a dedicated **supercharger bypass valve** (vacuum-diaphragm or electronically controlled DC motor, e.g., Bosch `DK` / bypass actuator) in parallel with the rotors.
  - Use dual pressure/temperature sensing: barometric/pre-blower `IAT1` at the intake tract plus post-intercooler `MAP` and `IAT2` (`MAT`) in the lower intake manifold.
  - Electronic bypass control allows OEM ECUs to actively bleed boost for torque limitation, traction control, shift torque reduction, and over-temperature protection without snapping the main throttle shut.
- **Aftermarket Centrifugal & PD Kits on OEM NA ECUs:**
  - Frequently keep the factory MAF upstream of the compressor (draw-through) or relocate it downstream (blow-through), or convert to Speed Density (`EcuTek`, `HP Tuners`, standalone ECUs).
  - Must rescale fuel/spark load axes above `1.0` NA load, raise factory load/MAF voltage caps, and update friction/loss torque tables if the OEM ECU models net torque for an automatic transmission.

## Calibration Procedure & Dependencies
1. **Verify Sensor Placement (`IAT2` / `MAP`):** Confirm `MAP` and charge temperature (`IAT2`) are measured *downstream* of the supercharger and intercooler core. Never calibrate supercharged spark-vs-IAT retard tables using a pre-blower ambient `IAT1` sensor.
2. **Confirm Bypass Valve Operation First:** Log manifold vacuum and `IAT2` at steady cruise (`2000-3000 RPM`, light throttle). The bypass valve must be fully open in vacuum so `IAT2` stays close to ambient/coolant loop temp; a stuck-closed bypass heats the manifold rapidly at cruise and causes harsh tip-in surge.
3. **Map Airflow and Fueling for Instant Transients:** Because PD superchargers build full boost in `< 100 ms` upon throttle opening, transient enrichment (`X-tau` / tip-in fuel) must respond immediately without waiting for slow boost spool. Verify injector duty cycle includes the extra mass flow needed to overcome `P_sc`.
4. **Shape Ignition Timing for the Blower Type:**
   - **Roots / Twin-Screw:** Peak cylinder pressure and knock sensitivity occur early (low-to-mid RPM torque plateau) and intensify with rising `IAT2`. Calibrate aggressive `IAT2` spark-retard tables (`-1` to `-2 deg` per `10 C` above `45-55 C`) and verify knock stability during back-to-back pulls when the AWIC loop is heat-soaked.
   - **Centrifugal:** Unlike NA engines where timing climbs toward redline, boost rises continuously with `RPM^2` -- ignition timing must progressively retard past mid-range toward redline as load climbs.
5. **Leverage Low `EMP` in VVT Calibration:** Because exhaust backpressure remains near atmospheric, supercharged engines tolerate slightly more intake-cam advance and positive valve overlap than small-turbine turbos without trapping excessive hot residuals, though excessive overlap on PFI engines can still blow fresh charge straight into the exhaust and skew wideband lambda lean.

## Failure Modes & Safety Limits
- **Belt Slip (False Boost Drop / Lean-Rich Confusion):** At high RPM and peak `P_sc`, inadequate belt wrap or tension causes the drive belt to slip; boost flattens or drops erratically near redline (`MAP` trace develops ragged sawtooth dips). Always inspect belt tension/dust before chasing ECU fueling or bypass faults.
- **Rotor / Impeller Overspeed:** Exceeding maximum rated blower shaft RPM (e.g., `~18,000-22,000 RPM` for many Roots/TVS rotors; `~50,000-65,000 RPM` for centrifugal impellers) causes bearing seizure, rotor-to-case contact (shedding coating/metal into cylinders), or internal step-up gearbox failure. Enforce engine `RPM Limit` strictly below the pulley-derived rotor ceiling.
- **AWIC Pump Failure / Heat-Soak Detonation:** If the electric intercooler coolant pump fails or air-locks, `IAT2` jumps past `80-120 C` within seconds of WOT. Without an `IAT2`-based spark retard + electronic bypass opening (or RPM/load cut) failsafe, immediate severe detonation occurs.
- **Bypass / Recirc Valve MAF Reversion:** On draw-through MAF setups, dumping pressurized bypass air back too close to the MAF element creates turbulent back-flow spikes on throttle lift, corrupting load estimation and causing stalling or violent deceleration bucking.
- **Crankshaft Snout / Keyway Fatigue:** High-boost multi-rib/cogged drives exert heavy radial bending loads on the front crankshaft snout; excessive belt tension or rapid rev-limiter cuts on cog drives can shear crank keys or fracture the snout.
