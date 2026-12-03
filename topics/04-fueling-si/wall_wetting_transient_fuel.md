+++
id = "wall_wetting_transient_fuel"
title = "Transient Fueling & Wall-Wetting Fuel Film Models (Aquino X-tau / EAE)"
domain = "04-fueling-si"
kind = "model"
profiles = ["si", "hev", "alt-fuel", "motorsport"]
ecu_families = ["standalone", "bosch_motronic", "siemens_ms4x", "hitachi_nissan", "denso_subaru", "gm_vve", "ford_hdfx"]
keywords = ["wall wetting", "X-tau", "tau-X", "Aquino", "fuel film", "EAE", "acceleration enrichment", "tip-in", "tip-out", "asynchronous injection", "WE", "KFWK", "puddle model"]
sources = ["guzzella_onder_ice", "giryavets_engine_control", "injector_dynamics_library", "link_pclink_help", "maxxecu_webhelp", "bosch_funktionsrahmen"]
updated = "2026-12-03"
summary_l0 = "Models intake-port liquid fuel film deposition (X) and evaporation time constant (tau) plus asynchronous tip-in enrichment so rapid throttle transients avoid lean stumbles and rich overshoots."

[[edges]]
type = "depends_on"
target = "injector_characterization_spw"
note = "Dead-time and short-pulsewidth nonlinearity must be verified before tuning transient fuel film or asynchronous adders."

[[edges]]
type = "depends_on"
target = "speed_density_ve_model"
note = "Steady-state VE errors mimic transient lean/rich excursions and must be eliminated before tuning wall-wetting."

[[edges]]
type = "depends_on"
target = "steady_state_lambda_targeting"
note = "Clean steady-state target tracking across the load transition endpoints is required to isolate pure transient film error."

[[edges]]
type = "related_to"
target = "gdi_dual_injection_timing"
note = "Port injection exhibits strong intake-runner fuel films, whereas high-pressure GDI minimizes port wall-wetting but retains smaller in-cylinder piston/wall film dynamics."

[[edges]]
type = "causes_symptom"
target = "symptom_tip_in_lean_stumble"
note = "Insufficient film-deposition compensation (X) or missing async dTPS enrichment causes immediate tip-in lean stumble."

[[citations]]
source = "guzzella_onder_ice"
section = "Sec. 2.4.2: Wall-Wetting Dynamics (pp. 53-58)"
fact = "Port-injected fuel splits into a fraction (1 - X) entering the cylinder directly and a fraction X depositing into a wall film that evaporates with time constant tau: dm_f/dt = X*m_inj - m_f/tau."

[[citations]]
source = "injector_dynamics_library"
section = "X-Tau Transient Fueling Compensation (Dave Steck / Paul Yaw)"
fact = "Equilibrium wall-film mass increases steeply with manifold pressure (higher boiling point, lower evaporation rate) and decreases with port/coolant temperature, driving tip-in lean spikes when MAP rises rapidly."

[[citations]]
source = "link_pclink_help"
section = "Accel Fuel & Async Injection / Wall Wetting"
fact = "Asynchronous extra injection pulses triggered immediately by rapid dTPS/dt bridge the angular delay between throttle opening and the next scheduled sequential injection event."
+++

## L1: Core Invariants & Equations
- **Never Tune Transients Before Steady State Is Clean:** If steady-state lambda at `35 kPa` and `90 kPa` does not match target within `+/-2%`, transient adders will chase steady-state VE/MAF/injector errors.
- **Aquino First-Order Wall-Wetting (`tau-X`) Model:**
  - Film mass balance: `dm_film / dt = X * m_dot_inj - (1 / tau) * m_film`
  - Actual fuel entering cylinder: `m_dot_cyl = (1 - X) * m_dot_inj + (1 / tau) * m_film`
  - Steady-state equilibrium film mass: `m_film_eq = X * tau * m_dot_cyl`
  - **Inverted Feedforward Compensator (What the ECU Computes):** To force `m_dot_cyl` to equal desired `m_dot_des` instantaneously:
    `m_dot_inj = (m_dot_des - m_film / tau) / (1 - X)`
- **Physical Behavior of `X` (Deposition Fraction, `0.1-0.6+`) and `tau` (Evaporation Time Constant, `0.05-1.5+ s`):**
  - **Cold Engine (Low `ECT`):** Fuel vapor pressure is low -> `X` and `tau` are **very large** (`3-6x` hot values) -> cold tip-ins require massive transient enrichment to prevent stall/backfire.
  - **Rapid Tip-In (`MAP` jumps from `35 -> 95 kPa`):** Higher manifold pressure raises fuel boiling point and demands a much larger equilibrium puddle `m_film_eq`. Without extra fuel to build the new puddle, the cylinder suffers an immediate **lean spike** (hesitation, stumble, knock).
  - **Rapid Tip-Out (`MAP` drops from `95 -> 25 kPa`):** High vacuum flashes the large wall puddle rapidly into the cylinder -> causes a **rich overshoot** (`lambda < 0.80`) unless the ECU pulls fuel below steady-state calculation (negative transient trim / wall-film subtraction).
- **Why Both Physics Film (`X-tau`) AND Asynchronous `dTPS` Pulses Matter:** Even a perfect `X-tau` model updated once per cylinder cycle waits up to `180-720 deg CA` before the next scheduled injection; an **asynchronous tip-in pulse** triggered immediately by `dTPS/dt` prevents the 1-2 cycle lean hole on crisp throttle blips at low RPM.

## Physical Principle & Equations

### 1. Thermodynamics of the Intake Port Fuel Film
In port fuel injection (PFI), injectors spray onto the back of the closed intake valve and lower runner walls. Only a fraction `(1 - X)` atomizes and vaporizes immediately into the airstream; fraction `X` forms a liquid puddle.
- Evaporation rate `1 / tau` increases exponentially with intake valve/port temperature (`ECT`, modeled valve temp) and intake air velocity (`RPM`), and decreases with manifold absolute pressure (`MAP`).
- **Ethanol / E85 Effect:** Ethanol has a higher latent heat of vaporization (`840` vs `350 kJ/kg`) and single boiling point (`78 C`) lacking gasoline's light volatile fractions (`30-60 C` butane/pentane). At cold `ECT` (`< 20-40 C`), E85 wall-wetting `X` and `tau` are dramatically higher than gasoline; once fully hot (`ECT > 85 C`), E85 transient behavior becomes crisp again.
- **Injection Timing (EOI) Coupling:** Spraying onto a **closed hot intake valve** gives longer vaporization residence time (lower effective `X` when hot, better atomization), whereas spraying into an **open valve** at cold start or high load can reduce wall impact or alter transient puddle dynamics. Changing EOI shifts `X` and `tau`!

### 2. Two-Time-Constant Films (Fast + Slow Puddles)
Advanced OEM models (Bosch `WE` / `WK`, Ford, GM, MoTeC M1) sometimes separate a **fast film** (back of hot intake valve, `tau_fast ~= 0.05-0.2 s`) from a **slow film** (cooler aluminum runner walls, `tau_slow ~= 0.5-3.0 s`). In practice, single-film `X-tau` (or `Impact Factor + Decay Rate`) captures `~90%` of transient error when calibrated cleanly across `MAP`, `RPM`, and `ECT`.

### 3. Reading Wideband Logs During Transients (Transport Delay Trap!)
Exhaust gas takes **`100-400 ms`** at low RPM/load (and `30-80 ms` at high RPM) to travel from the exhaust valve to the wideband O2 sensor, plus sensor response time (`~50-100 ms`).
- Always time-align wideband `lambda` backward by the measured transport delay relative to `TPS`/`MAP` before judging whether a spike happened at the *start* of tip-in (needs more `X` / async `dTPS` enrichment) or *after* tip-in (too much decay / `tau` too long).
- **Classic Diagnostic Signature:**
  - *Immediate lean spike then steady on target:* `X` (or async enrichment) is too **low**.
  - *Immediate rich dip then lean hole:* Async pulse too big, but `tau` (sustain/decay) too **short**.
  - *Immediate lean spike followed by prolonged rich tail:* Steady-state VE too high at destination load, or `tau` too **long** while `X` is too low.
  - *Sharp rich spike on sudden throttle lift (tip-out):* Decel wall-film subtraction (`X-tau` negative term or decel enleanment) is insufficient.

## ECU Implementation Patterns
- **Physics Wall-Wetting (`X-tau` / `EAE` / Film Model):**
  - **Bosch Motronic (`WE` / `KFWK` / `KFBAKL`):** Full continuous wall-film mass observer (`m_film`) driven by modeled cylinder fuel, with `ECT`, `RPM`, and load-indexed deposition and evaporation maps; automatically handles both tip-in addition and tip-out subtraction.
  - **GM (`Transient Fuel: Impact Factor & Boiling Time`), Ford (`Transient Fuel Mass`), MoTeC M1 (`Fuel Film`), Emtron (`Wall Wetting`), MS3 (`EAE`), Link (`Accel Fuel` + `Async`):** Maintain live state variable `m_film` per cycle and output signed transient correction (`+` on tip-in, `-` on tip-out).
- **Empirical Derivative Enrichment (`dTPS/dt` + `dMAP/dt` Accel Enrichment):**
  - Simpler standalone strategy (MaxxECU, Speeduino, Link Traditional/Accel): triggers an additive fuel pulse proportional to `dTPS/dt` (deadband-gated to ignore noise) with `RPM` and `ECT` scaling and exponential `Decay` over `N` engine cycles. Effective for crisp tip-in, but requires explicit **Decel Enleanment** to prevent tip-out rich spikes.

## Calibration Procedure & Dependencies
1. Confirm steady-state VE/MAF matches target lambda within `+/-2%` at every steady RPM/MAP endpoint involved in the transient test, and confirm injector dead-time/SPW are accurate.
2. Disable closed-loop lambda (`STFT = 0`) during transient calibration so slow O2 feedback does not fight and mask true transient film behavior.
3. Log at **`>= 50-100 Hz`**: `RPM`, `TPS`, `dTPS`, `MAP`, `PW_eff`, `Accel/Film Fuel`, `Target Lambda`, `Measured Lambda`, `ECT`.
4. **Hot Engine First (`ECT = 85-95 C`):** Perform repeatable crisp throttle stabs (`e.g., 5% -> 35%`, `10% -> 70%`) from steady cruise in 2nd/3rd gear at `1500`, `2500`, `3500`, `4500 RPM`, plus quick throttle lifts (tip-out):
   - Set `dTPS` deadband just above sensor noise floor (`typically 15-30 %/s`).
   - Tune `X` / `Impact Factor` (and async pulse) until the initial lean excursion stays within `<= +0.03-0.05` lambda without rich bogging.
   - Tune `tau` / `Decay` until lambda returns smoothly to steady target with no secondary lean dip or rich tail.
   - Verify tip-out does not plunge excessively rich (`lambda < 0.80`) or stall returning to idle.
5. **Cold Engine Pass (`ECT = 10-60 C`):** Repeat light-to-moderate throttle tips during real cold warm-up and scale the `ECT Multiplier` on `X` and `tau` (typically `2.0-4.0x` at `20 C`, tapering to `1.0x` at `80 C`).

## Failure Modes & Safety Limits
- **Too Low `dTPS` Deadband (Noise Triggering):** Noisy TPS signal repeatedly triggers acceleration enrichment at steady cruise, causing wild rich oscillations and terrible fuel economy.
- **Over-Enriched Tip-In (Rich Bog / Plug Fouling):** Dumping excessive async fuel (`lambda < 0.70`) quenches flame kernels, causing a stumble that *reads lean on wideband O2* due to misfire! Always check whether a stumble is truly lean or rich-misfire by testing a small **reduction** in enrichment if adding fuel makes the stumble worse.
- **Tip-In Knock Under Turbo Spool:** Insufficient wall-wetting enrichment during rapid boost onset creates a `200-500 ms` lean window (`lambda > 0.95-1.05` under rising MAP), triggering severe transient detonation right as boost arrives.
