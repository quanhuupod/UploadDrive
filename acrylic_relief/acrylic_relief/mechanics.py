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


def e_star(E1, nu1, E2, nu2) -> float:
    return 1.0 / ((1 - nu1 ** 2) / E1 + (1 - nu2 ** 2) / E2)


def hertz_elliptic(F: float, R1: float, R2: float, Es: float) -> dict:
    """Hertz point contact of a body with principal radii R1, R2 (convex,
    the other body flat), R2 >= R1. Exact elliptical solution (Johnson,
    Contact Mechanics 1985, sec. 4.2):
        A = 1/(2 R2), B = 1/(2 R1),
        B/A = [(a/b)^2 E(e) - K(e)] / [K(e) - E(e)],   e^2 = 1 - (b/a)^2
        a^3 = 3 F (K - E) / (2 pi A Es e^2),  p0 = 3 F / (2 pi a b),
        delta = p0 b K(e) / Es
    (a along the R2 direction). Circular limit -> sphere formulas."""
    from scipy.optimize import brentq
    from scipy.special import ellipe, ellipk
    R1, R2 = min(R1, R2), max(R1, R2)
    A, B = 1.0 / (2 * R2), 1.0 / (2 * R1)
    if B / A < 1 + 1e-9:
        a = (3 * F * R1 / (4 * Es)) ** (1 / 3)
        return {"a_mm": a, "b_mm": a, "p0_mpa": 3 * F / (2 * math.pi * a * a), "delta_mm": a * a / R1,
                "e": 0.0, "load_n": F, "R1_mm": R1, "R2_mm": R2, "E_star_mpa": Es}

    def ratio(m):  # m = e^2
        K, E = ellipk(m), ellipe(m)
        return ((1.0 / (1 - m)) * E - K) / (K - E)
    m = brentq(lambda m: ratio(m) - B / A, 1e-12, 1 - 1e-14, xtol=1e-15)
    K, E = ellipk(m), ellipe(m)
    a = (3 * F * (K - E) / (2 * math.pi * A * Es * m)) ** (1 / 3)
    b = a * math.sqrt(1 - m)
    p0 = 3 * F / (2 * math.pi * a * b)
    return {"a_mm": a, "b_mm": b, "p0_mpa": p0, "delta_mm": p0 * b * K / Es, "e": math.sqrt(m),
            "load_n": F, "R1_mm": R1, "R2_mm": R2, "E_star_mpa": Es}


def hertz_line(q: float, R1: float, Es: float) -> dict:
    """Cylinder on flat, load per length q (N/mm): half width b, p0."""
    b = math.sqrt(4 * q * R1 / (math.pi * Es))
    return {"b_mm": b, "p0_mpa": 2 * q / (math.pi * b), "load_per_len_n_mm": q}


def shoulder_contact(F: float, R: float, rf: float, tilt: float, mc) -> dict:
    """R2 #19: plate on the shoulder fillet torus. Principal radii at the
    contact: R1 = rf (tube), R2 = Rc / sin(theta) with Rc = R - rf + rf sin(theta)
    (normal section along the parallel circle; Meusnier). A flat plate
    (theta < 0.5 deg) bears on the whole ring -> line contact on 2 pi Rc."""
    Es = e_star(mc.pin_E_mpa, mc.pin_nu, mc.acrylic_E_mpa, mc.acrylic_nu)
    Rc = R - rf + rf * math.sin(tilt)
    out = {"Rc_mm": Rc, "E_star_mpa": Es}
    if tilt < math.radians(0.5):
        out.update(mode="ring (line)", **hertz_line(F / (2 * math.pi * Rc), rf, Es))
        out.update(a_mm=None, delta_mm=None, R1_mm=rf, R2_mm=None, load_n=F)
    else:
        out.update(mode="point (elliptical)", **hertz_elliptic(F, rf, Rc / math.sin(tilt), Es))
    # max tensile stress at the contact edge, circular-contact formula
    # (1 - 2 nu)/3 p0 used as an ESTIMATE for the ellipse (acrylic side)
    out["tensile_edge_est_mpa"] = (1 - 2 * mc.acrylic_nu) / 3 * out["p0_mpa"]
    return out


def hertz_torus_plane(F, r_tube, r_ring, tilt, E1, nu1, E2, nu2) -> dict:
    """Backward-compatible wrapper (v0.2 API). r_ring = R - rf (old
    convention); now uses the exact elliptical solution with R2 = Rc/sin."""
    class _M:
        pin_E_mpa, pin_nu, acrylic_E_mpa, acrylic_nu = E1, nu1, E2, nu2
    r = shoulder_contact(F, r_ring + r_tube, r_tube, tilt, _M)
    r["contact_radius_mm"] = r.get("a_mm") or r.get("b_mm")
    r["R_eq_mm"] = math.sqrt(r["R1_mm"] * (r["R2_mm"] or 1e9))
    return r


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


def wall_reactions(pins_xyz, com, W: float, shear_share) -> np.ndarray:
    """R2 #16: axial reactions N_i (along +Z, out of the wall; N > 0 pulls
    the plate TOWARDS the wall = retention must hold it; N < 0 = the plate
    presses on the shoulder) of a wall-hung plate (gravity -Y) on 3 pins.
    Shear S_i = share_i W (along +Y) acts at the pin load height z_i.
    Equilibrium of the plate:
        sum N_i = 0
        sum y_i N_i = -W z_com + sum z_i S_i          (moment about X)
        sum x_i N_i = 0                                (moment about Y)
    3 equations, 3 unknowns: statically determinate for given shear shares."""
    P = np.asarray(pins_xyz, float)
    S = W * np.asarray(shear_share, float)
    A = np.vstack([np.ones(len(P)), P[:, 1], P[:, 0]])
    rhs = np.array([0.0, -W * com[2] + float(np.sum(P[:, 2] * S)), 0.0])
    if len(P) == 3:
        return np.linalg.solve(A, rhs)
    return np.linalg.lstsq(A, rhs, rcond=None)[0]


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
           "method": "analytical", "measured": None, "pins": {},
           "allowable_status": "SCREENING threshold from ASSUMED data (yield x interlayer x creep / SF); "
                               "not a verified allowable: creep, stress relaxation, print orientation and "
                               "temperature are UNVALIDATED"}
    issues = []
    worst = 0.0
    zl = []
    for q in pins:
        z_load = float(p.plane.bottom_z(q.x, q.y, des.t)) + des.t / 2
        zl.append(z_load)
        one = pin_sections(des, q, W, z_load)            # uneven sharing: one pin carries all
        shared = pin_sections(des, q, W / n, z_load)     # even sharing
        peak = max(v["sigma_peak_mpa"] for k, v in one.items() if isinstance(v, dict))
        worst = max(worst, peak)
        res["pins"][q.id] = {"z_load_mm": round(z_load, 3), "single_pin": one, "shared": shared,
                             "sigma_peak_single_mpa": peak}
    # R2 #16: force + moment equilibrium for several shear distributions
    xyz = [(q.x, q.y, z) for q, z in zip(pins, zl)]
    cases = {"equal": [1.0 / n] * n}
    for k, q in enumerate(pins):
        cases[f"all_on_{q.id}"] = [1.0 if i == k else 0.0 for i in range(n)]
    reac = {}
    for name, share in cases.items():
        try:
            reac[name] = wall_reactions(xyz, com, W, share)
        except np.linalg.LinAlgError:
            continue
    pull = max((float(v.max()) for v in reac.values()), default=0.0)
    press = max((float(-v.min()) for v in reac.values()), default=0.0)
    res["wall_reactions_n"] = {k: [round(float(x), 5) for x in v] for k, v in reac.items()}
    res["pullout_needed_n"] = round(max(pull, 0.0), 5)
    res["pullout_method"] = "3x3 force/moment equilibrium, worst shear distribution (R2 #16)"
    res["pullout_available_n"] = None  # = rib retention, to be MEASURED (kit A6/B2)
    # contact mechanics (R2 #19) ---------------------------------------
    tilt = p.plane.tilt
    seat0 = pins[0].seat(lib)
    rf = max(cfg.pins.seat_fillet, 0.05)
    R = lib.seat_radius(seat0)
    c_press = shoulder_contact(mc.press_force_n / n, R, rf, tilt, mc)
    c_hang = shoulder_contact(max(press, W), R, rf, tilt, mc)
    res["shoulder_contact"] = {
        "press": _r(c_press), "wall_hung": _r(c_hang),
        "press_per_pin_n": round(mc.press_force_n / n, 3),
        "hertz_p0_press_mpa": round(c_press["p0_mpa"], 2),
        "hertz_p0_weight_mpa": round(c_hang["p0_mpa"], 3),
        "fillet_r_mm": rf,
        "acrylic_craze_limit_mpa": mc.acrylic_craze_mpa,
        "status": "UNRESOLVED mechanical blocker until measured (kit A6/B, contact marks, crazing)",
        "note": "p0 is COMPRESSIVE; it is not compared with the tensile crazing stress. The tensile "
                "edge stress is an estimate ((1-2nu)/3 p0, circular-contact formula)."}
    res["sigma_allowable_sustained_mpa"] = round(allow, 3)
    res["sigma_peak_single_pin_mpa"] = round(worst, 5)
    if worst > allow:
        issues.append({"type": "pin-stress", "a": f"piece:{p.id}", "value": worst, "limit": allow,
                       "severity": "error", "gate": "mechanical_screening",
                       "what": "peak bending stress (one pin carries the weight) above the screening threshold"})
    for nm, c in (("press", c_press), ("wall_hung", c_hang)):
        if c["tensile_edge_est_mpa"] > mc.acrylic_craze_mpa or c["p0_mpa"] > mc.pin_yield_mpa:
            issues.append({"type": "seat-contact-stress", "a": f"piece:{p.id}", "case": nm,
                           "value": round(c["p0_mpa"], 2), "tensile_est": round(c["tensile_edge_est_mpa"], 2),
                           "severity": "warning", "gate": "contact_mechanics",
                           "what": f"{nm}: Hertz p0 above the assumed PETG yield or tensile edge estimate above "
                                   "the assumed crazing stress (analytical; UNVALIDATED)"})
    return res, issues


def _r(d):
    return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in d.items()}


def base_mechanics(des) -> tuple[dict, list[dict]]:
    """R2 #21: whole base plate - total load, ligaments, hanging points,
    pull-out of the artwork and base deflection (analytical screening)."""
    cfg = des.cfg
    b, mc = cfg.base, cfg.mechanics
    from .baseplate import base_outline, keyhole_shape, pin_hole_d
    from shapely.geometry import Point
    W_art = sum(des.piece_mass_g(p) for p in des.pieces.values()) * G_ACC
    pin_vol = 0.0
    for q in des.pins.values():
        for z0, z1, r in des.lib.profile(q.seat(des.lib), b.thickness, des.pin_head(q)):
            pin_vol += math.pi * r * r * (z1 - z0)
    W_pins = pin_vol * 1.27e-3 * G_ACC  # PETG density assumed 1.27 g/cm^3
    outline = base_outline(des)
    W_base = outline.area * b.thickness * cfg.acrylic_density * G_ACC
    W = W_art + W_pins + W_base
    from .baseplate import base_hole_poly
    holes = [base_hole_poly(des, q) for q in des.pins.values()]
    kh = [keyhole_shape(des, k) for k in des.keyholes]
    lig = math.inf
    for i in range(len(holes)):
        for j in range(i + 1, len(holes)):
            lig = min(lig, holes[i].distance(holes[j]))
        for k in kh:
            lig = min(lig, holes[i].distance(k))
        lig = min(lig, outline.exterior.distance(holes[i]))
    # moment of the art about the wall: sum m g z_com
    M = sum(des.piece_mass_g(p) * G_ACC * float(des.piece_com(p)[2]) for p in des.pieces.values())
    nk = max(len(des.keyholes), 1)
    y_k = max((k.y for k in des.keyholes), default=cfg.canvas_h)
    lever = max(y_k - (-b.margin), 1.0)  # keyholes near the top, base bears on the wall at the bottom edge
    F_pull_screws = M / lever
    screw_shear = W / nk
    bearing = screw_shear / (b.keyhole_slot_w * b.thickness)
    # base as a beam between the keyhole line and the bottom edge, loaded by the
    # pull-out reaction (point load at mid-span, worst): delta = F L^3 / (48 E I)
    E = mc.acrylic_E_mpa
    I = (cfg.canvas_w + 2 * b.margin) * b.thickness ** 3 / 12
    defl = F_pull_screws * lever ** 3 / (48 * E * I)
    res = {"weight_total_n": round(W, 4), "weight_art_n": round(W_art, 4), "weight_pins_n": round(W_pins, 4),
           "weight_base_n": round(W_base, 4), "min_ligament_mm": round(lig, 3), "ligament_limit_mm": b.min_web,
           "art_moment_nmm": round(M, 3), "keyhole_pull_total_n": round(F_pull_screws, 4),
           "keyhole_shear_each_n": round(screw_shear, 4), "keyhole_bearing_mpa": round(bearing, 4),
           "base_deflection_mm": round(defl, 6), "method": "analytical screening (assumed materials)"}
    issues = []
    if lig < b.min_web:
        issues.append({"type": "base-ligament", "value": round(lig, 3), "limit": b.min_web, "severity": "error",
                       "gate": "mechanical_screening"})
    if not des.keyholes:
        issues.append({"type": "base-hanging", "severity": "warning", "gate": "mechanical_screening",
                       "what": "no keyholes: the hanging method is not modelled"})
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
                           "max_tensile_edge_press_est_mpa": round(max(v["shoulder_contact"]["press"]["tensile_edge_est_mpa"] for v in out.values()), 3),
                           "status": "analytical only - not measured"},
               "pieces": out}
    return out, issues
