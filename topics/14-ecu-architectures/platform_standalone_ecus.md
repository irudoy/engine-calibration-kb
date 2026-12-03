+++
id = "platform_standalone_ecus"
title = "Standalone & Motorsport ECU Architectures: MoTeC, Link, Emtron, Haltech, MaxxECU, ECUMaster, FuelTech, Syvecs, MS3, rusEFI, Speeduino"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["standalone"]
keywords = ["standalone ECU", "MoTeC M1", "Link G4X", "Link G5", "Emtron", "Haltech Nexus", "MaxxECU", "ECUMaster EMU PRO", "FuelTech FT700", "Syvecs SCal", "Megasquirt MS3", "rusEFI", "Speeduino", "modeled VE"]
sources = ["motec_manuals", "link_pclink_help", "emtron_manuals", "haltech_manuals", "maxxecu_webhelp", "ecumaster_manuals", "fueltech_manuals", "syvecs_manuals", "rusefi_docs", "speeduino_wiki"]
updated = "2026-12-03"
summary_l0 = "Cross-platform architecture reference comparing modern motorsport and open-source standalone ECUs across fuel models, trigger decoding, DBW/VVT/GDI hardware, CAN, and motorsport features."

[[edges]]
type = "related_to"
target = "speed_density_ve_model"
note = "All modern standalone ECUs center on Modeled Speed Density VE with charge-temperature blending and optional Alpha-N/ITB overlays."

[[edges]]
type = "related_to"
target = "injector_characterization_spw"
note = "Standalone fuel accuracy depends directly on entering verified flow, differential pressure, dead-time, and SPW tables."

[[edges]]
type = "related_to"
target = "obd_rationality_checks_and_limp_home"
note = "Unlike OEM ECUs, standalone platforms require calibrators to configure analog fault ranges and safety engine protections manually."

[[citations]]
source = "motec_manuals"
section = "M1 Tune & GPRP Pro Setup and Tuning Guide"
fact = "MoTeC M1 uses fully physical SI-unit modeled engine management (volumetric efficiency, fuel mass, differential pressure, charge temp, and closed-loop lambda/knock/boost) programmable via M1 Build packages."

[[citations]]
source = "link_pclink_help"
section = "Modelled & Modelled Multi-Fuel Equation, Trigger Scope & Engine Protection"
fact = "Link G4X/G5 supports Traditional, Modelled, and Modelled Multi-Fuel equations with built-in trigger oscilloscope, up to 4-cam VVT, dual DBW, knock DSP, and CAN integration."

[[citations]]
source = "emtron_manuals"
section = "Emtron Engine Management & Emtune Architecture (KV / SL Series)"
fact = "Emtron KV/SL ECUs integrate high-speed 3-axis IMU, dual-channel knock DSP, torque-estimation tables, GDI/PFI staging, and comprehensive motorsport traction/shift/ALS strategies."
+++

## L1: Core Invariants & Equations
- **Unified Modern Standalone Architecture:** Despite different UI terminologies, every top-tier modern standalone ECU (`MoTeC M1`, `Emtron`, `Syvecs`, `Link G4X/G5`, `Haltech Nexus`, `MaxxECU`, `ECUMaster EMU PRO`, `FuelTech FT600/700`) implements the **exact same physical pipeline**:
  `Crank/Cam Sync -> Ideal-Gas Modeled Air Charge (VE + Charge Temp) -> Target Lambda -> Fuel Mass / Stoich(Flex) -> Injector Flow(dP) + DeadTime(V_bat, dP) + SPW -> EOI/SOI Timing`.
- **Tiered Capability Matrix (Selection Guide):**
  - **Tier 1 -- Top Motorsport / GDI / Fully Custom Firmware:** `MoTeC M1` (M130/M150/M190, `M1 Build` C-like packages, native GDI/DI+PFI, in-cylinder combustion), `Syvecs` (`SCal` / `S7`/`S8`/`S12` + `GDi4`, OEM plug-and-play + extreme motorsport), `Emtron` (`KV8`/`KV12`/`KV16`, integrated IMU, torque modeling, GDI).
  - **Tier 2 -- Pro Street / Track / Drag Standalones:** `Link G4X / G5` (extensive OEM PnP, G5 adds GDI/high-speed MCU), `Haltech Nexus R3/R5/S3` (integrated PDM power distribution + ECU in one box), `MaxxECU` (`Race`/`PRO`, built-in wideband/EGT/MAP, strong OEM CAN AT/DCT support like ZF 8HP/DSG), `ECUMaster EMU PRO / Black` (strong European motorsport & external `GDI Driver`), `FuelTech FT550/FT600/FT700` (integrated dash + drag/boost/CO2/methanol dominance).
  - **Tier 3 -- Open-Source / DIY / Legacy Entry:** `Megasquirt MS3/MS3Pro` (`TunerStudio`, `EAE` wall-wetting, huge community), `rusEFI` (open-source STM32, native DBW, VVT, GDI development), `Speeduino` (Arduino/Teensy entry-level budget PFI/basic VVT/boost).
- **Critical Calibrator Responsibility on Standalones:** Factory OEM ECUs come pre-loaded with thousands of safety monitors (`oil pressure`, `fuel pressure`, `overboost`, `analog open/short`, `misfire`). A blank standalone base map has **ZERO active protections** until you configure every `Error Low/High`, `Error Substitute Value`, and `Engine Protection Cut`!

## Physical Principle & Equations

### 1. Cross-Platform Terminology Translation Table
| Concept | MoTeC M1 | Link G4X/G5 | MaxxECU | Emtron | Haltech NSP | FuelTech |
|---|---|---|---|---|---|---|
| Primary Airflow | `Engine Efficiency` (VE) | `Fuel Table` (Modelled VE) | `VE Table` | `VE Table` | `VE Table` | `Main Fuel` (VE or ms) |
| Temp Blending | `Inlet Air Temp` / Charge Cooling | `Charge Temp Approximation` | `IAT/CLT Blend` | `Charge Temp Est.` | `Charge Air Temp` | `Air Temp Comp` |
| Injector Latency | `Injector Linearisation` + `Dead Time` | `Dead Time` + `SPWA` | `Deadtime (V x dP)` | `Deadtime` + `Short PW` | `Dead Time` + `Min Effective` | `Deadtime (V x dP)` |
| Wall-Wetting | `Fuel Film` (Impact/Decay) | `Accel Fuel` + `Async` / Wall Wetting | `Accel Enrichment` | `Wall Wetting (X-tau)` | `Transient Throttle` | `Quick Accel / Film` |
| Target Mixture | `Fuel Mixture Aim` (lambda) | `AFR/Lambda Target` | `Lambda Target` | `Lambda Target` | `Target Lambda` | `Target O2` (lambda) |
| Boost Feedforward | `Boost Aim` + `Feed Forward` | `Wastegate DC Table` | `Boost Base Duty` | `WGDC Base` | `Boost Base Duty` | `BoostController2` |

### 2. High-Speed Logging & CAN Ecosystem Advantage
Modern standalones log internally at **`100-1000 Hz`** (essential for trigger debugging, knock FFT, shift-cut timing, and DBW PID tuning -- far faster than `10-20 Hz` OBD-II!). Always integrate **Wideband O2, EGT, Flex-Fuel, Wheel Speeds, and OEM Dash/TCU over CAN bus** rather than `0-5 V` analog wires wherever supported to eliminate ground-offset drift.

## ECU Implementation Patterns
- **OEM Plug-and-Play (PnP) + CAN Integration:** `Link`, `Syvecs`, `Haltech`, `MaxxECU`, and `MoTeC` supply pre-built OEM CAN vehicle profiles (preserving factory dash gauges, ABS wheel speeds, steering angle, A/C request, and even `ZF 8HP` / `DSG` / `BMW DCT` transmissions!).
- **Torque Modeling in High-End Standalones:** `MoTeC M1`, `Emtron`, `Syvecs`, and `ECUMaster EMU PRO` implement optional **Engine Torque Estimation Tables** so the standalone can output accurate `Actual Torque [Nm]` to OEM automatic/DCT TCUs and execute smooth torque-based DBW/traction control!

## Calibration Procedure & Dependencies
1. Select the platform matching required **hardware I/O count** (cylinders, staged/GDI injectors, dual DBW, 4-cam VVT, dual knock, CAN buses, wheel speeds, EGTs) with `>= 20%` spare I/O headroom.
2. Always start in **Modeled VE / Lambda** mode (never legacy raw-ms tables unless an entry platform lacks modeled mode).
3. Complete the full **Bench Pre-Start Checklist**: sensor ground integrity, KOEO sensor checks, output bench tests (injectors, coil polarity/edge, pumps, fans, solenoids), DBW learn, trigger scope + timing light sync.
4. Configure **ALL Engine Protection Safeties** (analog fault bounds, oil pressure vs RPM, diff fuel pressure, overboost, ECT/IAT/EGT limits, lean-under-boost cut) **before** the first WOT pull.

## Failure Modes & Safety Limits
- **Unconfigured Analog Fault Defaults:** Leaving a broken `MAP` or `Fuel Pressure` input without error bounds or cut action causes catastrophic failure from a simple pinched sensor wire.
- **Wrong Coil Trigger Edge on First Key-On:** Melts smart coils within `10-20 seconds` if configured as rising-edge when hardware expects falling-edge.
- **Using Traditional (Non-Modeled) Fuel Mode on Flex-Fuel or Returnless Systems:** Breaks linearity whenever fuel pressure or ethanol content changes; always select Modeled / Differential-Pressure Fuel mode.
