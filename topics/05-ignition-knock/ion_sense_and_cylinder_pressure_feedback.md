+++
id = "ion_sense_and_cylinder_pressure_feedback"
title = "Spark-Plug Ionization Sensing (Trionic) and In-Cylinder Pressure Feedback"
domain = "05-ignition-knock"
kind = "sensor"
profiles = ["si", "motorsport"]
ecu_families = ["saab_trionic", "standalone", "bosch_motronic"]
keywords = ["ionization sensing", "ion current", "Saab Trionic", "T5", "T7", "T8", "LPP", "in-cylinder pressure", "IMEP", "MFB50 closed loop", "piezo spark plug", "misfire", "cam phase"]
sources = ["kiencke_nielsen_acs", "isermann_engine_control", "trionic_t7_doc", "bosch_gasoline_mgmt", "heywood_ice_fundamentals"]
updated = "2026-12-03"
summary_l0 = "Covers direct in-cylinder combustion sensing via spark-plug ionization current (Saab Trionic) and piezo/optical cylinder-pressure transducers for knock, misfire, LPP/MFB50, and IMEP control."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "High-resolution crank angle synchronization is required to integrate cylinder pressure (P-V work) and phase ion-current peaks."

[[edges]]
type = "depends_on"
target = "fuel_injectors_coils_actuators"
note = "Ion-sense systems integrate a low-voltage DC measurement bias directly into the ignition coil secondary and spark plug."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Direct measurement of LPP or MFB50 enables cycle-by-cycle closed-loop combustion phasing right at MBT."

[[edges]]
type = "related_to"
target = "knock_detection_windowing_filtering"
note = "Ion current and cylinder pressure measure knock waves directly inside the chamber without block acoustic attenuation."

[[edges]]
type = "implemented_by"
target = "platform_siemens_ms4x_and_trionic"
note = "Saab Trionic T5/T7/T8 uses spark-plug ionization inside the Direct Ignition Cassette for knock, misfire, and phase sync."

[[citations]]
source = "kiencke_nielsen_acs"
section = "Combustion Sensing: Cylinder Pressure & Spark-Plug Ion Current"
fact = "Applying a ~80-100 V DC bias across the spark gap after spark discharge measures ion current exhibiting three distinct phases: ignition ring, chemi-ionization flame-front peak, and thermal post-flame peak tracking peak cylinder pressure (LPP)."

[[citations]]
source = "isermann_engine_control"
section = "Cylinder-Pressure-Based Combustion Control & MFB50 Estimation"
fact = "Direct in-cylinder pressure measurement computes net IMEP, Rassweiler-Withrow mass fraction burned (MFB50), peak pressure (PCP), and high-pass knock intensity (MAPO) every combustion cycle."

[[citations]]
source = "trionic_t7_doc"
section = "Saab Trionic T5/T7/T8 Direct Ignition Cassette & Ion-Sense Architecture"
fact = "Saab Trionic uses the spark plugs inside the Direct Ignition Cassette (DIC) as in-cylinder sensors for per-cylinder knock detection, misfire counting, and cam-less 720-deg combustion phase identification."
+++

## L1: Core Invariants & Equations
- **Spark-Plug Ionization Current (Three Physical Phases):**
  Immediately after spark discharge completes, the ECU/coil module applies a low DC bias (`~80-100 V`) across the spark-plug gap and measures microampere ion current (`I_ion`, `0-300 uA`):
  1. **Ignition Phase:** Residual coil ringing right after arc extinction.
  2. **Flame-Front (Chemi-Ionization) Peak:** Chemical reactions (`CH + O -> CHO+ + e-`) around the gap produce a sharp first peak -> confirms **combustion presence** (instant misfire detection AND cam-less compression-stroke sync!).
  3. **Post-Flame (Thermal Ionization) Peak:** As cylinder pressure rises adiabatically, nitric oxide (`NO -> NO+ + e-`) thermally ionizes -> the second peak tracks **Location of Peak Cylinder Pressure (`LPP`)** closely, while high-frequency `5-15 kHz` ripples on its tail measure **in-cylinder knock directly**!
- **In-Cylinder Piezo/Optical Pressure Transducer Metrics (Motorsport / Lab Calibration):**
  - **Indicated Work:** `IMEP = (1 / V_d) * integral(P dV)` (requires exact **TDC thermodynamic pegging within `<= 0.1-0.2 deg CA`!** A `1.0 deg` TDC error creates a `~5-10%` IMEP error!).
  - **Rassweiler-Withrow Heat Release -> `MFB50`:** Separates compression/expansion polytropic pressure (`P * V^n = const`) from combustion pressure rise (`dP_comb`) to compute `MFB10`, `MFB50`, `MFB90` cycle-by-cycle.
  - **Maximum Amplitude of Pressure Oscillation (`MAPO`):** High-pass filtered (`4-25 kHz`) peak-to-peak cylinder pressure ripple -- gold-standard knock metric (`MAPO > 1.0-2.0 bar` = light knock; `> 5 bar` = heavy knock).
- **Mandatory Hardware Constraint for Ion-Sense:** Ion current requires specific **resistor-type spark plugs** (typically NGK `BCPR/PFR` ~`5 kOhm` internal resistor, exact electrode geometry). Installing non-resistor, wrong-resistance, or heavily fouled plugs ruins ion-sense knock and misfire detection!

## Physical Principle & Equations

### 1. Why Ion-Sense Eliminates Mechanical False Knock
Block-mounted piezoelectric knock sensors pick up valvetrain noise, forged piston slap, and exhaust rattle transmitted through metal, forcing complex noise-floor tuning. Ionization current only exists inside the ionized plasma of the combustion chamber itself: mechanical block rattle creates **zero** ion current, yielding superior SNR on knock, pre-ignition (ion current appears *before* spark fires!), and misfire across all RPMs.

### 2. Limitations of Ion-Sense vs Piezo Pressure Transducers
- **Ion-Sense Sensitivity to Fuel Additives & Mixture:** Lean mixtures (`lambda > 1.15`) and high-ethanol/methanol fuels (lower post-flame temperature -> less thermal `NO+` ionization) weaken the 2nd thermal peak, making `LPP` estimation less reliable at extreme lean/high-ethanol conditions, though chemi-ionization flame detection and high-frequency knock oscillation remain usable when recalibrated. Fuel additives containing potassium/sodium/ferrocene dramatically alter baseline ion conductivity!
- **In-Cylinder Piezo Sensors (Kistler / AVL / Beru PSG):** Provide absolute physics truth (`PCP`, `dP/dTheta`, `MFB50`, `IMEP`, `MAPO`) immune to fuel chemistry, enabling true **closed-loop MFB50 control** on dyno and top-tier motorsport ECUs (MoTeC M1, Bosch MS6/MS7) and glow-plug-integrated production diesel sensors (Beru PSG).

## ECU Implementation Patterns
- **Saab Trionic (`T5`, `T7`, `T8`):** Uses the Direct Ignition Cassette (`DIC`) with per-cylinder ion-sense circuits to handle (a) cam-less 720-deg phase sync (fires wasted-spark during cranking; whichever cylinder shows chemi-ionization peak identifies compression TDC!), (b) per-cylinder knock retard + fuel enrichment, and (c) instantaneous misfire counters.
- **BMW M (`S65`/`S85` Siemens MSS60/MSS65):** Uses per-cylinder ion-current ignition coils for knock detection and misfire monitoring on high-revving `8400 RPM` NA V8/V10 engines where mechanical valvetrain noise makes block piezo sensors challenging.
- **Motorsport & OEM Lab ECUs (MoTeC M1 Combustion / Bosch MS6 / Indicom):** Sample in-cylinder pressure at `0.1-1.0 deg CA` resolution to close the loop directly on `MFB50 = 8 deg ATDC` while clamping `PCP <= PCP_max` and `MAPO <= MAPO_limit`.

## Calibration Procedure & Dependencies
1. **For Ion-Sense ECUs (Saab Trionic / BMW MSS60):**
   - Always verify OEM-specified spark plugs and healthy ignition cassette/coils before trusting knock or misfire logs.
   - When converting Saab Trionic (`T7`/`T8` BioPower) to E85, verify knock-window and ion-sensitivity maps match BioPower calibration baselines because ethanol lowers flame-zone ion conductivity.
2. **For In-Cylinder Pressure Calibration (Dyno / Motorsport):**
   - Perform **motoring-curve thermodynamic TDC pegging** (confirm motoring peak pressure occurs `~0.5-1.0 deg BTDC` due to heat transfer loss angle; never trust visual flywheel marks alone!).
   - Peg relative piezo sensor pressure against `MAP` at intake BDC (`180 deg BTDC` firing) every cycle to eliminate thermal piezo drift.
   - Sweep spark advance until `MFB50 = 7-9 deg ATDC` while verifying `PCP` stays below mechanical head-stud/rod limits and `MAPO` stays below knock threshold.

## Failure Modes & Safety Limits
- **Wrong Spark Plugs on Trionic / Ion-Sense:** Non-resistor or aftermarket iridium plugs with different internal impedance cause false misfire codes, erratic knock retard, or blind knock detection.
- **Carbon-Fouled Plugs / Coolant Intrusion:** Conductive deposits across the porcelain insulator shunt the `80 V` DC bias to ground, saturating the ion amplifier and masking real knock/misfire.
- **Piezo Sensor Thermal Shock / Bad TDC Pegging:** A `1.5 deg` error in encoder TDC offset makes calculated `IMEP` and `MFB50` systematically wrong, leading calibrators to over-advance spark past real MBT.
