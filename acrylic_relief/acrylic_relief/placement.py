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
        z = seat_height_needed(plane, t, xy, lib.radius(1))
        seat = lib.nearest(z, 1)[0]
        rho[i] = lib.rho(seat)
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


# ------------------------------------------------------------------ seats
def _contact_plane(pins_xy, seats: list[Seat], lib: PinLibrary, cx, cy, t, start: Plane) -> Plane:
    plane = start
    for _ in range(30):
        pts = [np.r_[contact_point(plane, xy, lib.radius(s.tier)), s.z] for xy, s in zip(pins_xy, seats)]
        new = plane_through_bottom_points(pts, cx, cy, t)
        if abs(new.gx - plane.gx) + abs(new.gy - plane.gy) + abs(new.zc - plane.zc) < 1e-12:
            plane = new
            break
        plane = new
    return plane


def solve_seats(poly_xy: np.ndarray, desired: Plane, pins_xy: list[np.ndarray], cfg: Config,
                lib: PinLibrary, k: int = 3):
    """Return (plane, seats, info). Plane rests exactly on the chosen shoulders."""
    t = cfg.acrylic_t
    tmax = math.tan(math.radians(cfg.tilt_max_deg)) + 1e-9
    V = np.asarray(poly_xy, float)
    zd = desired.z(V[:, 0], V[:, 1])
    cx, cy = desired.cx, desired.cy

    def evaluate(plane: Plane):
        top = plane.z(V[:, 0], V[:, 1])
        # bottom-face vertices = top vertices - t*n  ->  z = top - t*cos(tilt)
        bot3 = top - t * plane.normal[2]
        viol = 0.0
        viol += max(0.0, plane.slope - tmax) * 100
        viol += max(0.0, cfg.h_min - float(bot3.min()))
        viol += max(0.0, float(top.max()) - cfg.h_max)
        cost = float(np.sqrt(np.mean((top - zd) ** 2)))
        return viol, cost

    if len(pins_xy) == 2:
        # flat mode: both shoulders equal, plate horizontal
        zt = float(np.mean(zd))
        best = None
        for s in lib.nearest(zt - t, 3):
            pl = Plane(cx, cy, s.z + t, 0.0, 0.0)
            v, c = evaluate(pl)
            if best is None or (v, c) < best[0]:
                best = ((v, c), pl, [s, s])
        (v, c), pl, seats = best
        return pl, seats, {"violation": v, "rms_to_art": c}

    plane = desired
    best = None
    for _outer in range(4):
        opts = []
        for xy in pins_xy:
            # candidate seats near the required shoulder height for each tier radius
            zs = []
            for s in lib.seats:
                zn = seat_height_needed(desired, t, xy, lib.radius(s.tier))
                zs.append((abs(s.z - zn), s))
            zs.sort(key=lambda a: a[0])
            opts.append([s for _, s in zs[:k]])
        for combo in itertools.product(*opts):
            pl = _contact_plane(pins_xy, list(combo), lib, cx, cy, t, plane)
            v, c = evaluate(pl)
            key = (round(v, 9), c)
            if best is None or key < best[0]:
                best = (key, pl, list(combo))
        if best[1] is plane:
            break
        plane = best[1]
    (v, c), pl, seats = best
    return pl, seats, {"violation": v, "rms_to_art": c}


def verify_seating(plane: Plane, pins_xy, seats, lib: PinLibrary, t: float) -> float:
    """Max |shoulder height - plate bottom at contact| (should be ~0)."""
    err = 0.0
    for xy, s in zip(pins_xy, seats):
        err = max(err, abs(seat_height_needed(plane, t, xy, lib.radius(s.tier)) - s.z))
    return err
