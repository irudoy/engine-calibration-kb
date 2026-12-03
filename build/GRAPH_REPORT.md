# Knowledge Graph Report

Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.

## Overview
- Domains: 15
- Topics: 31
- Typed edges: 123
- Detected communities: 5
- `depends_on` DAG valid: yes

## Domain Coverage
| Domain | Profiles | Topics | Summary |
|---|---|---|---|
| `01-physics-combustion` | si, diesel, hev, alt-fuel, motorsport | 4 | Otto/Diesel/Atkinson/Miller cycles, combustion phasing (MFB50), stoichiometry, detonation/LSPI, gas exchange, volumetric efficiency. |
| `02-sensors-actuators` | si, diesel, hev, alt-fuel, motorsport | 4 | Crank/cam triggers, MAF/MAP/Baro/IAT/ECT/TPS/PPS, narrowband/wideband O2 (LSU 4.2/4.9), EGT, knock, flex fuel, PFI/GDI/piezo injectors, coils/dwell, DBW, OCV, wastegate/VGT. |
| `03-airflow-load` | si, diesel, hev, alt-fuel, motorsport | 3 | Speed Density, Alpha-N, MAF, hybrid airflow blending, charge-temperature modeling, manifold filling dynamics, GM VVE, Ford Mapped Points/HDFX. |
| `04-fueling-si` | si, hev, alt-fuel, motorsport | 5 | Injector characterization (flow, dead-time, SPW, differential pressure), target lambda, wall-wetting (X-tau/EAE), cranking/ASE/WUE/DFCO, GDI/dual injection, injection timing (EOI/SOI). |
| `05-ignition-knock` | si, hev, alt-fuel, motorsport | 4 | MBT vs knock-limited spark, dwell control, per-cylinder trim, knock acoustics, bandpass/windowing/noise floor, retard/recovery, octane learning (DAM/IAM/KLR), ionization sensing. |
| `06-valvetrain-vvt-vvl` | si, diesel, hev, motorsport | 3 | Intake/exhaust/dual cam phasing, valve overlap and internal EGR, VVL/VVEL/VTEC/Valvetronic, cam phaser PID control, coupling between cam phase, VE, and knock. |
| `07-torque-dbw-idle` | si, diesel, hev, motorsport | 4 | Torque-based coordination (Driver Wish -> limiters -> air/spark paths), efficiency cascades, DBW PID and safety monitoring, airflow + spark reserve idle control, transmission/ESP torque intervention. |
| `08-forced-induction` | si, diesel, motorsport | 4 | Compressor and turbine maps (surge/choke), superchargers, feedforward WGDC + PID boost control, boost-by-gear, BOV/recirc, IAT/EGT/EMP/overspeed protection. |
| `09-closed-loop-diag` | si, diesel, hev, alt-fuel, motorsport | 0 | STFT/LTFT lambda control, exhaust transport delay, catalyst and EGT thermal models, misfire detection, OBD-II/UDS rationality checks, limp-home strategies. |
| `10-diesel-ci` | diesel | 0 | CI combustion and ignition delay, CRDI rail pressure, pilot/main/post injection, SOI and duration maps, Driver Wish/Torque/Smoke/IQ limiters, VGT/VNT, HP/LP EGR, DPF/DOC/SCR. |
| `11-hybrids-hev-phev` | hev | 0 | P0-P4 and power-split architectures, ICE/e-motor torque split, moving start-stop, SOC sustaining/depleting control, catalyst and battery thermal management, regenerative braking. |
| `12-alt-fuels` | alt-fuel, si, motorsport | 0 | Ethanol/E85 flex-fuel blending, stoichiometry and latent heat charge cooling, cold-start ethanol behavior, LPG/CNG gaseous and liquid injection, methanol, WMI and failsafe integration. |
| `13-motorsport-features` | motorsport, si | 0 | Anti-lag (ALS), launch and rolling launch control, flat-foot/no-lift shift, pit speed limiter, traction control (slip and torque cut), map switching, fuel/spark/DBW rev limiters. |
| `14-ecu-architectures` | si, diesel, hev, alt-fuel, motorsport | 0 | Cross-platform mapping across Standalone (MS3, MaxxECU, Link, MoTeC, ECUMaster, rusEFI, Speeduino) and OEM platforms (Bosch Motronic/EDC, Siemens MS4x, Hitachi/Nissan, Denso/Subaru, GM VVE, Ford HDFX, Saab Trionic). |
| `15-methodology-safety` | si, diesel, hev, alt-fuel, motorsport | 0 | End-to-end calibration workflow, steady-state vs road tuning, Design of Experiments (DoE), datalog diagnostics, validation checklists, failure triage and hard safety boundaries. |

## God Nodes (Central Hubs)
| Topic ID | Domain | Kind | Degree (in/out) | PageRank | Summary |
|---|---|---|---|---|---|
| `steady_state_lambda_targeting` | `04-fueling-si` | `control` | 6/6 | 0.0556 | Establishes physics-based steady-state lambda targets across idle, stoichiometric cruise, NA/boosted WOT, EGT component protection, and per-cylinder fueling trim. |
| `mbt_vs_knock_limited_spark` | `05-ignition-knock` | `control` | 6/6 | 0.0555 | Guides ignition advance mapping between MBT and borderline knock limits, IAT/ECT/lambda/VVT spark compensations, high-RPM dwell boundaries, and per-cylinder timing trim. |
| `speed_density_ve_model` | `03-airflow-load` | `model` | 11/4 | 0.0532 | Computes cylinder air mass from MAP, displacement, VE, and blended IAT/ECT charge temperature, including manifold filling dynamics and barometric pressure corrections. |
| `knock_detonation_lspi_physics` | `01-physics-combustion` | `physics` | 11/3 | 0.0496 | Distinguishes end-gas spark knock, hot-spot pre-ignition, and TGDI LSPI via Livengood-Wu autoignition kinetics, cylinder acoustic modes (Draper equation), and fuel octane sensitivity. |
| `crank_cam_triggers_sync` | `02-sensors-actuators` | `sensor` | 10/2 | 0.0495 | Covers VR vs Hall crank/cam sensors, missing-tooth and OEM trigger wheel decoding, arming thresholds, phase synchronization, and mandatory timing-light base offset verification. |
| `gas_exchange_volumetric_efficiency` | `01-physics-combustion` | `physics` | 10/3 | 0.0455 | Defines volumetric efficiency, intake/exhaust acoustic wave tuning, scavenging, residual gas fraction, and exhaust-to-intake pressure ratio effects on trapped cylinder air mass. |
| `si_combustion_phasing_mfb50` | `01-physics-combustion` | `physics` | 9/3 | 0.0442 | Explains SI flame kernel development, turbulent burn duration, Wiebe heat release, and why placing MFB50 near 7-10 deg ATDC achieves Minimum advance for Best Torque (MBT). |
| `airflow_pressure_temp_sensors` | `02-sensors-actuators` | `sensor` | 9/1 | 0.0390 | Details operating physics, transfer curves, wiring/pull-up math, heat-soak artifacts, and dual-track safety redundancy for MAF, MAP/Baro, NTC thermistors, and TPS/PPS sensors. |
| `wastegate_feedforward_pid_boost_control` | `08-forced-induction` | `control` | 3/6 | 0.0388 | Covers wastegate actuator mechanics, fail-safe 3-port/4-port and CO2 dome plumbing, base feedforward WGDC calibration before PID, anti-windup staging, and multi-axis boost trims. |
| `fuel_injectors_coils_actuators` | `02-sensors-actuators` | `actuator` | 6/2 | 0.0386 | Covers electrical drive physics, voltage/current profiles, duty limits, and failure modes of PFI/GDI injectors, inductive/CDI coils, DBW H-bridges, VVT OCVs, and boost/VGT solenoids. |
| `injector_characterization_spw` | `04-fueling-si` | `model` | 6/4 | 0.0385 | Defines complete SI injector modeling: static mass flow, Bernoulli differential pressure compensation, voltage/pressure dead-time, nonlinear short-pulsewidth adders, and duty-cycle limits. |
| `vvt_cam_phasing_overlap_iegr` | `06-valvetrain-vvt-vvl` | `control` | 3/6 | 0.0355 | Explains how intake, exhaust, and dual cam phasing govern IVC torque shaping, valve overlap scavenging vs internal EGR, volumetric efficiency shifts, and knock margin. |

## Cross-Domain Bridges
- `mbt_vs_knock_limited_spark` (`05-ignition-knock`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `08-forced-induction` (betweenness=0.1217)
- `crank_cam_triggers_sync` (`02-sensors-actuators`) -> bridges to `01-physics-combustion`, `03-airflow-load`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl` (betweenness=0.1021)
- `speed_density_ve_model` (`03-airflow-load`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle` (betweenness=0.0966)
- `steady_state_lambda_targeting` (`04-fueling-si`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `03-airflow-load`, `05-ignition-knock`, `07-torque-dbw-idle`, `08-forced-induction` (betweenness=0.0955)
- `knock_detonation_lspi_physics` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `08-forced-induction` (betweenness=0.0771)
- `airflow_pressure_temp_sensors` (`02-sensors-actuators`) -> bridges to `03-airflow-load`, `04-fueling-si`, `07-torque-dbw-idle`, `08-forced-induction` (betweenness=0.0664)
- `gas_exchange_volumetric_efficiency` (`01-physics-combustion`) -> bridges to `03-airflow-load`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `08-forced-induction` (betweenness=0.0640)
- `fuel_injectors_coils_actuators` (`02-sensors-actuators`) -> bridges to `01-physics-combustion`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `08-forced-induction` (betweenness=0.0559)
- `si_combustion_phasing_mfb50` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock` (betweenness=0.0485)
- `wastegate_feedforward_pid_boost_control` (`08-forced-induction`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `07-torque-dbw-idle` (betweenness=0.0469)

## Communities
- **Community 1** (size 9, domains: `04-fueling-si`, `03-airflow-load`, `02-sensors-actuators`): `airflow_pressure_temp_sensors`, `cranking_ase_wue_dfco`, `injector_characterization_spw`, `lambda_o2_egt_knock_flex_sensors`, `maf_alpha_n_hybrid_load`, `oem_vve_and_mapped_points`, `speed_density_ve_model`, `steady_state_lambda_targeting`, `wall_wetting_transient_fuel`
- **Community 2** (size 7, domains: `05-ignition-knock`, `02-sensors-actuators`, `06-valvetrain-vvt-vvl`): `cam_phaser_ocv_pid_control`, `closed_loop_knock_octane_learning`, `crank_cam_triggers_sync`, `fuel_injectors_coils_actuators`, `ion_sense_and_cylinder_pressure_feedback`, `knock_detection_windowing_filtering`, `si_combustion_phasing_mfb50`
- **Community 3** (size 6, domains: `07-torque-dbw-idle`, `05-ignition-knock`, `08-forced-induction`): `electronic_throttle_dbw_control`, `idle_speed_airflow_spark_reserve`, `mbt_vs_knock_limited_spark`, `oem_torque_structure_coordination`, `supercharger_roots_twinscrew_centrifugal`, `transmission_esp_torque_intervention`
- **Community 4** (size 6, domains: `01-physics-combustion`, `06-valvetrain-vvt-vvl`, `04-fueling-si`): `gas_exchange_volumetric_efficiency`, `gdi_dual_injection_timing`, `knock_detonation_lspi_physics`, `otto_atkinson_miller_cycles`, `vvl_vvel_valvetronic_lift_control`, `vvt_cam_phasing_overlap_iegr`
- **Community 5** (size 3, domains: `08-forced-induction`): `bov_recirc_and_fi_thermal_protection`, `turbo_compressor_turbine_maps`, `wastegate_feedforward_pid_boost_control`

## Topological Calibration Order (`depends_on` DAG)
1. `airflow_pressure_temp_sensors` -- Airflow, Pressure, Temperature, and Position Sensors (MAF, MAP, IAT, ECT, TPS/PPS)
2. `crank_cam_triggers_sync` -- Crank/Cam Position Triggers, Decoding, and Base Timing Sync
3. `fuel_injectors_coils_actuators` -- Fuel Injectors (PFI/GDI), Ignition Coils, DBW, OCV, and Boost Solenoids
4. `cam_phaser_ocv_pid_control` -- Cam Phaser Hydraulics, OCV PWM Control, and VVT PID Calibration
5. `electronic_throttle_dbw_control` -- Electronic Throttle Control (DBW / ETC): PID, Feedforward, and Dual-Channel Safety
6. `injector_characterization_spw` -- SI Injector Characterization: Flow, Differential Pressure, Dead-Time, and Low-Pulsewidth Nonlinearity
7. `ion_sense_and_cylinder_pressure_feedback` -- Spark-Plug Ionization Sensing (Trionic) and In-Cylinder Pressure Feedback
8. `lambda_o2_egt_knock_flex_sensors` -- Wideband/Narrowband O2, EGT, Piezo Knock, and Flex-Fuel Sensors
9. `knock_detection_windowing_filtering` -- Knock Detection: Acoustic Bandpass Filtering, Crank Windowing, and Noise Floor
10. `maf_alpha_n_hybrid_load` -- MAF, Alpha-N, and Hybrid Airflow Load Estimation
11. `speed_density_ve_model` -- Speed Density, Volumetric Efficiency, and Charge Temperature Modeling
12. `cranking_ase_wue_dfco` -- Cranking, Afterstart Enrichment (ASE), Warm-Up Enrichment (WUE), and DFCO
13. `oem_vve_and_mapped_points` -- OEM Airflow Models: Bosch Relative Charge (rl), GM Virtual VE (VVE), and Ford HDFX Mapped Points
14. `steady_state_lambda_targeting` -- Steady-State Lambda Targeting, Component Protection, and Per-Cylinder Trim
15. `gdi_dual_injection_timing` -- Injection Timing (EOI/SOI), Gasoline Direct Injection (GDI), and Dual PFI+GDI Staging
16. `vvt_cam_phasing_overlap_iegr` -- Variable Valve Timing (VVT): Cam Phasing, Overlap, Scavenging, and Internal EGR
17. `mbt_vs_knock_limited_spark` -- Ignition Timing Calibration: MBT vs Knock-Limited Spark, Compensations, and Per-Cylinder Trim
18. `closed_loop_knock_octane_learning` -- Closed-Loop Knock Control, Retard/Recovery, and Adaptive Octane Learning (DAM/IAM/KLR)
19. `idle_speed_airflow_spark_reserve` -- Idle Speed Control: Airflow Base Position, Spark Torque Reserve, and Load Feedforwards
20. `oem_torque_structure_coordination` -- OEM Torque-Based ECU Structure: Driver Wish, Limiters, Efficiency Cascade, and Air/Spark Paths
21. `transmission_esp_torque_intervention` -- Transmission (AT/DCT) and Stability Control (ESP/TCS) Torque Intervention
22. `vvl_vvel_valvetronic_lift_control` -- Variable Valve Lift & Event Control (VTEC, AVS, MIVEC, VVEL, Valvetronic, MultiAir)
23. `wall_wetting_transient_fuel` -- Transient Fueling & Wall-Wetting Fuel Film Models (Aquino X-tau / EAE)
24. `wastegate_feedforward_pid_boost_control` -- Wastegate Boost Control: Feedforward WGDC, Closed-Loop PID, and Solenoid Plumbing
25. `bov_recirc_and_fi_thermal_protection` -- Blow-Off/Recirculation Valves, Surge Mitigation, and Forced-Induction Thermal/Overspeed Protection
