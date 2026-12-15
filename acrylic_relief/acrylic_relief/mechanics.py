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


def shoulder_contact(F: float, R: float, rf: float, tilt: float, mc, bearing: float | None = None) -> dict:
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
    out.update(contact_regime(out, Rc, rf, tilt, mc, bearing))
    return out


def contact_regime(c: dict, Rc: float, rf: float, tilt: float, mc, bearing: float | None = None) -> dict:
    """R3 #7: which contact model applies. Hertz needs a contact small
    compared with both principal radii, away from edges, and elastic.
      flat annular   : tilt < 0.5 deg (whole ring bears; line contact)
      near-flat      : the ellipse major semi-axis a is not small vs the
                       ring radius Rc (a > 0.25 Rc): the patch follows the
                       ring curvature -> elliptical Hertz NOT applicable
      outside Hertz  : a / R2 > 0.1 or b / R1 > 0.1 (contact not small)
      edge contact   : radial half-width b reaches the hole rim (bearing < b)
      elastic-plastic: p0 > 1.6 Y (yield onset under a Hertz contact), Y =
                       the lower of the assumed yield stresses
    The (1 - 2 nu)/3 p0 tensile value is an estimate, not a failure
    criterion. Every regime stays UNVALIDATED until measured."""
    regs = []
    a, b = c.get("a_mm"), c.get("b_mm")
    if tilt < math.radians(0.5):
        regs.append("flat annular (line)")
    else:
        if a is not None and a > 0.25 * Rc:
            regs.append("near-flat transition")
        if (a is not None and c.get("R2_mm") and a / c["R2_mm"] > 0.1) or (b is not None and b / rf > 0.1):
            regs.append("outside Hertz validity (contact not small vs radius)")
        if not regs:
            regs.append("local toroidal (elliptical Hertz)")
    if bearing is not None and b is not None and bearing < b:
        regs.append("edge contact (patch reaches the hole rim)")
    Y = min(mc.pin_yield_mpa, getattr(mc, "acrylic_yield_mpa", mc.pin_yield_mpa))
    if c["p0_mpa"] > 1.6 * Y:
        regs.append("elastic-plastic (p0 > 1.6 Y)")
    ok = regs in (["local toroidal (elliptical Hertz)"], ["flat annular (line)"])
    return {"regime": regs, "hertz_applicable": bool(ok)}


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


def allowable_short(cfg) -> float:
    """Short-term (assembly) screening value: no creep knock-down."""
    mc = cfg.mechanics
    return mc.pin_yield_mpa * mc.fdm_interlayer_factor / mc.safety_factor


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


def wall_reactions_full(pins_xyz, com, W: float, shear_share=None) -> dict:
    """R3 #11: full 6-equation equilibrium of a wall-hung plate (art frame:
    x horizontal, y up the wall, z out of the wall; gravity -y at com).
    Reactions F_i = (X_i, S_i, N_i) at the pin load points r_i = (x, y, z):
        sum X = 0                 sum S = W               sum N = 0
        sum (y N - z S) = -W z_com
        sum (z X - x N) = 0
        sum (x S - y X) =  W x_com
    9 unknowns, 6 equations: statically INDETERMINATE. Two closures:
      shear_share = None -> 'elastic': the in-plane (X, S) of a rigid plate
        on 3 identical isotropic springs (exact for equal pin stiffness),
        then N from the 3 remaining equations (determinate);
      shear_share given  -> S_i = share_i W, and (X, N) = the minimum-norm
        solution of the 5 remaining equations.
    Returns X, S, N and the equation residuals (must be ~0)."""
    P = np.asarray(pins_xyz, float)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    n = len(P)
    xc, yc, zc = (float(v) for v in com)
    if shear_share is None:
        # rigid plate, springs k: F_i = k (u + phi e_z x (r_i - c)), c = pin centroid
        cx, cy = x.mean(), y.mean()
        dx, dy = x - cx, y - cy
        Jr = float(np.sum(dx * dx + dy * dy))
        # sum F = n k u = (0, W); moment about c: k phi Jr = W (xc - cx)
        ux, uy = 0.0, W / n
        phi = W * (xc - cx) / Jr if Jr > 1e-12 else 0.0
        X = ux - phi * dy
        S = uy + phi * dx
        A = np.vstack([np.ones(n), y, -x])
        rhs = np.array([0.0, -W * zc + float(np.sum(z * S)), -float(np.sum(z * X))])
        N = np.linalg.lstsq(A, rhs, rcond=None)[0]
        case = "elastic (equal pin stiffness)"
    else:
        S = W * np.asarray(shear_share, float)
        Z0 = np.zeros(n)
        # unknowns [X (n), N (n)]
        A = np.vstack([np.concatenate([np.ones(n), Z0]),
                       np.concatenate([Z0, np.ones(n)]),
                       np.concatenate([Z0, y]),
                       np.concatenate([z, -x]),
                       np.concatenate([-y, Z0])])
        rhs = np.array([0.0, 0.0, -W * zc + float(np.sum(z * S)), 0.0, W * xc - float(np.sum(x * S))])
        sol = np.linalg.lstsq(A, rhs, rcond=None)[0]
        X, N = sol[:n], sol[n:]
        case = "prescribed shear shares, min-norm (X, N)"
    res = [float(np.sum(X)), float(np.sum(S) - W), float(np.sum(N)),
           float(np.sum(y * N - z * S) + W * zc), float(np.sum(z * X - x * N)),
           float(np.sum(x * S - y * X) - W * xc)]
    return {"X": X, "S": S, "N": N, "residuals": res, "case": case}


def wall_reactions_stiffness(pins_xyz, com, W: float, k_lat, k_ax) -> dict:
    """R4-07: rigid plate on per-pin springs (lateral k_lat_i in X and S,
    axial k_ax_i in N), 6 dof u = (ux, uy, uz, rx, ry, rz).  Pin displacement
    d_i = u_t + r x r_i, force F_i = diag(k_lat, k_lat, k_ax) d_i.  The 6x6
    system  sum F_i = (0, W, 0),  sum r_i x F_i = com x (0, W, 0)  gives the
    UNIQUE reactions for that stiffness set (compatibility + equilibrium).
    Different stiffness sets give different reactions: no set is a certified
    worst case (clearance, preload, friction and unilateral contact are not
    modelled - screening only).  Raises LinAlgError for a mechanism (e.g. two
    remaining pins: rotation about the line through them is unrestrained)."""
    P = np.asarray(pins_xyz, float)
    kl = np.asarray(k_lat, float)
    ka = np.asarray(k_ax, float)
    K6 = np.zeros((6, 6))
    for r, a, b in zip(P, kl, ka):
        Ki = np.diag([a, a, b])
        Rx = np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])
        B = np.hstack([np.eye(3), -Rx])          # d_i = B @ u
        K6 += B.T @ Ki @ B                        # virtual work: [F; M] = K6 u
    c = np.asarray(com, float)
    rhs = np.concatenate([[0.0, W, 0.0], np.cross(c, [0.0, W, 0.0])])
    # R5-14: decide from the ACTUAL stiffness matrix (rank / eigenvalues),
    # not from the number of pins. Units are mixed (N/mm, N mm/rad): scale to
    # unit diagonal before the rank test.
    dsc = 1.0 / np.sqrt(np.maximum(np.diag(K6), 1e-300))
    Ks = K6 * np.outer(dsc, dsc)
    ev, evec = np.linalg.eigh(Ks)
    rank = int(np.sum(ev > 1e-10 * max(ev.max(), 1e-300)))
    if rank < 6:
        null = evec[:, ev <= 1e-10 * max(ev.max(), 1e-300)]
        load_on_null = float(np.max(np.abs(null.T @ (rhs * dsc)))) / max(np.linalg.norm(rhs * dsc), 1e-300)
        err = np.linalg.LinAlgError(
            f"mechanism: stiffness matrix rank {rank}/6 (scaled eigenvalues {np.round(ev, 12).tolist()}); "
            f"load component on the null space {load_on_null:.3g} "
            + ("-> load NOT equilibrated" if load_on_null > 1e-9 else "-> load equilibrated, neutral mode"))
        err.rank, err.eigenvalues, err.load_on_null = rank, ev.tolist(), load_on_null
        raise err
    u = np.linalg.solve(K6, rhs)
    F = []
    for r, a, b in zip(P, kl, ka):
        d = u[:3] + np.cross(u[3:], r)
        F.append(np.array([a, a, b]) * d)
    F = np.array(F)
    X, S, N = F[:, 0], F[:, 1], F[:, 2]
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    xc, yc, zc = c
    res = [float(np.sum(X)), float(np.sum(S) - W), float(np.sum(N)),
           float(np.sum(y * N - z * S) + W * zc), float(np.sum(z * X - x * N)),
           float(np.sum(x * S - y * X) - W * xc)]
    return {"X": X, "S": S, "N": N, "residuals": res, "u": u, "case": "stiffness",
            "rank": rank, "scaled_eigenvalues": ev.tolist()}


def stiffness_cases(des, p, pins, zl) -> dict:
    """R4-07 screening stiffness sets (none is a certified worst case):
      equal          all pins equal (lateral = axial ratio from the mean pin)
      pin_geometry   lateral k from the stepped-cantilever deflection of each
                     pin at its own load height, axial E A / L of the post
      stiff_<id>     pin <id> 27x stiffer laterally and axially than the
                     others (uniform beams: k ~ 1/L^3, 10 vs 30 mm -> 27)
      soft_<id>      pin <id> 27x softer
      lost_<id>      pin <id> carries nothing (loss of contact): 2 pins"""
    mc = des.cfg.mechanics
    lib = des.lib
    kl, ka = [], []
    for q, z in zip(pins, zl):
        d1 = pin_sections(des, q, 1.0, z)["deflection_at_load_mm"]
        kl.append(1.0 / max(d1, 1e-9))
        A = math.pi * (2 * lib.seat_radius(q.seat(lib))) ** 2 / 4
        ka.append(mc.pin_E_mpa * A / max(q.seat(lib).z, 1.0))
    kl, ka = np.array(kl), np.array(ka)
    out = {"equal": (np.full(len(pins), kl.mean()), np.full(len(pins), ka.mean())),
           "pin_geometry": (kl, ka)}
    for k, q in enumerate(pins):
        m = np.ones(len(pins))
        m[k] = 27.0
        out[f"stiff_{q.id}"] = (kl.mean() * m, ka.mean() * m)
        out[f"soft_{q.id}"] = (kl.mean() / m, ka.mean() / m)
        z0 = np.ones(len(pins))
        z0[k] = 0.0
        out[f"lost_{q.id}"] = (kl * z0, ka * z0)
    return out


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
    # R3 #11: full 6-equation equilibrium for several closures (elastic,
    # equal shear, all shear on each pin); every case satisfies all six
    # equations (residuals reported). None of them is assumed to be THE
    # worst case: each quantity takes its max over the cases.
    xyz = [(q.x, q.y, z) for q, z in zip(pins, zl)]
    cases = {"elastic": None, "equal": [1.0 / n] * n}
    for k, q in enumerate(pins):
        cases[f"all_shear_on_{q.id}"] = [1.0 if i == k else 0.0 for i in range(n)]
    reac = {}
    for name, share in cases.items():
        try:
            reac[name] = wall_reactions_full(xyz, com, W, share)
        except np.linalg.LinAlgError:
            continue
    # R4-07: stiffness-based screening sets (unequal stiffness, one pin
    # lost). A lost pin leaving a mechanism is reported, not hidden.
    mechanisms = []
    for name, (kl, ka) in stiffness_cases(des, p, pins, zl).items():
        try:
            r_ = wall_reactions_stiffness(xyz, com, W, kl, ka)
            if max(abs(v) for v in r_["residuals"]) > 1e-6 * max(W, 1e-9) + 1e-9:
                raise np.linalg.LinAlgError("residual")
            reac["k_" + name] = r_
        except np.linalg.LinAlgError as ex:
            mechanisms.append({"case": name, "rank": getattr(ex, "rank", None),
                               "load_on_null_space": getattr(ex, "load_on_null", None),
                               "model": "point springs (no moment transmitted by a pin): a real pin with "
                                        "moment stiffness may not be a mechanism - UNVALIDATED (kit B13)"})
    res["stiffness_mechanisms"] = mechanisms
    res["reaction_cases_status"] = ("SCREENING cases (shear shares, equal / pin-geometry / 27x-ratio "
                                    "stiffness, loss of one pin); not a certified worst case: clearance, "
                                    "preload, friction, unilateral contact and creep are UNVALIDATED")
    if mechanisms:
        issues.append({"type": "support-loss-mechanism", "a": f"piece:{p.id}", "cases": mechanisms,
                       "severity": "warning", "gate": "mechanical_screening",
                       "what": "with one pin out of contact the remaining pins cannot hold the plate "
                               "statically (rotation about the line through them): retention must be proven "
                               "physically (kit B13)"})
    pull = max((float(np.max(v["N"])) for v in reac.values()), default=0.0)
    press = max((float(-np.min(v["N"])) for v in reac.values()), default=0.0)
    lat = max((float(np.max(np.hypot(v["X"], v["S"]))) for v in reac.values()), default=0.0)
    res["wall_reactions_n"] = {k: {"X": [round(float(a), 5) for a in v["X"]],
                                   "S": [round(float(a), 5) for a in v["S"]],
                                   "N": [round(float(a), 5) for a in v["N"]],
                                   "max_abs_residual": float(f"{max(abs(r) for r in v['residuals']):.3g}")}
                               for k, v in reac.items()}
    res["pullout_needed_n"] = round(max(pull, 0.0), 5)
    res["lateral_max_n"] = round(lat, 5)
    res["pullout_method"] = "6-equation equilibrium, max over elastic / shear-share closures (R3 #11)"
    # pin bending with the largest lateral reaction of each pin over the cases
    for k, q in enumerate(pins):
        Fk = max(float(np.hypot(v["X"][k], v["S"][k])) for v in reac.values()) if reac else W
        sec = pin_sections(des, q, Fk, zl[k])
        pk = max(v["sigma_peak_mpa"] for v in sec.values() if isinstance(v, dict))
        res["pins"][q.id]["equilibrium_lateral_n"] = round(Fk, 5)
        res["pins"][q.id]["sigma_peak_equilibrium_mpa"] = pk
        worst = max(worst, pk)
    res["pullout_available_n"] = None  # = rib retention, to be MEASURED (kit A6/B2)
    # contact mechanics (R2 #19) ---------------------------------------
    tilt = p.plane.tilt
    seat0 = pins[0].seat(lib)
    rf = max(cfg.pins.seat_fillet, 0.05)
    R = lib.seat_radius(seat0)
    brg = min((lib.bearing(q.seat(lib), tilt) for q in pins), default=None)
    c_press = shoulder_contact(mc.press_force_n / n, R, rf, tilt, mc, brg)
    c_hang = shoulder_contact(max(press, W), R, rf, tilt, mc, brg)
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
        if not c["hertz_applicable"]:
            issues.append({"type": "seat-contact-regime", "a": f"piece:{p.id}", "case": nm,
                           "regime": c["regime"], "severity": "warning", "gate": "contact_mechanics",
                           "what": f"{nm}: elastic Hertz not applicable ({', '.join(c['regime'])}); "
                                   "contact UNVALIDATED - needs kit B5/B6"})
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
