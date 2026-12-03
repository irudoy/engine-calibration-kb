+++
id = "airflow_pressure_temp_sensors"
title = "Airflow, Pressure, Temperature, and Position Sensors (MAF, MAP, IAT, ECT, TPS/PPS)"
domain = "02-sensors-actuators"
kind = "sensor"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["MAF", "hot-film", "HFM", "MAP", "baro", "NTC", "thermistor", "Steinhart-Hart", "IAT", "ECT", "heat soak", "TPS", "PPS", "dual-track", "ratiometric", "pull-up"]
sources = ["bosch_gasoline_mgmt", "denton_automotive_diagnostics", "link_pclink_help", "maxxecu_webhelp", "megamanual"]
updated = "2026-12-03"
summary_l0 = "Details operating physics, transfer curves, wiring/pull-up math, heat-soak artifacts, and dual-track safety redundancy for MAF, MAP/Baro, NTC thermistors, and TPS/PPS sensors."

[[edges]]
type = "related_to"
target = "crank_cam_triggers_sync"
note = "Sensor readings are sampled synchronously or on fixed timebases alongside engine phase to compute cylinder charge."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Sensors: Hot-Film Air-Mass Meter (HFM), Pressure & NTC Temperature Sensors"
fact = "Hot-film MAF sensors measure mass airflow directly via convective cooling of a heated diaphragm, with HFM5/HFM6 variants sensing reverse flow pulsations and outputting either nonlinear voltage or frequency."

[[citations]]
source = "denton_automotive_diagnostics"
section = "Practical Worksheets: Sensors & Signal Testing"
fact = "Ratiometric 5V reference sensors (MAP, TPS, PPS) must share clean ECU sensor ground and regulated 5V supply; ground offset directly corrupts calibrated pressure and position readings."

[[citations]]
source = "link_pclink_help"
section = "Analog Inputs, MAP/BAP, Temperature Sensors & E-Throttle TPS/APS"
fact = "NTC temperature sensors form a voltage divider with a known ECU pull-up resistor, and MAP sensors must read local barometric pressure with key-on engine-off (KOEO) before calibration."
+++

## L1: Core Invariants & Equations
- **KOEO (Key-On Engine-Off) Sanity Gate:** Before starting or tuning any engine:
  - `MAP` must equal local barometric pressure (`~101.3 kPa` at sea level; drops `~11.5 kPa` per `1000 m` altitude).
  - Cold-soaked `ECT`, `IAT`, and `Oil Temp` must agree within `+/-2-3 C` of ambient temperature.
  - `TPS` / `PPS` must sweep smoothly from `0%` to `100%` without dead zones, noise spikes, or track-1/track-2 correlation faults.
- **MAP Sensor Linear Transfer (Ratiometric 5V):**
  `P_abs [kPa] = Slope * V_out + Offset`
  Always select a MAP sensor range matching peak boost with minimal headroom loss (e.g., `2.5-3 bar` for `< 1.8 bar` boost, `4-5 bar` for high boost) to maximize ADC resolution per kPa.
- **NTC Thermistor Voltage Divider & Steinhart-Hart Equation:**
  `R_ntc = R_pullup * (V_out / (V_ref - V_out))`
  `1 / T [K] = A + B * ln(R_ntc) + C * (ln(R_ntc))^3`
  (Most ECUs use a `1 kOhm` or `2.49 kOhm` internal pull-up to `5 V`; using the wrong pull-up value shifts temperature readings nonlinearly across the entire range.)
- **Hot-Wire / Hot-Film MAF Physics (King's Law):**
  `P_elec = I^2 * R_h = (A + B * (rho * v)^n) * (T_h - T_air)` (`n ~= 0.45-0.50`)
  Output is strongly nonlinear (roughly 4th-order polynomial vs voltage, or frequency `Hz` on modern HFM6/GM/Ford sensors). Any change in intake pipe diameter or flow straightening upstream of the MAF invalidates the factory transfer curve!
- **Dual-Track Safety Redundancy (DBW TPS & PPS):** Electronic throttle bodies and accelerator pedals use two independent tracks (inverted slopes `0.5->4.5 V` and `4.5->0.5 V`, or 2:1 voltage ratio) plus out-of-range fault bands (`< 0.2 V` or `> 4.8 V`) so single-wire opens/shorts trigger immediate safe limp mode.

## Physical Principle & Equations

### 1. Mass Airflow (MAF) Sensors
- **Hot-Wire / Hot-Film (Analog Voltage, Bosch HFM5 / Hitachi / Denso):** Maintains a sensing element at constant temperature excess (`~100-180 C`) above ambient `T_air`. Because heat transfer depends on mass flux `rho * v`, MAF automatically compensates for ambient pressure, temperature, and humidity (except at extreme moisture). Voltage-output MAFs saturate near `4.8-5.0 V` (`~250-450 g/s` depending on housing diameter), causing hard fuel cut or dangerous lean-out if airflow exceeds sensor ceiling.
- **Digital Frequency MAF (Bosch HFM6 / GM / Ford / Late Hitachi):** Outputs a variable-frequency pulse train (`~1.5-15 kHz`) immune to wiring ground-offset voltage drops and capable of encoding reverse-flow pulsation via low-frequency bands.
- **Sensitivity to Installation:** MAF measures *local velocity* at the sensor element and infers total pipe mass flow from an assumed velocity profile. Changing tube ID scales airflow roughly with cross-sectional area `(D_new / D_old)^2`, while bends, open cone filters near radiator fans, or vented BOVs placed upstream/downstream create turbulence or unmetered mass errors.

### 2. Piezoresistive Pressure Sensors (MAP, Baro, Fuel, Oil, EMP)
Silicon diaphragm strain-gauge bridges powered by regulated `5.00 V` produce linear ratiometric outputs (`0.5 V` at min pressure, `4.5 V` at full scale):
- **MAP Sampling & Pulsation Filtering:** Intake manifold pressure pulsates at firing frequency (`f_fire = RPM * N_cyl / 120`), especially with ITBs or long-duration cams. ECUs sample MAP synchronously at a fixed crank angle per cylinder event (or apply crank-angle-domain averaging) so steady-state load readings do not jitter.
- **Barometric Pressure (BAP):** Dedicated external Baro sensor (or KOEO MAP snapshot + WOT update) is critical for altitude compensation in boost control (absolute vs gauge pressure), exhaust backpressure estimation, and Alpha-N / Speed Density residual corrections.
- **Fuel & Oil Pressure Sensors:** Use stainless-steel isolated transducers (`0-10 bar` PFI, `0-250+ bar` GDI rail). Fuel pressure is essential for differential pressure (`dP = P_rail - P_map`) injector compensation and pump-starvation safeties.

### 3. Temperature Sensors (IAT / MAT / ECT) & Heat Soak
- **Response Time Constant (`tau_sensor`):** Closed brass-tip NTC sensors (designed for coolant/oil) have slow thermal time constants (`10-30 s`) and conduct heat heavily from aluminum intake manifolds. Always use an **open-element fast-response plastic-body thermistor** (`tau < 1-3 s`, e.g., GM/Delphi open-tip or Bosch TMAP) for Intake Air Temperature (`IAT`).
- **Heat Soak Artifact:** At idle or hot restart, stagnant air and radiant manifold heat warm the IAT sensor `20-40 C` above true moving charge temperature. If the ECU applies raw ideal-gas `1 / T_iat` density compensation without Charge Temperature Blending or airflow-weighted filtering, hot restarts run excessively lean (`+10-15%`).

### 4. Throttle & Pedal Position (TPS / PPS)
- Contact potentiometers suffer wiper wear and dead spots; modern DBW uses dual contactless Hall/inductive sensors.
- Clean `dTPS/dt` derivative is a primary trigger for asynchronous acceleration enrichment; noisy TPS wiring causes false tip-in fueling spikes and erratic idle-mode entry.

## ECU Implementation Patterns
- **Dedicated Sensor Ground (`SGND` / `AGND`):** All 5V analog sensors (MAP, TPS, MAF, IAT, ECT, fuel pressure) MUST return exclusively to the ECU's analog sensor ground pin -- never to chassis, battery negative, or cylinder head -- to eliminate starter/alternator/coil ground-loop offsets (`0.1-0.5 V` ground offset = catastrophic MAF/MAP error).
- **Fault Diagnostic Windows:** OEM and motorsport ECUs enforce low/high voltage clamps (`< 0.15-0.25 V` short-to-ground, `> 4.75-4.85 V` open/short-to-5V) and substitute safe fallback values (e.g., `ECT = 80 C` or `90 C` default, `IAT = 40 C`, Speed Density fallback on MAF failure) while logging DTCs and disabling boost/aggressive spark.

## Calibration Procedure & Dependencies
1. Verify `5.00 V` regulated sensor supply (`+/-0.05 V`) and `< 10 mV` difference between ECU sensor ground and battery negative under electrical load (headlights, cooling fans).
2. Perform KOEO verification for every pressure and temperature sensor before first start.
3. For MAP sensors, check calibration at two physical pressures (KOEO ambient baro + hand vacuum/pressure pump with calibrated gauge).
4. For unknown NTC sensors, measure resistance at three known temperatures (ice bath `0 C`, ambient `~20-25 C`, boiling water `100 C`) and fit Steinhart-Hart coefficients or populate the lookup table.
5. Run automated TPS/PPS zero-and-span calibration (and DBW spring-return limp-position learn) before enabling throttle control.

## Failure Modes & Safety Limits
- **MAF Saturation (`~4.9 V` ceiling):** ECU stops seeing rising airflow while actual boost/RPM climbs -> immediate severe lean-out at peak power. Fix by moving to a larger MAF housing (re-scaling transfer curve), switching to frequency MAF, or blending to Speed Density above threshold.
- **Wrong Pull-Up Resistor Selected for NTC:** Causes `20-60 C` temperature errors, breaking WUE, ASE, charge-temp density, and overheating protection.
- **Pre-Throttle / Heat-Soaked IAT Placement:** Leads to persistent hot-restart lean stumbles and erratic boost/spark IAT-trim behavior.
- **Broken MAP Reference Hose (Pinched/Popped Off):** Under boost, ECU reads atmospheric pressure instead of boost -> cuts fuel dramatically while leaving high vacuum-level ignition advance -> instant catastrophic detonation. Configure MAP min/max plausibility vs TPS/RPM failsafes!
