# Profile Overlay: Motorsport & Auxiliary Strategies

## Core Principle: Explicit State Machines + Thermal/Mechanical Timeouts
Every motorsport function overrides normal drivability controls (spark, fuel, throttle, torque). Never enable a strategy without explicit entry conditions, exit hysteresis, and hard safety timeouts (EGT, ECT, max duration, vehicle speed / clutch / brake interlocks).

## Primary Strategies & Calibration Mechanics
- **Launch Control & Rolling Launch:**
  - *Static Launch:* Stationary speed threshold + clutch/switch active -> holds target RPM via spark retard + cyclic spark cut (builds turbo boost on the line) or soft fuel/DBW cut (NA engines).
  - *Rolling Launch:* Captures current speed/RPM on button press -> holds vehicle speed while building boost via torque-reducing spark retard and controlled throttle/cut -> clean ramp-out on release to avoid driveline shock.
- **Flat-Foot Shift / No-Lift Shift (FFS / NLS):**
  - Clutch switch active above min RPM/TPS -> cuts spark (preferred on turbo to keep turbine spooled) or limits RPM to target shift drop -> restores power cleanly on clutch release. Must verify clutch switch debouncing so normal shifts do not false-trigger.
- **Anti-Lag System (ALS):**
  - Off-throttle high-RPM state -> combines **air bypass** (jacked-open DBW or ALS valve) + **extreme spark retard** (`10` to `25 deg ATDC`, i.e., `-10` to `-25 deg BTDC`) + **fuel enrichment** + **cyclic spark/fuel cut** so combustion continues in the exhaust manifold to keep turbine RPM high.
  - *Hard limits:* Mandatory EGT ceiling (`~900-950 C`), max continuous active timer (typically 3-5 s), and brake-booster vacuum check if manifold stays pressurized.
- **Traction Control & Torque Reduction:**
  - Compares driven vs non-driven wheel speeds (slip %) -> staged authority: fast **spark retard** first (smooth, 1-cycle latency), then **cyclic cylinder cut**, then **DBW closure** / **boost reduction** for sustained slip.
- **Rev Limiters:**
  - *Fuel cut:* Safe for catalysts and exhaust valves, harsher feel; never use partial lean fuel reduction (use full-cylinder discrete cuts only).
  - *Spark cut:* Fast and keeps turbo spooled, but dumps raw fuel into hot exhaust/catalyst (destroys ceramic catalytic converters).
  - *DBW soft limit:* Smoothest progressive torque ceiling when paired with hard fuel/spark backup.
