"""P0.2 / P0.3 / P0.4 / P0.5 / P0.7 - Tolerance Engine.

Everything here is ANALYTICAL with the tolerance profile in
config.tolerances. The defaults of that profile are ASSUMPTIONS; the
physical validation kit (kit.py) produces the measurement sheets that
replace them (calibrate). Nothing here is a physical verification.

Conventions (radial values unless stated):
  head radius     r_h  nominal, MMC = r_h + pin_d/2,   LMC = r_h - pin_d/2
  hole passage    rho  nominal, MMC = rho - hole_d/2 - taper/2 (narrowest),
                                LMC = rho + hole_d/2 + taper/2 (widest)
  seat radius     R    nominal, LMC = R - pin_d/2 (smallest shoulder)
  MMC fit  -> jam check (clearance >= 0 and the hole clears the root fillet)
  LMC fit  -> loose check (play, bearing, rib contact)

Independent hole oracle: point_in_hole() decides membership from the
plate frame alone (u, v inside the cut outline and -t <= w <= 0), i.e. from
the definition of a perpendicular laser cut - not from the ellipse formula.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

from .geometry import Plane
from .pins import PinLibrary, Seat


# ------------------------------------------------------------ hole oracle
def _ellipse_inside(uv, c, a, b, ang):
    d = np.asarray(uv, float) - np.asarray(c, float)
    ca, sa = math.cos(ang), math.sin(ang)
    x = d[..., 0] * ca + d[..., 1] * sa
    y = -d[..., 0] * sa + d[..., 1] * ca
    return (x / a) ** 2 + (y / b) ** 2


def point_in_hole(plane: Plane, t: float, hole: dict, P) -> np.ndarray:
    """True where world points P (n,3) are inside the hole volume (strictly
    within the plate slab). hole: dict from Design.holes_uv."""
    P = np.atleast_2d(np.asarray(P, float))
    P0, U, V, N = plane.frame()
    d = P - P0
    uv = np.column_stack([d @ U, d @ V])
    w = d @ N
    if hole.get("shape", "ellipse") == "ellipse":
        ins = _ellipse_inside(uv, hole["center"], hole["a"], hole["b"], hole["angle"]) <= 1.0
    else:
        ins = shapely.contains_xy(Polygon(hole["poly"]), uv[:, 0], uv[:, 1])
    return ins | (w > 0) | (w < -t)  # outside the slab = no material either


def in_slab(plane: Plane, t: float, P) -> np.ndarray:
    P = np.atleast_2d(np.asarray(P, float))
    P0, _, _, N = plane.frame()
    w = (P - P0) @ N
    return (w <= 0) & (w >= -t)


def wall_distance(plane: Plane, t: float, hole: dict, axis_xy, phi: float, z: float,
                  rmax: float = 15.0) -> float:
    """Horizontal distance from the pin axis, in direction phi at height z,
    to the first plate material (inf if the ray never meets the slab)."""
    a = np.asarray(axis_xy, float)
    d = np.array([math.cos(phi), math.sin(phi)])
    rs = np.linspace(0.0, rmax, 3001)
    P = np.column_stack([a[0] + rs * d[0], a[1] + rs * d[1], np.full_like(rs, z)])
    free = point_in_hole(plane, t, hole, P)
    bad = np.nonzero(~free)[0]
    if len(bad) == 0:
        return math.inf
    i = bad[0]
    if i == 0:
        return 0.0
    lo, hi = rs[i - 1], rs[i]
    for _ in range(40):
        m = 0.5 * (lo + hi)
        q = np.array([[a[0] + m * d[0], a[1] + m * d[1], z]])
        if point_in_hole(plane, t, hole, q)[0]:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def vertical_line_free(plane: Plane, t: float, hole: dict, xy: np.ndarray, n: int = 9) -> np.ndarray:
    """True where the vertical line through each xy (m,2) crosses the slab
    without meeting material (n samples from bottom to top face)."""
    xy = np.atleast_2d(np.asarray(xy, float))
    zb = plane.bottom_z(xy[:, 0], xy[:, 1], t)
    zt = plane.z(xy[:, 0], xy[:, 1])
    ok = np.ones(len(xy), bool)
    for f in np.linspace(1e-9, 1 - 1e-9, n):
        z = zb + f * (zt - zb)
        ok &= point_in_hole(plane, t, hole, np.column_stack([xy, z]))
    return ok


def passage_radius(plane: Plane, t: float, hole: dict, axis_xy, phis, rmax: float = 15.0) -> np.ndarray:
    """Per-azimuth radius of the see-through passage around the pin axis
    (bisection on the free-vertical-line test)."""
    a = np.asarray(axis_xy, float)
    phis = np.asarray(phis, float)
    d = np.column_stack([np.cos(phis), np.sin(phis)])
    lo, hi = np.zeros(len(phis)), np.full(len(phis), rmax)
    for _ in range(50):
        m = 0.5 * (lo + hi)
        free = vertical_line_free(plane, t, hole, a + m[:, None] * d)
        lo = np.where(free, m, lo)
        hi = np.where(free, hi, m)
    return lo


def cylinder_margin(plane: Plane, t: float, hole: dict, axis_xy, r: float, n_phi: int = 720,
                    **_ignored) -> tuple[float, np.ndarray]:
    """Min over azimuth of (passage radius - r): >= 0 means a vertical pin of
    radius r crosses the plate without touching. Also returns the per-azimuth
    margin (anisotropic play, P0.2)."""
    phis = np.linspace(0, 2 * math.pi, n_phi, endpoint=False)
    per = passage_radius(plane, t, hole, axis_xy, phis) - r
    return float(per.min()), per


# --------------------------------------------------------- position budget
def pos_error_pin(tp, z: float) -> float:
    """Worst radial position error of a pin axis at height z (base hole
    position + plug play + perpendicularity lever)."""
    return tp.base_hole_pos + tp.plug_play + z * math.tan(math.radians(tp.perpendicularity_deg))


def assign_roles(pins_xy) -> list[str]:
    """A and B are the ends of the longest side (best rotation lock), A the
    one closer to the triangle centroid; C the third pin."""
    P = [np.asarray(p, float) for p in pins_xy]
    n = len(P)
    if n == 1:
        return ["A"]
    if n == 2:
        return ["A", "B"]
    best = max(itertools.combinations(range(n), 2), key=lambda ij: np.linalg.norm(P[ij[0]] - P[ij[1]]))
    cen = np.mean(P, axis=0)
    i, j = best
    if np.linalg.norm(P[j] - cen) < np.linalg.norm(P[i] - cen):
        i, j = j, i
    roles = ["C"] * n
    roles[i], roles[j] = "A", "B"
    return roles


def _comb(vals, mode):
    vals = [abs(v) for v in vals]
    return sum(vals) if mode == "worst" else math.sqrt(sum(v * v for v in vals))


def hole_allowances(cfg, lib: PinLibrary, pins_xy, seats, heads, roles, mode: str | None = None) -> list[dict]:
    """Extra radial clearance / slot length per hole so that the plate can
    be placed on pins with position errors (no over-constraint, P0.7).
    mode "rss" (default, cfg.tolerances.stack) or "worst".
    Returned per pin: extra (added to rho; also the misalignment budget of
    the hole), slot_half (B: half length of the slot along AB), slot_dir."""
    tp = cfg.tolerances
    mode = mode or tp.stack
    hp = tp.hole_pos
    P = [np.asarray(p, float) for p in pins_xy]
    e = [pos_error_pin(tp, s.z + h / 2) for s, h in zip(seats, heads)]
    out = [{"extra": 0.0, "slot_half": 0.0, "slot_dir": None} for _ in P]
    if cfg.pins.locating == "uniform" or len(P) < 2 or "A" not in roles or "B" not in roles:
        for k in range(len(P)):
            out[k]["extra"] = _comb([e[k], hp], mode)
        return out
    a = roles.index("A")
    b = roles.index("B")
    LAB = float(np.linalg.norm(P[b] - P[a]))
    dirAB = (P[b] - P[a]) / max(LAB, 1e-9)
    out[b]["slot_half"] = _comb([e[a], e[b], hp, hp], mode)
    out[b]["slot_dir"] = dirAB
    for k, r in enumerate(roles):
        if r == "C":
            LAC = float(np.linalg.norm(P[k] - P[a]))
            rot = _comb([e[a], e[b], hp, hp], mode) * LAC / max(LAB, 1e-9)
            out[k]["extra"] = _comb([e[k], hp, e[a], hp, rot], mode)
    return out


def monte_carlo_assembly(cfg, lib: PinLibrary, pins_xy, seats, heads, roles, allowances,
                         n: int = 2000, seed: int = 1) -> float:
    """Fraction of random builds (pin/hole position + diameter errors drawn
    uniformly inside their tolerance) in which the plate can be put on its
    pins: A centred on its pin, rotated about A so that B lies on the slot
    axis, then B (along) and C must fit within their actual clearances."""
    tp = cfg.tolerances
    rng = np.random.default_rng(seed)
    P = np.array([np.asarray(p, float) for p in pins_xy])
    k = len(P)
    if k < 2 or "A" not in roles or "B" not in roles:
        return 1.0
    ez = np.array([pos_error_pin(tp, s.z + h / 2) for s, h in zip(seats, heads)])
    rh = np.array([lib.head_radius(s) for s in seats])
    rho = np.array([lib.rho(s, al["extra"]) for s, al in zip(seats, allowances)])
    a, b = roles.index("A"), roles.index("B")

    def disc(r, m):
        ang = rng.uniform(0, 2 * np.pi, m)
        rad = r * np.sqrt(rng.uniform(0, 1, m))
        return np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])

    ok = 0
    for _ in range(n):
        pin = P + np.vstack([disc(ez[i], 1) for i in range(k)])
        hole = P + disc(tp.hole_pos, k)
        rpin = rh + rng.uniform(-tp.pin_d / 2, tp.pin_d / 2, k)
        rhole = rho + rng.uniform(-tp.hole_d / 2 - tp.hole_taper / 2, tp.hole_d / 2, k)
        # rigid motion: hole A centre -> pin A, hole AB direction -> pin AB direction
        hv, pv = hole[b] - hole[a], pin[b] - pin[a]
        ang = math.atan2(pv[1], pv[0]) - math.atan2(hv[1], hv[0])
        Rm = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
        H = (hole - hole[a]) @ Rm.T + pin[a]
        good = rhole[a] >= rpin[a]
        along = abs(np.linalg.norm(pv) - np.linalg.norm(hv))
        good &= along <= allowances[b]["slot_half"] + (rhole[b] - rpin[b])
        good &= rhole[b] >= rpin[b]
        for i in range(k):
            if roles[i] == "C":
                good &= np.linalg.norm(H[i] - pin[i]) <= rhole[i] - rpin[i]
        ok += bool(good)
    return ok / n


# ------------------------------------------------------------- fit stack
def fit_stack(cfg, lib: PinLibrary, seat: Seat, head: float, tilt: float, rho: float,
              slot_half: float = 0.0, slot_cos: float = 0.0, extra: float = 0.0,
              plate_play: float | None = None) -> dict:
    """Nominal / MMC / LMC fit of one pin in one hole (radial, mm)."""
    tp, pc = cfg.tolerances, cfg.pins
    rh = lib.head_radius(seat)
    R = lib.seat_radius(seat)
    t = cfg.acrylic_t
    rh_mmc, rh_lmc = rh + tp.pin_d / 2, rh - tp.pin_d / 2
    rho_mmc = rho - tp.hole_d / 2 - tp.hole_taper / 2
    rho_lmc = rho + tp.hole_d / 2 + tp.hole_taper / 2
    rf = pc.seat_fillet
    Rc = R - rf + rf * math.sin(tilt)
    Rc_lmc = Rc - tp.pin_d / 2
    play_lmc = rho_lmc - rh_lmc
    slot_dh = slot_half * abs(slot_cos)
    out = {
        "nominal": {"clearance": rho - rh, "bearing": Rc - rho - slot_dh},
        "MMC": {"clearance": rho_mmc - rh_mmc, "root_fillet_clearance": rho_mmc - rh_mmc - pc.root_fillet},
        "LMC": {"clearance": play_lmc,
                # hole rim offset from the pin axis by its misalignment budget
                # (extra) + plate pushed downhill by the plate play (gravity)
                "bearing": Rc_lmc - rho_lmc - slot_dh - extra
                - (play_lmc if plate_play is None else plate_play)},
    }
    # head engagement / hiding with thickness tolerance and seat tolerance
    out["engagement_min"] = lib.engagement(seat, head - tp.shoulder_z, tilt)
    out["hidden_min"] = lib.hidden_margin(seat, head + tp.shoulder_z, tilt, t - tp.acrylic_t)
    # ribs (crush ribs on the head): radial interference vs passage
    if pc.retention == "ribs":
        r_rib = lib.head_radius(seat) + pc.hole_clearance + pc.rib_interference
        out["rib"] = {"r_rib_nominal": r_rib,
                      "interference_max": (r_rib + tp.pin_d / 2) - rho_mmc,
                      "interference_min_round": (r_rib - tp.pin_d / 2) - rho_lmc}
    jam = out["MMC"]["clearance"] < 0 or out["MMC"]["root_fillet_clearance"] < 0
    out["checks"] = {
        "no_jam_MMC": not jam,
        "bearing_LMC_ok": out["LMC"]["bearing"] >= pc.min_bearing - 1e-9,
        "engaged": out["engagement_min"] >= 0.0,
        "hidden": out["hidden_min"] >= 0.0,
    }
    if "rib" in out:
        out["checks"]["rib_not_overcrushed"] = out["rib"]["interference_max"] <= tp.rib_crush_max + 1e-9
    return out


def rib_contact_profile(des, p, pin, hole: dict, n_phi: int = 36) -> dict:
    """Per-azimuth rib interference and contact length for a pin in its
    real (ellipse / slot) hole, evaluated over the head length inside the
    slab (the pin can be pressed in at any rotation)."""
    lib, cfg = des.lib, des.cfg
    seat, head = pin.seat(lib), des.pin_head(pin)
    r_rib = lib.head_radius(seat) + cfg.pins.hole_clearance + cfg.pins.rib_interference
    z0, z1 = seat.z + 0.3, seat.z + head - cfg.pins.head_chamfer
    inter, length = [], []
    for phi in np.linspace(0, 2 * math.pi, n_phi, endpoint=False):
        best, ln = -math.inf, 0.0
        zs = np.linspace(z0, z1, 12)
        for z in zs:
            w = wall_distance(p.plane, des.t, hole, pin.xy, phi, z)
            if math.isfinite(w):
                i = r_rib - w
                best = max(best, i)
                if i > 0:
                    ln += (z1 - z0) / (len(zs) - 1)
        inter.append(best)
        length.append(ln)
    inter = np.array(inter)
    return {"interference_nominal_min": float(inter.min()), "interference_nominal_max": float(inter.max()),
            "contact_length_min": float(min(length)), "contact_length_max": float(max(length))}


# ------------------------------------------------- piece-level robustness
def seat_tilt_sensitivity(plane: Plane, pins_xy, dz: float, verts_xy) -> tuple[float, float]:
    """Max tilt change (deg) and max vertex height change (mm) when each of
    the 3 contact heights moves by +-dz (8 sign combinations)."""
    P = np.asarray(pins_xy, float)
    if len(P) < 3:
        return 0.0, dz
    A = np.column_stack([np.ones(3), P[:3, 0] - plane.cx, P[:3, 1] - plane.cy])
    n0 = plane.normal
    worst_t, worst_h = 0.0, 0.0
    V = np.asarray(verts_xy, float)
    for sg in itertools.product((-1, 1), repeat=3):
        d = np.linalg.solve(A, dz * np.array(sg))
        g = np.array([plane.gx + d[1], plane.gy + d[2]])
        n = np.array([-g[0], -g[1], 1.0]) / math.sqrt(1 + g @ g)
        worst_t = max(worst_t, math.degrees(math.acos(min(1.0, float(n @ n0)))))
        dh = d[0] + d[1] * (V[:, 0] - plane.cx) + d[2] * (V[:, 1] - plane.cy)
        worst_h = max(worst_h, float(np.max(np.abs(dh))))
    return worst_t, worst_h


def piece_tolerance(des, p, mc: bool = True) -> dict:
    """Robustness summary of one piece under the tolerance profile."""
    cfg, lib = des.cfg, des.lib
    tp = cfg.tolerances
    pins = des.own_pins(p)
    if not pins:
        return {}
    tilt = p.plane.tilt
    holes = {h["pin"]: h for h in des.holes_uv(p) if h["kind"] == "seat"}
    per_pin, issues = {}, []
    dh = p.plane.downhill()
    a_pin = next((q for q in pins if q.role == "A"), None)
    a_play = None
    if a_pin is not None:
        hA = holes[a_pin.id]
        a_play = fit_stack(cfg, lib, a_pin.seat(lib), des.pin_head(a_pin), tilt, hA["rho"])["LMC"]["clearance"]
    for q in pins:
        h = holes[q.id]
        seat = q.seat(lib)
        slot_cos = float(np.dot(h["slot_dir"], dh)) if h.get("slot_dir") is not None else 0.0
        fs = fit_stack(cfg, lib, seat, des.pin_head(q), tilt, h["rho"], h.get("slot_half", 0.0), slot_cos,
                       extra=h.get("extra", 0.0), plate_play=a_play)
        per_pin[q.id] = {"role": q.role, **_round(fs)}
        for k, ok in fs["checks"].items():
            if not ok:
                issues.append({"type": f"tolerance-{k}", "a": f"pin:{q.id}", "severity": "error",
                               "what": f"{k} fails under the tolerance profile ({tp.source})"})
    # play and drift of the whole plate --------------------------------
    xy = [q.xy for q in pins]
    T = des.top_vertices3d(p)
    roles = [q.role for q in pins]
    e = [pos_error_pin(tp, q.seat(lib).z) for q in pins]
    rib_zero_play = cfg.pins.retention == "ribs" and all(
        per_pin[q.id].get("rib", {}).get("interference_min_round", -1) >= 0
        for q in pins if q.role in ("A", "B", "U"))
    if "A" in roles and "B" in roles:
        a, b = roles.index("A"), roles.index("B")
        LAB = float(np.linalg.norm(xy[b] - xy[a]))
        ca = 0.0 if rib_zero_play else per_pin[pins[a].id]["LMC"]["clearance"]
        cb = 0.0 if rib_zero_play else per_pin[pins[b].id]["LMC"]["clearance"]
        rot_play = (ca + cb) / LAB
        Rmax = float(np.max(np.linalg.norm(T[:, :2] - xy[a], axis=1)))
        play = ca + rot_play * Rmax
        ea, eb = e[a] + tp.hole_pos, e[b] + tp.hole_pos
        drift_wc = ea + (ea + eb) / LAB * Rmax
        drift_rss = math.sqrt(ea ** 2 + ((ea ** 2 + eb ** 2) ** 0.5 / LAB * Rmax) ** 2)
    else:  # uniform scheme: the plate can move inside every clearance
        cs = [per_pin[q.id]["LMC"]["clearance"] for q in pins]
        L = min(np.linalg.norm(xy[i] - xy[j]) for i, j in itertools.combinations(range(len(xy)), 2))
        rot_play = 2 * min(cs) / L
        Rmax = float(np.max(np.linalg.norm(T[:, :2] - np.mean(xy, axis=0), axis=1)))
        play = min(cs) + rot_play * Rmax
        drift_wc = max(e) + tp.hole_pos
        drift_rss = math.sqrt(max(e) ** 2 + tp.hole_pos ** 2)
    span = max(np.linalg.norm(xy[i] - xy[j]) for i, j in itertools.combinations(range(len(xy)), 2)) \
        if len(xy) > 1 else 0.0
    dz = tp.shoulder_z + tp.base_flatness * min(1.0, span / max(cfg.canvas_w, cfg.canvas_h))
    tilt_err, h_err = seat_tilt_sensitivity(p.plane, xy, dz, T[:, :2])
    h_err += tp.acrylic_t / p.plane.cos
    seats_ = [q.seat(lib) for q in pins]
    heads_ = [des.pin_head(q) for q in pins]
    allow = [{"extra": holes[q.id].get("extra", 0.0), "slot_half": holes[q.id].get("slot_half", 0.0)}
             for q in pins]
    mc = monte_carlo_assembly(cfg, lib, xy, seats_, heads_, roles, allow, n=500) if mc else 1.0
    if mc < 0.99:
        issues.append({"type": "tolerance-assembly-mc", "a": f"piece:{p.id}", "value": mc, "severity": "warning",
                       "what": "Monte-Carlo: plate cannot be placed in >1% of random builds"})
    return {"pins": per_pin, "play_mm": round(play, 4), "rot_play_rad": round(rot_play, 5),
            "assembly_success_mc": round(mc, 4),
            "rib_zero_play": rib_zero_play,
            "drift_worst_mm": round(drift_wc, 4), "drift_rss_mm": round(drift_rss, 4),
            "uncertainty_mm": round(play + drift_rss, 4),
            "tilt_error_deg": round(tilt_err, 3), "height_error_mm": round(h_err, 3),
            "issues": issues}


def _round(d):
    if isinstance(d, dict):
        return {k: _round(v) for k, v in d.items()}
    if isinstance(d, float):
        return round(d, 4)
    return d


def design_tolerance(des) -> tuple[dict, list[dict]]:
    out, issues = {}, []
    for p in des.pieces.values():
        r = piece_tolerance(des, p)
        if not r:
            continue
        issues += r.pop("issues")
        out[p.label] = r
    tg = {"tilt_deg": 1.0, "height_mm": 0.3, "drift_mm": 0.2}
    if out:
        summ = {"max_tilt_error_deg": max(v["tilt_error_deg"] for v in out.values()),
                "max_height_error_mm": max(v["height_error_mm"] for v in out.values()),
                "max_drift_worst_mm": max(v["drift_worst_mm"] for v in out.values()),
                "max_drift_rss_mm": max(v["drift_rss_mm"] for v in out.values()),
                "max_play_mm": max(v["play_mm"] for v in out.values()),
                "physical_targets": tg,
                "profile_source": des.cfg.tolerances.source,
                "status": "analytical prediction from an ASSUMED tolerance profile - not measured"}
        summ["meets_targets_predicted"] = {
            "tilt": summ["max_tilt_error_deg"] <= tg["tilt_deg"],
            "height": summ["max_height_error_mm"] <= tg["height_mm"],
            "drift_rss": summ["max_drift_rss_mm"] <= tg["drift_mm"]}
        out = {"summary": summ, "pieces": out}
    return out, issues
