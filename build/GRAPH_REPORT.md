# Knowledge Graph Report

Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.

## Overview
- Domains: 15
- Topics: 48
- Typed edges: 191
- Detected communities: 7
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
| `09-closed-loop-diag` | si, diesel, hev, alt-fuel, motorsport | 4 | STFT/LTFT lambda control, exhaust transport delay, catalyst and EGT thermal models, misfire detection, OBD-II/UDS rationality checks, limp-home strategies. |
| `10-diesel-ci` | diesel | 5 | CI combustion and ignition delay, CRDI rail pressure, pilot/main/post injection, SOI and duration maps, Driver Wish/Torque/Smoke/IQ limiters, VGT/VNT, HP/LP EGR, DPF/DOC/SCR. |
| `11-hybrids-hev-phev` | hev | 4 | P0-P4 and power-split architectures, ICE/e-motor torque split, moving start-stop, SOC sustaining/depleting control, catalyst and battery thermal management, regenerative braking. |
| `12-alt-fuels` | alt-fuel, si, motorsport | 4 | Ethanol/E85 flex-fuel blending, stoichiometry and latent heat charge cooling, cold-start ethanol behavior, LPG/CNG gaseous and liquid injection, methanol, WMI and failsafe integration. |
| `13-motorsport-features` | motorsport, si | 0 | Anti-lag (ALS), launch and rolling launch control, flat-foot/no-lift shift, pit speed limiter, traction control (slip and torque cut), map switching, fuel/spark/DBW rev limiters. |
| `14-ecu-architectures` | si, diesel, hev, alt-fuel, motorsport | 0 | Cross-platform mapping across Standalone (MS3, MaxxECU, Link, MoTeC, ECUMaster, rusEFI, Speeduino) and OEM platforms (Bosch Motronic/EDC, Siemens MS4x, Hitachi/Nissan, Denso/Subaru, GM VVE, Ford HDFX, Saab Trionic). |
| `15-methodology-safety` | si, diesel, hev, alt-fuel, motorsport | 0 | End-to-end calibration workflow, steady-state vs road tuning, Design of Experiments (DoE), datalog diagnostics, validation checklists, failure triage and hard safety boundaries. |

## God Nodes (Central Hubs)
| Topic ID | Domain | Kind | Degree (in/out) | PageRank | Summary |
|---|---|---|---|---|---|
| `mbt_vs_knock_limited_spark` | `05-ignition-knock` | `control` | 11/6 | 0.0476 | Guides ignition advance mapping between MBT and borderline knock limits, IAT/ECT/lambda/VVT spark compensations, high-RPM dwell boundaries, and per-cylinder timing trim. |
| `steady_state_lambda_targeting` | `04-fueling-si` | `control` | 11/6 | 0.0447 | Establishes physics-based steady-state lambda targets across idle, stoichiometric cruise, NA/boosted WOT, EGT component protection, and per-cylinder fueling trim. |
| `knock_detonation_lspi_physics` | `01-physics-combustion` | `physics` | 14/3 | 0.0391 | Distinguishes end-gas spark knock, hot-spot pre-ignition, and TGDI LSPI via Livengood-Wu autoignition kinetics, cylinder acoustic modes (Draper equation), and fuel octane sensitivity. |
| `speed_density_ve_model` | `03-airflow-load` | `model` | 13/4 | 0.0381 | Computes cylinder air mass from MAP, displacement, VE, and blended IAT/ECT charge temperature, including manifold filling dynamics and barometric pressure corrections. |
| `crank_cam_triggers_sync` | `02-sensors-actuators` | `sensor` | 12/2 | 0.0366 | Covers VR vs Hall crank/cam sensors, missing-tooth and OEM trigger wheel decoding, arming thresholds, phase synchronization, and mandatory timing-light base offset verification. |
| `airflow_pressure_temp_sensors` | `02-sensors-actuators` | `sensor` | 13/1 | 0.0355 | Details operating physics, transfer curves, wiring/pull-up math, heat-soak artifacts, and dual-track safety redundancy for MAF, MAP/Baro, NTC thermistors, and TPS/PPS sensors. |
| `injector_characterization_spw` | `04-fueling-si` | `model` | 9/4 | 0.0315 | Defines complete SI injector modeling: static mass flow, Bernoulli differential pressure compensation, voltage/pressure dead-time, nonlinear short-pulsewidth adders, and duty-cycle limits. |
| `si_combustion_phasing_mfb50` | `01-physics-combustion` | `physics` | 10/3 | 0.0303 | Explains SI flame kernel development, turbulent burn duration, Wiebe heat release, and why placing MFB50 near 7-10 deg ATDC achieves Minimum advance for Best Torque (MBT). |
| `wastegate_feedforward_pid_boost_control` | `08-forced-induction` | `control` | 5/6 | 0.0292 | Covers wastegate actuator mechanics, fail-safe 3-port/4-port and CO2 dome plumbing, base feedforward WGDC calibration before PID, anti-windup staging, and multi-axis boost trims. |
| `oem_torque_structure_coordination` | `07-torque-dbw-idle` | `model` | 6/5 | 0.0291 | Maps the unified OEM torque-coordination pipeline from pedal Driver Wish through arbitrated limiters and spark/lambda efficiency cascades into slow air-path and fast spark-path actuators. |
| `gas_exchange_volumetric_efficiency` | `01-physics-combustion` | `physics` | 10/3 | 0.0286 | Defines volumetric efficiency, intake/exhaust acoustic wave tuning, scavenging, residual gas fraction, and exhaust-to-intake pressure ratio effects on trapped cylinder air mass. |
| `fuel_injectors_coils_actuators` | `02-sensors-actuators` | `actuator` | 6/2 | 0.0240 | Covers electrical drive physics, voltage/current profiles, duty limits, and failure modes of PFI/GDI injectors, inductive/CDI coils, DBW H-bridges, VVT OCVs, and boost/VGT solenoids. |

## Cross-Domain Bridges
- `mbt_vs_knock_limited_spark` (`05-ignition-knock`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `12-alt-fuels` (betweenness=0.1433)
- `airflow_pressure_temp_sensors` (`02-sensors-actuators`) -> bridges to `03-airflow-load`, `04-fueling-si`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `10-diesel-ci`, `12-alt-fuels` (betweenness=0.1077)
- `crank_cam_triggers_sync` (`02-sensors-actuators`) -> bridges to `01-physics-combustion`, `03-airflow-load`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `09-closed-loop-diag`, `10-diesel-ci` (betweenness=0.1042)
- `oem_torque_structure_coordination` (`07-torque-dbw-idle`) -> bridges to `03-airflow-load`, `05-ignition-knock`, `08-forced-induction`, `09-closed-loop-diag`, `10-diesel-ci`, `11-hybrids-hev-phev` (betweenness=0.0742)
- `knock_detonation_lspi_physics` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `08-forced-induction`, `12-alt-fuels` (betweenness=0.0738)
- `steady_state_lambda_targeting` (`04-fueling-si`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `03-airflow-load`, `05-ignition-knock`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `12-alt-fuels` (betweenness=0.0729)
- `speed_density_ve_model` (`03-airflow-load`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `12-alt-fuels` (betweenness=0.0696)
- `otto_atkinson_miller_cycles` (`01-physics-combustion`) -> bridges to `06-valvetrain-vvt-vvl`, `10-diesel-ci`, `11-hybrids-hev-phev` (betweenness=0.0590)
- `si_combustion_phasing_mfb50` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `09-closed-loop-diag` (betweenness=0.0447)
- `transmission_esp_torque_intervention` (`07-torque-dbw-idle`) -> bridges to `05-ignition-knock`, `11-hybrids-hev-phev` (betweenness=0.0387)

## Communities
- **Community 1** (size 11, domains: `04-fueling-si`, `12-alt-fuels`, `03-airflow-load`): `cranking_ase_wue_dfco`, `ethanol_e85_flex_fuel_blending`, `idle_speed_airflow_spark_reserve`, `injector_characterization_spw`, `lpg_cng_gaseous_liquid_injection`, `maf_alpha_n_hybrid_load`, `methanol_fuel_calibration`, `oem_vve_and_mapped_points`, `speed_density_ve_model`, `steady_state_lambda_targeting` (+1 more)
- **Community 2** (size 8, domains: `07-torque-dbw-idle`, `08-forced-induction`, `02-sensors-actuators`): `airflow_pressure_temp_sensors`, `bov_recirc_and_fi_thermal_protection`, `electronic_throttle_dbw_control`, `obd_rationality_checks_and_limp_home`, `oem_torque_structure_coordination`, `transmission_esp_torque_intervention`, `wastegate_feedforward_pid_boost_control`, `water_methanol_injection_failsafes`
- **Community 3** (size 8, domains: `05-ignition-knock`, `02-sensors-actuators`, `06-valvetrain-vvt-vvl`): `cam_phaser_ocv_pid_control`, `closed_loop_knock_octane_learning`, `crank_cam_triggers_sync`, `fuel_injectors_coils_actuators`, `ion_sense_and_cylinder_pressure_feedback`, `knock_detection_windowing_filtering`, `mbt_vs_knock_limited_spark`, `si_combustion_phasing_mfb50`
- **Community 4** (size 8, domains: `01-physics-combustion`, `08-forced-induction`, `06-valvetrain-vvt-vvl`): `gas_exchange_volumetric_efficiency`, `gdi_dual_injection_timing`, `knock_detonation_lspi_physics`, `otto_atkinson_miller_cycles`, `supercharger_roots_twinscrew_centrifugal`, `turbo_compressor_turbine_maps`, `vvl_vvel_valvetronic_lift_control`, `vvt_cam_phasing_overlap_iegr`
- **Community 5** (size 5, domains: `10-diesel-ci`): `bosch_edc_torque_smoke_iq_chain`, `crdi_rail_pressure_multi_injection`, `diesel_ci_combustion_ignition_delay`, `diesel_soi_duration_eoi_calibration`, `diesel_vgt_egr_dpf_scr_aftertreatment`
- **Community 6** (size 4, domains: `09-closed-loop-diag`, `02-sensors-actuators`): `catalyst_egt_thermal_models`, `closed_loop_lambda_stft_ltft`, `lambda_o2_egt_knock_flex_sensors`, `misfire_detection_crank_acceleration`
- **Community 7** (size 4, domains: `11-hybrids-hev-phev`): `hybrid_energy_management_soc_ecms`, `hybrid_ice_start_stop_catalyst_thermal`, `hybrid_topologies_p0_p4_powersplit`, `regenerative_braking_torque_blending`

## Topological Calibration Order (`depends_on` DAG)
1. `airflow_pressure_temp_sensors` -- Airflow, Pressure, Temperature, and Position Sensors (MAF, MAP, IAT, ECT, TPS/PPS)
2. `crank_cam_triggers_sync` -- Crank/Cam Position Triggers, Decoding, and Base Timing Sync
3. `crdi_rail_pressure_multi_injection` -- Common Rail Direct Injection (CRDI): Rail Pressure Control and Multi-Pulse Scheduling
4. `diesel_ci_combustion_ignition_delay` -- Compression-Ignition (Diesel) Combustion Physics, Ignition Delay, and NOx-Soot Trade-Off
5. `diesel_soi_duration_eoi_calibration` -- Diesel Injection Timing (SOI), Duration Maps, and End-of-Injection (EOI) Physics
6. `bosch_edc_torque_smoke_iq_chain` -- Bosch EDC Torque, Smoke (MAF/MAP Lambda), and Injected Quantity (IQ) Limiting Chain
7. `fuel_injectors_coils_actuators` -- Fuel Injectors (PFI/GDI), Ignition Coils, DBW, OCV, and Boost Solenoids
8. `cam_phaser_ocv_pid_control` -- Cam Phaser Hydraulics, OCV PWM Control, and VVT PID Calibration
9. `electronic_throttle_dbw_control` -- Electronic Throttle Control (DBW / ETC): PID, Feedforward, and Dual-Channel Safety
10. `hybrid_topologies_p0_p4_powersplit` -- Hybrid Powertrain Topologies: P0-P4 Parallel, Series, and Planetary Power-Split (THS/HSD)
11. `injector_characterization_spw` -- SI Injector Characterization: Flow, Differential Pressure, Dead-Time, and Low-Pulsewidth Nonlinearity
12. `ion_sense_and_cylinder_pressure_feedback` -- Spark-Plug Ionization Sensing (Trionic) and In-Cylinder Pressure Feedback
13. `lambda_o2_egt_knock_flex_sensors` -- Wideband/Narrowband O2, EGT, Piezo Knock, and Flex-Fuel Sensors
14. `knock_detection_windowing_filtering` -- Knock Detection: Acoustic Bandpass Filtering, Crank Windowing, and Noise Floor
15. `maf_alpha_n_hybrid_load` -- MAF, Alpha-N, and Hybrid Airflow Load Estimation
16. `si_combustion_phasing_mfb50` -- SI Combustion Phasing, Flame Propagation, and MFB50
17. `misfire_detection_crank_acceleration` -- Misfire Detection via Crankshaft Angular Acceleration and Diagnostic Filtering
18. `speed_density_ve_model` -- Speed Density, Volumetric Efficiency, and Charge Temperature Modeling
19. `cranking_ase_wue_dfco` -- Cranking, Afterstart Enrichment (ASE), Warm-Up Enrichment (WUE), and DFCO
20. `oem_vve_and_mapped_points` -- OEM Airflow Models: Bosch Relative Charge (rl), GM Virtual VE (VVE), and Ford HDFX Mapped Points
21. `steady_state_lambda_targeting` -- Steady-State Lambda Targeting, Component Protection, and Per-Cylinder Trim
22. `gdi_dual_injection_timing` -- Injection Timing (EOI/SOI), Gasoline Direct Injection (GDI), and Dual PFI+GDI Staging
23. `turbo_compressor_turbine_maps` -- Turbocharger Compressor & Turbine Maps, Intercooling, and Exhaust Energy
24. `diesel_vgt_egr_dpf_scr_aftertreatment` -- Diesel Air & Aftertreatment Control: VGT/VNT, HP/LP EGR, DOC, DPF Regeneration, and SCR
25. `vvt_cam_phasing_overlap_iegr` -- Variable Valve Timing (VVT): Cam Phasing, Overlap, Scavenging, and Internal EGR
26. `mbt_vs_knock_limited_spark` -- Ignition Timing Calibration: MBT vs Knock-Limited Spark, Compensations, and Per-Cylinder Trim
27. `catalyst_egt_thermal_models` -- Exhaust Gas Temperature (EGT) and Three-Way Catalyst Thermal Models
28. `closed_loop_knock_octane_learning` -- Closed-Loop Knock Control, Retard/Recovery, and Adaptive Octane Learning (DAM/IAM/KLR)
29. `ethanol_e85_flex_fuel_blending` -- Ethanol / E85 Chemistry, Flex-Fuel Blending, MBT Spark Trap, and Cold-Start Compensation
30. `idle_speed_airflow_spark_reserve` -- Idle Speed Control: Airflow Base Position, Spark Torque Reserve, and Load Feedforwards
31. `lpg_cng_gaseous_liquid_injection` -- LPG (Autogas) and CNG (Methane) Gaseous vs Liquid Injection Calibration
32. `methanol_fuel_calibration` -- Pure Methanol (M100) Fuel Calibration: Extreme Latent Heat, Fuel Volume, and Safety
33. `oem_torque_structure_coordination` -- OEM Torque-Based ECU Structure: Driver Wish, Limiters, Efficiency Cascade, and Air/Spark Paths
34. `hybrid_energy_management_soc_ecms` -- Hybrid Energy Management: Two-Layer Control, SOC Windows (CD/CS), OOL, and ECMS
35. `hybrid_ice_start_stop_catalyst_thermal` -- Hybrid Moving ICE Start-Stop, Driveline NVH Matching, and Catalyst/Battery Thermal Control
36. `obd_rationality_checks_and_limp_home` -- OBD-II / UDS Sensor Rationality Checks, Plausibility Monitors, and Limp-Home Strategies
37. `regenerative_braking_torque_blending` -- Regenerative Braking Torque Blending, Battery Charge Limits, and Stability Integration
38. `transmission_esp_torque_intervention` -- Transmission (AT/DCT) and Stability Control (ESP/TCS) Torque Intervention
39. `vvl_vvel_valvetronic_lift_control` -- Variable Valve Lift & Event Control (VTEC, AVS, MIVEC, VVEL, Valvetronic, MultiAir)
40. `wall_wetting_transient_fuel` -- Transient Fueling & Wall-Wetting Fuel Film Models (Aquino X-tau / EAE)
41. `closed_loop_lambda_stft_ltft` -- Closed-Loop Lambda Control: STFT/LTFT Adaptation and Exhaust Transport Delay
42. `wastegate_feedforward_pid_boost_control` -- Wastegate Boost Control: Feedforward WGDC, Closed-Loop PID, and Solenoid Plumbing
43. `bov_recirc_and_fi_thermal_protection` -- Blow-Off/Recirculation Valves, Surge Mitigation, and Forced-Induction Thermal/Overspeed Protection
44. `water_methanol_injection_failsafes` -- Water-Methanol Injection (WMI): Mix Ratios, Nozzle Physics, and Mandatory Failsafe Integration
