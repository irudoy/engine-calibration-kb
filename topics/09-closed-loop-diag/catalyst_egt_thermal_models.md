+++
id = "catalyst_egt_thermal_models"
title = "Exhaust Gas Temperature (EGT) and Three-Way Catalyst Thermal Models"
domain = "09-closed-loop-diag"
kind = "model"
profiles = ["si", "diesel", "hev", "alt-fuel", "motorsport"]
ecu_families = ["all"]
keywords = ["EGT model", "catalyst temperature", "three-way catalyst", "TWC", "OSC", "oxygen storage", "P0420", "component protection", "tabgm", "KFLBTS", "light-off", "thermal runaway"]
sources = ["bosch_funktionsrahmen", "bosch_gasoline_mgmt", "isermann_engine_control", "guzzella_onder_ice", "mxt_me7_med17_docs"]
updated = "2026-12-03"
summary_l0 = "Models steady-state and transient exhaust/catalyst temperatures from load, spark efficiency, and lambda for component protection enrichment, light-off control, and TWC diagnostics."

[[edges]]
type = "depends_on"
target = "lambda_o2_egt_knock_flex_sensors"
note = "Physical EGT probes (during dyno model validation) and pre/post-cat O2 sensors anchor thermal and oxygen-storage models."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Fuel enrichment lowers exhaust enthalpy while stoichiometric control governs catalytic converter exothermic oxidation."

[[edges]]
type = "depends_on"
target = "mbt_vs_knock_limited_spark"
note = "Ignition retard relative to MBT (dSpark) is the single strongest driver of rising exhaust gas temperature."

[[edges]]
type = "affects"
target = "steady_state_lambda_targeting"
note = "Modeled or measured EGT exceeding thermal thresholds triggers mandatory component-protection fuel enrichment (KFLBTS)."

[[edges]]
type = "constrained_by"
target = "bov_recirc_and_fi_thermal_protection"
note = "Turbine inlet and catalyst substrate temperature ceilings impose hard upper limits on sustained boost and spark retard."

[[citations]]
source = "bosch_funktionsrahmen"
section = "ATRM / LAMBTS (Exhaust Gas & Catalyst Temperature Model, VAG MED9.1)"
fact = "Bosch Motronic estimates steady-state exhaust temperature from RPM/load base maps plus additive offsets for spark retard from MBT and lambda deviation, filtered through mass-flow-dependent first-order thermal inertia."

[[citations]]
source = "bosch_gasoline_mgmt"
section = "Catalytic Exhaust-Gas Treatment & OBD Catalyst Monitoring (OSC)"
fact = "Three-way catalysts achieve > 95% simultaneous conversion of CO, HC, and NOx only within a tight +/-0.005 lambda window above light-off (~300 C), monitored via post-cat O2 oxygen storage damping."

[[citations]]
source = "isermann_engine_control"
section = "Thermal Exhaust Modeling & Catalyst Protection"
fact = "Retarding ignition shifts heat release later into the expansion stroke, raising exhaust blowdown enthalpy sharply; raw misfired fuel combusting exothermically inside the catalyst can push substrate temps > 1100 C."
+++

## L1: Core Invariants & Equations
- **First-Order Dynamic EGT Model (Used in Virtually Every Modern OEM ECU):**
  `T_exh_ss = T_base(RPM, Load) + dT_spark(Spark_MBT - Spark_actual) + dT_lambda(lambda) + dT_iat`
  `dT_model / dt = (T_exh_ss - T_model) / tau_th(m_dot_exh)`
  where thermal time constant `tau_th` shrinks as exhaust mass flow rises (`~15-30 s` at cruise, `~3-6 s` at high-RPM WOT).
- **Three Dominant Physical Drivers of EGT:**
  1. **Spark Retard from MBT (`dSpark`):** Most potent lever (`+7 to +12 C` per `1 deg` of retard at WOT!).
  2. **Mixture Lambda (`lambda`):** Peak exhaust temperature occurs right near **`lambda ~= 0.98-1.02`**; enriching to `0.80` cuts EGT by **`~120-180 C`**, while leaning past `1.10` also lowers cylinder EGT (though unburned `O2` risks valve oxidation).
  3. **Misfire / Unburned Fuel Exotherm Inside the Catalyst:** A single dead cylinder dumping unburned fuel + `O2` onto a hot `600 C` platinum/rhodium substrate creates an internal catalytic furnace (`+300 to +600 C` rise -> **melts ceramic monolith in `< 30 seconds`**!). That is why flashing Check Engine Light (catalyst-damaging misfire) forces immediate **injector cut on the misfiring cylinder**!
- **Three-Way Catalyst (TWC) Thermal & Lambda Windows:**
  - **Light-off temperature:** `~280-320 C` (cold-start catalyst heating retards spark to `10 to 20 deg ATDC`, i.e., `-10 to -20 deg BTDC`, for `20-45 s` to hit light-off quickly).
  - **Normal efficient operating band:** `400-850 C` within `lambda = 0.995-1.005`.
  - **Thermal sintering / melt damage:** `> 900-950 C` sustained (ceramic); `> 1000-1050 C` (metallic sports cat).
- **Catalyst Oxygen Storage Capacity (`OSC`) Diagnosis (`P0420`/`P0430`):** A healthy TWC absorbs and releases `O2` as pre-cat lambda oscillates, holding the **post-cat narrowband O2** nearly flat (`~0.6-0.7 V`). As the catalyst degrades (or is removed), post-cat O2 begins oscillating in sync with pre-cat O2 -> triggers `P0420`.

## Physical Principle & Equations

### 1. Why Steady-State Dyno Pulls Hide Sustained Thermal Runaway
A quick 3rd-gear chassis-dyno pull lasts only **`5-8 seconds`**, barely `1-2` thermal time constants (`tau_th`) of the cast-iron manifold, turbine housing, and catalyst! Peak EGT on a 4th/5th-gear highway pull (`20-30 s`) or continuous road-course lap is routinely **`100-180 C` hotter** than a short 3rd-gear dyno pull!
- Never judge EGT safety solely from a 5-second dyno pull; always validate against physical or calibrated modeled EGT under sustained load.

### 2. Catalyst Heating vs Component Protection Trade-Off
- **Cold Start (`ECT < 40 C`, `T_cat < 300 C`):** ECU *intentionally* raises EGT via high idle + extreme spark retard (`10 to 20 deg ATDC`, i.e., `-10 to -20 deg BTDC`) + secondary air injection (or split GDI) to light off the catalyst rapidly.
- **High Load (`T_exh > 850-900 C`):** ECU switches to **Component Protection (`KFLBTS`)**, commanding rich lambda (`0.72-0.80`) and capping boost/load if temperature continues climbing.

## ECU Implementation Patterns
- **Bosch Motronic (`ATRM`, `tabgm`, `tcat`, `TABGSS`, `KFLBTS`, `KFFDLBTS`):** Tracks modeled temperature at exhaust manifold (`tabgm`), turbo inlet, and catalyst core (`tcat`) continuously; triggers `KFLBTS` enrichment when `tabgm > TABGSS` (`~850-920 C`), with extra enrichment when knock retard raises `dT_spark`.
- **Ford / GM / Hitachi / Denso (`Cat Over-Temp Protection` / `COT`):** Separate `COT` enrichment multiplier activates whenever modeled catalyst temp crosses threshold (`~870-920 C`).
- **Standalone ECUs (`MaxxECU`, `Link`, `MoTeC M1`, `Emtron`, `ECUMaster`):** Typically rely on real **Type-K EGT thermocouple(s)** over CAN (`EGT-to-CAN`), driving 3D `EGT Fuel Enrichment` and `EGT Boost/RPM Protection` directly without waiting for a thermal model.

## Calibration Procedure & Dependencies
1. Keep OEM `KFZWOP` (MBT spark) and `Load` models physically honest so the OEM EGT estimator (`tabgm`/`tcat`) remains accurate after tuning!
2. On modified turbo/exhaust setups, validate modeled EGT against a temporary real pre-turbine Type-K thermocouple during a sustained 4th-gear pull; adjust OEM `EGT base map` or `TABGSS` threshold if turbine/manifold hardware changed thermal response.
3. Never disable `COT` / `KFLBTS` component protection on a catalyst-equipped street or track vehicle! Instead, calibrate base WOT `Target Lambda` safely (`0.78-0.84`) so protection acts smoothly as a thermal ceiling rather than cutting in violently late.
4. For standalone track cars with real EGT probes: configure progressive fuel enrichment (`+3-8%` above `880-900 C`) followed by boost derate (`above 930-950 C`) and hard limp (`above 980 C`).

## Failure Modes & Safety Limits
- **Disabling Component Protection (`KFLBTS`/`COT`) While Raising Boost:** Running `lambda = 0.90-1.00` during long high-speed pulls melts catalytic converters into solid ceramic plugs, driving exhaust backpressure sky-high and shattering pistons/turbos.
- **Overrun Crackle / Burble Tunes on Catalyst Cars:** Igniting fuel inside the exhaust manifold during decel sends raw flame fronts straight into the catalyst core (`> 1100 C`), destroying OEM catalysts rapidly.
- **Misfire Without Cylinder Fuel Cut:** Leaving the injector firing on a cylinder with a dead ignition coil pumps raw fuel + `O2` directly into the hot catalyst, causing glowing-red exhaust fires within `30-60 seconds`.
