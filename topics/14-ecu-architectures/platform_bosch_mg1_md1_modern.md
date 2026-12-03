+++
id = "platform_bosch_mg1_md1_modern"
title = "Modern Bosch Platform: MG1 (Gasoline/Hybrid) and MD1 (Diesel) Next-Gen Architectures"
domain = "14-ecu-architectures"
kind = "platform"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["bosch_motronic", "bosch_edc", "hev_supervisor"]
keywords = ["Bosch MG1", "Bosch MD1", "MG1CS001", "MG1CS024", "MD1CS001", "Aurix", "TriCore", "SPC58", "HSM", "Secure Boot", "GPF", "OPF", "lambda 1 WOT", "350 bar GDI", "Miller cycle", "48V mild hybrid"]
sources = ["bosch_gasoline_mgmt", "bosch_diesel_mgmt", "bosch_fundamentals_reif", "mxt_me7_med17_docs", "ecutek_manuals"]
updated = "2026-12-03"
summary_l0 = "Details Bosch MG1 (gasoline/hybrid) and MD1 (diesel) architectures: unified TriCore/SPC58 platform, 350-bar GDI/GPF lambda=1 WOT emissions constraints, 48V/PHEV torque coordination, and HSM security."

[[edges]]
type = "related_to"
target = "platform_bosch_motronic_and_edc"
note = "MG1 and MD1 evolve directly from MED17 and EDC17, preserving core Bosch torque and charging physics while unifying hardware and hybrid interfaces."

[[edges]]
type = "related_to"
target = "oem_torque_structure_coordination"
note = "MG1/MD1 extend the three-level Bosch torque coordinator natively across 48V P0/P2 mild hybrids, PHEVs, and multi-actuator air paths."

[[edges]]
type = "related_to"
target = "gdi_dual_injection_timing"
note = "MG1 manages 350-bar multi-pulse GDI, dual PFI+GDI staging, Miller-cycle VVL/VVT, and electric wastegates simultaneously."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Modern DI-Motronic / MG1 Architecture (350-bar GDI, Particulate Filter & Hybrid Coordination)"
fact = "Modern Bosch gasoline architectures combine 350-bar multi-injection GDI, integrated exhaust-manifold cooling, gasoline particulate filters (GPF/OPF), and unified torque coordination with 48V/PHEV electric drives."

[[citations]]
source = "bosch_diesel_mgmt"
section = "Modern CRDI / MD1 Air-Path, Dual-Loop EGR & Euro 6d SCR Aftertreatment"
fact = "Modern Bosch diesel ECUs coordinate 2000-2500 bar piezo/solenoid CRDI, coupled HP+LP EGR, VGT/e-booster charging, and dual-dosing SCR NOx aftertreatment inside a unified torque structure."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Hybrid Powertrain Integration, 48V Systems & Multi-Level Safety Monitoring"
fact = "Next-generation powertrain ECUs integrate 48V belt/crank starter-generators and PHEV torque arbitration directly into the Level-1/Level-2 torque monitoring architecture."
+++

## L1: Core Invariants & Equations
- **Unified Hardware/Software Lineage (`ME7/MED17 + EDC17 -> MG1/MD1`, ~2017+):**
  Bosch consolidated gasoline (`MG1`: BMW B58/S58, VAG EA888 Gen4/EA825, Ford EcoBoost/Coyote Gen3+, Mercedes, Porsche) and diesel (`MD1`: VAG/BMW/Mercedes/Cummins/Ford Euro 6d+) onto one scalable **32-bit multi-core MCU platform** (Infineon **TriCore Aurix TC2xx/TC3xx** or NXP/ST **SPC58**):
  - Retains the core Bosch physical paradigm (`rl = (p_br - pirg) * fupsrl`, forward/inverse torque structure, `eta_spark`/`eta_lambda`, `ATRM` EGT model, `KLR` knock, `LDR` boost, `Nm -> IQ -> Smoke/Lambda` on MD1).
  - Adds native **Multi-Core RTOS partitioning**, **CAN-FD / FlexRay / Automotive Ethernet** powertrain buses, and integrated **Hardware Security Module (HSM / Secure Boot)**!
- **Four Defining Calibration Shifts on `MG1` (Gasoline):**
  1. **`Lambda = 1.00` Full-Load WLTP/RDE Strategy (`Scavenging + GPF/OPF`):** Strict Euro 6d/WLTP regulations force factory MG1 engines to hold **`lambda = 1.00` even at WOT** across much of the map using water-cooled integrated exhaust manifolds, high-temp `1050 C` turbines, Miller-cycle VVL, and moderate boost! **CRITICAL TUNER TRAP:** Raising boost/power on an MG1 without lowering high-load `Target Lambda` (`0.80-0.84` safe enrichment) and verifying `ATRM` component protection rapidly melts pistons and valves!
  2. **Gasoline Particulate Filter (`GPF` / `OPF`) Soot & Regeneration Model:** Monitors differential pressure across the GPF; excessive rich soot or late GDI `EOI` plugs the GPF, while coasting `DFCO` oxygen supply burns accumulated GPF soot passively!
  3. **`350-bar` Multi-Pulse GDI + Dual PFI/GDI + Electric Wastegates:** High-speed brushless DC **electric wastegates** (`ewg`) with direct position feedback replace vacuum/N75 solenoids -> eliminates vacuum lag and lets MG1 open wastegate fully at cruise to slash pumping loss and speed catalyst light-off!
  4. **Native 48V Mild-Hybrid (`P0`/`P1`) & PHEV (`P2`) Torque Fill:** MG1 directly commands 48V e-motor torque fill during turbo spool and coasting sailing (`ICE off` at highway cruise!), embedded directly inside the Level-2 torque monitor!
- **Three Defining Calibration Shifts on `MD1` (Diesel):**
  1. **Dual-Loop `HP-EGR` + `LP-EGR` Coupled MIMO Air Path** (with intake throttle and exhaust flap coordination).
  2. **`2200-2500+ bar` CRDI + Closed-Loop Glow-Plug Pressure Sensing (`PSG`):** Real-time cycle-by-cycle `MFB50` and `PCP` feedback adapts automatically to fuel cetane variations (`CN 40-55`).
  3. **Twin-Dosing `SCR` (`AdBlue` close-coupled + underfloor) & Strict RDE NOx/Soot Monitoring:** Defeating smoke limits immediately overwhelms DPF/SCR thermal and differential-pressure diagnostics.

## Physical Principle & Equations

### 1. Electric Wastegate Position-Based Boost Control (`MG1`)
Unlike legacy N75 PWM duty loops (where exhaust backpressure fights a spring diaphragm), MG1's electric wastegate controller converts desired boost (`plsol`) + modeled turbine mass flow directly into an **exact physical wastegate valve opening (`mm` / `%` lift)** via an inverted turbine/wastegate flow model, closed by a fast motor-position servo (`< 50 ms`) and outer boost trim!
- **Calibration consequence:** Mechanical actuator end-stop voltage/position adaptation MUST be clean after turbo swaps, and boost calibration adjusts **Target Load / Boost / Compressor Model** cleanly rather than blindly hacking raw duty percentages.

### 2. Why `HSM` / Secure Boot Changes Flashing & Diagnostics Completely
Post-2020 Bosch MG1/MD1 ECUs enforce cryptographic **RSA/ECDSA signature verification** inside an isolated on-chip Hardware Security Module (`HSM`):
- Unauthorized OBD flash writes are rejected outright (or permanently lock the bootloader!).
- Legitimate calibration requires factory/bench unlock support, exact matching calibration IDs, verified multi-zone checksums/signatures, and stabilized `13.5-14.0 V` power supply (never attempt blind byte edits on locked MG1/MD1 flashes!).

## ECU Implementation Patterns
- **BMW B58/S58 (`MG1CS003`/`MG1CS024`), VAG EA888 Gen4 (`MG1CS011`/`MG1CS111`), Ford EcoBoost/Coyote (`MG1CS015`/`MG1CS019`), Porsche/Audi (`MG1CS002`/`MG1CS008`):** Share unified Bosch torque-monitor architecture (`Torque Request -> Load Ceiling -> Electric Wastegate + Valvetronic/AVS/VVT + 350-bar GDI`), exposing rich `UDS 0x22` high-speed RAM logging (`25-100 Hz`) for active torque-limiter flags, per-cylinder knock, rail pressure, electric wastegate position, and modeled catalyst/GPF/turbine temperatures!

## Calibration Procedure & Dependencies
1. Verify exact **MG1/MD1 hardware variant, bootloader lock status, and verified matching definition** before attempting any read/write.
2. Log full **UDS RAM channels** on stock baseline: `Load Actual vs Target`, `Boost Target vs Actual`, `Electric Wastegate Position`, `Lambda Target vs Actual`, `Rail Pressure Target vs Actual`, `HPFP Demand %`, `Per-Cyl Knock Retard`, `Modeled Turbine/Cat/GPF Temp`, and `Active Torque Limiter Flag`.
3. On tuned MG1 gasoline builds: verify **High-Load Lambda Enrichment** activates promptly (`lambda ~= 0.80-0.84` vs stock `1.00` emissions hold!), keep **Forward/Inverse Torque Models** and **Electric Wastegate Linearization** physically consistent, and respect **HPFP volume limits** (especially on ethanol blends!).
4. On tuned MD1 diesels: preserve **Smoke/Lambda (`>= 1.22-1.28`)**, **Baro Altitude Derate**, **DPF/SCR Thermal Monitors**, and **Fuel-Temp Rail Derates**!

## Failure Modes & Safety Limits
- **Tuned Boost Left on Stock `lambda = 1.00` WOT Map:** Raising boost `+0.5 bar` while retaining Euro 6d `lambda = 1.00` WOT fueling pushes EGT past `1050 C` and detonates pistons rapidly!
- **Uncalibrated Electric Wastegate End-Stop After Turbo Swap:** Causes permanent boost deviation faults (`P0234`/`P0299`), limp-home throttle closure, or cracked wastegate linkages.
- **Tripping Level-2 Torque Monitor on 48V/PHEV MG1:** Modifying ICE torque maps inconsistently with 48V/P2 hybrid torque requests causes immediate `P0606` / hybrid-drive shutdown limp mode!
- **GPF Over-Temperature From Severe Spark Retard or Burble Tunes:** Unburned fuel igniting inside a close-coupled GPF cracks the ceramic particulate monolith (`> 1100 C`) and triggers permanent backpressure limp.
