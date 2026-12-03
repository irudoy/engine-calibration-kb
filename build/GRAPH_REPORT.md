# Knowledge Graph Report

Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.

## Overview
- Domains: 15
- Topics: 16
- Typed edges: 54
- Detected communities: 4
- `depends_on` DAG valid: yes

## Domain Coverage
| Domain | Profiles | Topics | Summary |
|---|---|---|---|
| `01-physics-combustion` | si, diesel, hev, alt-fuel, motorsport | 4 | Otto/Diesel/Atkinson/Miller cycles, combustion phasing (MFB50), stoichiometry, detonation/LSPI, gas exchange, volumetric efficiency. |
| `02-sensors-actuators` | si, diesel, hev, alt-fuel, motorsport | 4 | Crank/cam triggers, MAF/MAP/Baro/IAT/ECT/TPS/PPS, narrowband/wideband O2 (LSU 4.2/4.9), EGT, knock, flex fuel, PFI/GDI/piezo injectors, coils/dwell, DBW, OCV, wastegate/VGT. |
| `03-airflow-load` | si, diesel, hev, alt-fuel, motorsport | 3 | Speed Density, Alpha-N, MAF, hybrid airflow blending, charge-temperature modeling, manifold filling dynamics, GM VVE, Ford Mapped Points/HDFX. |
| `04-fueling-si` | si, hev, alt-fuel, motorsport | 5 | Injector characterization (flow, dead-time, SPW, differential pressure), target lambda, wall-wetting (X-tau/EAE), cranking/ASE/WUE/DFCO, GDI/dual injection, injection timing (EOI/SOI). |
| `05-ignition-knock` | si, hev, alt-fuel, motorsport | 0 | MBT vs knock-limited spark, dwell control, per-cylinder trim, knock acoustics, bandpass/windowing/noise floor, retard/recovery, octane learning (DAM/IAM/KLR), ionization sensing. |
| `06-valvetrain-vvt-vvl` | si, diesel, hev, motorsport | 0 | Intake/exhaust/dual cam phasing, valve overlap and internal EGR, VVL/VVEL/VTEC/Valvetronic, cam phaser PID control, coupling between cam phase, VE, and knock. |
| `07-torque-dbw-idle` | si, diesel, hev, motorsport | 0 | Torque-based coordination (Driver Wish -> limiters -> air/spark paths), efficiency cascades, DBW PID and safety monitoring, airflow + spark reserve idle control, transmission/ESP torque intervention. |
| `08-forced-induction` | si, diesel, motorsport | 0 | Compressor and turbine maps (surge/choke), superchargers, feedforward WGDC + PID boost control, boost-by-gear, BOV/recirc, IAT/EGT/EMP/overspeed protection. |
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
| `speed_density_ve_model` | `03-airflow-load` | `model` | 7/4 | 0.0963 | Computes cylinder air mass from MAP, displacement, VE, and blended IAT/ECT charge temperature, including manifold filling dynamics and barometric pressure corrections. |
| `steady_state_lambda_targeting` | `04-fueling-si` | `control` | 2/6 | 0.0931 | Establishes physics-based steady-state lambda targets across idle, stoichiometric cruise, NA/boosted WOT, EGT component protection, and per-cylinder fueling trim. |
| `injector_characterization_spw` | `04-fueling-si` | `model` | 6/4 | 0.0921 | Defines complete SI injector modeling: static mass flow, Bernoulli differential pressure compensation, voltage/pressure dead-time, nonlinear short-pulsewidth adders, and duty-cycle limits. |
| `si_combustion_phasing_mfb50` | `01-physics-combustion` | `physics` | 6/3 | 0.0758 | Explains SI flame kernel development, turbulent burn duration, Wiebe heat release, and why placing MFB50 near 7-10 deg ATDC achieves Minimum advance for Best Torque (MBT). |
| `knock_detonation_lspi_physics` | `01-physics-combustion` | `physics` | 6/3 | 0.0726 | Distinguishes end-gas spark knock, hot-spot pre-ignition, and TGDI LSPI via Livengood-Wu autoignition kinetics, cylinder acoustic modes (Draper equation), and fuel octane sensitivity. |
| `gas_exchange_volumetric_efficiency` | `01-physics-combustion` | `physics` | 6/3 | 0.0667 | Defines volumetric efficiency, intake/exhaust acoustic wave tuning, scavenging, residual gas fraction, and exhaust-to-intake pressure ratio effects on trapped cylinder air mass. |
| `gdi_dual_injection_timing` | `04-fueling-si` | `control` | 1/5 | 0.0667 | Explains PFI End-of-Injection (EOI) phasing, GDI Start-of-Injection (SOI) and rail-pressure control, multi-pulse split injection, and dual PFI+GDI split-ratio calibration. |
| `crank_cam_triggers_sync` | `02-sensors-actuators` | `sensor` | 5/2 | 0.0665 | Covers VR vs Hall crank/cam sensors, missing-tooth and OEM trigger wheel decoding, arming thresholds, phase synchronization, and mandatory timing-light base offset verification. |
| `airflow_pressure_temp_sensors` | `02-sensors-actuators` | `sensor` | 6/1 | 0.0611 | Details operating physics, transfer curves, wiring/pull-up math, heat-soak artifacts, and dual-track safety redundancy for MAF, MAP/Baro, NTC thermistors, and TPS/PPS sensors. |
| `maf_alpha_n_hybrid_load` | `03-airflow-load` | `model` | 3/4 | 0.0598 | Covers direct MAF mass-flow scaling, Alpha-N throttle-based load for ITBs and radical cams, and OEM/standalone MAF-plus-Speed-Density hybrid blending and plausibility strategies. |
| `cranking_ase_wue_dfco` | `04-fueling-si` | `control` | 0/5 | 0.0542 | Covers engine startability state transitions (Prime -> Cranking -> ASE -> WUE) across coolant temperature and Deceleration Fuel Cut-Off (DFCO) entry/exit hysteresis for smooth drivability. |
| `wall_wetting_transient_fuel` | `04-fueling-si` | `model` | 1/4 | 0.0492 | Models intake-port liquid fuel film deposition (X) and evaporation time constant (tau) plus asynchronous tip-in enrichment so rapid throttle transients avoid lean stumbles and rich overshoots. |

## Cross-Domain Bridges
- `speed_density_ve_model` (`03-airflow-load`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `04-fueling-si` (betweenness=0.1343)
- `steady_state_lambda_targeting` (`04-fueling-si`) -> bridges to `01-physics-combustion`, `02-sensors-actuators`, `03-airflow-load` (betweenness=0.1189)
- `gas_exchange_volumetric_efficiency` (`01-physics-combustion`) -> bridges to `03-airflow-load`, `04-fueling-si` (betweenness=0.0896)
- `si_combustion_phasing_mfb50` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si` (betweenness=0.0838)
- `injector_characterization_spw` (`04-fueling-si`) -> bridges to `02-sensors-actuators`, `03-airflow-load` (betweenness=0.0832)
- `crank_cam_triggers_sync` (`02-sensors-actuators`) -> bridges to `01-physics-combustion`, `03-airflow-load`, `04-fueling-si` (betweenness=0.0678)
- `knock_detonation_lspi_physics` (`01-physics-combustion`) -> bridges to `02-sensors-actuators`, `04-fueling-si` (betweenness=0.0592)
- `airflow_pressure_temp_sensors` (`02-sensors-actuators`) -> bridges to `03-airflow-load`, `04-fueling-si` (betweenness=0.0519)
- `gdi_dual_injection_timing` (`04-fueling-si`) -> bridges to `01-physics-combustion`, `02-sensors-actuators` (betweenness=0.0478)
- `maf_alpha_n_hybrid_load` (`03-airflow-load`) -> bridges to `02-sensors-actuators`, `04-fueling-si` (betweenness=0.0229)

## Communities
- **Community 1** (size 7, domains: `04-fueling-si`, `03-airflow-load`, `02-sensors-actuators`): `airflow_pressure_temp_sensors`, `cranking_ase_wue_dfco`, `injector_characterization_spw`, `maf_alpha_n_hybrid_load`, `oem_vve_and_mapped_points`, `speed_density_ve_model`, `wall_wetting_transient_fuel`
- **Community 2** (size 4, domains: `01-physics-combustion`, `04-fueling-si`): `gas_exchange_volumetric_efficiency`, `gdi_dual_injection_timing`, `knock_detonation_lspi_physics`, `otto_atkinson_miller_cycles`
- **Community 3** (size 3, domains: `02-sensors-actuators`, `01-physics-combustion`): `crank_cam_triggers_sync`, `fuel_injectors_coils_actuators`, `si_combustion_phasing_mfb50`
- **Community 4** (size 2, domains: `02-sensors-actuators`, `04-fueling-si`): `lambda_o2_egt_knock_flex_sensors`, `steady_state_lambda_targeting`

## Topological Calibration Order (`depends_on` DAG)
1. `airflow_pressure_temp_sensors` -- Airflow, Pressure, Temperature, and Position Sensors (MAF, MAP, IAT, ECT, TPS/PPS)
2. `crank_cam_triggers_sync` -- Crank/Cam Position Triggers, Decoding, and Base Timing Sync
3. `fuel_injectors_coils_actuators` -- Fuel Injectors (PFI/GDI), Ignition Coils, DBW, OCV, and Boost Solenoids
4. `injector_characterization_spw` -- SI Injector Characterization: Flow, Differential Pressure, Dead-Time, and Low-Pulsewidth Nonlinearity
5. `lambda_o2_egt_knock_flex_sensors` -- Wideband/Narrowband O2, EGT, Piezo Knock, and Flex-Fuel Sensors
6. `maf_alpha_n_hybrid_load` -- MAF, Alpha-N, and Hybrid Airflow Load Estimation
7. `speed_density_ve_model` -- Speed Density, Volumetric Efficiency, and Charge Temperature Modeling
8. `cranking_ase_wue_dfco` -- Cranking, Afterstart Enrichment (ASE), Warm-Up Enrichment (WUE), and DFCO
9. `oem_vve_and_mapped_points` -- OEM Airflow Models: Bosch Relative Charge (rl), GM Virtual VE (VVE), and Ford HDFX Mapped Points
10. `steady_state_lambda_targeting` -- Steady-State Lambda Targeting, Component Protection, and Per-Cylinder Trim
11. `gdi_dual_injection_timing` -- Injection Timing (EOI/SOI), Gasoline Direct Injection (GDI), and Dual PFI+GDI Staging
12. `wall_wetting_transient_fuel` -- Transient Fueling & Wall-Wetting Fuel Film Models (Aquino X-tau / EAE)
