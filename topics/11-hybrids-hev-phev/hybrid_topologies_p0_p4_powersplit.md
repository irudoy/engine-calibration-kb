+++
id = "hybrid_topologies_p0_p4_powersplit"
title = "Hybrid Powertrain Topologies: P0-P4 Parallel, Series, and Planetary Power-Split (THS/HSD)"
domain = "11-hybrids-hev-phev"
kind = "physics"
profiles = ["hev"]
ecu_families = ["hev_supervisor", "all"]
keywords = ["HEV", "PHEV", "P0", "P1", "P2", "P3", "P4", "series hybrid", "parallel hybrid", "power-split", "THS", "HSD", "planetary gear", "MG1", "MG2", "Willis equation", "e-CVT"]
sources = ["bosch_fundamentals_reif", "hev_control_encyclopedia", "nrel_fastsim_docs", "series_hybrid_model_docs"]
updated = "2026-12-03"
summary_l0 = "Defines mechanical and electrical power-flow physics across P0-P4 parallel, series, and planetary power-split (THS/HSD) hybrid topologies, including Willis kinematic speed-torque coupling."

[[edges]]
type = "affects"
target = "hybrid_energy_management_soc_ecms"
note = "Drivetrain topology dictates whether ICE speed is mechanically coupled to wheel speed or decoupled onto an optimal operating line (OOL)."

[[edges]]
type = "related_to"
target = "otto_atkinson_miller_cycles"
note = "Series and power-split hybrids pair e-motors with high-expansion-ratio Atkinson-cycle ICEs because electric torque fills low-RPM deficits."

[[citations]]
source = "bosch_fundamentals_reif"
section = "Hybrid Drives & Degrees of Hybridization (pp. 218-235)"
fact = "Hybrid architectures are classified by electric-machine placement (P0 belt, P1 crankshaft, P2 pre-transmission with K0 clutch, P3 post-transmission, P4 separate axle) and power-flow topology (series, parallel, power-split)."

[[citations]]
source = "hev_control_encyclopedia"
section = "Hybrid Vehicle Drivetrain & Hybrid Synergy Drive (Planetary Power-Split)"
fact = "Planetary power-split (Toyota THS/HSD) connects ICE to carrier, MG1 to sun gear, and MG2 + wheels to ring gear, enforcing the Willis speed-coupling equation to act as an electronic CVT."

[[citations]]
source = "series_hybrid_model_docs"
section = "Series Hybrid Powertrain Architecture & Energy Flow"
fact = "In a pure series hybrid, the ICE drives a generator exclusively with zero mechanical wheel link, operating strictly on its peak-efficiency BSFC island while traction motors deliver all wheel torque."
+++

## L1: Core Invariants & Equations
- **Parallel Placement Taxonomy (`P0` to `P4`, Where the Electric Machine Sits):**
  - **`P0` (Belt-Driven BSG, 48V Mild Hybrid):** Belt-coupled to crank front; start-stop, mild torque fill (`~10-15 kW`), limited regen (ICE drag cannot be decoupled).
  - **`P1` (Crankshaft-Mounted ISG):** Direct on flywheel/crank; zero belt slip, higher torque, still shares ICE drag during coasting.
  - **`P2` (Between ICE & Transmission, with `K0` Disconnect Clutch):** Industry workhorse for modern **PHEVs** (VW, BMW, Mercedes, Hyundai, ZF 8HP PHEV). Opening `K0` enables pure EV driving and zero-ICE-drag regenerative braking; closing `K0` blends full ICE + EM torque through all transmission gears!
  - **`P3` (Transmission Output / Driveshaft):** Pure EV + high regen efficiency without transmission losses, cannot charge battery while vehicle is stationary.
  - **`P4` (Dedicated Rear/Front Electric Axle, "Through-the-Road" Hybrid):** Creates electric AWD automatically without a central driveshaft; couples ICE front axle + EM rear axle via tire-to-road traction!
- **Series Hybrid (e.g., Nissan e-POWER, Honda i-MMD low/mid speed, Range Extender):**
  - Zero mechanical link between ICE and wheels (`P_ice -> Generator -> HV Bus/Battery -> Traction Motor -> Wheels`).
  - ICE runs exclusively along its peak thermal-efficiency line (`BSFC_min`), **but** suffers double electrical conversion losses (`~12-18%`) at sustained highway cruise (which is why Honda i-MMD adds a single **lock-up clutch** to couple ICE mechanically at highway speed!).
- **Planetary Power-Split (`Toyota THS / HSD`, `Ford HF35/HF45`):**
  Connects **Carrier = ICE (`omega_ice`)**, **Sun = MG1 (`omega_mg1`, generator/starter)**, **Ring = MG2 + Output (`omega_ring ~ v_veh`)** with ring-to-sun tooth ratio `rho = Z_ring / Z_sun` (typically `~2.6`):
  - **Willis Speed Equation (Continuous `e-CVT`):**
    `omega_mg1 = (1 + rho) * omega_ice - rho * omega_ring`
  - **Steady-State Torque Balance:**
    `T_mg1 = -T_ice / (1 + rho)` and `T_ring_mech = (rho / (1 + rho)) * T_ice` (typically `~72%` ICE torque goes mechanically to wheels, `~28%` splits electrically through `MG1 -> MG2`!).
    Because `MG1` continuously controls `omega_ice` independently of vehicle speed, the ICE stays locked onto its peak efficiency **Optimal Operating Line (OOL)** at every road speed!

## Physical Principle & Equations

### 1. Why Hybrid Topologies Change ICE Calibration Completely
On a conventional non-hybrid vehicle, the ICE must deliver high low-RPM torque (`1200-2000 RPM`), ultra-crisp throttle tip-in response, and clean light-load cruise. In a full HEV/PHEV:
- **Electric Motor Fills Transients & Low-RPM Torque:** Instant electric torque (`< 10 ms`) hides turbo lag, Atkinson-cycle low-end torque deficit, and aggressive ICE torque-rate filters!
- **ICE Operates in a Narrow High-Efficiency Band:** Instead of lugging at `15-20%` load (`BSFC ~ 320 g/kWh`), the hybrid supervisor either turns the ICE **OFF** (EV mode) or runs it at **`60-85%` load** (`BSFC ~ 210-220 g/kWh`), storing surplus power into the HV battery ("load-point shifting")!
- **High-Expansion Atkinson Cycle (`r_e = 13-14:1`):** Becomes viable with zero drivability compromise because MG2/P2 supplies instant launch torque.

### 2. Power-Split Recirculation Loss Trap
In planetary power-split systems at high highway speeds (`> 110-130 km/h`) with low ICE RPM, `omega_mg1` can turn **negative** while applying negative reaction torque (`P_mg1 = T_mg1 * omega_mg1 > 0`), causing **power recirculation** (MG2 acts as a generator feeding MG1 as a motor, wasting electrical conversion efficiency). Multi-stage power-split gearboxes (Toyota Multi-Stage THS / Lexus) add a 2-to-4-speed gearset after MG2 to eliminate high-speed recirculation.

## ECU Implementation Patterns
- **Supervisory Control Hierarchy (`HCU / VCU` -> `ECM` + `MCU/Inverter` + `BMS` + `TCU`):**
  - `HCU` (Hybrid Control Unit) translates driver pedal into total wheel torque request, enforces `BMS` charge/discharge power limits (`P_chg_max`, `P_dis_max`), decides EV vs HEV mode, and dispatches synchronized `Torque Requests` (`Nm`) to `ECM` (ICE) and `MCU` (electric motors) every `5-10 ms` over CAN.
  - The ICE `ECM` no longer owns driver pedal demand directly -- it obeys `HCU` torque, RPM (on power-split/series), and engine-start/stop commands!

## Calibration Procedure & Dependencies
1. Always map exact topology constraints before calibrating an HEV/PHEV: know `K0` clutch torque capacity (P2), `MG1`/`MG2` speed and torque envelopes (power-split), inverter continuous vs peak thermal derate curves, and `BMS` `SOC`/`Temp` power ceilings.
2. Verify ICE **BSFC efficiency map (`RPM x Torque -> g/kWh`)** and derive the exact **Optimal Operating Line (`OOL`)** (curve of minimum BSFC per kW power demand) -- this single curve drives series and power-split speed/torque targets.
3. Never modify ICE torque tables (`KFMIRL`/`KFMIOP`) on a P2 or power-split hybrid without validating `HCU` torque handoff smoothness (`K0` clutch engagement shock and MG1 reaction torque balance!).

## Failure Modes & Safety Limits
- **MG1 Overspeed in Power-Split (`|omega_mg1| > 10,000-14,000 RPM`):** Driving at high vehicle speed (`omega_ring` high) with ICE shut off (`omega_ice = 0`) spins `MG1` backward at `-rho * omega_ring` -> forces mandatory **ICE spin-up** above EV max speed (`~70-135 km/h` depending on gear ratios) even when battery SOC is full!
- **`K0` Clutch Thermal Overload (P2 Hybrids):** Repeated slip engagements under mismatched ICE vs transmission input speeds overheat the `K0` wet/dry clutch rapidly.
- **Inverter / HV Bus Overvoltage on Hard Regen:** If `BMS` opens HV contactors or hits `P_chg_max` abruptly during high-speed regen without instant friction-brake/MG1-drag takeover, DC bus voltage spikes and trips inverter protection.
