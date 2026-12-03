+++
id = "gdi_dual_injection_timing"
title = "Injection Timing (EOI/SOI), Gasoline Direct Injection (GDI), and Dual PFI+GDI Staging"
domain = "04-fueling-si"
kind = "control"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "hitachi_nissan", "denso_subaru", "gm_vve", "ford_hdfx"]
keywords = ["injection timing", "EOI", "SOI", "GDI", "direct injection", "dual injection", "port and direct", "split injection", "HPFP", "rail pressure", "KRKATE", "wall impingement", "soot", "LSPI"]
sources = ["bosch_gasoline_mgmt", "bosch_funktionsrahmen", "ecumaster_manuals", "ecutek_manuals", "syvecs_manuals", "mxt_me7_med17_docs", "link_pclink_help"]
updated = "2026-12-03"
summary_l0 = "Explains PFI End-of-Injection (EOI) phasing, GDI Start-of-Injection (SOI) and rail-pressure control, multi-pulse split injection, and dual PFI+GDI split-ratio calibration."

[[edges]]
type = "depends_on"
target = "crank_cam_triggers_sync"
note = "Crank-angle accurate 720-deg phase sync is mandatory for sequential PFI EOI, GDI SOI, and cam-driven HPFP spill-valve phasing."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Both PFI and GDI injectors require exact differential pressure flow curves, dead-time, and minimum pulsewidth limits."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Dual PFI+GDI staging must preserve exact total fuel mass across split-ratio transitions without shifting delivered lambda."

[[edges]]
type = "affects"
target = "knock_detonation_lspi_physics"
note = "GDI in-cylinder evaporative cooling suppresses knock, while improper early SOI wall wetting triggers LSPI and particulate emissions."

[[edges]]
type = "affects"
target = "gas_exchange_volumetric_efficiency"
note = "Injecting inside the cylinder after IVC/EVC eliminates port air displacement and permits pure-air turbo scavenging."

[[edges]]
type = "causes_symptom"
target = "symptom_high_load_lean_out"
note = "HPFP rail pressure drop or GDI crank-angle window overrun causes severe high-RPM WOT lean-out."

[[edges]]
type = "causes_symptom"
target = "symptom_knock_and_dam_drop"
note = "Improper early GDI SOI liner wetting or late compression EOI promotes LSPI and detonation."

[[edges]]
type = "causes_symptom"
target = "symptom_gdi_hpfp_rail_pressure_drop"
note = "HPFP cam-lobe saturation, spill-valve mis-phasing, or high-RPM GDI angle-window overrun triggers P0087 and WOT fuel starvation."

[[edges]]
type = "implemented_by"
target = "platform_bosch_mg1_md1_modern"
note = "Bosch MG1 orchestrates 350-bar multi-pulse GDI, dual PFI+GDI staging, and GPF soot constraints."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Gasoline Direct Injection (DI-Motronic: Homogeneous, Stratified & Multi-Injection)"
fact = "Homogeneous GDI injects during the intake stroke (~300-220 deg BTDC firing) at 50-350 bar rail pressure for full mixing and evaporative cooling, while multi-pulse split injection reduces piston/wall wetting at high load and cold catalyst heating."

[[citations]]
source = "mxt_me7_med17_docs"
section = "MED17 Calibration Guide: Dual Injection (KRKTE_PFI, KRKTE_GDI & Split Ratio)"
fact = "Dual-injection ECUs maintain independent injector constants and dead-time tables for PFI and GDI stages, dynamically apportioning fuel mass via load/RPM split-ratio maps while respecting each stage's minimum pulsewidth."

[[citations]]
source = "ecutek_manuals"
section = "Direct Injection & Port/Direct Split Tuning Guides (Toyota D-4S / Subaru FA20 / Ford)"
fact = "Direct injection window is strictly bounded in crank-angle degrees between intake opening and late compression; exceeding the available injection window at high RPM requires higher rail pressure or transitioning additional fuel mass to PFI."
+++

## L1: Core Invariants & Equations
- **Crank-Angle Window Constraint (Why GDI Runs Out of Time Before `100%` IDC!):**
  Unlike PFI (which can spray against a closed intake valve over `~500-600 deg CA`), homogeneous GDI must finish injecting before late compression (~`60-90 deg BTDC` firing) to prevent liquid fuel pooling on the piston crown, heavy soot, and misfire!
  - Available homogeneous GDI injection window: typically **`~180-240 deg CA`** (`~300 deg BTDC` to `~90 deg BTDC` firing).
  - Time available in that window: `t_window [ms] = (Theta_window [deg] / (6 * RPM)) * 1000`.
  - Example: at `7000 RPM`, a `210 deg` GDI window is only **`5.0 ms`** (only `~29%` of the `17.1 ms` 720-deg cycle!). Exceeding this angle window forces **higher rail pressure** (`Q ~ sqrt(P_rail)`), larger GDI injectors, or **supplementary Port Fuel Injection (PFI)**.
- **PFI Injection Timing (`EOI` -- End of Injection Reference):**
  - Low/Mid Load: Set `EOI` so injection finishes shortly **before IVO** (`~380-420 deg BTDC` firing, closed-valve injection) to maximize vaporization off the hot intake valve, minimize HC emissions, and improve idle/cruise stability.
  - High Load / High RPM: As pulse width widens (`> 300-450 deg CA`), shift `EOI` slightly into the intake stroke (`~280-340 deg BTDC` firing) so the bulk of fuel is drawn cleanly into the open intake port with peak intake air velocity.
- **GDI Injection Timing (`SOI` -- Start of Injection Reference):**
  - **Homogeneous Single-Pulse:** Typical `SOI ~= 300-260 deg BTDC` firing (early intake stroke, once piston clears top so spray avoids direct piston-crown impingement, using peak intake tumble to mix).
  - **High-Load / Low-RPM Split Injection (LSPI & Soot Control):** Splits total fuel into `2-3` pulses (e.g., `60-70%` intake stroke + `30-40%` late intake / early compression) to prevent spray penetration onto cylinder liner oil film (suppressing LSPI) and improve charge cooling.
  - **Cold Catalyst Heating Split:** Early intake homogeneous pulse + small late compression pulse (`~40-60 deg BTDC` firing) stabilizes combustion under extreme spark retard (`10 to 20 deg ATDC`, i.e., `-10 to -20 deg BTDC`).
- **Dual Injection (`PFI + GDI`) Fuel Mass Conservation:**
  `m_fuel_total = m_fuel_pfi + m_fuel_gdi`, where `m_fuel_pfi = f_pfi * m_fuel_total` and `m_fuel_gdi = (1 - f_pfi) * m_fuel_total`.
  Both stages MUST have exact independent injector characterization (`Q`, `dP`, `DeadTime`, `SPW`) and respect **minimum pulsewidth floors** (`PW_min`): if `f_pfi` yields `PW_pfi < PW_min`, snap `f_pfi` to `0` (100% GDI) or clamp safely rather than commanding unstable ballistic pulses.

## Physical Principle & Equations

### 1. GDI Evaporative Charge Cooling & Knock Advantage
In PFI, roughly `~50-70%` of fuel latent heat is absorbed from the hot intake port walls rather than the air charge. In GDI, nearly `100%` of vaporization occurs directly inside the closed cylinder, cooling the trapped air charge by `15-30 C` (gasoline) or `40-60 C` (E85). This raises trapped mass (`+3-6%` VE) and allows `~1.0-1.5` higher geometric compression ratio at identical octane knock limit.

### 2. GDI Rail Pressure (`P_rail`) Physics & HPFP Limits
- GDI rail pressure (`35-50 bar` idle -> `150-350 bar` WOT) is generated by a cam-driven mechanical High-Pressure Fuel Pump (HPFP) fed by a `4-6 bar` low-pressure in-tank lift pump.
- Higher `P_rail` yields:
  - Finer droplet Sauter Mean Diameter (`SMD`, better mixing, lower particulate number `PN`).
  - Shorter injection duration (`PW ~ 1 / sqrt(P_rail - P_cyl)`), keeping `EOI` safely before late compression at high RPM.
  - Higher mechanical pump drag and acoustic tick at idle (hence low `35-50 bar` targets at idle).
- **HPFP Flow Ceiling:** Pump volume per revolution is mechanically fixed by plunger bore * stroke * number of cam lobes (`3` or `4` lobes typical). Once spill-valve duty hits `100%` at high load/E85, rail pressure collapses (`P_rail_actual << P_rail_target`), causing immediate WOT lean-out unless PFI staging takes over or an upgraded HPFP/cam lobe is installed.

### 3. Why Dual PFI + GDI Is the Engineering Sweet Spot
Modern architectures (Toyota D-4S, Ford Gen 3 Coyote / EcoBoost, VW EA888 Gen 3, motorsport GDI+PFI conversions) combine both:
- **Idle / Light Cruise:** High PFI share (`50-100%`) washes intake valves (preventing GDI carbon buildup), cuts GDI injector/HPFP noise, and reduces particulate emissions.
- **Mid-Load / Low-RPM High Boost:** High GDI share (`70-100%`) maximizes in-cylinder charge cooling, knock suppression, and pure-air scavenging.
- **High-RPM / Extreme Power / E85:** Re-introduces PFI (`30-70%`) to stay within GDI crank-angle window and HPFP flow capacity without sacrificing GDI charge cooling.

## ECU Implementation Patterns
- **Bosch MED9 / MED17 / MG1 (`KRKATE`, `Rail Pressure Target`, `SOI` & `Split` Maps):** Uses `KRKATE` (pressure-compensated injector constant) + live rail pressure feedback loop controlling HPFP spill-valve angle (`MSV`); dual-injection MED17/MG1 adds `KRKTE_PFI`, `TVUB_PFI`, and `Split Factor` tables.
- **Toyota D-4S / Subaru FA20 (`EcuTek`):** Dedicated `DI/PI Split Ratio` tables per operating state (warm-up, idle, cruise, WOT) plus `DI End-of-Injection` / `SOI` timing tables and `HPFP Pressure Target`.
- **Standalone GDI / Dual-Stage ECUs (MoTeC M1 GPRP-DI, Syvecs S8/S12/GDi4, Emtron KV, ECUMaster EMU PRO + GDI Driver, Link G5):** Provide full `PFI/GDI Staging Ratio (RPM x Load)` tables, separate `EOI`/`SOI` timing maps, `HPFP Spill Valve PID + Cam Phase` calibration, and automatic rail-pressure-drop safety cuts.

## Calibration Procedure & Dependencies
1. **Verify PFI EOI (Single-Stage PFI):**
   - Baseline `EOI` at `~380-400 deg BTDC` firing at idle/low load (closed valve).
   - On a steady-state dyno at idle/light cruise, sweep `EOI` in `30-45 deg` steps while holding fixed VE/PW: the `EOI` angle producing the **richest measured lambda** (or smoothest vacuum/lowest HC) maximizes fuel delivery into the cylinder with minimum wall-film loss.
2. **Verify GDI SOI & Rail Pressure:**
   - Log `SOI`, `EOI` (calculated `SOI - PW_deg`), `P_rail_target`, `P_rail_actual`, and `HPFP Spill Duty` on every pull.
   - Ensure `EOI` finishes no later than `~120-160 deg BTDC` firing at high RPM WOT (never encroaching past `~80-90 deg BTDC` unless intentionally running stratified/split late pulse) and verify `P_rail_actual` tracks target within `+/-3-5%`.
3. **Dual PFI + GDI Calibration Sequence (Critical!):**
   - Lock `100% PFI` (where flow permits) and verify PFI injector data + VE match target lambda.
   - Lock `100% GDI` (within safe HPFP/window limits) and verify GDI injector data + VE match target lambda. Note: GDI will typically show `+2-5%` higher effective air charge (better charge cooling) and require slightly different wall-wetting compensation than PFI.
   - Enable smooth `PFI/GDI Split Ratio` transitions and verify zero lambda spikes or minimum-PW glitches across the blend zone.

## Failure Modes & Safety Limits
- **HPFP Rail Pressure Drop Under WOT (`P_rail_actual < P_rail_target` by `> 10-15%`):** Common when converting a stock GDI engine to E85 (`+38-43%` volume demand vs E10/E0) or higher boost. Causes sudden high-RPM lean-out -> immediate piston damage. Configure hard **Rail Pressure Deviation Safety Cut**.
- **GDI Injection Window Overrun (`EOI` Pushing Into Late Compression):** Liquid fuel hits the rising piston crown, creating heavy black smoke, cylinder washdown, misfire, and severe knock/LSPI. Reduce GDI share (shift to PFI), raise rail pressure within HPFP limits, or advance `SOI` cautiously (avoiding early IVO back-spray into intake port).
- **Early GDI `SOI` Bore Wash & LSPI:** Firing high-pressure GDI too early (`> 320-340 deg BTDC`) when the piston is near TDC blasts fuel straight onto the piston crown or across the open cylinder liner, diluting oil and triggering LSPI.
- **Intake Valve Carbon Deposits (GDI-Only Engines):** Without PFI fuel washing the intake valves, PCV oil mist bakes onto hot intake valves over `40-80k km`, choking swirl/tumble and causing cold-start misfires and VE loss.
