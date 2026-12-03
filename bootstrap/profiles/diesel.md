# Profile Overlay: Compression-Ignition (Diesel / CRDI)

## Core Structural Difference from SI
- **Unthrottled, lean-burn, fuel-controlled torque:** There is no flame front across a premixed stoichiometric charge and no spark plug. Torque is governed primarily by injected fuel quantity (`IQ`, mg/stroke); air mass sets the upper smoke/EGT ceiling.
- **Limiting Chain (Bosch EDC16/17 pattern):**
  `Driver Wish (Nm) -> min(Torque Limiters: gear/baro/ECT/clutch) -> Nm-to-IQ conversion -> min(Smoke/Lambda Limiter, Thermal/Rail Protections) -> Final IQ -> Rail Pressure + SOI + Injection Duration`.

## Key Diesel Calibration Rules
- **Smoke / Lambda Limiter First:** Keep full-load lambda `>= 1.15-1.25` (AFR `>= 16.8-18.0:1`). Overfueling below `lambda ~1.10` produces dense soot, skyrocketing EGT, clogged DPF, and minimal torque gain.
- **SOI & End-of-Injection (EOI) Discipline:**
  - Advancing SOI increases ignition delay pressure rise (`dP/dtheta`), peak cylinder pressure (PCP), diesel knock noise, and NOx, while lowering EGT.
  - Retarding SOI (or excessive duration pushing EOI too far ATDC, e.g. `> 12-18 deg ATDC` at full load) drives extreme pre-turbine EGT and cracks pistons/turbines.
  - Never raise IQ solely by stretching duration without verifying EOI and extending duration/SOI axes cleanly (no blind scaling hacks).
- **Rail Pressure:** Raising rail pressure shortens duration (earlier EOI, better atomization, less soot) but increases pump parasitic load, hydraulic stress, and combustion noise. Respect pump flow limits at high RPM + high IQ.
- **VGT / VNT & EMP:** Closing VGT vanes builds low-RPM boost but spikes Exhaust Manifold Pressure (EMP / backpressure). Keep `EMP / MAP` ratio controlled to avoid pumping losses, turbo overspeed, and exhaust valve float.
- **EGR & Aftertreatment:** EGR dilutes O2 to cut peak combustion temp and NOx, trading off against soot/PM. DPF regeneration relies on late post-injections and DOC exotherm -- never break EGT/differential-pressure safety routines if DPF/SCR remains fitted.
