"""Round-2 worst-case engine (R2 #3, #5, #6, #8-#13, #18, #27, E).

Everything here is a GUARANTEED (worst-case) bound for the tolerance box
of config.tolerances, which is itself ASSUMED until measured. RSS is not
used anywhere in this module.

1. Rigid-body pose envelope (R2 #9, #11, #12)
   A plate resting on its shoulders can move only in its own plane:
   translation a U + b V and rotation w about the plate normal N through o.
   The displacement of a plate point r is (linearised, |w| << 1)

       d(r) = a U + b V + w N x (r - o)        (exact error <= w^2 |r-o| / 2, added)

   Pin i (vertical) must stay inside the hole passage of its plate. With
   the pin position error e_i (|e_i| <= E_i: base hole + plug play + axis
   tilt lever, R2 #13) and the hole position error f_i (|f_i| <= hp):

       e_i - f_i - d_xy(r_i)  in  K_i = passage_i (LMC) eroded by r_head (LMC)

   so the set of plate poses reachable in SOME build is
       { x : d_xy(r_i) in K_i (+) disc(E_i + hp)  for all pins i },
   a convex polytope after replacing each convex set by its support
   half-planes (outer approximation = conservative). Its vertices are
   enumerated exactly (scipy HalfspaceIntersection); the maximum of the
   convex function |d(v)| over the polytope is attained at a vertex, so the
   in-plane envelope M = max over polytope vertices and plate vertices.
   Ribs (if their WORST-case interference is >= 0) centre A/B: K = {0}
   -- conditional on rib retention, which is UNVALIDATED (flagged).

2. Out-of-plane envelope Z: each contact height moves by dz_i (shoulder
   height, base flatness, fillet radius and post diameter tolerances through
   the exact seat-height formula); the plane change is linear in dz, so
   the 2^3 sign corners give the exact worst vertical vertex motion; plus
   the sheet-thickness tolerance on the top face, plus pin deflection under
   the wall-hung load (R2 #18).

3. Gap rule (R2 #11): nominal_gap >= residual_gap + closure, with
       closure = c_P(n) + c_Q(-n),  c_P(n) = M_P |n_par P| + Z_P |n . N_P|
   along the separating direction n of the nearest points (exact for convex
   outlines: the separating plane theorem); non-convex outlines use
   c_P = M_P + Z_P (direction-free). Two pieces moving 0.5 mm towards each
   other close 1.0 mm (sum, not hypot).

4. Bearing (R2 #3, #10): evaluated on the real hole contour: the pin axis
   can be anywhere in F = passage_LMC eroded by r_head_LMC; the fillet
   contact point is axis + Rc_min dh; bearing = min over F of the distance
   from the contact point to the void of the hole's BOTTOM outline (LMC) and
   to the plate's bottom outline edge. Negative = contact in the hole/void.

5. Head engagement / hiding (R2 #5, #6): usable engagement = e - chamfer,
   minimised over the corners of the box (head length, head and post
   diameter, fillet, chamfer, sheet thickness, tilt +- predicted tilt error).
   Both functions are monotone in every variable, so the corner minimum is
   the exact box minimum.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
from scipy.spatial import HalfspaceIntersection
from shapely.geometry import Point, Polygon

from .pins import engagement_raw, hidden_raw

K_DIRS = 48


def _normals(k=K_DIRS):
    a = np.linspace(0, 2 * math.pi, k, endpoint=False)
    return np.column_stack([np.cos(a), np.sin(a)])


# ----------------------------------------------------------- pin budgets
def pin_pos_error(tp, z: float) -> float:
    """Worst radial position error of a pin axis at height z (R2 #13: the
    axis tilt lever z tan(perp) is included, 32 mm x 0.3 deg = 0.168 mm)."""
    return tp.base_hole_pos + tp.plug_play + z * math.tan(math.radians(tp.perpendicularity_deg))


def rib_worst_interference(cfg, lib, seat) -> dict:
    """R2 #7. Rib outer radius = r_head + hole_clearance + rib_interference,
    i.e. the rib PROTRUDES clearance + interference above the head. The
    interference is measured against the A passage (radius rho)."""
    tp, pc = cfg.tolerances, cfg.pins
    rho = lib.rho(seat)
    r_rib = lib.head_radius(seat) + pc.hole_clearance + pc.rib_interference
    hole_lo = tp.hole_d / 2 + tp.hole_taper / 2
    rib_lo = tp.rib_h
    return {"rib_protrusion_mm": round(pc.hole_clearance + pc.rib_interference, 4),
            "interference_nominal": round(r_rib - rho, 4),
            "interference_max": round((r_rib + rib_lo) - (rho - hole_lo), 4),
            "interference_min": round((r_rib - rib_lo) - (rho + hole_lo), 4),
            "crush_limit_requirement": tp.rib_crush_max,
            "crush_limit_status": "REQUIREMENT - UNVALIDATED (kit A6)"}


def ribs_center(cfg, lib, seat) -> bool:
    return (cfg.pins.retention == "ribs" and cfg.tolerances.assume_rib_centering
            and rib_worst_interference(cfg, lib, seat)["interference_min"] >= 0.0)


# ------------------------------------------------------------- pose set
class PoseModel:
    """Linear in-plane pose model of one plate."""

    def __init__(self, plane, o3):
        P0, U, V, N = plane.frame()
        self.U, self.V, self.N = U, V, N
        self.o = np.asarray(o3, float)

    def J(self, r3) -> np.ndarray:
        """3x3: d(r) = J(r) @ [a, b, w] (3D displacement)."""
        rot = np.cross(self.N, np.asarray(r3, float) - self.o)
        return np.column_stack([self.U, self.V, rot])


def _support_rows(Jxy, support, normals):
    """Half-planes n . (Jxy x) <= h(n) for one pin."""
    A = normals @ Jxy
    b = np.array([support(n) for n in normals])
    return A, b


def pose_polytope(rows: list[tuple[np.ndarray, np.ndarray]], box=(5.0, 5.0, 0.3)):
    """Vertices of {x : A x <= b} (3 variables), bounded by a safety box.
    Returns (vertices, hit_box)."""
    A = np.vstack([r[0] for r in rows] + [np.vstack([np.eye(3), -np.eye(3)])])
    b = np.concatenate([r[1] for r in rows] + [np.array(list(box) * 2)])
    if np.any(b <= 0):
        # zero-size constraint (e.g. exact centring): shrink to a point set
        b = np.maximum(b, 1e-9)
    hs = np.column_stack([A, -b])
    try:
        H = HalfspaceIntersection(hs, np.zeros(3))
        X = H.intersections
    except Exception:
        # R3 #5: never fall back to "no motion": use the safety box itself
        # (conservative) and flag it as unbounded
        X = np.array(list(itertools.product(*[(-v, v) for v in box])), float)
        return X, True
    hit = bool(np.any(np.abs(X[:, :3]) >= np.array(box) * 0.999))
    return X, hit


def disc_support(r):
    return lambda n: r


def stadium_support(L, s, r):
    s = np.asarray(s, float) / max(np.linalg.norm(s), 1e-12)
    return lambda n: L * abs(float(n @ s)) + r


# ----------------------------------------------- per-piece worst envelope
def _hole_lmc(tp):
    return tp.hole_d / 2 + tp.hole_taper / 2


def pin_constraint(des, p, q, hole, normals, include_errors=True):
    """(support function, centred_by_ribs) of the relative-motion set of pin q."""
    cfg, lib = des.cfg, des.lib
    tp = cfg.tolerances
    seat = q.seat(lib)
    rh_lmc = lib.head_radius(seat) - tp.tol("head_d") / 2
    E = pin_pos_error(tp, des.pin_top(q)) + tp.hole_pos if include_errors else 0.0
    tess = 0.002  # circumscribed cut polygon / sampling allowance
    if ribs_center(cfg, lib, seat) and q.role in ("A", "B", "U"):
        c = 0.0
        centred = True
    else:
        c = hole["rho"] + _hole_lmc(tp) - rh_lmc
        centred = False
    if hole.get("slot_dir") is not None and hole.get("slot_half", 0.0) > 0:
        return stadium_support(hole["slot_half"], hole["slot_dir"], c + E + tess), centred
    if hole.get("shape") == "ellipse" and not centred:
        # ellipse passage: sample its true see-through radius (outer bound)
        from .tolerance import passage_radius
        phis = np.linspace(0, 2 * math.pi, 128, endpoint=False)
        pr = passage_radius(p.plane, des.t, hole, q.xy, phis)
        B = np.column_stack([np.cos(phis) * pr, np.sin(phis) * pr])
        extra = _hole_lmc(tp) - rh_lmc + E + tess + float(pr.max()) * (1 - math.cos(math.pi / 128))
        return (lambda n, B=B, extra=extra: float(np.max(B @ n)) + extra), centred
    return disc_support(c + E + tess), centred


def piece_envelope(des, p, holes=None, roles_only=("A", "B"), load_deflection: float = 0.0) -> dict:
    """In-plane (M) and out-of-plane (Z) worst-case motion of a plate."""
    cfg, lib = des.cfg, des.lib
    tp = cfg.tolerances
    pins = des.own_pins(p)
    if not pins:
        return {}
    holes = holes or {h["pin"]: h for h in des.holes_uv(p) if h["kind"] == "seat"}
    roles = [q.role for q in pins]
    use = [q for q in pins if q.role in roles_only] if ("A" in roles and "B" in roles) else pins
    plane = p.plane
    o = plane.lift(np.array([np.mean([q.xy for q in use], axis=0)]))[0]
    pm = PoseModel(plane, o)
    normals = _normals()
    cons, centred = [], {}
    for q in use:
        r3 = plane.lift(np.array([q.xy]))[0]
        sup, cen = pin_constraint(des, p, q, holes[q.id], normals)
        centred[q.id] = cen
        cons.append((pm.J(r3)[:2], sup, float(np.linalg.norm(r3 - o))))
    # R3 #5: the TRUE (finite-rotation) pin displacement differs from the
    # linear J x by at most w^2 r / 2 (|R(w) r - r - w N x r| <= w^2 r / 2).
    # So every actual pose satisfies the linear constraints with the support
    # inflated by w_max^2 r_i / 2. w_max depends on the set itself ->
    # fixed-point iteration (monotone increasing, converges because w^2 is
    # tiny); the remainder is therefore INSIDE the outer bound, not only
    # added afterwards.
    w_infl = 0.0
    for _ in range(10):
        rows = [_support_rows(Jxy, (lambda n, sup=sup, e=w_infl ** 2 * r / 2: sup(n) + e), normals)
                for Jxy, sup, r in cons]
        X, hit = pose_polytope(rows)
        w_new = float(np.max(np.abs(X[:, 2])))
        if w_new <= w_infl + 1e-12:
            break
        w_infl = w_new
    Vt = des.top_vertices3d(p)
    Vb = des.bottom_vertices3d(p)
    Vall = np.vstack([Vt, Vb])
    disp = np.stack([X @ pm.J(v).T for v in Vall])  # (nv, nX, 3)
    nrm = np.linalg.norm(disp, axis=2)
    w_max = float(np.max(np.abs(X[:, 2])))
    rmax = float(np.max(np.linalg.norm(Vall - o, axis=1)))
    M = float(nrm.max()) + w_max ** 2 * rmax / 2 + load_deflection
    # out-of-plane -----------------------------------------------------
    xy = [q.xy for q in pins]
    span = max((np.linalg.norm(a - b) for a, b in itertools.combinations(xy, 2)), default=0.0)
    dz = [seat_dz_worst(cfg, lib, plane, q, span) for q in pins]
    tilt_err, h_err = tilt_height_error(plane, xy, dz, Vt[:, :2])
    # R3 #3: flatness is inside dz (independent +- f per contact): no
    # separate common-mode term (it would be counted twice)
    Z = h_err * plane.cos + tp.acrylic_t + math.radians(tilt_err) * des.t
    D = tp.acrylic_t + math.radians(tilt_err) * des.t
    return {"M_inplane_mm": round(M, 4), "Z_normal_mm": round(Z, 4),
            "H_vertical_mm": round(h_err, 4), "D_normal_mm": round(D, 4),
            "sin_slope": round(float(plane.slope * plane.cos), 6),
            "rot_max_rad": round(w_max, 6), "pose_vertices": int(len(X)), "unbounded": hit,
            "rotation_remainder_in_constraints_rad": round(w_infl, 8),
            "outer_approximation": "48 exact support half-planes per pin -> SUPERSET of the feasible "
                                   "poses: valid for maxima (play, closure), never used as a fit proof",
            "ribs_centre": centred, "tilt_error_deg": round(tilt_err, 3),
            "height_error_mm": round(h_err + tp.acrylic_t / plane.cos, 3),
            "seat_dz_mm": [round(v, 4) for v in dz], "load_deflection_mm": round(load_deflection, 5),
            "method": "worst case: exact vertices of the pose polytope (HalfspaceIntersection)"}


def seat_dz_worst(cfg, lib, plane, q, span: float = 0.0, seat_z: float | None = None) -> float:
    """Worst INDEPENDENT vertical shift of the plate at one contact (R3 #3).

      * shoulder height tolerance                     shoulder_z
      * base flatness: base_flatness is a +- bound of every base point about
        the nominal plane (peak-to-valley 2 f). Without a MEASURED local
        slope bound, two supports may sit at +f and -f, whatever their
        distance -> each contact moves independently by +- f (the sign
        corners of tilt_height_error then give the 2 f differential). With
        tolerances.base_local_slope (mm/mm, from a measured height map) the
        differential is min(2 f, slope * span) -> f_i = min(f, slope*span/2).
        The old 2 f span / L ("bow") term assumed a shape and is removed.
      * fillet radius and post diameter through the exact seat formula
        z = zb - (R - rf) q + rf - rf sqrt(1 + q^2)
      * XY -> Z coupling: a support whose axis is displaced horizontally by
        delta (base hole position, plug play, axis tilt x lever up to the
        contact) meets the plate where its height differs by up to
        q * delta (q = slope). The plane solver uses nominal axes, so this
        is NOT counted twice. 32 mm x tan 0.3 deg = 0.1676 mm -> 0.0782 mm
        at 25 deg."""
    tp = cfg.tolerances
    s = plane.slope
    f = tp.base_flatness
    ls = getattr(tp, "base_local_slope", None)
    d_flat = f if ls is None else min(f, ls * span / 2.0)
    d_rf = abs(s + 1.0 - math.sqrt(1 + s * s)) * tp.fillet_r
    d_R = s * tp.tol("seat_d") / 2
    if seat_z is None:
        try:
            seat_z = q.seat(lib).z
        except Exception:
            seat_z = lib.z_range[1]
    d_xy = s * pin_pos_error(tp, seat_z)
    return tp.shoulder_z + d_flat + d_rf + d_R + d_xy


def tilt_height_error(plane, pins_xy, dz, verts_xy) -> tuple[float, float]:
    """Exact worst tilt change (deg) and vertical vertex motion (mm) when the
    contact heights move by +-dz_i independently.

    Why the 2^3 sign corners are EXACT (R3 #3):
      * the plane correction d = A^-1 (dz_i s_i) is LINEAR in the box
        variables, so the image of the box is a parallelepiped P whose
        vertices are the images of the corners;
      * vertex height change dh(v) = d0 + d1 (x - cx) + d2 (y - cy) is linear
        in d -> |dh| is convex -> its max over P is at a vertex;
      * tilt change = angle(n(g0 + dg), n0). Its sublevel set
        {g : angle <= a} = {g : (-g, 1).n0 >= cos(a) sqrt(1 + |g|^2)} is the
        inside of a conic section (ellipse for a < 90 deg - tilt0) - a convex
        set. A function with convex sublevel sets (quasi-convex) attains its
        max over a polytope at a vertex.
    (tested against random sampling of the box, tests/test_r3.py)"""
    P = np.asarray(pins_xy, float)
    V = np.asarray(verts_xy, float)
    if len(P) < 3:
        return 0.0, float(max(dz))
    A = np.column_stack([np.ones(3), P[:3, 0] - plane.cx, P[:3, 1] - plane.cy])
    n0 = plane.normal
    wt, wh = 0.0, 0.0
    for sg in itertools.product((-1, 1), repeat=3):
        d = np.linalg.solve(A, np.asarray(dz[:3]) * np.array(sg))
        g = np.array([plane.gx + d[1], plane.gy + d[2]])
        n = np.array([-g[0], -g[1], 1.0]) / math.sqrt(1 + g @ g)
        wt = max(wt, math.degrees(math.acos(min(1.0, float(n @ n0)))))
        dh = d[0] + d[1] * (V[:, 0] - plane.cx) + d[2] * (V[:, 1] - plane.cy)
        wh = max(wh, float(np.max(np.abs(dh))))
    return wt, wh


def support_height(pins_xy) -> float:
    P = np.asarray(pins_xy, float)
    if len(P) < 3:
        return 0.0
    d = max(np.linalg.norm(P[i] - P[j]) for i, j in ((0, 1), (1, 2), (0, 2)))
    a2 = abs((P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[1, 1] - P[0, 1]) * (P[2, 0] - P[0, 0]))
    return a2 / d


def required_support_height(dz: float, tilt_deg: float) -> float:
    """R2 #27: a height error 2 dz across a support of height h tilts the
    plate by atan(2 dz / h) at most -> h >= 2 dz / tan(target)."""
    return 2 * dz / math.tan(math.radians(tilt_deg))


def _parts(env):
    M = env.get("M_inplane_mm", 0.0)
    if "H_vertical_mm" in env:
        return M, env["H_vertical_mm"], env["D_normal_mm"], env.get("sin_slope", 1.0)
    return M, 0.0, env.get("Z_normal_mm", 0.0), 1.0   # legacy dicts: Z along N


def closure(env: dict, Nplane, n) -> float:
    """Worst closure of a plate along unit direction n (3D).

    Every point of the plate moves by  d = d_ip + dh e_z + dN N  with
    |d_ip| <= M (in-plane pose motion, plate plane), |dh| <= H (world
    vertical motion from the contact heights) and |dN| <= D (sheet
    thickness tolerance + tilt x t). Hence  d.n <= M |n_par| + H |n_z| +
    D |n.N|  exactly (triangle inequality per component; no RSS).
    Valid as a separation bound for CONVEX bodies along their nominal
    separating direction n (support-function argument)."""
    M, H, D, _ = _parts(env)
    n = np.asarray(n, float)
    nn = float(abs(n @ Nplane))
    par = math.sqrt(max(0.0, 1 - nn * nn))
    return M * par + H * float(abs(n[2])) + D * nn


def closure_any(env: dict) -> float:
    """Direction-free worst closure = bound on |d| of any point (valid for
    any solid: dist(A', B') >= dist(A, B) - max|d_A| - max|d_B|).
    d_ip lies in the plate plane, so |d_ip . e_z| <= |d_ip| sin(theta):
    |d_ip + dh e_z|^2 <= M^2 + H^2 + 2 M H sin(theta)  (exact upper bound of
    the Euclidean norm of ONE vector whose components are both at their
    maxima - this is not a statistical RSS of independent errors)."""
    M, H, D, s = _parts(env)
    return math.sqrt(M * M + H * H + 2 * M * H * s) + D


# ----------------------------------------------------- bearing on contour
def _xy_poly_from_uv(plane, uv, w):
    P = plane.to_world(np.asarray(uv, float), w)
    return Polygon(P[:, :2]).buffer(0)


def hole_outlines_xy(des, p, hole, n=128):
    """(top_xy, bottom_xy, passage_xy) of a hole, polygons that CONTAIN the
    true outlines (circumscribed) -> conservative for void / passage."""
    from .geometry import ellipse_points
    if hole["shape"] == "poly":
        uv = hole["poly_cut"]
    else:
        uv = ellipse_points(hole["center"], hole["a"], hole["b"], hole["angle"], n, circumscribed=True)
    top = _xy_poly_from_uv(p.plane, uv, 0.0)
    bot = _xy_poly_from_uv(p.plane, uv, -des.t)
    return top, bot, top.intersection(bot)


def bearing_on_contour(des, p, q, hole, tilt_extra_deg: float = 0.0, _n: int = 128, _qs: int = 64) -> dict:
    """Bearing on the real hole contour (R2 #3). R3 #6: when the result is
    within a few tessellation errors of the limit it is recomputed with a
    16x finer tessellation (adaptive refinement) before any verdict; the
    refined value is the one reported."""
    res = _bearing_on_contour(des, p, q, hole, _n, _qs)
    lim = des.cfg.pins.min_bearing
    m = min(v for v in (res["bearing_hole_mm"], res["bearing_edge_mm"], res["bearing_other_hole_mm"])
            if v is not None)
    if abs(m - lim) <= 4 * res["tessellation_err_mm"] + 1e-4 and _n < 2048:
        fine = _bearing_on_contour(des, p, q, hole, 2048, 512)
        fine["refined_from"] = {"n": _n, "bearing_min_mm": m}
        return fine
    return res


def _bearing_on_contour(des, p, q, hole, n_poly: int, qs: int) -> dict:
    cfg, lib = des.cfg, des.lib
    tp = cfg.tolerances
    seat = q.seat(lib)
    lmc = _hole_lmc(tp)
    top, bot, passage = hole_outlines_xy(des, p, hole, n=n_poly)
    passage = passage.buffer(lmc, qs)
    void = bot.buffer(lmc, qs)
    rh_lmc = lib.head_radius(seat) - tp.tol("head_d") / 2
    F = passage.buffer(-rh_lmc, qs)
    if hole.get("need") is not None:
        # loose (C) hole: the pin offset is bounded by the plate pose that A/B
        # impose (hole_allowances 'need'), not by the oversized hole
        F = F.intersection(Point(q.xy).buffer(hole["need"], qs))
    if F.is_empty:
        F = Point(q.xy).buffer(1e-3)
    R_min = lib.seat_radius(seat) - tp.tol("seat_d") / 2
    rf_max = lib.r_f + tp.fillet_r
    tilt = p.plane.tilt
    outline_bot = _xy_poly_from_uv(p.plane, des.outline_uv(p), -des.t)
    if tilt < math.radians(1.0):
        # (near-)flat: bears on the shoulder ring; worst = ring edge vs farthest void
        ring_r = R_min - rf_max
        far = max(np.linalg.norm(np.asarray(void.exterior.coords) - np.asarray(q.xy), axis=1))
        b_hole = ring_r - far
        C = Point(q.xy).buffer(ring_r, qs)
        b_edge = outline_bot.exterior.distance(C) if outline_bot.contains(C) else -1.0
        mode = "ring"
    else:
        Rc_min = R_min - rf_max + rf_max * math.sin(tilt)
        dh = p.plane.downhill()
        from shapely import affinity
        C = affinity.translate(F, Rc_min * dh[0], Rc_min * dh[1])
        if C.intersects(void):
            inter = C.intersection(void)
            pts = np.vstack([np.asarray(g.exterior.coords) for g in getattr(inter, "geoms", [inter])
                             if hasattr(g, "exterior")] or [np.zeros((1, 2))])
            b_hole = -max(void.exterior.distance(Point(*x)) for x in pts)
        else:
            b_hole = C.distance(void)
        b_edge = outline_bot.exterior.distance(C) if outline_bot.contains(C) else -1.0
        mode = "point"
    # other holes of the same plate must not swallow the contact either
    b_other = math.inf
    for h2 in des.holes_uv(p):
        if h2["pin"] == q.id:
            continue
        _, b2, _ = hole_outlines_xy(des, p, h2, n=n_poly)
        b_other = min(b_other, C.distance(b2.buffer(lmc, qs)))
    rmax = hole.get("a", hole.get("rho", 0.0)) + hole.get("slot_half", 0.0) + lmc
    tess = rmax * (1 / math.cos(math.pi / n_poly) - 1) + 3 * rmax * (1 - math.cos(math.pi / (4 * qs)))
    return {"bearing_hole_mm": round(float(b_hole), 4), "bearing_edge_mm": round(float(b_edge), 4),
            "tessellation_err_mm": round(float(tess), 6), "tessellation_n": n_poly,
            "bearing_other_hole_mm": round(float(b_other), 4) if math.isfinite(b_other) else None,
            "contact_mode": mode,
            "ok": bool(min(b_hole, b_edge, b_other) >= cfg.pins.min_bearing - 1e-9)}


# ------------------------------------------- engagement / hidden worst
def worst_head(cfg, lib, seat, head: float, tilt: float, tilt_err_deg: float, t: float) -> dict:
    tp = cfg.tolerances
    R, rh, rf = lib.seat_radius(seat), lib.head_radius(seat), lib.r_f
    ch = lib.chamfer_len(head)
    dth = math.radians(tilt_err_deg)
    rng = {"h": (head - tp.head_len, head + tp.head_len),
           "R": (R - tp.tol("seat_d") / 2, R + tp.tol("seat_d") / 2),
           "rh": (rh - tp.tol("head_d") / 2, rh + tp.tol("head_d") / 2),
           "rf": (max(rf - tp.fillet_r, 0.0), rf + tp.fillet_r),
           "ch": (max(ch - tp.chamfer, 0.0), ch + tp.chamfer),
           "th": (max(tilt - dth, 0.0), tilt + dth),
           "t": (t - tp.acrylic_t, t + tp.acrylic_t)}
    keys = list(rng)
    e_min, hid_min = math.inf, math.inf
    for corner in itertools.product(*[rng[k] for k in keys]):
        v = dict(zip(keys, corner))
        e = engagement_raw(v["h"], v["R"], v["rh"], v["rf"], v["th"]) - v["ch"]
        hd = hidden_raw(v["h"], v["R"], v["rh"], v["rf"], v["th"], v["t"])
        e_min, hid_min = min(e_min, e), min(hid_min, hd)
    e_nom = engagement_raw(head, R, rh, rf, tilt)
    return {"engagement_geometric_nominal": round(e_nom, 4),
            "engagement_usable_nominal": round(e_nom - ch, 4),
            "engagement_usable_worst": round(e_min, 4),
            "hidden_nominal": round(hidden_raw(head, R, rh, rf, tilt, t), 4),
            "hidden_worst": round(hid_min, 4),
            "engaged_ok": bool(e_min >= cfg.pins.engage_min - 1e-9),
            "hidden_ok": bool(hid_min >= 0.0)}


# ------------------------------------------------------- Monte Carlo
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


# ---------------------------------------------- R3 #4 per-SKU tilt table
def sku_tilt_table(cfg, lib, t: float, tilt_err_deg: float = 0.7, step_deg: float = 0.05) -> list[dict]:
    """Per finished SKU (seat x head): nominal and worst-case maximum tilt
    and the minimum usable engagement / hidden margin at that tilt.

    Corner enumeration in worst_head is exact because, on the domain
    0 <= theta < 90 deg, Rc > rh, each objective is MONOTONE in every
    variable separately with a sign that does not depend on the others:
      e = h - dz - (Rc + rh) tan(th) - ch,  dz = -rf (1 - cos th),
          Rc = R - rf + rf sin th
        de/dh = 1, de/dR = de/drh = -tan th, de/dch = -1,
        de/drf = (1 - cos th) + (1 - sin th) tan th >= 0,
        de/dth = -(Rc + rh) sec^2 th < 0
      hidden = dz + (Rc - rh) tan th + t sec th - h
        dh/dt = sec th > 0, dh/dh = -1, dh/dR = tan th, dh/drh = -tan th,
        dh/drf = -(1 - cos th) - (1 - sin th) tan th <= 0,
        dh/dth = (Rc - rh) sec^2 th + t sec th tan th > 0
    A function monotone in each coordinate (fixed signs) takes its min over
    a box at a corner. Necessary condition for ANY head (h cancels):
        e_usable + hidden = t sec th - 2 rh tan th - ch >= engage_min."""
    from .pins import contact_geom  # noqa
    rows = []
    seen = {}
    for s in lib.seats:
        for h in lib.head_options():
            ch = lib.chamfer_len(h)
            key = (round(lib.seat_radius(s), 6), round(lib.head_radius(s), 6), h)
            if key not in seen:  # the tilt window depends on the cross-section only
                nom, wor = [], []
                for d in np.arange(0.0, 45.0 + 1e-9, step_deg):
                    th = math.radians(d)
                    if lib.engagement_usable(s, h, th) >= cfg.pins.engage_min and lib.hidden_margin(s, h, th, t) >= 0:
                        nom.append(d)
                    w = worst_head(cfg, lib, s, h, th, tilt_err_deg, t)
                    if w["engaged_ok"] and w["hidden_ok"]:
                        wor.append(d)
                ws = [worst_head(cfg, lib, s, h, math.radians(d), tilt_err_deg, t) for d in wor] if wor else []
                seen[key] = (nom, wor, min((w["engagement_usable_worst"] for w in ws), default=None),
                             min((w["hidden_worst"] for w in ws), default=None))
            nom, wor, emin, hmin = seen[key]
            rows.append({"sku": lib.code(s, h), "seat_z": s.z, "shoulder_d": round(2 * lib.seat_radius(s), 3),
                         "head_d": round(2 * lib.head_radius(s), 3), "head_len": h, "fillet_r": lib.r_f,
                         "chamfer": round(ch, 3), "t_mm": t,
                         "nominal_tilt_range_deg": [round(float(min(nom)), 2), round(float(max(nom)), 2)] if nom else None,
                         "worst_tilt_range_deg": [round(float(min(wor)), 2), round(float(max(wor)), 2)] if wor else None,
                         "engagement_usable_worst_min": emin, "hidden_worst_min": hmin,
                         "status": "feasible" if wor else "INFEASIBLE at every tilt (worst case)"})
    return rows
