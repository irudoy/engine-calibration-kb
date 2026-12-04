#!/usr/bin/env python3
"""Zero-dependency engineering calculators grounded in engine-calibration-kb formulas.

Requires Python 3.11+ standard library only. Every equation matches the canonical
definitions in bootstrap/02-formulas-quickref.md and the corresponding KB topics.
"""

from __future__ import annotations

import math
from typing import Any

# Physical constants (SI / automotive standard)
R_AIR = 287.05  # J / (kg * K)
GAMMA_AIR = 1.4
RHO_AIR_0_G_L = 1.2929  # Dry air density at 0 C, 1013.25 mbar (Bosch rl reference)

# Reference fuel properties (matching bootstrap/02-formulas-quickref.md & ethanol topic)
FUEL_E0 = {
    "afr_stoich": 14.7,
    "rho_g_cc": 0.745,
    "lhv_mj_kg": 43.4,
    "latent_kj_kg": 350.0,
}
FUEL_E100 = {
    "afr_stoich": 9.0,
    "rho_g_cc": 0.789,
    "lhv_mj_kg": 26.8,
    "latent_kj_kg": 840.0,
}


def _pos(value: float, name: str) -> float:
    val = float(value)
    if not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"{name} must be > 0 (got {value})")
    return val


def _nonneg(value: float, name: str) -> float:
    val = float(value)
    if not math.isfinite(val) or val < 0.0:
        raise ValueError(f"{name} must be >= 0 (got {value})")
    return val


def _unit_interval(value: float, name: str, allow_zero: bool = True, allow_one: bool = True) -> float:
    val = float(value)
    lo_ok = val >= 0.0 if allow_zero else val > 0.0
    hi_ok = val <= 1.0 if allow_one else val < 1.0
    if not math.isfinite(val) or not (lo_ok and hi_ok):
        raise ValueError(f"{name} out of range [0, 1] (got {value})")
    return val


def calc_knock_freq(
    bore_mm: float,
    c_sound_m_s: float = 978.0,
) -> dict[str, Any]:
    """Draper cylinder acoustic knock resonance modes for a given bore diameter."""
    b_mm = _pos(bore_mm, "bore_mm")
    c_s = _pos(c_sound_m_s, "c_sound_m_s")

    # 1st circumferential mode eigenvalue alpha_1,0 = 1.8412
    f1_khz = (1.8412 * c_s) / (math.pi * b_mm)
    f1_low_khz = (1.8412 * 950.0) / (math.pi * b_mm)
    f1_high_khz = (1.8412 * 1050.0) / (math.pi * b_mm)

    modes = {
        "mode_1_circumferential_khz": round(f1_khz, 2),
        "mode_2_khz": round(f1_khz * 1.66, 2),
        "mode_3_khz": round(f1_khz * 2.08, 2),
        "mode_4_khz": round(f1_khz * 2.28, 2),
    }
    return {
        "calculator": "knock_freq",
        "topic_refs": ["knock_detonation_lspi_physics", "knock_detection_windowing_filtering"],
        "inputs": {"bore_mm": b_mm, "c_sound_m_s": c_s},
        "results": {
            **modes,
            "typical_mode_1_range_khz": [round(f1_low_khz, 2), round(f1_high_khz, 2)],
            "suggested_bandpass_khz": [round(f1_khz * 0.85, 2), round(f1_khz * 1.15, 2)],
            "min_nyquist_sample_khz": round(modes["mode_4_khz"] * 2.5, 1),
        },
        "notes": [
            "Draper formula f1 ~= 1.8412 * c_sound / (pi * B_mm) gives a starting bandpass target.",
            "Refine exact center frequency using FFT on logged knock-sensor audio across knock vs non-knock cycles.",
        ],
    }


def calc_injector(
    rated_cc_min: float,
    dp_rated_bar: float = 3.0,
    dp_actual_bar: float | None = None,
    rho_fuel_g_cc: float = 0.745,
    rpm: float | None = None,
    fuel_mg_stroke: float | None = None,
    dead_time_ms: float = 1.0,
    spw_adder_ms: float = 0.0,
    disp_l: float | None = None,
    cylinders: int | None = None,
    afr_stoich: float = 14.7,
) -> dict[str, Any]:
    """SI injector flow scaling (Bernoulli dP), pulse width, IDC, and Bosch KRKTE."""
    q_rated = _pos(rated_cc_min, "rated_cc_min")
    dp_ref = _pos(dp_rated_bar, "dp_rated_bar")
    dp_act = _pos(dp_ref if dp_actual_bar is None else dp_actual_bar, "dp_actual_bar")
    rho = _pos(rho_fuel_g_cc, "rho_fuel_g_cc")
    dt_ms = _nonneg(dead_time_ms, "dead_time_ms")
    spw_ms = float(spw_adder_ms)
    afr = _pos(afr_stoich, "afr_stoich")

    dp_scale = math.sqrt(dp_act / dp_ref)
    q_actual_cc_min = q_rated * dp_scale
    q_mass_g_s = (q_actual_cc_min * rho) / 60.0
    q_mass_mg_ms = q_mass_g_s  # 1 g/s == 1 mg/ms

    results: dict[str, Any] = {
        "dp_flow_multiplier": round(dp_scale, 4),
        "flow_actual_cc_min": round(q_actual_cc_min, 2),
        "flow_actual_lb_hr": round(q_actual_cc_min / 10.5, 2),
        "flow_mass_g_s": round(q_mass_g_s, 4),
        "flow_mass_mg_ms": round(q_mass_mg_ms, 4),
    }
    warnings: list[str] = []

    if fuel_mg_stroke is not None:
        m_fuel = _nonneg(fuel_mg_stroke, "fuel_mg_stroke")
        pw_eff = m_fuel / q_mass_mg_ms
        pw_total = pw_eff + dt_ms + spw_ms
        results["pw_eff_ms"] = round(pw_eff, 4)
        results["pw_total_ms"] = round(pw_total, 4)
        if pw_total < 1.8:
            warnings.append(
                f"Total PW {pw_total:.2f} ms is inside or near the ballistic short-pulsewidth region (< 1.8-2.0 ms)."
            )
        if rpm is not None:
            rpm_v = _pos(rpm, "rpm")
            t_cycle_ms = 120000.0 / rpm_v
            idc_pct = (pw_total / t_cycle_ms) * 100.0
            results["cycle_time_ms"] = round(t_cycle_ms, 3)
            results["idc_pct"] = round(idc_pct, 2)
            if idc_pct > 90.0:
                warnings.append(f"IDC {idc_pct:.1f}% exceeds 90% hard static ceiling (lean-out risk).")
            elif idc_pct > 85.0:
                warnings.append(f"IDC {idc_pct:.1f}% exceeds 85% recommended safety ceiling.")
    elif rpm is not None:
        rpm_v = _pos(rpm, "rpm")
        t_cycle_ms = 120000.0 / rpm_v
        max_pw_85 = max(0.0, t_cycle_ms * 0.85 - dt_ms - spw_ms)
        results["cycle_time_ms"] = round(t_cycle_ms, 3)
        results["max_fuel_mg_stroke_at_85_idc"] = round(max_pw_85 * q_mass_mg_ms, 2)

    if disp_l is not None and cylinders is not None:
        v_disp = _pos(disp_l, "disp_l")
        n_cyl = int(_pos(cylinders, "cylinders"))
        v_cyl_l = v_disp / n_cyl
        q_mass_g_ms = q_mass_g_s / 1000.0
        krkte_ms_pct = (RHO_AIR_0_G_L * v_cyl_l) / (100.0 * afr * q_mass_g_ms)
        results["v_cyl_l"] = round(v_cyl_l, 4)
        results["bosch_krkte_ms_per_pct"] = round(krkte_ms_pct, 5)

    return {
        "calculator": "injector",
        "topic_refs": ["injector_characterization_spw", "platform_bosch_motronic_and_edc"],
        "inputs": {
            "rated_cc_min": q_rated,
            "dp_rated_bar": dp_ref,
            "dp_actual_bar": dp_act,
            "rho_fuel_g_cc": rho,
            "rpm": rpm,
            "fuel_mg_stroke": fuel_mg_stroke,
            "dead_time_ms": dt_ms,
            "spw_adder_ms": spw_ms,
            "disp_l": disp_l,
            "cylinders": cylinders,
            "afr_stoich": afr,
        },
        "results": results,
        "warnings": warnings,
    }


def _blend_properties(e_pct: float) -> dict[str, float]:
    v_e = _unit_interval(e_pct / 100.0, "e_pct / 100")
    v_g = 1.0 - v_e
    rho = v_g * FUEL_E0["rho_g_cc"] + v_e * FUEL_E100["rho_g_cc"]
    w_e = (v_e * FUEL_E100["rho_g_cc"]) / rho
    w_g = 1.0 - w_e
    afr_stoich = w_g * FUEL_E0["afr_stoich"] + w_e * FUEL_E100["afr_stoich"]
    lhv = w_g * FUEL_E0["lhv_mj_kg"] + w_e * FUEL_E100["lhv_mj_kg"]
    latent = w_g * FUEL_E0["latent_kj_kg"] + w_e * FUEL_E100["latent_kj_kg"]
    return {
        "v_e": v_e,
        "w_e": w_e,
        "rho_g_cc": rho,
        "afr_stoich": afr_stoich,
        "lhv_mj_kg": lhv,
        "latent_kj_kg": latent,
    }


def calc_ethanol(
    e_pct: float,
    base_pct: float = 0.0,
    lambda_target: float = 1.0,
) -> dict[str, Any]:
    """Gasoline-ethanol blend stoichiometry, density, energy, and flow ratios."""
    lam = _pos(lambda_target, "lambda_target")
    target = _blend_properties(e_pct)
    base = _blend_properties(base_pct)

    mass_ratio = base["afr_stoich"] / target["afr_stoich"]
    vol_ratio = mass_ratio * (base["rho_g_cc"] / target["rho_g_cc"])
    fallback_lambda_mult = mass_ratio  # Running base calibration on target fuel -> leaner by mass_ratio

    warnings: list[str] = []
    if e_pct >= 50.0:
        warnings.append(
            "High-ethanol blend (>= E50) has low cold volatility below 10-15 C; increase cold cranking, ASE, and X-tau."
        )
    if mass_ratio > 1.25:
        warnings.append(
            f"Requires +{(vol_ratio - 1.0) * 100:.1f}% fuel volume vs E{base_pct:g}; verify injector IDC and pump/HPFP headroom."
        )

    return {
        "calculator": "ethanol",
        "topic_refs": ["ethanol_e85_flex_fuel_blending", "injector_characterization_spw"],
        "inputs": {
            "e_pct": float(e_pct),
            "base_pct": float(base_pct),
            "lambda_target": lam,
        },
        "results": {
            "ethanol_mass_pct": round(target["w_e"] * 100.0, 2),
            "afr_stoich": round(target["afr_stoich"], 3),
            "afr_at_target_lambda": round(target["afr_stoich"] * lam, 3),
            "density_g_cc": round(target["rho_g_cc"], 4),
            "lhv_mj_kg": round(target["lhv_mj_kg"], 2),
            "latent_heat_kj_kg": round(target["latent_kj_kg"], 1),
            "mass_flow_multiplier_vs_base": round(mass_ratio, 4),
            "mass_flow_delta_pct_vs_base": round((mass_ratio - 1.0) * 100.0, 2),
            "vol_flow_multiplier_vs_base": round(vol_ratio, 4),
            "vol_flow_delta_pct_vs_base": round((vol_ratio - 1.0) * 100.0, 2),
            "sensor_fault_fallback_lambda_multiplier": round(fallback_lambda_mult, 4),
        },
        "warnings": warnings,
    }


def calc_air_mass(
    cylinders: int,
    disp_l: float | None = None,
    map_kpa: float | None = None,
    ve: float = 0.9,
    iat_c: float = 30.0,
    ect_c: float | None = None,
    c_blend: float = 0.0,
    maf_g_s: float | None = None,
    rpm: float | None = None,
    afr_stoich: float = 14.7,
    lambda_target: float = 1.0,
) -> dict[str, Any]:
    """4-stroke cylinder air mass, MAF, g/rev load, Bosch rl%, and target fuel mass."""
    n_cyl = int(_pos(cylinders, "cylinders"))
    afr = _pos(afr_stoich, "afr_stoich")
    lam = _pos(lambda_target, "lambda_target")

    sd_mode = disp_l is not None and map_kpa is not None
    maf_mode = maf_g_s is not None and rpm is not None
    if not sd_mode and not maf_mode:
        raise ValueError("Provide either (disp_l and map_kpa) for Speed Density or (maf_g_s and rpm) for MAF mode.")

    results: dict[str, Any] = {}
    t_charge_k: float | None = None

    if sd_mode:
        v_disp = _pos(disp_l, "disp_l")  # type: ignore[arg-type]
        p_map_pa = _pos(map_kpa, "map_kpa") * 1000.0  # type: ignore[arg-type]
        ve_val = _pos(ve, "ve")
        t_iat_k = float(iat_c) + 273.15
        if ect_c is not None:
            blend = _unit_interval(c_blend, "c_blend")
            t_ect_k = float(ect_c) + 273.15
            t_charge_k = t_iat_k + blend * (t_ect_k - t_iat_k)
        else:
            t_charge_k = t_iat_k
        if t_charge_k <= 0.0:
            raise ValueError("Charge temperature must be > 0 K")

        v_cyl_m3 = (v_disp / 1000.0) / n_cyl
        m_air_kg = (p_map_pa * v_cyl_m3 * ve_val) / (R_AIR * t_charge_k)
        m_air_mg = m_air_kg * 1e6
        results["mode"] = "speed_density"
        results["t_charge_c"] = round(t_charge_k - 273.15, 2)
        results["t_charge_k"] = round(t_charge_k, 2)
        results["air_mass_mg_stroke"] = round(m_air_mg, 2)
        results["load_g_rev"] = round((m_air_mg / 1000.0) * (n_cyl / 2.0), 4)
        m_air_ref_mg = RHO_AIR_0_G_L * (v_disp / n_cyl) * 1000.0
        results["rel_load_rl_pct"] = round((m_air_mg / m_air_ref_mg) * 100.0, 2)
        if rpm is not None:
            rpm_v = _pos(rpm, "rpm")
            results["maf_g_s"] = round((m_air_mg / 1000.0) * rpm_v * n_cyl / 120.0, 2)
    else:
        maf_v = _pos(maf_g_s, "maf_g_s")  # type: ignore[arg-type]
        rpm_v = _pos(rpm, "rpm")  # type: ignore[arg-type]
        m_air_g = (maf_v * 120.0) / (rpm_v * n_cyl)
        m_air_mg = m_air_g * 1000.0
        results["mode"] = "maf"
        results["maf_g_s"] = round(maf_v, 2)
        results["air_mass_mg_stroke"] = round(m_air_mg, 2)
        results["load_g_rev"] = round((maf_v * 60.0) / rpm_v, 4)
        if disp_l is not None:
            v_disp = _pos(disp_l, "disp_l")
            m_air_ref_mg = RHO_AIR_0_G_L * (v_disp / n_cyl) * 1000.0
            results["rel_load_rl_pct"] = round((m_air_mg / m_air_ref_mg) * 100.0, 2)

    m_fuel_mg = results["air_mass_mg_stroke"] / (afr * lam)
    results["fuel_mass_mg_stroke"] = round(m_fuel_mg, 3)
    if "maf_g_s" in results:
        results["fuel_flow_total_g_s"] = round(results["maf_g_s"] / (afr * lam), 3)

    return {
        "calculator": "air_mass",
        "topic_refs": ["speed_density_ve_model", "maf_alpha_n_hybrid_load"],
        "inputs": {
            "cylinders": n_cyl,
            "disp_l": disp_l,
            "map_kpa": map_kpa,
            "ve": ve if sd_mode else None,
            "iat_c": iat_c if sd_mode else None,
            "ect_c": ect_c,
            "c_blend": c_blend if ect_c is not None else None,
            "maf_g_s": maf_g_s,
            "rpm": rpm,
            "afr_stoich": afr,
            "lambda_target": lam,
        },
        "results": results,
    }


def calc_turbo(
    map_kpa: float,
    baro_kpa: float = 101.325,
    dp_filter_kpa: float = 2.0,
    dp_ic_kpa: float = 5.0,
    dp_throttle_kpa: float = 0.0,
    t_in_c: float = 25.0,
    eta_comp: float = 0.72,
    eps_ic: float = 0.75,
    t_amb_c: float | None = None,
    maf_g_s: float | None = None,
) -> dict[str, Any]:
    """Turbocharger compressor PR, discharge temperature, intercooler outlet, and corrected flow."""
    p_map = _pos(map_kpa, "map_kpa")
    p_baro = _pos(baro_kpa, "baro_kpa")
    dp_f = _nonneg(dp_filter_kpa, "dp_filter_kpa")
    dp_ic = _nonneg(dp_ic_kpa, "dp_ic_kpa")
    dp_th = _nonneg(dp_throttle_kpa, "dp_throttle_kpa")
    eta = _unit_interval(eta_comp, "eta_comp", allow_zero=False, allow_one=True)
    eps = _unit_interval(eps_ic, "eps_ic", allow_zero=True, allow_one=True)

    p1_kpa = p_baro - dp_f
    if p1_kpa <= 0.0:
        raise ValueError("baro_kpa - dp_filter_kpa must be > 0")
    p2_kpa = p_map + dp_ic + dp_th
    pr = p2_kpa / p1_kpa

    t1_k = float(t_in_c) + 273.15
    t_amb_k = float(t_in_c if t_amb_c is None else t_amb_c) + 273.15
    if t1_k <= 0.0 or t_amb_k <= 0.0:
        raise ValueError("Temperatures must be > 0 K")

    exp = (GAMMA_AIR - 1.0) / GAMMA_AIR
    t2_isen_k = t1_k * (pr**exp)
    t2_k = t1_k * (1.0 + ((pr**exp) - 1.0) / eta)
    t_ic_out_k = t2_k - eps * (t2_k - t_amb_k)

    # Air density ratio at intake manifold vs ambient reference
    density_ratio = (p_map / p_baro) * (t_amb_k / t_ic_out_k)

    results: dict[str, Any] = {
        "p1_inlet_abs_kpa": round(p1_kpa, 2),
        "p2_comp_out_abs_kpa": round(p2_kpa, 2),
        "boost_gauge_kpa": round(p_map - p_baro, 2),
        "boost_gauge_bar": round((p_map - p_baro) / 100.0, 3),
        "pressure_ratio": round(pr, 3),
        "t_comp_out_isentropic_c": round(t2_isen_k - 273.15, 1),
        "t_comp_out_c": round(t2_k - 273.15, 1),
        "t_ic_out_c": round(t_ic_out_k - 273.15, 1),
        "ic_temp_drop_c": round(t2_k - t_ic_out_k, 1),
        "charge_density_ratio_vs_amb": round(density_ratio, 3),
    }

    if maf_g_s is not None:
        m_dot = _pos(maf_g_s, "maf_g_s")
        # SAE J1826 / standard compressor map reference: T_ref = 298.15 K (25 C), P_ref = 100.0 kPa
        m_dot_cor_g_s = m_dot * math.sqrt(t1_k / 298.15) / (p1_kpa / 100.0)
        comp_power_kw = (m_dot / 1000.0) * 1.005 * (t2_k - t1_k)
        results["maf_corrected_g_s"] = round(m_dot_cor_g_s, 2)
        results["maf_corrected_lb_min"] = round(m_dot_cor_g_s * 0.132277, 2)
        results["compressor_power_kw"] = round(comp_power_kw, 2)

    warnings: list[str] = []
    if pr > 3.2:
        warnings.append(f"High compressor PR ({pr:.2f}): verify turbo overspeed, surge, and EMP/MAP limits.")
    if (t2_k - 273.15) > 180.0:
        warnings.append(f"Compressor outlet temp {t2_k - 273.15:.1f} C is near aluminum wheel thermal ceiling (~180-200 C).")

    return {
        "calculator": "turbo",
        "topic_refs": ["turbo_compressor_turbine_maps", "bov_recirc_and_fi_thermal_protection"],
        "inputs": {
            "map_kpa": p_map,
            "baro_kpa": p_baro,
            "dp_filter_kpa": dp_f,
            "dp_ic_kpa": dp_ic,
            "dp_throttle_kpa": dp_th,
            "t_in_c": float(t_in_c),
            "eta_comp": eta,
            "eps_ic": eps,
            "t_amb_c": float(t_in_c if t_amb_c is None else t_amb_c),
            "maf_g_s": maf_g_s,
        },
        "results": results,
        "warnings": warnings,
    }


def calc_diesel_eoi(
    rpm: float,
    duration_us: float,
    soi_btdc: float,
    iq_mg: float | None = None,
    cylinders: int = 4,
    bsfc_g_kwh: float = 215.0,
    air_mg_stroke: float | None = None,
) -> dict[str, Any]:
    """Diesel injection duration in crank degrees, EOI [deg ATDC], smoke AFR, and power estimate."""
    rpm_v = _pos(rpm, "rpm")
    dur_us = _pos(duration_us, "duration_us")
    soi = float(soi_btdc)
    n_cyl = int(_pos(cylinders, "cylinders"))
    bsfc = _pos(bsfc_g_kwh, "bsfc_g_kwh")

    deg_per_ms = 0.006 * rpm_v
    dur_ms = dur_us / 1000.0
    dur_deg = dur_ms * deg_per_ms
    eoi_atdc = dur_deg - soi

    if eoi_atdc <= 22.0:
        eoi_status = "safe"
    elif eoi_atdc <= 26.0:
        eoi_status = "caution"
    else:
        eoi_status = "high_egt_soot_risk"

    results: dict[str, Any] = {
        "deg_per_ms": round(deg_per_ms, 3),
        "duration_ms": round(dur_ms, 4),
        "duration_deg": round(dur_deg, 2),
        "eoi_atdc_deg": round(eoi_atdc, 2),
        "eoi_status": eoi_status,
    }

    warnings: list[str] = []
    if eoi_atdc > 25.0:
        warnings.append(
            f"EOI {eoi_atdc:.1f} deg ATDC exceeds ~25 deg ATDC ceiling: high soot and pre-turbine EGT risk."
        )
    if soi > 26.0:
        warnings.append(
            f"SOI {soi:.1f} deg BTDC is very early: verify Peak Cylinder Pressure (PCP) margin."
        )

    if iq_mg is not None:
        iq = _pos(iq_mg, "iq_mg")
        fuel_g_s = (iq * rpm_v * n_cyl) / 120_000_000.0
        fuel_g_h = fuel_g_s * 3600.0
        est_power_kw = fuel_g_h / bsfc
        est_torque_nm = (est_power_kw * 9549.0) / rpm_v
        results["fuel_flow_total_g_s"] = round(fuel_g_s, 3)
        results["est_power_kw"] = round(est_power_kw, 1)
        results["est_torque_nm"] = round(est_torque_nm, 1)

        if air_mg_stroke is not None:
            air_mg = _pos(air_mg_stroke, "air_mg_stroke")
            afr = air_mg / iq
            lam = afr / 14.5
            results["afr"] = round(afr, 2)
            results["lambda"] = round(lam, 3)
            if lam < 1.15:
                warnings.append(
                    f"Diesel lambda {lam:.2f} (AFR {afr:.1f}) is below 1.15 smoke limit: expect black soot and rising EGT."
                )

    return {
        "calculator": "diesel_eoi",
        "topic_refs": ["diesel_soi_duration_eoi_calibration", "bosch_edc_torque_smoke_iq_chain"],
        "inputs": {
            "rpm": rpm_v,
            "duration_us": dur_us,
            "soi_btdc": soi,
            "iq_mg": iq_mg,
            "cylinders": n_cyl,
            "bsfc_g_kwh": bsfc,
            "air_mg_stroke": air_mg_stroke,
        },
        "results": results,
        "warnings": warnings,
    }


def calc_maf_scale(
    d_old_mm: float,
    d_new_mm: float,
    maf_old_g_s: float | None = None,
) -> dict[str, Any]:
    """Initial cross-sectional area-ratio MAF transfer scaling for housing diameter change."""
    d_old = _pos(d_old_mm, "d_old_mm")
    d_new = _pos(d_new_mm, "d_new_mm")

    area_ratio = (d_new / d_old) ** 2
    results: dict[str, Any] = {
        "diameter_ratio": round(d_new / d_old, 4),
        "area_multiplier": round(area_ratio, 4),
        "flow_delta_pct": round((area_ratio - 1.0) * 100.0, 2),
    }
    if maf_old_g_s is not None:
        m_old = _nonneg(maf_old_g_s, "maf_old_g_s")
        results["maf_new_est_g_s"] = round(m_old * area_ratio, 3)

    return {
        "calculator": "maf_scale",
        "topic_refs": ["maf_alpha_n_hybrid_load", "airflow_pressure_temp_sensors"],
        "inputs": {
            "d_old_mm": d_old,
            "d_new_mm": d_new,
            "maf_old_g_s": maf_old_g_s,
        },
        "results": results,
        "notes": [
            "Area-ratio scaling (D_new / D_old)^2 is a starting estimate only.",
            "Always verify and trim the MAF transfer curve cell-by-cell against wideband O2 after installation.",
        ],
    }


def calc_torque_power(
    rpm: float,
    torque_nm: float | None = None,
    power_kw: float | None = None,
    disp_l: float | None = None,
    fuel_g_s: float | None = None,
) -> dict[str, Any]:
    """Convert between torque, power (kW/hp), 4-stroke BMEP, and BSFC."""
    rpm_v = _pos(rpm, "rpm")
    if (torque_nm is None) == (power_kw is None):
        raise ValueError("Provide exactly one of torque_nm or power_kw.")

    if torque_nm is not None:
        t_nm = _pos(torque_nm, "torque_nm")
        p_kw = (t_nm * rpm_v) / 9549.2966
    else:
        p_kw = _pos(power_kw, "power_kw")  # type: ignore[arg-type]
        t_nm = (p_kw * 9549.2966) / rpm_v

    results: dict[str, Any] = {
        "rpm": rpm_v,
        "torque_nm": round(t_nm, 2),
        "torque_lbft": round(t_nm * 0.737562, 2),
        "power_kw": round(p_kw, 2),
        "power_hp_mech": round(p_kw * 1.341022, 2),
        "power_ps_metric": round(p_kw * 1.359622, 2),
    }

    if disp_l is not None:
        v_disp = _pos(disp_l, "disp_l")
        # 4-stroke: BMEP [bar] = 4 * pi * T [Nm] / (V_disp [L] * 100)
        bmep_bar = (4.0 * math.pi * t_nm) / (v_disp * 100.0)
        results["bmep_bar"] = round(bmep_bar, 2)
        results["specific_power_kw_per_l"] = round(p_kw / v_disp, 2)
        results["specific_torque_nm_per_l"] = round(t_nm / v_disp, 2)
        if bmep_bar < 9.0:
            regime = "part_load_or_low_bmep"
        elif bmep_bar <= 13.3:
            regime = "street_naturally_aspirated"
        elif bmep_bar <= 15.5:
            regime = "race_na_or_mild_boost"
        else:
            regime = "forced_induction"
        results["bmep_regime"] = regime

    if fuel_g_s is not None:
        f_g_s = _pos(fuel_g_s, "fuel_g_s")
        bsfc = (f_g_s * 3600.0) / p_kw
        results["bsfc_g_kwh"] = round(bsfc, 1)

    return {
        "calculator": "torque_power",
        "topic_refs": ["otto_atkinson_miller_cycles", "oem_torque_structure_coordination"],
        "inputs": {
            "rpm": rpm_v,
            "torque_nm": torque_nm,
            "power_kw": power_kw,
            "disp_l": disp_l,
            "fuel_g_s": fuel_g_s,
        },
        "results": results,
    }


CALCULATORS: dict[str, dict[str, Any]] = {
    "knock_freq": {
        "fn": calc_knock_freq,
        "summary": "Draper 1st-4th cylinder acoustic knock frequencies and suggested bandpass window from bore_mm.",
        "required": ["bore_mm"],
        "optional": ["c_sound_m_s"],
    },
    "injector": {
        "fn": calc_injector,
        "summary": "Bernoulli dP injector flow scaling, effective/total PW, IDC%, and Bosch KRKTE.",
        "required": ["rated_cc_min"],
        "optional": [
            "dp_rated_bar",
            "dp_actual_bar",
            "rho_fuel_g_cc",
            "rpm",
            "fuel_mg_stroke",
            "dead_time_ms",
            "spw_adder_ms",
            "disp_l",
            "cylinders",
            "afr_stoich",
        ],
    },
    "ethanol": {
        "fn": calc_ethanol,
        "summary": "Flex-fuel E0-E100 stoichiometry, density, LHV, latent heat, and mass/volume flow ratios.",
        "required": ["e_pct"],
        "optional": ["base_pct", "lambda_target"],
    },
    "air_mass": {
        "fn": calc_air_mass,
        "summary": "4-stroke cylinder air mass (mg/stroke), load (g/rev, rl%), MAF, and target fuel mass (SD or MAF).",
        "required": ["cylinders"],
        "optional": [
            "disp_l",
            "map_kpa",
            "ve",
            "iat_c",
            "ect_c",
            "c_blend",
            "maf_g_s",
            "rpm",
            "afr_stoich",
            "lambda_target",
        ],
    },
    "turbo": {
        "fn": calc_turbo,
        "summary": "Compressor pressure ratio, isentropic/actual outlet temp, intercooler outlet temp, and corrected MAF.",
        "required": ["map_kpa"],
        "optional": [
            "baro_kpa",
            "dp_filter_kpa",
            "dp_ic_kpa",
            "dp_throttle_kpa",
            "t_in_c",
            "eta_comp",
            "eps_ic",
            "t_amb_c",
            "maf_g_s",
        ],
    },
    "diesel_eoi": {
        "fn": calc_diesel_eoi,
        "summary": "Diesel injection duration [deg CA], EOI [deg ATDC], smoke AFR/lambda, and BSFC power/torque sanity check.",
        "required": ["rpm", "duration_us", "soi_btdc"],
        "optional": ["iq_mg", "cylinders", "bsfc_g_kwh", "air_mg_stroke"],
    },
    "maf_scale": {
        "fn": calc_maf_scale,
        "summary": "Cross-sectional area-ratio starting estimate (D_new / D_old)^2 for MAF housing scaling.",
        "required": ["d_old_mm", "d_new_mm"],
        "optional": ["maf_old_g_s"],
    },
    "torque_power": {
        "fn": calc_torque_power,
        "summary": "Convert torque <-> power (kW/hp/PS), 4-stroke BMEP [bar], specific output, and BSFC.",
        "required": ["rpm"],
        "optional": ["torque_nm", "power_kw", "disp_l", "fuel_g_s"],
    },
}


def run_calculator(name: str, params: dict[str, Any]) -> dict[str, Any]:
    """Dispatch a named calculator with validated keyword arguments."""
    if name not in CALCULATORS:
        valid = ", ".join(sorted(CALCULATORS))
        raise KeyError(f"Unknown calculator '{name}'. Available: {valid}")
    spec = CALCULATORS[name]
    allowed = set(spec["required"]) | set(spec["optional"])
    unknown = sorted(k for k in params if k not in allowed)
    if unknown:
        raise ValueError(f"Unknown parameter(s) for '{name}': {', '.join(unknown)}")
    missing = [k for k in spec["required"] if k not in params or params[k] is None]
    if missing:
        raise ValueError(f"Missing required parameter(s) for '{name}': {', '.join(missing)}")
    cleaned = {k: v for k, v in params.items() if v is not None}
    return spec["fn"](**cleaned)


def format_calc_markdown(payload: dict[str, Any]) -> str:
    """Render a calculator result dictionary as clean ASCII Markdown."""
    lines = [f"# Calculator: `{payload['calculator']}`"]
    if payload.get("topic_refs"):
        refs = ", ".join(f"`{r}`" for r in payload["topic_refs"])
        lines.append(f"KB topics: {refs}")
    lines.append("\n## Results")
    for k, v in payload["results"].items():
        lines.append(f"- `{k}`: `{v}`")
    if payload.get("warnings"):
        lines.append("\n## Warnings")
        for w in payload["warnings"]:
            lines.append(f"- WARNING: {w}")
    if payload.get("notes"):
        lines.append("\n## Notes")
        for n in payload["notes"]:
            lines.append(f"- {n}")
    return "\n".join(lines)
