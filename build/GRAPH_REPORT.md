# Knowledge Graph Report

Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.

## Overview
- Domains: 15
- Topics: 0
- Typed edges: 0
- Detected communities: 0
- `depends_on` DAG valid: yes

## Domain Coverage
| Domain | Profiles | Topics | Summary |
|---|---|---|---|
| `01-physics-combustion` | si, diesel, hev, alt-fuel, motorsport | 0 | Otto/Diesel/Atkinson/Miller cycles, combustion phasing (MFB50), stoichiometry, detonation/LSPI, gas exchange, volumetric efficiency. |
| `02-sensors-actuators` | si, diesel, hev, alt-fuel, motorsport | 0 | Crank/cam triggers, MAF/MAP/Baro/IAT/ECT/TPS/PPS, narrowband/wideband O2 (LSU 4.2/4.9), EGT, knock, flex fuel, PFI/GDI/piezo injectors, coils/dwell, DBW, OCV, wastegate/VGT. |
| `03-airflow-load` | si, diesel, hev, alt-fuel, motorsport | 0 | Speed Density, Alpha-N, MAF, hybrid airflow blending, charge-temperature modeling, manifold filling dynamics, GM VVE, Ford Mapped Points/HDFX. |
| `04-fueling-si` | si, hev, alt-fuel, motorsport | 0 | Injector characterization (flow, dead-time, SPW, differential pressure), target lambda, wall-wetting (X-tau/EAE), cranking/ASE/WUE/DFCO, GDI/dual injection, injection timing (EOI/SOI). |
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
- None yet (populate `topics/` and run `python3 tools/kb.py build`).

## Cross-Domain Bridges
- No cross-domain edges compiled yet.

## Communities
- No topic communities compiled yet.

## Topological Calibration Order (`depends_on` DAG)
- No `depends_on` chains compiled yet.
