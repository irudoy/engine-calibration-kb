+++
id = "fuel_injectors_coils_actuators"
title = "Fuel Injectors (PFI/GDI), Ignition Coils, DBW, OCV, and Boost Solenoids"
domain = "02-sensors-actuators"
kind = "actuator"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["saturated injector", "peak and hold", "GDI injector", "piezo", "ignition coil", "dwell", "inductive", "CDI", "DBW", "H-bridge", "OCV", "VVT solenoid", "MAC valve", "wastegate solenoid", "flyback"]
sources = ["bosch_gasoline_mgmt", "ecumaster_manuals", "injector_dynamics_library", "link_pclink_help", "maxxecu_webhelp"]
updated = "2026-12-03"
summary_l0 = "Covers electrical drive physics, voltage/current profiles, duty limits, and failure modes of PFI/GDI injectors, inductive/CDI coils, DBW H-bridges, VVT OCVs, and boost/VGT solenoids."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Sequential injector timing and coil dwell scheduling require verified crank/cam angular synchronization."

[[edges]]
type = "affects"
target = "si_combustion_phasing_mfb50"
note = "Insufficient coil dwell or spark blowout delays or prevents flame kernel initiation under high cylinder pressure."

[[citations]]
source = "ecumaster_manuals"
section = "GDI Driver Manual (pp. 3-15)"
fact = "Direct-injection solenoid injectors require high-voltage boost phase (~65-90 V, up to 10-12 A peak) for rapid pintle lift against 50-350 bar rail pressure, followed by low-voltage PWM hold phase (~2-4 A) and fast flyback recirculation."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Actuators: Injection Valves, Ignition Coils, Electronic Throttle & Cam Phasers"
fact = "Inductive ignition coils store energy E = 0.5 * L * I_p^2 during dwell; dwell time must increase as battery voltage drops to maintain constant primary peak current without coil saturation overheating."

[[citations]]
source = "link_pclink_help"
section = "Ignition Dwell, E-Throttle & Auxiliary PWM Outputs"
fact = "PWM solenoids (VVT OCV, boost MAC valves, IACV) require matched carrier frequency (typically 25-40 Hz for 3-port boost valves, 200-350 Hz for OCVs) and freewheeling flyback diodes to prevent driver damage and hysteresis."
+++

## L1: Core Invariants & Equations
- **PFI Solenoid Injectors (High-Z vs Low-Z):**
  - **High-Impedance / Saturated (`10-16 Ohm`, e.g., Bosch EV14):** Driven directly by `12-14 V` low-side switches (`~1 A`). Clean linearization, minimal heat, modern OEM/performance standard.
  - **Low-Impedance / Peak-and-Hold (`1.5-4 Ohm`):** Require active current-controlled driver (`~4 A` peak for fast opening -> `~1 A` hold). Connecting Low-Z injectors directly to a saturated ECU output without P&H drivers or ballast resistors destroys the ECU driver or melts coils.
- **GDI Solenoid & Piezo Injectors (`50-350 bar` rail):**
  - **Solenoid GDI:** Driven by dedicated high-side/low-side boost converter (`~65-90 V` boost pulse -> `8-12 A` peak -> `2-4 A` PWM hold -> rapid energy recovery). Supports multiple pulses per stroke (split injection) down to `< 0.3-0.5 ms`.
  - **Piezo GDI / CRDI:** Capacitive stack driven at `~100-200 V`; ultra-fast (`~0.1 ms` switching) but requires dedicated bidirectional charge/discharge amplifiers.
- **Inductive Ignition Coil Energy & Dwell:**
  `E_coil = 0.5 * L_pri * I_peak^2`
  `I(t) = (V_bat / R_pri) * (1 - exp(-t * R_pri / L_pri))`
  Dwell time MUST compensate for battery voltage (`V_bat`): longer dwell at low `V_bat` (cranking/alternator load), shorter dwell at high `V_bat`. Exceeding saturation current converts excess dwell purely into heat, killing coils and igniters.
- **Smart Coils vs Dumb Coils:** Smart coils contain an internal IGBT igniter triggered by a `5 V` logic pulse (`falling edge` usually fires spark; setting wrong polarity charges the coil continuously and melts it in seconds!). Dumb coils require an external igniter module or high-current ECU IGBT drivers.
- **PWM Solenoid Carrier Frequencies (Typical):**
  - 3-port / 4-port boost control valves (MAC / Pierburg): `20-40 Hz` (too high -> valve sticks/narrow linear band; too low -> audible chatter and boost ripple).
  - VVT Oil Control Valves (OCV): `200-350 Hz` (dither prevents spool stiction; neutral/hold duty typically `~40-55%`).
  - Electronic Throttle (DBW) DC motor H-bridge: `500-2000 Hz` (bidirectional PWM with dead-band/friction feed-forward).

## Physical Principle & Equations

### 1. Injector Opening & Closing Dynamics (Flyback Voltage)
When an injector turns off, collapsing magnetic flux generates a flyback voltage spike `V = -L * dI/dt`. Higher flyback clamping voltage (`~30-60 V` Zener/TVS clamp on ECU outputs) collapses current faster, giving a crisp, repeatable closing time. Putting an ordinary `0.7 V` freewheeling diode across a **fuel injector** slows closing dramatically (ruining short-pulse accuracy and flow linearity); freewheeling diodes belong across slower PWM solenoids (OCV, boost valve, IACV), not fast fuel injectors.

### 2. Ignition Secondary Breakdown & Spark Blowout
Required breakdown voltage across the spark plug gap scales roughly with cylinder gas density at ignition (`P_cyl / T_cyl`) and gap width (Paschen's Law):
- At high boost (`2+ bar`) and rich mixtures, breakdown demand climbs to `25-35+ kV`.
- If coil energy is insufficient or gap is too wide, the arc extinguishes ("spark blowout"), producing high-RPM misfire that reads falsely lean on wideband O2.
- Fixes in priority order: verify clean battery/alternator supply and coil ground, calibrate dwell to manufacturer current limit (`~6-10 A` typical modern smart COP), inspect plug condition, then tighten plug gap modestly (`0.55-0.70 mm` on high-boost SI vs `0.8-1.1 mm` stock NA).
- **High-RPM Dwell Limit:** Available time per firing event on COP (`720 deg / RPM`) is `t_avail [ms] = 120000 / RPM` (or half that on wasted spark, `60000 / RPM`). On wasted spark at `8000 RPM`, `t_avail = 7.5 ms`; reserving `>= 1.5-2.0 ms` for spark burn duration leaves `<= 5.5 ms` maximum safe dwell.

### 3. DBW H-Bridge & Fail-Safe Spring
DBW throttle bodies use a brushed DC motor driven by a full H-bridge against dual opposing return springs that hold the plate at a mechanical **limp-home crack angle (`~5-8%`)** when unpowered. The ECU must know motor polarity, spring neutral point, and mechanical end-stops (`0%` and `100%`) before closing PID control.

### 4. VVT OCV & Hydraulic Phasing
An OCV is a proportional spool valve routing pressurized engine oil to either the advance or retard chambers of a vane-type cam phaser:
- At `hold duty` (`~45-55%`), ports are blocked and the cam holds steady angle.
- Above hold duty -> advances cam; below hold duty -> retards cam (or vice versa depending on OEM plumbing).
- Phaser slew rate scales strongly with oil pressure and inversely with oil viscosity (`ECT/Oil Temp`).

## ECU Implementation Patterns
- **GDI High-Pressure Fuel Pump (HPFP) Spill Valve Control:** Mechanically cam-driven plunger pump regulated via a crank-synchronous PWM/phase-controlled spill valve (MSV). Closing the spill valve earlier on the cam lobe pumps more fuel into the rail; requires exact cam-lobe phase angle calibration (`pump lobe TDC`) relative to crank trigger.
- **Smart Ignition Polarity & Output Testing:** Standalone ECUs (Link, MaxxECU, Emtron, Haltech, MoTeC) include low-duty bench test modes to verify cylinder firing order, coil trigger edge, injector wiring order, and solenoid click/polarity **before** cranking fuel into the engine.

## Calibration Procedure & Dependencies
1. **Bench-Test Every Output Before First Start:** Use ECU output test mode to confirm injector cylinder order, coil firing order, spark quality, fuel pump prime, fan relays, and solenoid click.
2. **Verify Coil Trigger Edge & Dwell:** Confirm smart coil logic edge (`falling` = spark on most Bosch/Denso/VAG/GM coils) with an oscilloscope or brief test pulse while checking coil housing temperature (never warm at KOEO!). Measure primary current with a current clamp if coil dwell specs are unknown -- set dwell just below the linear-to-saturation knee.
3. **Verify DBW Polarity & Limits:** Run automated TPS/APS/DBW learning with engine off; confirm smooth tracking across slow and step pedal inputs with zero H-bridge overcurrent trips.
4. **Verify OCV & Boost Solenoid Polarity:** Confirm at idle/low load whether increasing duty advances or retards cam phase (OCV) and whether `0%` wastegate duty yields minimum mechanical spring boost (mandatory fail-safe plumbing!).

## Failure Modes & Safety Limits
- **Inverted Smart-Coil Logic Polarity:** Keeps coils energized continuously (`~95%` duty) -> melts coils, pops ignition fuses, or burns ECU drivers within seconds of key-on.
- **Excessive Dwell / High-RPM Saturation:** Overheats coils, causing thermal breakdown/misfire under sustained track/dyno load.
- **Boost Solenoid Plumbed Inverted (`0%` Duty = Maximum Boost):** Any blown fuse, cut wire, or ECU failsafe shutdown causes instant uncontrolled overboost. Always plumb wastegate solenoids so unpowered (`0%` duty) routes manifold pressure directly to the wastegate lower port (minimum spring pressure).
- **GDI Driver / HPFP Spill Valve Mis-Phasing:** Causes rail pressure oscillation, pressure relief valve lifting, or rail pressure collapse under WOT.
