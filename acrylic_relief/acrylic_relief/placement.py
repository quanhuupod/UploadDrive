"""B2 - pin placement inside a piece and seat snapping (A <-> B co-design).

Placement: candidate axis points on a 1 mm grid inside the piece, far enough
from its edge for the (tilt-dependent) hole plus the acrylic web, far enough
from every other pin's flange and from keyhole screw heads. Among convex
hull candidates we pick the triple with the largest support triangle that
also contains the piece's centre of mass (statically stable when the art lies
flat during assembly).

Seat snapping: the art asks for a plane; the pin library only offers
discrete shoulder heights. For every pin the two or three nearest seats are
tried (3^3 combinations), the exact plane resting on those shoulders is
solved (fixed point on the contact geometry), and the combination closest to
the art plane that satisfies tilt and height limits wins. The plane is
therefore DEFINED by the pins - geometry is never "hoped" to fit them.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import shapely
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon

from .config import Config
from .geometry import Plane, plane_through_bottom_points
from .pins import PinLibrary, Seat, contact_point, seat_height_needed


def _tri_area(a, b, c):
    return 0.5 * abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _bary_min(p, a, b, c):
    T = np.array([[a[0] - c[0], b[0] - c[0]], [a[1] - c[1], b[1] - c[1]]])
    try:
        l1, l2 = np.linalg.solve(T, np.asarray(p) - c)
    except np.linalg.LinAlgError:
        return -1.0
    return min(l1, l2, 1 - l1 - l2)


def candidate_points(poly_xy: np.ndarray, plane: Plane, cfg: Config, lib: PinLibrary,
                     occupied: list[np.ndarray], keepouts: list[tuple[np.ndarray, float]],
                     inset_est: float, step: float = 1.0, extra_margin: float = 0.0) -> np.ndarray:
    poly = Polygon(poly_xy)
    minx, miny, maxx, maxy = poly.bounds
    xs = np.arange(minx + step / 2, maxx, step)
    ys = np.arange(miny + step / 2, maxy, step)
    if len(xs) == 0 or len(ys) == 0:
        return np.zeros((0, 2))
    G = np.array(np.meshgrid(xs, ys)).reshape(2, -1).T
    pts = shapely.points(G)
    inside = shapely.contains(poly, pts)
    G, pts = G[inside], pts[inside]
    if len(G) == 0:
        return G
    t = cfg.acrylic_t
    sin = plane.slope * plane.cos
    s = t * sin / 2
    # per-candidate seat tier estimate -> passage radius
    rho = np.empty(len(G))
    for i, xy in enumerate(G):
        z = seat_height_needed(plane, t, xy, lib.radius(min(1, len(lib.cfg.tier_diams) - 2)), lib.r_f)
        seat = lib.nearest(z, 1)[0]
        rho[i] = lib.rho(seat)
    # loose / slot holes are bigger than rho: budget the largest allowance
    rho = rho + hole_allowance_estimate(cfg, lib)
    need = rho + 2 * s + cfg.hole_edge_margin + inset_est + cfg.tolerance + extra_margin
    d_edge = shapely.distance(pts, poly.exterior)
    ok = d_edge >= need
    # base plate: hole must keep min_edge material to the plate border
    m = cfg.base.margin
    r_hole = (cfg.pins.plug_d + cfg.base.hole_fit) / 2
    if cfg.pins.key_angles:  # R3 #9: the peg holes (any rotation) must keep min_edge too
        r_hole = max(r_hole, cfg.pins.key_r + cfg.pins.key_peg_d / 2 + cfg.pins.key_clear)
    bedge = cfg.base.min_edge + r_hole + cfg.tolerance
    ok &= (G[:, 0] >= -m + bedge) & (G[:, 0] <= cfg.canvas_w + m - bedge)
    ok &= (G[:, 1] >= -m + bedge) & (G[:, 1] <= cfg.canvas_h + m - bedge)
    # flange of this pin must also stay under the piece? Not required (flange is
    # at base level, below everything) - only spacing to other pins matters.
    dmin = cfg.pins.flange_d + cfg.pin_pin_gap
    for q in occupied:
        ok &= np.linalg.norm(G - q, axis=1) >= dmin
    for c, r in keepouts:
        ok &= np.linalg.norm(G - c, axis=1) >= r + cfg.pins.flange_d / 2 + cfg.pin_pin_gap
    return G[ok]


def choose_pins(cands: np.ndarray, com_xy: np.ndarray, n: int, dmin: float) -> list[np.ndarray] | None:
    if len(cands) < n:
        return None
    if n == 2:
        best, bd = None, -1
        H = cands if len(cands) < 400 else cands[np.linspace(0, len(cands) - 1, 400).astype(int)]
        for a, b in itertools.combinations(range(len(H)), 2):
            d = np.linalg.norm(H[a] - H[b])
            if d > bd:
                best, bd = (H[a], H[b]), d
        return list(best) if bd >= dmin else None
    try:
        hull = ConvexHull(cands)
        H = cands[hull.vertices]
    except Exception:
        H = cands
    if len(H) > 48:
        H = H[np.linspace(0, len(H) - 1, 48).astype(int)]
    # include a few interior points so tiny/odd regions still have options
    if len(H) < 12 and len(cands) > len(H):
        extra = cands[np.linspace(0, len(cands) - 1, min(24, len(cands))).astype(int)]
        H = np.vstack([H, extra])
    best, bscore = None, -1.0
    for a, b, c in itertools.combinations(range(len(H)), 3):
        A, B, C = H[a], H[b], H[c]
        if min(np.linalg.norm(A - B), np.linalg.norm(B - C), np.linalg.norm(A - C)) < dmin:
            continue
        area = _tri_area(A, B, C)
        if area < 1e-6:
            continue
        lam = _bary_min(com_xy, A, B, C)
        score = area * (1.0 if lam >= 0.12 else 0.25 + max(lam, -0.5) * 0.5)
        if score > bscore:
            best, bscore = [A, B, C], score
    return best


def hole_allowance_estimate(cfg: Config, lib: PinLibrary) -> float:
    """Upper estimate of the extra hole radius of B/C holes (placement margin)."""
    from .tolerance import _comb, pos_error_pin
    tp = cfg.tolerances
    e = pos_error_pin(tp, lib.z_range[1] + max(lib.head_options()))
    if cfg.pins.locating == "uniform":
        return _comb([e, tp.hole_pos], tp.stack)
    rot = _comb([e, e, tp.hole_pos, tp.hole_pos], tp.stack) * 1.3
    return max(_comb([e, tp.hole_pos, e, tp.hole_pos, rot], tp.stack), _comb([e, e, tp.hole_pos, tp.hole_pos], tp.stack))


# ------------------------------------------------------------------ seats
def _contact_plane(pins_xy, seats: list[Seat], lib: PinLibrary, cx, cy, t, start: Plane) -> Plane:
    """Fixed-point solver (v0.1), kept as an independent ORACLE for the
    analytic solver: iterate contact points -> plane through them."""
    plane = start
    for _ in range(60):
        tilt = plane.tilt
        pts = [np.r_[contact_point(plane, xy, lib.contact_radius(s, tilt)), s.z + lib.contact_dz(tilt)]
               for xy, s in zip(pins_xy, seats)]
        new = plane_through_bottom_points(pts, cx, cy, t)
        if abs(new.gx - plane.gx) + abs(new.gy - plane.gy) + abs(new.zc - plane.zc) < 1e-13:
            plane = new
            break
        plane = new
    return plane


class DegenerateSupport(ValueError):
    pass


def slope_roots(A: float, B: float, C: float, tol: float = 1e-12) -> tuple[str, list[float]]:
    """All real roots q >= 0 of A q^2 + B q + C = 0 (R2 #4).
    Returns (status, roots): status in {"two", "double", "one", "linear",
    "none", "infinite"}. Degenerate leading coefficient -> linear case;
    A = B = C = 0 -> every q is a root (infinite)."""
    sc = max(abs(A), abs(B), abs(C), 1.0)
    a, b, c = A / sc, B / sc, C / sc
    if abs(a) < tol:
        if abs(b) < tol:
            return ("infinite", []) if abs(c) < tol else ("none", [])
        q = -c / b
        return ("linear", [q]) if q >= -tol else ("none", [])
    disc = b * b - 4 * a * c
    if disc < -tol:
        return "none", []
    if abs(disc) <= tol:
        q = -b / (2 * a)
        return ("double", [max(q, 0.0)]) if q >= -tol else ("none", [])
    sq = math.sqrt(disc)
    # numerically stable pair
    qa = (-b - math.copysign(sq, b)) / (2 * a)
    qb = c / (a * qa) if abs(qa) > 1e-300 else (-b + sq) / (2 * a)
    rs = sorted(q for q in (qa, qb) if q >= -tol)
    rs = [max(q, 0.0) for q in rs]
    return ("two" if len(rs) == 2 else ("one" if rs else "none")), rs


def analytic_contact_plane(pins_xy, h, R, t, cx, cy, r_f: float = 0.0, cond_max: float = 1e6,
                           min_height: float = 2.0, prefer_q: float | None = None,
                           return_all: bool = False):
    """P1.1 - closed-form three-support solution.

    Offset plane (r_f below the plate bottom) z = b' + g.x, q = |g|. Every
    contact lies on the torus core circle (R_eff = R - r_f, h_eff = h - r_f)
    on the downhill side:  b' + g.x_i - R_eff q = h_eff, i.e.
        M [b', gx, gy] = h_eff + R_eff q,     M = [1, x_i - cx, y_i - cy]
    -> [b', g] = u0 + v0 q, g = u + v q, and q = |g| (with q >= 0) gives
        (1 - |v|^2) q^2 - 2 (u.v) q - |u|^2 = 0.
    The plate top is a = b' + t_eff sqrt(1 + q^2) with t_eff = t + r_f.
    ONLY effective parameters are used (mixing raw h/R with t_eff shifts
    the plate by r_f (1 + q): 0.2933 mm at r_f = 0.2, 25 deg, test R2-G2).

    Every non-negative root is checked in the UNSQUARED equation
    q = |u + v q|; with return_all=True all valid planes are returned.
    Raises DegenerateSupport for near-collinear supports (numerical guard,
    on the scale-normalised matrix, R2 #28), for no valid root, and for the
    infinite case (|v| = 1, u = 0: the slope is undetermined)."""
    P = np.asarray(pins_xy, float)
    if len(P) != 3:
        raise DegenerateSupport("needs exactly 3 supports")
    d = [np.linalg.norm(P[i] - P[j]) for i, j in ((0, 1), (1, 2), (0, 2))]
    area2 = abs((P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[1, 1] - P[0, 1]) * (P[2, 0] - P[0, 0]))
    if area2 / max(d) < min_height:
        raise DegenerateSupport(f"near-collinear supports (min triangle height {area2 / max(d):.3f} mm)")
    # R2 #28: condition number of the scale-normalised system (centroid, unit size)
    c0 = P.mean(axis=0)
    L = max(float(np.max(np.linalg.norm(P - c0, axis=1))), 1e-9)
    Mn = np.column_stack([np.ones(3), (P[:, 0] - c0[0]) / L, (P[:, 1] - c0[1]) / L])
    cond = float(np.linalg.cond(Mn))
    if cond > cond_max:
        raise DegenerateSupport(f"ill-conditioned support matrix (normalised cond {cond:.3g})")
    M = np.column_stack([np.ones(3), P[:, 0] - cx, P[:, 1] - cy])
    hh = np.asarray(h, float) - r_f
    RR = np.asarray(R, float) - r_f
    Minv = np.linalg.inv(M)
    u0, v0 = Minv @ hh, Minv @ RR
    u, v = u0[1:], v0[1:]
    status, roots = slope_roots(1.0 - v @ v, -2.0 * (u @ v), -(u @ u))
    if status == "infinite":
        raise DegenerateSupport("slope undetermined (|v| = 1, u = 0)")
    sols = []
    for q in roots:
        g = u + v * q
        if abs(np.linalg.norm(g) - q) > 1e-7 * max(1.0, q):  # unsquared check
            continue
        b = u0[0] + v0[0] * q
        a = b + (t + r_f) * math.sqrt(1.0 + q * q)
        sols.append((q, Plane(cx, cy, float(a), float(g[0]), float(g[1]))))
    if not sols:
        raise DegenerateSupport("no real non-negative slope solution")
    if return_all:
        return [pl for _, pl in sols], status
    if prefer_q is not None:
        sols.sort(key=lambda s: abs(s[0] - prefer_q))
    return sols[0][1]


def effective_tilt_max(cfg: Config, lib: PinLibrary) -> float:
    """Degrees. Config limit, further limited (single style) by head
    engagement + hiding at the thinnest sheet (P0.5)."""
    lim = cfg.tilt_max_deg
    if lib.single:
        lim = min(lim, math.degrees(lib.max_tilt_for(cfg.acrylic_t - cfg.tolerances.acrylic_t)))
        lim = min(lim, worst_tilt_max(cfg, lib))
    return lim


def tilt_feasible_intervals(cfg, lib: PinLibrary, tilt_err_deg: float = 0.7) -> list[tuple[float, float]]:
    """R5-08: degrees. UNION of the exact worst-case head windows (catalogue
    reference tilt error) intersected with [0, requested / thin-sheet limit]
    - a per-piece PLANNING prefilter only. The final head of every pin is
    still checked with the piece's own certified tilt error
    (choose_head_worst, tolerance.worst_head); the product capability (25 deg,
    contiguous from 0) is reported separately by the tilt_capability gate."""
    lim = cfg.tilt_max_deg
    if not lib.single:
        return [(0.0, lim)]
    lim = min(lim, math.degrees(lib.max_tilt_for(cfg.acrylic_t - cfg.tolerances.acrylic_t)))
    key = (cfg.acrylic_t, lim, tilt_err_deg, id(cfg.tolerances), id(cfg.pins))
    cache = getattr(lib, "_tilt_union_cache", None)
    if cache is None:
        cache = lib._tilt_union_cache = {}
    if key in cache:
        return cache[key]
    from .worstcase import tilt_capability
    cap = tilt_capability(cfg, lib, cfg.acrylic_t, tilt_err_deg, worst=True)
    iv = sorted((max(0.0, w[0]), min(lim, w[1])) for w in cap["windows_deg"].values()
                if w is not None and w[0] <= lim)
    merged: list[list[float]] = []
    for a, b in iv:
        if merged and a <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    out = [(a, b) for a, b in merged if b >= a]
    cache[key] = out
    return out


def project_tilt_deg(deg: float, intervals, margin: float = 1e-3) -> float:
    """Nearest tilt (deg) inside the union of intervals (kept strictly inside
    by margin when projected); deg itself if already feasible."""
    if not intervals:
        return 0.0
    best = None
    for a, b in intervals:
        if a <= deg <= b:
            return deg
        x = min(max(deg, a + margin), max(a + margin, b - margin)) if b - a > 2 * margin else 0.5 * (a + b)
        if best is None or abs(x - deg) < abs(best - deg):
            best = x
    return best


def slope_distance(slope: float, intervals) -> float:
    """Distance (tan units) of a slope from the feasible tilt union."""
    if not intervals:
        return slope
    d = min((0.0 if math.tan(math.radians(a)) <= slope <= math.tan(math.radians(b)) + 1e-9 else
             min(abs(slope - math.tan(math.radians(a))), abs(slope - math.tan(math.radians(b)))))
            for a, b in intervals)
    return d


def plane_with_tilt(pl: Plane, deg: float) -> Plane:
    """Same centre, height and azimuth; slope set to tan(deg)."""
    s = pl.slope
    if s < 1e-12:
        return Plane(pl.cx, pl.cy, pl.zc, pl.gx, pl.gy)
    k = math.tan(math.radians(deg)) / s
    return Plane(pl.cx, pl.cy, pl.zc, pl.gx * k, pl.gy * k)


def worst_tilt_max(cfg, lib: PinLibrary, tilt_err_deg: float = 0.7, step: float = 0.05) -> float:
    """Degrees: end of the CONTIGUOUS worst-case feasible range from 0 (R3 #4),
    computed from the exact head windows (R4-02, bisection, no sampling),
    capped at the requested limit.  This is a derived CAPABILITY; it never
    replaces the requested requirement cfg.tilt_max_deg (see
    worstcase.tilt_capability and the tilt_capability release gate)."""
    from .worstcase import tilt_capability
    cap = tilt_capability(cfg, lib, cfg.acrylic_t, tilt_err_deg, worst=True)
    c = cap["contiguous_from_zero_deg"]
    return 0.0 if c is None else min(c, cfg.tilt_max_deg)


def choose_head_worst(cfg, lib: PinLibrary, plane: Plane, pins_xy, seats, t: float) -> list[float | None]:
    """R2 #5/#6: per pin, the shortest head whose usable engagement and
    hiding hold in the WORST case, including this plane's predicted worst
    tilt error (from the seat-height tolerances)."""
    from .worstcase import seat_dz_worst, tilt_height_error, worst_head

    class _Q:  # minimal pin stand-in for seat_dz_worst
        pass
    from .worstcase import tilt_error_fixed_point
    terr, _, _ = tilt_error_fixed_point(cfg, lib, plane, pins_xy, [s.z for s in seats],
                                        np.asarray(pins_xy, float))
    out = []
    for s in seats:
        pick = None
        for h in lib.head_options():
            w = worst_head(cfg, lib, s, h, plane.tilt, terr, t)
            if w["engaged_ok"] and w["hidden_ok"]:
                pick = h
                break
        out.append(pick)
    return out


def solve_seats(poly_xy: np.ndarray, desired: Plane, pins_xy: list[np.ndarray], cfg: Config,
                lib: PinLibrary, k: int = 3, levels=(3, 5, 7)):
    """Return (plane, seats, info). Plane rests exactly on the chosen shoulders.
    P1.2 adaptive snap: the k nearest seats per pin are tried for k = 3, then
    5, 7 while the best combination still violates a limit or the art error
    keeps improving by > 0.05 mm. info["heads"] has the head length per pin."""
    t = cfg.acrylic_t
    t_min = t - cfg.tolerances.acrylic_t
    tmax = math.tan(math.radians(effective_tilt_max(cfg, lib))) + 1e-9
    intervals = tilt_feasible_intervals(cfg, lib)
    V = np.asarray(poly_xy, float)
    zd = desired.z(V[:, 0], V[:, 1])
    cx, cy = desired.cx, desired.cy
    art_in = desired
    # R5-08: target = the art plane with its tilt projected onto the UNION of
    # the feasible head windows (an 18 deg art plane may use the 3.2 head);
    # if snapping around it cannot satisfy every limit, the contiguous-from-0
    # target is tried as well and the better (violation, art error) wins.
    # The art error is always measured against the plane given here (zd).
    targets = [plane_with_tilt(desired, project_tilt_deg(math.degrees(desired.tilt), intervals))]
    if desired.slope > tmax:
        targets.append(plane_with_tilt(desired, math.degrees(math.atan(tmax - 1e-6))))

    state = {"best": None}

    def heads_for(plane, seats):
        if not lib.single:
            return [lib.cfg.tip_len for _ in seats]
        if len(pins_xy) != 3:
            return [lib.choose_head(s, plane.tilt, t_min) for s in seats]
        return choose_head_worst(cfg, lib, plane, pins_xy, seats, t)

    def evaluate(plane: Plane, seats=None):
        top = plane.z(V[:, 0], V[:, 1])
        bot3 = top - t * plane.normal[2]
        viol = 0.0
        viol += slope_distance(plane.slope, intervals) * 100
        viol += max(0.0, cfg.h_min - float(bot3.min()))
        viol += max(0.0, float(top.max()) - cfg.h_max)
        cost = float(np.sqrt(np.mean((top - zd) ** 2)))
        cur = state["best"]
        if seats is not None and lib.single and (cur is None or (round(viol, 9), round(cost, 9)) < cur[0]):
            viol += sum(1.0 for h in heads_for(plane, seats) if h is None)
        return viol, cost

    if len(pins_xy) == 2:
        zt = float(np.mean(zd))
        best = None
        for s in lib.nearest(zt - t, 3):
            pl = Plane(cx, cy, s.z + t, 0.0, 0.0)
            v, c = evaluate(pl, [s, s])
            if best is None or (v, c) < best[0]:
                best = ((v, c), pl, [s, s])
        (v, c), pl, seats = best
        return pl, seats, {"violation": v, "rms_to_art": c, "heads": heads_for(pl, seats), "k_used": 3}

    best = None
    evaluated = 0
    k_used = levels[0]
    target_used = targets[0]
    for desired in targets:
        if best is not None and best[0][0] <= 1e-6:
            break
        best_before = best
        best, evaluated, k_used = _snap_search(desired, best, evaluated, k_used, pins_xy, lib, t, cx, cy,
                                               evaluate, levels, state)
        if best is not best_before:
            target_used = desired
    if best is None:
        raise DegenerateSupport("no valid support combination")
    (v, c), pl, seats = best
    return pl, seats, {"violation": v, "rms_to_art": c, "heads": heads_for(pl, seats), "k_used": k_used,
                       "combinations": evaluated, "art_tilt_in_deg": round(math.degrees(art_in.tilt), 4),
                       "target_tilt_deg": round(math.degrees(target_used.tilt), 4),
                       "feasible_tilt_union_deg": [list(map(lambda x: round(x, 4), iv)) for iv in intervals]}


def _snap_search(desired, best, evaluated, k_used, pins_xy, lib, t, cx, cy, evaluate, levels, state):
    for kk in levels:
        plane = desired
        for _outer in range(3):
            opts = []
            for xy in pins_xy:
                zs = []
                for s in lib.seats:
                    zn = seat_height_needed(plane, t, xy, lib.seat_radius(s), lib.r_f)
                    zs.append((abs(s.z - zn), s.z, s))
                zs.sort(key=lambda a: (a[0], a[1]))
                opts.append([s for _, _, s in zs[:kk]])
            improved = False
            for combo in itertools.product(*opts):
                try:
                    pl = analytic_contact_plane(pins_xy, [s.z for s in combo],
                                                [lib.seat_radius(s) for s in combo], t, cx, cy, lib.r_f,
                                                prefer_q=desired.slope)
                except DegenerateSupport:
                    continue
                evaluated += 1
                v, c = evaluate(pl, list(combo))
                key = (round(v, 9), round(c, 9))
                if best is None or key < best[0]:
                    best = (key, pl, list(combo))
                    state["best"] = best
                    k_used = kk
                    improved = True
            if not improved:
                break
            plane = best[1]
    return best, evaluated, k_used


def verify_seating(plane: Plane, pins_xy, seats, lib: PinLibrary, t: float) -> float:
    """Max |shoulder height - height needed by the plate| (should be ~0)."""
    err = 0.0
    for xy, s in zip(pins_xy, seats):
        err = max(err, abs(seat_height_needed(plane, t, xy, lib.seat_radius(s), lib.r_f) - s.z))
    return err
