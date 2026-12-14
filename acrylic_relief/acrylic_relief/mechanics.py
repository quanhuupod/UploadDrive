"""P0.6 / P0.8 - analytical mechanics of pins and seats.

EVERY number here is ANALYTICAL (closed-form beam / Hertz theory with
literature or assumed material data from config.mechanics). None of it is a
measurement; FDM parts are anisotropic and creep, so the allowables are
deliberately knocked down and must be replaced by test results (kit B).

Units: N, mm, MPa (N/mm^2), g. Gravity: wall-hung panel, g along -Y.

Load cases per piece:
  W  = m g  (m in g -> W = m * 9.81e-3 N)
  wall-hung lateral: W carried in bearing by the heads at height z_load
      (plate mid-thickness at the pin). Uneven sharing: with clearance fits
      the first pin to touch can carry everything -> design case 1 pin = W.
  wall-hung pull-out: the weight acts at the COM, offset z_com from the base;
      moment W * z_com about the lowest pins is reacted by axial forces on the
      upper pins: F_ax = W * z_com / span_y (retention must exceed it).
  assembly: press force on the plate shared by its pins; contact stress on
      the shoulder fillet (Hertz, plate flat on a torus).
Sections checked (bending sigma = Kt M / Z, shear tau = 4V / 3A):
  head root (z_seat), post root (flange top, z = flange_t), plug at the base
  top (z = 0, slotted section if plug_slit), with a stepped-cantilever
  deflection at z_load.
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, box

G_ACC = 9.81e-3  # N per gram


def bending_stress_round(F: float, d: float, L: float) -> float:
    """Reviewer benchmark formula: sigma = 32 F L / (pi d^3)."""
    return 32.0 * F * L / (math.pi * d ** 3)


def section_props(d: float, slit_w: float = 0.0) -> dict:
    """Area and minimum elastic section modulus of a round section, or of a
    round section with a central through slit of width slit_w (numerical,
    both bending axes; the weaker one is returned)."""
    if slit_w <= 0:
        A = math.pi * d * d / 4
        I = math.pi * d ** 4 / 64
        return {"A": A, "I": I, "Z": I / (d / 2)}
    shape = Point(0, 0).buffer(d / 2, 256).difference(box(-d, -slit_w / 2, d, slit_w / 2))
    # integrate on a grid
    n = 600
    xs = np.linspace(-d / 2, d / 2, n)
    dx = xs[1] - xs[0]
    X, Y = np.meshgrid(xs, xs)
    inside = (X ** 2 + Y ** 2 <= (d / 2) ** 2) & (np.abs(Y) >= slit_w / 2)
    A = inside.sum() * dx * dx
    Ix = (Y[inside] ** 2).sum() * dx * dx
    Iy = (X[inside] ** 2).sum() * dx * dx
    Z = min(Ix / (d / 2), Iy / (d / 2))
    return {"A": float(A), "I": float(min(Ix, Iy)), "Z": float(Z), "area_check": shape.area}


def hertz_torus_plane(F: float, r_tube: float, r_ring: float, tilt: float, E1, nu1, E2, nu2) -> dict:
    """Max contact pressure of a flat plate on the shoulder fillet torus.
    Principal radii of the torus at the contact: r_tube (meridian) and
    r_ring / sin(tilt) (circumferential, -> inf when flat: line contact).
    Elliptical point contact via the equivalent radius sqrt(R1 R2); for a
    flat plate (tilt -> 0) the contact becomes a ring (pressure tends to the
    line-load value), so tilt is floored at 1 deg (conservative)."""
    Es = 1.0 / ((1 - nu1 ** 2) / E1 + (1 - nu2 ** 2) / E2)
    R1 = max(r_tube, 1e-3)
    R2 = r_ring / max(math.sin(tilt), math.sin(math.radians(1.0)))
    Re = math.sqrt(R1 * R2)
    a = (3 * F * Re / (4 * Es)) ** (1 / 3)
    p0 = 3 * F / (2 * math.pi * a * a)
    return {"p0_mpa": p0, "contact_radius_mm": a, "E_star_mpa": Es, "R_eq_mm": Re}


def pin_sections(des, q, F: float, z_load: float) -> dict:
    """Bending / shear at the critical sections of one pin under lateral F."""
    cfg, lib = des.cfg, des.lib
    pc, mc = cfg.pins, cfg.mechanics
    seat = q.seat(lib)
    head_d = 2 * lib.head_radius(seat)
    post_d = 2 * lib.seat_radius(seat)
    out = {}
    secs = [("head_root", seat.z, head_d, 0.0, 1.3),
            ("post_root", pc.flange_t, post_d, 0.0, 1.5),
            ("plug_at_base", 0.0, pc.plug_d, 0.8 if pc.plug_slit else 0.0, mc.stress_concentration)]
    for name, z, d, slit, kt in secs:
        arm = max(z_load - z, 0.0)
        sp = section_props(d, slit)
        M = F * arm
        out[name] = {"z": round(z, 3), "d": d, "slit_w": slit, "arm_mm": round(arm, 3),
                     "M_nmm": round(M, 5), "Kt": kt,
                     "sigma_nominal_mpa": round(M / sp["Z"], 5),
                     "sigma_peak_mpa": round(kt * M / sp["Z"], 5),
                     "tau_mpa": round(4 * F / (3 * sp["A"]), 5)}
    # stepped cantilever deflection at z_load (plug clamped at the base top)
    E = mc.pin_E_mpa
    zs = np.linspace(0, z_load, 400)
    EI = np.empty_like(zs)
    for i, z in enumerate(zs):
        d = pc.flange_d if z < pc.flange_t else (post_d if z < seat.z else head_d)
        EI[i] = E * math.pi * d ** 4 / 64
    curv = F * (z_load - zs) / EI
    slope = np.concatenate([[0], np.cumsum((curv[1:] + curv[:-1]) / 2 * np.diff(zs))])
    defl = float(np.trapezoid(slope, zs)) if hasattr(np, "trapezoid") else float(np.trapz(slope, zs))
    out["deflection_at_load_mm"] = round(defl, 6)
    return out


def allowable(cfg) -> float:
    mc = cfg.mechanics
    return mc.pin_yield_mpa * mc.fdm_interlayer_factor * mc.creep_factor / mc.safety_factor


def piece_mechanics(des, p) -> tuple[dict, list[dict]]:
    cfg, lib = des.cfg, des.lib
    mc = cfg.mechanics
    pins = des.own_pins(p)
    if not pins:
        return {}, []
    m = des.piece_mass_g(p)
    W = m * G_ACC
    com = des.piece_com(p)
    n = len(pins)
    allow = allowable(cfg)
    res = {"mass_g": round(m, 3), "weight_n": round(W, 6), "com_z_mm": round(float(com[2]), 3),
           "method": "analytical", "measured": None, "pins": {}}
    issues = []
    worst = 0.0
    for q in pins:
        z_load = float(p.plane.bottom_z(q.x, q.y, des.t)) + des.t / 2
        one = pin_sections(des, q, W, z_load)            # uneven sharing: one pin carries all
        shared = pin_sections(des, q, W / n, z_load)     # even sharing
        peak = max(v["sigma_peak_mpa"] for k, v in one.items() if isinstance(v, dict))
        worst = max(worst, peak)
        res["pins"][q.id] = {"z_load_mm": round(z_load, 3), "single_pin": one, "shared": shared,
                             "sigma_peak_single_mpa": peak}
    # pull-out: moment of W about the lowest pin row, reacted by the highest
    ys = np.array([q.y for q in pins])
    span = float(ys.max() - ys.min()) or 1e-3
    F_ax = W * float(com[2]) / span
    res["pullout_needed_n"] = round(F_ax, 5)
    res["pullout_available_n"] = None  # = rib retention, to be MEASURED (kit B)
    # assembly press + Hertz on the shoulder fillet
    tilt = p.plane.tilt
    Fp = mc.press_force_n / n
    seat0 = pins[0].seat(lib)
    rf = max(cfg.pins.seat_fillet, 0.05)
    hz = hertz_torus_plane(Fp, rf, lib.seat_radius(seat0) - rf, tilt, mc.pin_E_mpa, mc.pin_nu,
                           mc.acrylic_E_mpa, mc.acrylic_nu)
    hz_w = hertz_torus_plane(W, rf, lib.seat_radius(seat0) - rf, tilt, mc.pin_E_mpa, mc.pin_nu,
                             mc.acrylic_E_mpa, mc.acrylic_nu)
    res["shoulder_contact"] = {"press_per_pin_n": round(Fp, 3),
                               "hertz_p0_press_mpa": round(hz["p0_mpa"], 2),
                               "hertz_p0_weight_mpa": round(hz_w["p0_mpa"], 3),
                               "fillet_r_mm": rf,
                               "acrylic_craze_limit_mpa": mc.acrylic_craze_mpa,
                               "note": "short-term press contact may exceed PETG/PMMA local yield: the fillet "
                                       "flattens / the acrylic may craze. Needs kit-B test; do not press with "
                                       "more than the assumed force."}
    res["sigma_allowable_sustained_mpa"] = round(allow, 3)
    res["sigma_peak_single_pin_mpa"] = round(worst, 5)
    if worst > allow:
        issues.append({"type": "pin-stress", "a": f"piece:{p.id}", "value": worst, "limit": allow,
                       "severity": "error", "what": "peak bending stress (one pin carries the weight) above "
                       "the knocked-down sustained allowable"})
    if hz_w["p0_mpa"] > mc.acrylic_craze_mpa:
        issues.append({"type": "seat-contact-stress", "a": f"piece:{p.id}", "value": round(hz_w["p0_mpa"], 2),
                       "severity": "warning", "what": "sustained Hertz pressure on the fillet above the assumed "
                       "acrylic crazing stress (analytical; contact will yield/flatten)"})
    return res, issues


def design_mechanics(des) -> tuple[dict, list[dict]]:
    out, issues = {}, []
    for p in des.pieces.values():
        r, iss = piece_mechanics(des, p)
        if r:
            out[p.label] = r
            issues += iss
    if out:
        out = {"summary": {"max_sigma_peak_single_pin_mpa": max(v["sigma_peak_single_pin_mpa"] for v in out.values()),
                           "sigma_allowable_sustained_mpa": round(allowable(des.cfg), 3),
                           "max_pullout_needed_n": max(v["pullout_needed_n"] for v in out.values()),
                           "max_hertz_press_mpa": max(v["shoulder_contact"]["hertz_p0_press_mpa"] for v in out.values()),
                           "status": "analytical only - not measured"},
               "pieces": out}
    return out, issues
