+++
id = "knock_detonation_lspi_physics"
title = "Knock, Detonation, Pre-Ignition, and LSPI Physics"
domain = "01-physics-combustion"
kind = "physics"
profiles = ["si", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["knock", "detonation", "autoignition", "end-gas", "pre-ignition", "LSPI", "super-knock", "Draper", "octane", "RON", "MON", "AKI", "Livengood-Wu"]
sources = ["heywood_ice_fundamentals", "mit_261_ocw", "bosch_gasoline_mgmt", "kiencke_nielsen_acs"]
updated = "2026-12-03"
summary_l0 = "Distinguishes end-gas spark knock, hot-spot pre-ignition, and TGDI LSPI via Livengood-Wu autoignition kinetics, cylinder acoustic modes (Draper equation), and fuel octane sensitivity."

[[edges]]
type = "constrained_by"
target = "si_combustion_phasing_mfb50"
note = "Retarding spark lowers peak unburned gas pressure and temperature, preventing Livengood-Wu autoignition integral from reaching 1."

[[edges]]
type = "related_to"
target = "otto_atkinson_miller_cycles"
note = "Higher effective compression ratio increases end-gas compression temperature and shrinks knock margin."

[[edges]]
type = "related_to"
target = "gas_exchange_volumetric_efficiency"
note = "Hot exhaust residual fraction and intake charge temperature strongly accelerate end-gas autoignition chemistry."

[[citations]]
source = "mit_261_ocw"
section = "Lecture 10: Engine Knock (pp. 1-35)"
fact = "Spark knock originates from autoignition of the unburned end-gas ahead of the normal flame front, exciting cavity pressure oscillations that strip thermal boundary layers and erode pistons."

[[citations]]
source = "heywood_ice_fundamentals"
section = "Sec. 9.6: Abnormal Combustion - Knock and Surface Ignition"
fact = "End-gas autoignition occurs when the Livengood-Wu integral of inverse ignition delay over compression and flame propagation reaches unity before the normal flame consumes the end-gas."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Knock Control & Acoustic Detection"
fact = "Resonant cavity knock oscillations are determined primarily by cylinder bore diameter and burned-gas speed of sound, typically falling in the 5-18 kHz band across passenger-car bores."
+++

## L1: Core Invariants & Equations
- **Three Distinct Abnormal Combustion Modes (Do Not Confuse Them):**
  1. **Spark Knock (End-Gas Autoignition):** Normal spark starts a flame; rising pressure/temperature autoignites the remaining unburned end-gas before the flame arrives. Controllable by spark retard, enrichment, lower IAT, lower boost, or higher octane.
  2. **Pre-Ignition (Surface Ignition):** Hot spot (overheated spark plug tip, exhaust valve, glowing carbon deposit) ignites the charge **before** the spark fires. Spark retard CANNOT stop pre-ignition; runaway feedback rapidly melts pistons.
  3. **LSPI (Low-Speed Pre-Ignition / Super-Knock):** Stochastic pre-ignition in high-BMEP turbocharged GDI engines at low RPM (`~1200-3000 RPM`) and high load (`BMEP > 15-18 bar`), triggered by oil-fuel droplets ejected from ring crevices or cylinder walls. Produces extreme pressure spikes (`> 150-250 bar`) capable of snapping rods/ringlands in a single event.
- **Livengood-Wu Autoignition Integral:**
  `integral_0^(t_knock) (1 / tau_id(P(t), T(t), fuel)) dt = 1`
  where `tau_id = A * P^(-n) * exp(E_a / (R_u * T))`. Because `T` enters exponentially, modest reductions in charge temperature (`IAT`), residual heat, or peak pressure yield huge knock-margin gains.
- **Primary Acoustic Resonance Frequency (Draper Equation, 1st Circumferential Mode):**
  `f_(m,n) = (rho_(m,n) * c_sound) / (pi * B)`
  For the dominant `(1,0)` mode (`rho_(1,0) = 1.841`) with burned-gas `c_sound ~= 950-1050 m/s`:
  `f_1,0 [kHz] ~= 1800 / (pi * B [mm]) ~= 573 / B [mm]` (range `560-615 / B [mm]` -> e.g., `~6.7-7.1 kHz` for `85 mm` bore, `~6.0-6.3 kHz` for `96 mm` bore). Higher modes appear at `~1.66x` (`(2,0)`), `~2.08x` (`(0,1)`), and `~2.28x` (`(3,0)`).
- **Octane Sensitivity (`S = RON - MON`):** Modern boosted/GDI engines operate in a high-pressure, lower-temperature ("beyond-RON") regime where high-sensitivity fuels (especially ethanol blends) outperform their `AKI = (RON + MON)/2` rating.

## Physical Principle & Equations

### 1. Why Knock Destroys Engines
Knock damage is both **thermal** and **mechanical**:
- Intense high-frequency acoustic pressure waves (`5-25 kHz`, amplitudes `5-50+ bar` in heavy knock/super-knock) scrub away the protective stagnant gas boundary layer on the piston crown, ringlands, and cylinder head.
- Local convective heat flux increases by `2-5x`, overheating the piston crown/top ringland until aluminum softens or melts, while shock loads fracture ringlands, hammer rod bearings, and blow head gaskets.

### 2. Race Between Flame Propagation and End-Gas Chemistry
Knock is a race between two times:
- `t_burn`: time for the normal turbulent flame to traverse the bore and consume the end-gas.
- `t_auto`: time required for low-temperature cool-flame and high-temperature chain-branching reactions in the end-gas to reach thermal runaway (`Livengood-Wu integral = 1`).

Everything that speeds `t_burn` (compact pent-roof chamber, central spark plug, strong tumble, small bore, optimal mixture) or lengthens `t_auto` (higher octane/ethanol, lower `IAT`, cooler coolant/piston oil squirters, lower `r_c_eff`, lower exhaust backpressure/residuals, richer mixture for charge cooling and lower `gamma`) suppresses knock.
Conversely, low RPM at high load is often the hardest knock zone because `t_burn` in milliseconds is long (giving end-gas more real time to react), while high RPM can become knock-limited again if `IAT`, exhaust backpressure, and component temperatures climb.

### 3. LSPI Mechanism in Turbocharged GDI
In TGDI engines at low RPM and high boost:
- Early high-pressure direct injection aimed across a low-density charge wets cylinder walls, diluting the oil film with gasoline.
- Piston motion flings oil/fuel droplets into the compressed hot charge; calcium-based oil detergent additives (and low-boiling fuel/oil mixtures) dramatically shorten autoignition delay, initiating pre-ignition well before TDC.
- Because the flame starts early during compression, the unburned end-gas is compressed to extreme pressures, transitioning into a **detonation / super-knock wave** (`> 200 bar` spikes).
- Calibration mitigations: limit low-RPM boost/torque (`< 2500 RPM`), use **split injection** (early intake + late compression pulse to cut wall impingement), optimize GDI SOI/rail pressure, enrich slightly for charge cooling, and require API SP / ILSAC GF-6 low-calcium oil.

## ECU Implementation Patterns
- **Acoustic Bandpass + Crank-Angle Windowing (All Modern OEM & Motorsport ECUs):** Piezo knock sensor output is bandpass-filtered around `f_1,0` (and/or `f_2,0` harmonic when mechanical valvetrain noise pollutes the fundamental), rectified/integrated strictly inside the knock window (`~5-65 deg ATDC` per firing cylinder), and compared against a dynamically adapted RPM/load noise floor.
- **Ion-Current Sensing (Saab Trionic, some BMW/OEM):** Measures high-frequency oscillations on the spark-plug ionization current after combustion start, directly inside each cylinder without structural transfer-path attenuation.
- **LSPI Protection (Bosch MED17/MG1, Ford EcoBoost, GM Gen V):** Dedicated low-RPM torque/boost ceilings, split-injection schedules at high load / low RPM, and extreme single-event pressure/knock-integral detection that triggers temporary fuel enrichment and boost/torque clamp (never just spark retard, which cannot stop pre-ignition).

## Calibration Procedure & Dependencies
1. Always compute theoretical Draper frequencies (`f_1,0`, `f_2,0`, `f_0,1`) from exact cylinder bore `B`, then validate with an FFT/spectrogram of actual knock-sensor audio/logs while intentionally inducing trace borderline knock on a dyno (with det-cans).
2. Tune steady-state fuel, VVT, and boost cooling (`IAT`) before setting final spark limits; fixing a `20 C` IAT heat-soak issue or a lean cylinder often recovers more safe torque than chasing knock thresholds.
3. Keep spark retard margin (`2-4 deg` below borderline knock at worst-case ambient/fuel) and verify knock control reacts within 1-2 combustion events.
4. For TGDI engines, avoid aggressive boost ramps below `2500-3000 RPM` in high gears; verify split-injection and fuel-target strategies in the high-load / low-RPM corner.

## Failure Modes & Safety Limits
- **Ignoring Persistent Knock Because "ECU Pulls Timing":** Knock control is a safety net, not a steady-state tuning substitute. Repeated knock events per pull accumulate thermal fatigue on ringlands and bearings.
- **Misdiagnosing Pre-Ignition as Spark Knock:** Pulling spark further does not stop hot-spot pre-ignition and can worsen exhaust valve/spark plug temperatures. Inspect spark plug heat range (go colder if porcelain shows peppering/blistering), verify cooling/oil squirters, and eliminate lean cylinders.
- **False Knock (Mechanical Noise):** Forged piston slap, noisy valvetrain, loose exhaust heat shields, or stiff engine mounts can saturate knock sensors and cause phantom timing retard; resolve via narrow-band frequency selection, crank-window tightening, and per-cylinder noise-floor characterization -- never by disabling knock protection blindly.
