# Core Calibration Invariants & Safety Gates

## 1. Non-Negotiable Physical Principles
- **Ground truth is physical measurement, never assumed model accuracy.** Verify sensor transfer curves, base crank-to-cam sync, fuel pressure, and wideband O2 health before modifying any map.
- **Separate air, fuel, and torque models.** Never hide an injector dead-time or MAF/VE error inside a target lambda map, or hide a broken airflow model inside spark or torque tables.
- **Change one degree of freedom per pass.** Lock closed-loop trims, VVT (when establishing base VE), and transient enrichments when calibrating steady-state airflow; re-enable sequentially.
- **Never chase transients before steady state is clean.** Wall-wetting (X-tau / AE) cannot compensate for an uncalibrated VE/MAF surface or wrong injector latency.
- **Coupled subsystems require re-verification.** Changing cam phasing (VVT), intake/exhaust geometry, boost pressure, fuel type, or compression shifts trapped air mass, effective compression ratio, and knock limit -- re-verify VE/MAF and ignition afterward.

## 2. Universal Calibration Order (Dependency Chain)
1. **Mechanical & Safety Baseline:** Confirm compression/leakdown, fuel rail pressure (static + vacuum/boost referenced), no intake/exhaust leaks (especially pre-O2), and configure hard rev/boost/oil-pressure/ECT/EGT cutoffs.
2. **Sensors & Synchronization:** Linearize ECT, IAT, MAP/Baro, TPS/PPS, wideband O2, and flex/oil/fuel pressure sensors. Verify crank/cam trigger sync with zero lost-sync counts and confirm physical base ignition timing with a timing light (SI) or TDC reference (CI).
3. **Actuator Characterization:** Enter verified injector flow rate, differential fuel pressure compensation, battery-voltage dead-time, and short-pulsewidth nonlinearity (SI) or injector duration/SOI hydraulic maps (CI). Verify coil dwell, DBW tracking, and OCV/wastegate/VGT polarity.
4. **Idle & Startability Baseline:** Establish stable hot idle (air + spark reserve), then refine cranking, afterstart enrichment (ASE), and warm-up enrichment (WUE) across cold-to-hot ECT.
5. **Steady-State Airflow / Load Model:** Calibrate MAF transfer function, Speed Density VE table, GM VVE coefficients, or Ford Mapped Points at steady load/RPM until measured lambda matches target within +/-2%.
6. **Valvetrain (VVT / VVL):** Optimize cam phasing targets and PID tracking across load/RPM, then re-trim steady-state VE/MAF and ignition in all shifted regions.
7. **Combustion Phasing (Spark / SOI):**
   - SI: Advance toward MBT on dyno or stop at knock limit minus safety margin (typically 2-4 deg). Never advance past MBT (rising peak cylinder pressure for zero torque gain).
   - CI: Calibrate SOI and pilot/main split to place peak pressure safely (~10-15 deg ATDC) within peak cylinder pressure (PCP), smoke, and EGT limits.
8. **Forced Induction (Boost / VGT):** Calibrate feedforward duty-cycle (WGDC/VGT) first with PID disabled, then add closed-loop PID and altitude/IAT/gear compensations.
9. **Transient Calibration:** Tune wall-wetting (X-tau / EAE) and tip-in/tip-out enrichments (SI) or smoke-limiter / boost-transient dynamics (CI) using sharp throttle ramps across ECT.
10. **Closed-Loop, Torque Integration & Edge Cases:** Enable STFT/LTFT with bounded authority, verify torque model plausibility (DBW, shift cuts, ESP/TCS), knock learning, DFCO, A/C load, cold starts, and altitude/heat-soak margins.

## 3. Hard Safety Red Flags (Stop & Diagnose Immediately)
- Repeated knock retard on consecutive pulls, audible detonation, or sudden drop in learned octane multiplier (DAM/IAM).
- Measured lambda leaning out unexpectedly under high load (fuel pump starvation, pressure drop, injector duty cycle > 85-90%, or MAF saturation).
- Rapidly climbing EGT (> 900-950 C pre-turbine gasoline; > 800-850 C pre-turbine diesel) -- often caused by overly retarded timing, late SOI, or severe lean/rich misfire.
- Oil pressure dropping under RPM/lateral load, or ECT climbing above safe threshold.
- Trigger sync errors, unexpected DBW torque-monitor closures, or rail pressure failing to track target by > 10%.
- In OEM ECUs: checksum mismatch, unverified patch bytes, or mismatched ROM calibration ID.

## 4. Logging Minimums Before Judging a Calibration
Always require synchronized time-series data at adequate sample rate (20-100+ Hz for transients/knock/boost; 10-20 Hz minimum for steady state):
- **Core SI:** RPM, Load (MAP/MAF/Air Charge), TPS/PPS, Target & Measured Lambda, Injector PW/Duty, Fuel Pressure, Ignition Advance, Knock Retard/Noise, ECT, IAT, Battery Voltage, VVT Target/Actual, STFT/LTFT.
- **Core CI (Diesel):** RPM, Pedal, Requested/Actual Torque & IQ (mg/str), Rail Pressure Target/Actual, Boost Target/Actual, MAF, Lambda/Smoke Limit, SOI, Injection Duration, VGT Duty, EGR Position, EGT, ECT.
- **Core HEV:** Above ICE channels + Battery SOC, HV Pack Current/Voltage/Temp, MG1/MG2 Speed & Torque, Clutch/Mode State, Catalyst Temp.
