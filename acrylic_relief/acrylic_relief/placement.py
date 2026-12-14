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
    bedge = cfg.base.min_edge + (cfg.pins.plug_d + cfg.base.hole_fit) / 2 + cfg.tolerance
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


def analytic_contact_plane(pins_xy, h, R, t, cx, cy, r_f: float = 0.0, cond_max: float = 1e6,
                           min_height: float = 2.0, prefer_q: float | None = None) -> Plane:
    """P1.1 - closed-form three-support solution.

    Bottom plane z = b + g.x, q = |g|. Contact of seat i (radius R_i, height
    h_i, sharp edge) on the downhill side:  b + g.x_i = h_i + R_i q.
    With M = [1, x_i - cx, y_i - cy]:  [b, g] = M^-1 (h + R q) = u0 + v0 q,
    g = u + v q, and q = |g| gives (1 - |v|^2) q^2 - 2 (u.v) q - |u|^2 = 0.
    A fillet r_f is handled exactly by solving for the plane offset r_f below
    the plate bottom, which passes through the torus core circles
    (R - r_f, h - r_f); the plate is then t + r_f above that offset plane.
    Raises DegenerateSupport for near-collinear supports."""
    P = np.asarray(pins_xy, float)
    if len(P) != 3:
        raise DegenerateSupport("needs exactly 3 supports")
    d = [np.linalg.norm(P[i] - P[j]) for i, j in ((0, 1), (1, 2), (0, 2))]
    area2 = abs((P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[1, 1] - P[0, 1]) * (P[2, 0] - P[0, 0]))
    if area2 / max(d) < min_height:
        raise DegenerateSupport(f"near-collinear supports (min triangle height {area2 / max(d):.3f} mm)")
    M = np.column_stack([np.ones(3), P[:, 0] - cx, P[:, 1] - cy])
    if np.linalg.cond(M) > cond_max:
        raise DegenerateSupport(f"ill-conditioned support matrix (cond {np.linalg.cond(M):.3g})")
    hh = np.asarray(h, float) - r_f
    RR = np.asarray(R, float) - r_f
    Minv = np.linalg.inv(M)
    u0, v0 = Minv @ hh, Minv @ RR
    u, v = u0[1:], v0[1:]
    A = 1.0 - v @ v
    B = -2.0 * (u @ v)
    C = -(u @ u)
    roots = []
    if abs(A) < 1e-12:
        if abs(B) > 1e-15:
            roots = [-C / B]
    else:
        disc = B * B - 4 * A * C
        if disc >= -1e-15:
            sq = math.sqrt(max(disc, 0.0))
            roots = [(-B + sq) / (2 * A), (-B - sq) / (2 * A)]
    roots = [q for q in roots if q >= -1e-12]
    if not roots:
        raise DegenerateSupport("no real non-negative slope solution")
    if prefer_q is not None:
        roots.sort(key=lambda q: abs(q - prefer_q))
    else:
        roots.sort()
    q = max(roots[0], 0.0)
    g = u + v * q
    b = u0[0] + v0[0] * q
    a = b + (t + r_f) * math.sqrt(1.0 + q * q)
    return Plane(cx, cy, float(a), float(g[0]), float(g[1]))


def effective_tilt_max(cfg: Config, lib: PinLibrary) -> float:
    """Degrees. Config limit, further limited (single style) by head
    engagement + hiding at the thinnest sheet (P0.5)."""
    lim = cfg.tilt_max_deg
    if lib.single:
        lim = min(lim, math.degrees(lib.max_tilt_for(cfg.acrylic_t - cfg.tolerances.acrylic_t)))
    return lim


def solve_seats(poly_xy: np.ndarray, desired: Plane, pins_xy: list[np.ndarray], cfg: Config,
                lib: PinLibrary, k: int = 3, levels=(3, 5, 7)):
    """Return (plane, seats, info). Plane rests exactly on the chosen shoulders.
    P1.2 adaptive snap: the k nearest seats per pin are tried for k = 3, then
    5, 7 while the best combination still violates a limit or the art error
    keeps improving by > 0.05 mm. info["heads"] has the head length per pin."""
    t = cfg.acrylic_t
    t_min = t - cfg.tolerances.acrylic_t
    tmax = math.tan(math.radians(effective_tilt_max(cfg, lib))) + 1e-9
    V = np.asarray(poly_xy, float)
    zd = desired.z(V[:, 0], V[:, 1])
    cx, cy = desired.cx, desired.cy

    def heads_for(plane, seats):
        return [lib.choose_head(s, plane.tilt, t_min) if lib.single else lib.cfg.tip_len for s in seats]

    def evaluate(plane: Plane, seats=None):
        top = plane.z(V[:, 0], V[:, 1])
        bot3 = top - t * plane.normal[2]
        viol = 0.0
        viol += max(0.0, plane.slope - tmax) * 100
        viol += max(0.0, cfg.h_min - float(bot3.min()))
        viol += max(0.0, float(top.max()) - cfg.h_max)
        if seats is not None and lib.single:
            viol += sum(1.0 for h in heads_for(plane, seats) if h is None)
        cost = float(np.sqrt(np.mean((top - zd) ** 2)))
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
                    k_used = kk
                    improved = True
            if not improved:
                break
            plane = best[1]
    if best is None:
        raise DegenerateSupport("no valid support combination")
    (v, c), pl, seats = best
    return pl, seats, {"violation": v, "rms_to_art": c, "heads": heads_for(pl, seats), "k_used": k_used,
                       "combinations": evaluated}


def verify_seating(plane: Plane, pins_xy, seats, lib: PinLibrary, t: float) -> float:
    """Max |shoulder height - height needed by the plate| (should be ~0)."""
    err = 0.0
    for xy, s in zip(pins_xy, seats):
        err = max(err, abs(seat_height_needed(plane, t, xy, lib.seat_radius(s), lib.r_f) - s.z))
    return err
