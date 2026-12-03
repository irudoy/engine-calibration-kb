+++
id = "vvt_cam_phasing_overlap_iegr"
title = "Variable Valve Timing (VVT): Cam Phasing, Overlap, Scavenging, and Internal EGR"
domain = "06-valvetrain-vvt-vvl"
kind = "control"
profiles = ["si", "diesel", "hev", "motorsport"]
ecu_families = ["all"]
keywords = ["VVT", "cam phasing", "intake cam", "exhaust cam", "dual VVT", "valve overlap", "internal EGR", "scavenging", "IVC", "EVO", "AVCS", "VTC", "VANOS", "Ti-VCT"]
sources = ["heywood_ice_fundamentals", "bosch_gasoline_mgmt", "ms4x_wiki", "ecutek_manuals", "uprev_manuals", "link_pclink_help", "maxxecu_webhelp"]
updated = "2026-12-03"
summary_l0 = "Explains how intake, exhaust, and dual cam phasing govern IVC torque shaping, valve overlap scavenging vs internal EGR, volumetric efficiency shifts, and knock margin."

[[edges]]
type = "depends_on"
target = "cam_phaser_ocv_pid_control"
note = "Cam phaser hydraulic PID must track commanded angles accurately before optimizing VVT target tables."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Baseline airflow and fueling must be safe before sweeping cam angles on a dyno, and VE must be re-trimmed afterward."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Shifting IVC and valve overlap directly alters trapped air mass, ram tuning RPM, and residual gas fraction."

[[edges]]
type = "affects"
target = "otto_atkinson_miller_cycles"
note = "Late intake valve closing (LIVC) reduces effective compression ratio relative to expansion ratio for Miller/Atkinson efficiency."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "Advancing intake cam raises effective compression ratio and lowers knock limit, while controlled overlap scavenging flushes hot residuals."

[[edges]]
type = "affects"
target = "speed_density_ve_model"
note = "Any VVT target table change shifts cylinder VE by 10-30% and requires re-verifying airflow and fuel maps."

[[edges]]
type = "causes_symptom"
target = "symptom_vvt_tracking_and_bank_skew"
note = "Commanding target angles beyond physical phaser stops or ignoring bank-to-bank skew drives opposing STFTs and single-bank knock."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 6.3 & 6.5: Valve Timing Effects on Volumetric Efficiency & Residual Gas"
fact = "Intake valve closing (IVC) controls low-vs-high-RPM charge trapping (early IVC boosts low-end torque; late IVC extends high-RPM ram filling), while valve overlap controls scavenging and residual backflow."

[[citations]]
source = "ms4x_wiki"
section = "Siemens MS41/MS42/MS43 VANOS Setpoint & Fuel/Ignition Compensation"
fact = "OEM ECUs maintain dedicated fueling and ignition compensation surfaces tied to active VANOS cam angle because changing cam phase directly shifts cylinder filling and knock threshold."

[[citations]]
source = "ecutek_manuals"
section = "Dual VVT / AVCS / Ti-VCT Dyno Optimization Guides"
fact = "Advancing intake cam and retarding exhaust cam increases valve overlap, accelerating turbocharger spool via positive scavenging when intake pressure approaches or exceeds exhaust pressure, then reducing overlap at high RPM as EMP rises."
+++

## L1: Core Invariants & Equations
- **Four Physical Levers of Cam Phasing:**
  1. **Intake Valve Closing (`IVC`) -> Torque Curve & Effective CR:**
     - **Advance intake cam (earlier IVC, closer to BDC):** Traps more air at low/mid RPM (prevents backflow into intake runner), raises `r_c_eff` -> higher low/mid-RPM torque, **lower knock margin**.
     - **Retard intake cam (later IVC, well past BDC):** Uses high-speed intake runner inertia to keep filling past BDC at high RPM (more peak power) OR creates part-load **LIVC Atkinson/Miller** pumping reduction.
  2. **Valve Overlap (`IVO` before TDC + `EVC` after TDC) -> Dual-Regime Physics:**
     - **Part Load (`P_int << P_exh`):** Increasing overlap draws exhaust gas back into the cylinder -> **Internal EGR (`iEGR`)**, reducing pumping losses (`PMEP`), lowering combustion temperature and `NOx`, and improving cruise fuel economy (`3-6%`) -- up to the `COV_IMEP` stability limit (never run heavy overlap at idle!).
     - **Boosted Low/Mid RPM (`P_int >= P_exh` on GDI/Turbo):** Increasing overlap flushes hot residual gas out into the exhaust (**positive scavenging**), dramatically improving turbo spool (`300-600 RPM` earlier boost threshold) and reducing end-gas temperature.
     - **High-RPM Turbo (`P_exh >> P_int`):** High overlap reverses into **exhaust backflow** -> chokes fresh VE and triggers severe knock -> always **reduce overlap** (retard intake / advance exhaust) at high RPM when `EMP` climbs.
  3. **Exhaust Valve Opening (`EVO`):** Opening earlier dumps more blowdown energy into the turbocharger (faster spool) at a slight cost in NA expansion work; closing earlier retains hot residual gas.
- **Strict Coupled-Subsystem Rule:** Never finalize ignition or airflow before VVT, and **never change VVT targets without re-verifying VE/MAF and knock/ignition** in every modified RPM/load region.
- **Mechanical Valve-to-Piston Clearance Limit:** Always verify safe physical intake+exhaust overlap envelopes (especially on interference engines with aftermarket cams or milled heads) before expanding VVT authority beyond OEM limits.

## Physical Principle & Equations

### 1. Why Optimal VVT Varies Continuously Across `RPM x Load`
- **Idle (`650-900 RPM`, low load):** Zero or minimal overlap (intake parked retarded, exhaust parked advanced) minimizes residual gas dilution for smooth `COV_IMEP < 2%` and stable vacuum.
- **Light/Mid Cruise (`1500-3500 RPM`, `35-70 kPa`):** Moderate intake advance + exhaust retard creates controlled `iEGR` (`10-20%` residual fraction), letting the throttle open wider (cutting `PMEP`) and reducing `NOx` without an external EGR valve. Requires slightly more spark advance due to slower diluted flame speed.
- **Low/Mid-RPM WOT (`2000-4500 RPM`):**
  - *NA:* Strong intake advance (`25-45 deg CA`) closes IVC near BDC for peak low-end VE; moderate exhaust retard adds modest header scavenging.
  - *Turbo (especially GDI):* High overlap (`intake advanced + exhaust retarded`) accelerates turbine spool and flushes hot residuals while `P_map ~= P_exh`.
- **High-RPM WOT (`5000-8000+ RPM`):** Taper intake cam back toward retard (`0-15 deg CA`) so late IVC captures high-velocity intake inertia; on turbo engines with small turbines, advance exhaust cam (reduce overlap) as `EMP / MAP` climbs above `1.2-1.5` to block exhaust reversion.

### 2. Dual-VVT Interaction With Fueling & Lambda Sensing
On PFI engines with aggressive overlap scavenging (`P_int > P_exh`), unburned fresh air-fuel mixture can short-circuit straight through the exhaust valve:
- Collector wideband O2 sees extra free `O2` and reads falsely lean, while unburned fuel combusts in the manifold/catalyst (spiking EGT).
- On GDI engines injecting after `EVC`, pure air scavenges without wasting fuel, but the ECU's airflow model must separate *trapped* air mass from *scavenged* bypass air so fuel is metered only for trapped mass!

## ECU Implementation Patterns
- **OEM Multi-Table VVT Coupling:**
  - **Ford HDFX (`Mapped Points`):** Dedicated SD airflow, MBT spark, borderline spark, and torque tables per `(Intake, Exhaust)` cam angle pair.
  - **Hitachi / Nissan (`VTC`):** Intake hydraulic VTC target angle maps (`RPM x Load`, plus electromagnetic exhaust `eVTC` on VQ35HR, or intake `VVEL` continuous lift on VQ37VHR with fixed exhaust cams) paired with VTC-indexed fuel/spark compensations.
  - **Denso / Subaru (`AVCS`) & Siemens BMW (`VANOS`):** Target angle tables (`RPM x Load`) + `ECT` cold-enable gates + VVT-compensated spark/load tables.
- **Standalone ECUs (Link, MoTeC M1, Emtron, MaxxECU, Haltech, ECUMaster):** Separate 3D `Target Cam Angle (RPM x Load/TPS)` tables for each cam (Intake Bank 1/2, Exhaust Bank 1/2), plus 4D VE and Ignition trim overlays indexed by actual measured cam angle so temporary phaser lag does not cause transient lean/knock spikes.

## Calibration Procedure & Dependencies
1. Confirm mechanical timing marks, valve-to-piston clearance envelope, and clean closed-loop OCV PID tracking (`<= 1-2 deg` error).
2. **Dyno VVT Optimization Sweep (One Cam at a Time First):**
   - Fix safe steady-state lambda and conservative knock-free spark (`3-4 deg` below knock limit).
   - At steady-state dyno RPM cells (every `500 RPM` across WOT), sweep **Intake Cam** in `5 deg CA` increments while logging **wheel torque, MAF/VE, knock, and boost/spool rate**. Keep the angle delivering peak torque/air mass without excessive knock penalty.
   - Repeat sweep for **Exhaust Cam** (monitoring torque, spool rate, EGT, and EMP).
   - On high-load turbo spool runs (ramp pulls from `2000 RPM`), test overlap increments specifically to maximize boost-threshold response, then smoothly taper overlap out as RPM and `EMP` rise.
3. **Mandatory Post-VVT Pass:** After finalizing VVT targets, **re-calibrate steady-state VE/MAF** across all altered cells (expect `5-25%` shifts!) and **re-optimize MBT/knock-limited ignition timing**.

## Failure Modes & Safety Limits
- **Valve-to-Piston Contact:** Commanding excessive intake advance + exhaust retard simultaneously on high-lift aftermarket cams or high-compression pistons physically bends valves at TDC overlap. Always clay-check or degree mechanical clearance and set hard software max-advance/max-retard clamps.
- **Excessive Part-Load Overlap (`iEGR` Over-Dilution):** Causes lean-feeling stumble, rough cruise, and random misfire codes (`P0300`) when `COV_IMEP > 5%`.
- **Unrecalibrated Fuel/Spark After VVT Advance:** Advancing intake cam `+20 deg` at mid-RPM WOT can raise VE by `+15%` AND raise effective CR simultaneously -> immediate lean-out + severe detonation if VE and spark are not re-trimmed immediately.
