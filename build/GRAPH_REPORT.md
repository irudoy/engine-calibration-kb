# Knowledge Graph Report

Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.

## Overview
- Domains: 15
- Topics: 71
- Typed edges: 309
- Detected communities: 12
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
| `13-motorsport-features` | motorsport, si | 4 | Anti-lag (ALS), launch and rolling launch control, flat-foot/no-lift shift, pit speed limiter, traction control (slip and torque cut), map switching, fuel/spark/DBW rev limiters. |
| `14-ecu-architectures` | si, diesel, hev, alt-fuel, motorsport | 6 | Cross-platform mapping across Standalone (MS3, MaxxECU, Link, MoTeC, ECUMaster, rusEFI, Speeduino) and OEM platforms (Bosch Motronic/EDC, Siemens MS4x, Hitachi/Nissan, Denso/Subaru, GM VVE, Ford HDFX, Saab Trionic). |
| `15-methodology-safety` | si, diesel, hev, alt-fuel, motorsport | 13 | End-to-end calibration workflow, steady-state vs road tuning, Design of Experiments (DoE), datalog diagnostics, validation checklists, failure triage and hard safety boundaries. |

## God Nodes (Central Hubs)
| Topic ID | Domain | Kind | Degree (in/out) | PageRank | Summary |
|---|---|---|---|---|---|
| `mbt_vs_knock_limited_spark` | `05-ignition-knock` | `control` | 15/7 | 0.0403 | Guides ignition advance mapping between MBT and borderline knock limits, IAT/ECT/lambda/VVT spark compensations, high-RPM dwell boundaries, and per-cylinder timing trim. |
| `injector_characterization_spw` | `04-fueling-si` | `model` | 14/9 | 0.0331 | Defines complete SI injector modeling: static mass flow, Bernoulli differential pressure compensation, voltage/pressure dead-time, nonlinear short-pulsewidth adders, and duty-cycle limits. |
| `speed_density_ve_model` | `03-airflow-load` | `model` | 14/8 | 0.0330 | Computes cylinder air mass from MAP, displacement, VE, and blended IAT/ECT charge temperature, including manifold filling dynamics and barometric pressure corrections. |
| `crank_cam_triggers_sync` | `02-sensors-actuators` | `sensor` | 15/3 | 0.0310 | Covers VR vs Hall crank/cam sensors, missing-tooth and OEM trigger wheel decoding, arming thresholds, phase synchronization, and mandatory timing-light base offset verification. |
| `steady_state_lambda_targeting` | `04-fueling-si` | `control` | 11/6 | 0.0297 | Establishes physics-based steady-state lambda targets across idle, stoichiometric cruise, NA/boosted WOT, EGT component protection, and per-cylinder fueling trim. |
| `wastegate_feedforward_pid_boost_control` | `08-forced-induction` | `control` | 9/8 | 0.0286 | Covers wastegate actuator mechanics, fail-safe 3-port/4-port and CO2 dome plumbing, base feedforward WGDC calibration before PID, anti-windup staging, and multi-axis boost trims. |
| `knock_detonation_lspi_physics` | `01-physics-combustion` | `physics` | 15/3 | 0.0269 | Distinguishes end-gas spark knock, hot-spot pre-ignition, and TGDI LSPI via Livengood-Wu autoignition kinetics, cylinder acoustic modes (Draper equation), and fuel octane sensitivity. |
| `oem_torque_structure_coordination` | `07-torque-dbw-idle` | `model` | 10/8 | 0.0255 | Maps the unified OEM torque-coordination pipeline from pedal Driver Wish through arbitrated limiters and spark/lambda efficiency cascades into slow air-path and fast spark-path actuators. |
| `airflow_pressure_temp_sensors` | `02-sensors-actuators` | `sensor` | 13/1 | 0.0229 | Details operating physics, transfer curves, wiring/pull-up math, heat-soak artifacts, and dual-track safety redundancy for MAF, MAP/Baro, NTC thermistors, and TPS/PPS sensors. |
| `bov_recirc_and_fi_thermal_protection` | `08-forced-induction` | `safety` | 9/6 | 0.0226 | Defines BOV vs recirculation valve operation for surge protection and MAF integrity, alongside layered overboost, turbo overspeed, IAT, EGT, and EMP failsafe strategies. |
| `electronic_throttle_dbw_control` | `07-torque-dbw-idle` | `control` | 8/5 | 0.0209 | Covers dual-track APS/TPS redundancy, nonlinear pedal-to-throttle mapping, H-bridge PID with limp-spring feedforward, and Level-2 safety monitoring for Drive-By-Wire systems. |
| `si_combustion_phasing_mfb50` | `01-physics-combustion` | `physics` | 10/3 | 0.0201 | Explains SI flame kernel development, turbulent burn duration, Wiebe heat release, and why placing MFB50 near 7-10 deg ATDC achieves Minimum advance for Best Torque (MBT). |

## Cross-Domain Bridges
- `mbt_vs_knock_limited_spark` (`05-ignition-knock`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `12-alt-fuels`, `13-motorsport-features`, `15-methodology-safety` (betweenness=0.1311)
- `crank_cam_triggers_sync` (`02-sensors-actuators`) -> bridges to `01-physics-combustion`, `03-airflow-load`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `09-closed-loop-diag`, `10-diesel-ci`, `13-motorsport-features`, `15-methodology-safety` (betweenness=0.1091)
- `speed_density_ve_model` (`03-airflow-load`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si`, `06-valvetrain-vvt-vvl`, `07-torque-dbw-idle`, `12-alt-fuels`, `14-ecu-architectures`, `15-methodology-safety` (betweenness=0.0825)
- `oem_torque_structure_coordination` (`07-torque-dbw-idle`) -> bridges to `03-airflow-load`, `05-ignition-knock`, `08-forced-induction`, `09-closed-loop-diag`, `10-diesel-ci`, `11-hybrids-hev-phev`, `14-ecu-architectures`, `15-methodology-safety` (betweenness=0.0792)
- `airflow_pressure_temp_sensors` (`02-sensors-actuators`) -> bridges to `03-airflow-load`, `04-fueling-si`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `10-diesel-ci`, `12-alt-fuels` (betweenness=0.0741)
- `injector_characterization_spw` (`04-fueling-si`) -> bridges to `02-sensors-actuators`, `03-airflow-load`, `12-alt-fuels`, `14-ecu-architectures`, `15-methodology-safety` (betweenness=0.0733)
- `bov_recirc_and_fi_thermal_protection` (`08-forced-induction`) -> bridges to `02-sensors-actuators`, `03-airflow-load`, `09-closed-loop-diag`, `10-diesel-ci`, `13-motorsport-features`, `15-methodology-safety` (betweenness=0.0572)
- `wastegate_feedforward_pid_boost_control` (`08-forced-induction`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `07-torque-dbw-idle`, `12-alt-fuels`, `13-motorsport-features`, `15-methodology-safety` (betweenness=0.0533)
- `steady_state_lambda_targeting` (`04-fueling-si`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `03-airflow-load`, `05-ignition-knock`, `07-torque-dbw-idle`, `08-forced-induction`, `09-closed-loop-diag`, `12-alt-fuels` (betweenness=0.0529)
- `knock_detonation_lspi_physics` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si`, `05-ignition-knock`, `06-valvetrain-vvt-vvl`, `08-forced-induction`, `12-alt-fuels`, `15-methodology-safety` (betweenness=0.0453)

## Communities
- **Community 1** (size 9, domains: `10-diesel-ci`, `14-ecu-architectures`, `02-sensors-actuators`): `airflow_pressure_temp_sensors`, `bosch_edc_torque_smoke_iq_chain`, `crdi_rail_pressure_multi_injection`, `diesel_ci_combustion_ignition_delay`, `diesel_soi_duration_eoi_calibration`, `diesel_vgt_egr_dpf_scr_aftertreatment`, `platform_bosch_mg1_md1_modern`, `platform_bosch_motronic_and_edc`, `symptom_diesel_black_smoke_high_egt`
- **Community 2** (size 8, domains: `06-valvetrain-vvt-vvl`, `01-physics-combustion`, `08-forced-induction`): `cam_phaser_ocv_pid_control`, `gas_exchange_volumetric_efficiency`, `knock_detonation_lspi_physics`, `otto_atkinson_miller_cycles`, `supercharger_roots_twinscrew_centrifugal`, `symptom_vvt_tracking_and_bank_skew`, `vvl_vvel_valvetronic_lift_control`, `vvt_cam_phasing_overlap_iegr`
- **Community 3** (size 8, domains: `09-closed-loop-diag`, `15-methodology-safety`, `04-fueling-si`): `catalyst_egt_thermal_models`, `closed_loop_lambda_stft_ltft`, `doe_and_datalog_triage_methodology`, `lambda_o2_egt_knock_flex_sensors`, `misfire_detection_crank_acceleration`, `steady_state_lambda_targeting`, `symptom_tip_in_lean_stumble`, `wall_wetting_transient_fuel`
- **Community 4** (size 7, domains: `07-torque-dbw-idle`, `13-motorsport-features`, `09-closed-loop-diag`): `electronic_throttle_dbw_control`, `flat_foot_shift_pit_limiter_map_switch`, `obd_rationality_checks_and_limp_home`, `oem_torque_structure_coordination`, `symptom_dbw_torque_monitor_throttle_cut`, `traction_control_and_rev_limiters`, `transmission_esp_torque_intervention`
- **Community 5** (size 7, domains: `04-fueling-si`, `15-methodology-safety`, `12-alt-fuels`): `gdi_dual_injection_timing`, `injector_characterization_spw`, `lpg_cng_gaseous_liquid_injection`, `maf_alpha_n_hybrid_load`, `platform_standalone_ecus`, `symptom_gdi_hpfp_rail_pressure_drop`, `symptom_high_load_lean_out`
- **Community 6** (size 6, domains: `08-forced-induction`, `13-motorsport-features`, `15-methodology-safety`): `anti_lag_als_state_machine_thermal`, `bov_recirc_and_fi_thermal_protection`, `launch_and_rolling_launch_control`, `symptom_boost_oscillation_overboost`, `turbo_compressor_turbine_maps`, `wastegate_feedforward_pid_boost_control`
- **Community 7** (size 6, domains: `05-ignition-knock`, `12-alt-fuels`, `14-ecu-architectures`): `closed_loop_knock_octane_learning`, `mbt_vs_knock_limited_spark`, `methanol_fuel_calibration`, `platform_hitachi_nissan_and_denso_subaru`, `symptom_knock_and_dam_drop`, `water_methanol_injection_failsafes`
- **Community 8** (size 6, domains: `02-sensors-actuators`, `05-ignition-knock`, `14-ecu-architectures`): `crank_cam_triggers_sync`, `fuel_injectors_coils_actuators`, `ion_sense_and_cylinder_pressure_feedback`, `knock_detection_windowing_filtering`, `platform_siemens_ms4x_and_trionic`, `si_combustion_phasing_mfb50`
- **Community 9** (size 6, domains: `15-methodology-safety`, `04-fueling-si`, `12-alt-fuels`): `cranking_ase_wue_dfco`, `ethanol_e85_flex_fuel_blending`, `idle_speed_airflow_spark_reserve`, `speed_density_ve_model`, `symptom_cold_start_stall_and_flooding`, `symptom_idle_hunting_and_stall`
- **Community 10** (size 4, domains: `11-hybrids-hev-phev`): `hybrid_energy_management_soc_ecms`, `hybrid_ice_start_stop_catalyst_thermal`, `hybrid_topologies_p0_p4_powersplit`, `regenerative_braking_torque_blending`
- **Community 11** (size 2, domains: `15-methodology-safety`): `calibration_workflow_dyno_vs_road`, `hard_safety_limits_and_validation_gates`
- **Community 12** (size 2, domains: `03-airflow-load`, `14-ecu-architectures`): `oem_vve_and_mapped_points`, `platform_gm_vve_and_ford_hdfx`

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
10. `hard_safety_limits_and_validation_gates` -- Hard Safety Limits, Engine Protection Cutoffs, and Pre-Release Validation Gates
11. `calibration_workflow_dyno_vs_road` -- End-to-End Engine Calibration Workflow: Steady-State Dyno vs Road Tuning
12. `hybrid_topologies_p0_p4_powersplit` -- Hybrid Powertrain Topologies: P0-P4 Parallel, Series, and Planetary Power-Split (THS/HSD)
13. `injector_characterization_spw` -- SI Injector Characterization: Flow, Differential Pressure, Dead-Time, and Low-Pulsewidth Nonlinearity
14. `ion_sense_and_cylinder_pressure_feedback` -- Spark-Plug Ionization Sensing (Trionic) and In-Cylinder Pressure Feedback
15. `lambda_o2_egt_knock_flex_sensors` -- Wideband/Narrowband O2, EGT, Piezo Knock, and Flex-Fuel Sensors
16. `knock_detection_windowing_filtering` -- Knock Detection: Acoustic Bandpass Filtering, Crank Windowing, and Noise Floor
17. `maf_alpha_n_hybrid_load` -- MAF, Alpha-N, and Hybrid Airflow Load Estimation
18. `si_combustion_phasing_mfb50` -- SI Combustion Phasing, Flame Propagation, and MFB50
19. `misfire_detection_crank_acceleration` -- Misfire Detection via Crankshaft Angular Acceleration and Diagnostic Filtering
20. `speed_density_ve_model` -- Speed Density, Volumetric Efficiency, and Charge Temperature Modeling
21. `cranking_ase_wue_dfco` -- Cranking, Afterstart Enrichment (ASE), Warm-Up Enrichment (WUE), and DFCO
22. `oem_vve_and_mapped_points` -- OEM Airflow Models: Bosch Relative Charge (rl), GM Virtual VE (VVE), and Ford HDFX Mapped Points
23. `steady_state_lambda_targeting` -- Steady-State Lambda Targeting, Component Protection, and Per-Cylinder Trim
24. `gdi_dual_injection_timing` -- Injection Timing (EOI/SOI), Gasoline Direct Injection (GDI), and Dual PFI+GDI Staging
25. `turbo_compressor_turbine_maps` -- Turbocharger Compressor & Turbine Maps, Intercooling, and Exhaust Energy
26. `diesel_vgt_egr_dpf_scr_aftertreatment` -- Diesel Air & Aftertreatment Control: VGT/VNT, HP/LP EGR, DOC, DPF Regeneration, and SCR
27. `vvt_cam_phasing_overlap_iegr` -- Variable Valve Timing (VVT): Cam Phasing, Overlap, Scavenging, and Internal EGR
28. `mbt_vs_knock_limited_spark` -- Ignition Timing Calibration: MBT vs Knock-Limited Spark, Compensations, and Per-Cylinder Trim
29. `catalyst_egt_thermal_models` -- Exhaust Gas Temperature (EGT) and Three-Way Catalyst Thermal Models
30. `closed_loop_knock_octane_learning` -- Closed-Loop Knock Control, Retard/Recovery, and Adaptive Octane Learning (DAM/IAM/KLR)
31. `ethanol_e85_flex_fuel_blending` -- Ethanol / E85 Chemistry, Flex-Fuel Blending, MBT Spark Trap, and Cold-Start Compensation
32. `idle_speed_airflow_spark_reserve` -- Idle Speed Control: Airflow Base Position, Spark Torque Reserve, and Load Feedforwards
33. `lpg_cng_gaseous_liquid_injection` -- LPG (Autogas) and CNG (Methane) Gaseous vs Liquid Injection Calibration
34. `methanol_fuel_calibration` -- Pure Methanol (M100) Fuel Calibration: Extreme Latent Heat, Fuel Volume, and Safety
35. `oem_torque_structure_coordination` -- OEM Torque-Based ECU Structure: Driver Wish, Limiters, Efficiency Cascade, and Air/Spark Paths
36. `hybrid_energy_management_soc_ecms` -- Hybrid Energy Management: Two-Layer Control, SOC Windows (CD/CS), OOL, and ECMS
37. `hybrid_ice_start_stop_catalyst_thermal` -- Hybrid Moving ICE Start-Stop, Driveline NVH Matching, and Catalyst/Battery Thermal Control
38. `obd_rationality_checks_and_limp_home` -- OBD-II / UDS Sensor Rationality Checks, Plausibility Monitors, and Limp-Home Strategies
39. `regenerative_braking_torque_blending` -- Regenerative Braking Torque Blending, Battery Charge Limits, and Stability Integration
40. `transmission_esp_torque_intervention` -- Transmission (AT/DCT) and Stability Control (ESP/TCS) Torque Intervention
41. `traction_control_and_rev_limiters` -- Motorsport Traction Control (Staged Torque Cut) and Rev Limiter Strategies
42. `vvl_vvel_valvetronic_lift_control` -- Variable Valve Lift & Event Control (VTEC, AVS, MIVEC, VVEL, Valvetronic, MultiAir)
43. `wall_wetting_transient_fuel` -- Transient Fueling & Wall-Wetting Fuel Film Models (Aquino X-tau / EAE)
44. `closed_loop_lambda_stft_ltft` -- Closed-Loop Lambda Control: STFT/LTFT Adaptation and Exhaust Transport Delay
45. `wastegate_feedforward_pid_boost_control` -- Wastegate Boost Control: Feedforward WGDC, Closed-Loop PID, and Solenoid Plumbing
46. `bov_recirc_and_fi_thermal_protection` -- Blow-Off/Recirculation Valves, Surge Mitigation, and Forced-Induction Thermal/Overspeed Protection
47. `anti_lag_als_state_machine_thermal` -- Anti-Lag System (ALS): State Machine, Air Bypass, Retard/Cut Phasing, and Thermal Ceilings
48. `flat_foot_shift_pit_limiter_map_switch` -- Flat-Foot Shift (FFS / NLS), Pit Speed Limiter, and Multi-Mode Map Switching
49. `launch_and_rolling_launch_control` -- Static Launch Control (2-Step) and Rolling Launch (Boost-Building) Control
50. `water_methanol_injection_failsafes` -- Water-Methanol Injection (WMI): Mix Ratios, Nozzle Physics, and Mandatory Failsafe Integration
