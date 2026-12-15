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

# R4-12 ablation switches. The defaults are the current (R4) model; the
# ablation study (reports/r4/ablation.py) flips them one at a time on a FIXED
# design. Never change them in production code paths.
MODEL = {
    "flatness": "r3",            # "r2": 2 f span / L bow  | "r3": +-f per contact
    "xy_coupling": True,         # R3: slope x pin position error in dz
    "remainder_inside": True,    # R3: w^2 r / 2 inside the pose constraints
    "omega_independent": True,   # R4-05: |w| bound from two locating pins
    "common_mode_extra": False,  # R2: + base_flatness added again to height
    "load_deflection": True,     # wall-hung pin deflection in M
    "plane_change_stretch": True,  # R4-N1: XY stretch of plate points when the plane changes
    # R5-01/02: each USE of the stretch can be switched separately (ablation);
    # holes (slot B / need C) change the geometry -> regeneration experiment
    "stretch_formula": "r5",     # "r4": L(sin d sin(t+d) + 1 - cos d) | "r5": Rodrigues L(1 - cos d + sin d sin t)
    "stretch_support": True,     # inflate the A/B pose constraints
    "stretch_vertex": True,      # add to the in-plane motion M of every vertex
    "stretch_holes": True,       # widen slot B / need C (tolerance.hole_allowances)
    "remainder": "r5",           # "r4": (w^2 r/2) sqrt(1 + w^2/9) | "r5": w^2 r / 2 (Taylor integral)
    "omega_global": True,        # R5-05: global |w| bound 2 asin(.) before the asin branch
    "fixed_point_certified": True,  # R5-04: strict supersolution instead of plain iteration
    "stretch_lift_sec": True,    # R5-02: stretch (XY) lifted into the actual plane: x sec(tilt + d)
}


def plane_change_stretch(L: float, tilt: float, dtheta: float, use: str | None = None) -> float:
    """XY displacement bound of a plate chord of length L when the plate
    plane turns from the nominal normal N to an actual normal N' with
    angle(N, N') <= dtheta (the ANGLE BETWEEN NORMALS, tilt_height_error,
    not a difference of scalar tilts).

    R5-01 proof (Rodrigues). The actual plate frame is R U, R V with R the
    minimal rotation N -> N' (axis k = N x N' / |N x N'| lies IN the nominal
    plane, angle delta <= dtheta); the in-plane rotation w and translation
    are separate pose variables. For a unit u in the plate plane:
        (R - I) u = sin(delta) (k x u) - (1 - cos delta) u_perp
    with u_perp = u - k (k.u), |u_perp| = s <= 1, and k x u = +-s N (k, u in
    the plane). |XY(N)| = sin(tilt), |XY(u_perp)| <= s, so
        |XY((R - I) L u)| <= L s (sin(delta) sin(tilt) + 1 - cos(delta))
                          <= L (1 - cos(dtheta) + sin(dtheta) sin(tilt))
    (increasing in delta). Benchmark L = 20, tilt 20, dtheta 5 deg: 0.672 mm
    (exact along the slope 0.668; R4 formula sin(tilt + dtheta): 0.813).
    Oracle: tests/test_r5.py (exact rotations, random axes and normals)."""
    if not MODEL["plane_change_stretch"]:
        return 0.0
    if use is not None and not MODEL.get(use, True):
        return 0.0
    if MODEL["stretch_formula"] == "r4":
        return L * (math.sin(dtheta) * math.sin(tilt + dtheta) + 1.0 - math.cos(dtheta))
    return L * (1.0 - math.cos(dtheta) + math.sin(dtheta) * math.sin(tilt))


def certified_supersolution(f, x0: float = 0.0, iters: int = 60, rel: float = 1e-3, abs_: float = 1e-4,
                            x_max: float | None = None):
    """R5-04: upper bound U of the physical solution of x <= f(x) (f
    increasing), certified by a STRICT supersolution f(U) < U.

    Why it is an upper bound: the realised quantity x(lam) depends
    continuously on the tolerance scale lam in [0, 1] (x(0) = 0 < U) and
    satisfies x(lam) <= f_lam(x(lam)) <= f(x(lam)) (f_lam increasing in lam).
    x(lam) = U would need U <= f(U) - impossible - so x(lam) < U for all
    lam. A plain iteration from below may stop UNDER the fixed point
    (1D benchmark q = (a + d q)/L), so the iterate is only a starting guess.
    Returns (U, info); raises ArithmeticError when no strict supersolution
    is found below x_max (numerical failure, NOT 'no physical solution')."""
    x = x0
    for _ in range(iters):
        xn = f(x)
        if xn <= x:
            break
        x = xn
    U = max(x, x0) * (1 + rel) + abs_
    for k in range(60):
        if x_max is not None and U > x_max:
            break
        fu = f(U)
        if fu < U:
            return U, {"f_U": fu, "iterate": x, "certified": True, "inflations": k}
        U = max(fu, U) * (1 + rel) + abs_
    raise ArithmeticError("no strict supersolution found: fixed point not certified (numerical)")


def tilt_error_fixed_point(cfg, lib, plane, pins_xy, seat_zs, verts_xy, iters: int = 8):
    """R4-03 / R5-04: (tilt error deg, height error mm, dz list) with every
    slope-dependent seat term evaluated at the actual slope
    tan(tilt + tilt_error). f(te) = tilt error with dz at tan(tilt + te) is
    increasing in te; the returned te is a CERTIFIED strict supersolution
    f(te) < te (certified_supersolution), so dz/he are evaluated at a slope
    that is not smaller than the realised one."""
    xy = [np.asarray(v, float) for v in pins_xy]
    span = max((np.linalg.norm(a - b) for a, b in itertools.combinations(xy, 2)), default=0.0)

    class _Q:
        pass

    def at(te):
        s_max = math.tan(min(plane.tilt + math.radians(te), math.radians(89.0)))
        dz = [seat_dz_worst(cfg, lib, plane, _Q(), span, seat_z=z, slope=s_max) for z in seat_zs]
        t2, he = tilt_height_error(plane, xy, dz, verts_xy)
        return t2, he, dz

    if not MODEL["fixed_point_certified"]:
        te = 0.0
        for _ in range(iters):
            te_new, he, dz = at(te)
            if te_new <= te + 1e-9:
                te = max(te, te_new)
                break
            te = te_new
        return te, he, dz
    U, _ = certified_supersolution(lambda te: at(te)[0], 0.0, x_max=89.0 - math.degrees(plane.tilt))
    _, he, dz = at(U)
    return U, he, dz


def plate_tilt_error(cfg, lib, plane, pins_xy, seats) -> float:
    """Worst tilt change (rad) of a plate on these pins (same model as the
    envelope: seat_dz_worst + exact sign corners)."""
    xy = [np.asarray(v, float) for v in pins_xy]
    if len(xy) < 3:
        return 0.0
    span = max((np.linalg.norm(a - b) for a, b in itertools.combinations(xy, 2)), default=0.0)

    te, _, _ = tilt_error_fixed_point(cfg, lib, plane, xy, [s.z for s in seats], np.asarray(xy))
    return math.radians(te)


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


def pose_polytope(rows: list[tuple[np.ndarray, np.ndarray]], box=(5.0, 5.0, 0.3),
                  proven=(False, False, False)):
    """Vertices of {x : A x <= b} (3 variables), bounded by a box.
    A box side is either an arbitrary SAFETY bound (touching it means the pin
    constraints do not bound that variable -> hit_box) or a PROVEN bound
    (proven[k] True, e.g. the independent rotation bound Omega of R4-05):
    clipping by a proven bound is exact, touching it is not "unbounded".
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
    safety = ~np.asarray(proven, bool)
    hit = bool(np.any((np.abs(X[:, :3]) >= np.array(box) * 0.999)[:, safety]))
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
        c = tp.rib_centering_error   # R5-13: 0 = idealised rigid centring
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
    # worst plane change first (R4-N1 needs it for the stretch)
    xy = [q.xy for q in pins]
    span = max((np.linalg.norm(a - b) for a, b in itertools.combinations(xy, 2)), default=0.0)
    Vt = des.top_vertices3d(p)
    tilt_err, h_err, dz = tilt_error_fixed_point(cfg, lib, plane, xy, [q.seat(lib).z for q in pins], Vt[:, :2])
    dth = math.radians(tilt_err)
    cons, centred = [], {}
    for q in use:
        r3 = plane.lift(np.array([q.xy]))[0]
        sup, cen = pin_constraint(des, p, q, holes[q.id], normals)
        # R4-N1: the pin positions in the plate (holes) move in XY by the
        # plane-change stretch relative to o -> inflate the support
        sig = plane_change_stretch(float(np.linalg.norm(r3 - o)), plane.tilt, dth, use="stretch_support")
        sup = (lambda n, sup=sup, sig=sig: sup(n) + sig)
        centred[q.id] = cen
        cons.append((pm.J(r3)[:2], sup, float(np.linalg.norm(r3 - o))))
    # R4-05: certified outer bound of the NONLINEAR pose set.
    # (1) independent rotation bound from every pair of constrained pins
    #     i, j (|w| < 90 deg): the displacement difference of the two plate
    #     points is (R(w) - I)(r_i - r_j) whatever the translation; its
    #     component along the in-plane perpendicular u_perp of (r_i - r_j)
    #     is L sin(w) and must lie in K_i (+) (-K_j):
    #         L |sin w| <= max_s [h_i(s u_perp) + h_j(-s u_perp)]
    #     -> Omega = min over pairs of asin(min(1, .)).  No linearisation and
    #     no use of the linear polytope itself.
    # (2) the exact pin displacement differs from the linear J x by
    #     r sqrt((1 - cos w)^2 + (w - sin w)^2) <= w^2 r / 2 <= Omega^2 r / 2
    #     (Taylor integral, R5-06): every actual pose satisfies
    #     the linear constraints with that inflation -> outer polytope.
    # R5-05 (0) GLOBAL bound on the whole principal interval [-pi, pi], from
    #     the chord itself (no small-angle branch): the XY difference of the
    #     two hole displacements is XY((R(w) - I) c), |.| >= cos(tilt) |(R(w)
    #     - I) c| = cos(tilt) 2 L |sin(w / 2)| (XY projection of a vector of
    #     the plate plane shrinks by at most cos(tilt)), and it lies in
    #     K_i (+) (-K_j), so  2 L cos(tilt) |sin(w/2)| <= c_i + c_j  with
    #     c = max_n h(n):   |w| <= 2 asin((c_i + c_j) / (2 L cos tilt)).
    #     The directional asin branch (1) is used ONLY when this proves
    #     |w| <= pi / 2 (|sin w| <= k does NOT imply |w| <= asin k on [-pi, pi]).
    Omega_global = math.pi
    if MODEL["omega_global"] and len(cons) >= 2:
        for a_ in range(len(cons)):
            for b_ in range(a_ + 1, len(cons)):
                L3 = float(np.linalg.norm(plane.lift(np.array([use[a_].xy]))[0]
                                          - plane.lift(np.array([use[b_].xy]))[0]))
                if L3 < 1e-9:
                    continue
                ci = max(cons[a_][1](n) for n in normals)
                cj = max(cons[b_][1](n) for n in normals)
                arg = (ci + cj) / (2 * L3 * plane.cos)
                if arg < 1.0:
                    Omega_global = min(Omega_global, 2 * math.asin(arg))
    Omega = min(math.pi / 2, Omega_global) if MODEL["omega_global"] else math.pi / 2
    directional_ok = (not MODEL["omega_global"]) or Omega_global <= math.pi / 2
    if MODEL["omega_independent"] and len(cons) >= 2 and directional_ok:
        Rm = np.array([[0.0, -1.0], [1.0, 0.0]])
        for (Ji, si, _), (Jj, sj, _), qi, qj in [(cons[a], cons[b], use[a], use[b])
                                                  for a in range(len(cons)) for b in range(a + 1, len(cons))]:
            dvec = np.asarray(qi.xy, float) - np.asarray(qj.xy, float)
            L3 = float(np.linalg.norm(plane.lift(np.array([qi.xy]))[0] - plane.lift(np.array([qj.xy]))[0]))
            if L3 < 1e-9:
                continue
            # in-plane perpendicular of the pair, expressed by its XY projection
            # (the constraints live in XY): the plate-frame rotation of the
            # 3D chord maps to XY through Jxy; use the XY direction normal to
            # the XY image of the rotated chord, which is N x chord
            ch3 = plane.lift(np.array([qi.xy]))[0] - plane.lift(np.array([qj.xy]))[0]
            perp3 = np.cross(plane.normal, ch3)
            pxy = perp3[:2]
            # (R(w)-I) chord = (cos w - 1) chord + sin w perp3 ; project on the
            # XY unit m maximising the sin w term while killing the cos term
            # where possible: m orthogonal to chord_xy
            cxy = ch3[:2]
            m = Rm @ cxy
            nm = np.linalg.norm(m)
            if nm < 1e-12:
                continue
            m = m / nm
            gain = abs(float(m @ pxy))        # |d/dw| coefficient of sin w along m
            if gain < 1e-9:
                continue
            cap = max(si(m) + sj(-m), si(-m) + sj(m))
            Omega = min(Omega, math.asin(min(1.0, cap / gain)))
    w_infl = Omega if MODEL["remainder_inside"] else 0.0
    if not MODEL["omega_independent"] and MODEL["remainder_inside"]:
        # R3 fixed point (kept only for the ablation study)
        w_infl = 0.0
        for _ in range(10):
            rows = [_support_rows(Jxy, (lambda n, sup=sup, e=w_infl ** 2 * r / 2: sup(n) + e), normals)
                    for Jxy, sup, r in cons]
            X, hit = pose_polytope(rows)
            w_new = float(np.max(np.abs(X[:, 2])))
            if w_new <= w_infl + 1e-12:
                break
            w_infl = w_new
    # R5-06: Taylor integral remainder |R(w) r - r - w J r| <= w^2 r / 2 (exact:
    # r sqrt((1-cos w)^2 + (w-sin w)^2), never larger); R4 used an extra
    # sqrt(1 + w^2/9) factor (valid, looser - kept only for the ablation)
    rem_f = (lambda w: math.sqrt(1 + w ** 2 / 9)) if MODEL["remainder"] == "r4" else (lambda w: 1.0)
    infl = lambda r: w_infl ** 2 * r / 2 * rem_f(w_infl)  # noqa: E731
    rows = [_support_rows(Jxy, (lambda n, sup=sup, e=infl(r): sup(n) + e), normals)
            for Jxy, sup, r in cons]
    w_box = min(0.3, Omega + 1e-9)
    X, hit = pose_polytope(rows, box=(5.0, 5.0, w_box),
                           proven=(False, False, bool(MODEL["omega_independent"]) and w_box < 0.3))
    Vb = des.bottom_vertices3d(p)
    Vall = np.vstack([Vt, Vb])
    disp = np.stack([X @ pm.J(v).T for v in Vall])  # (nv, nX, 3)
    nrm = np.linalg.norm(disp, axis=2)
    w_max = float(np.max(np.abs(X[:, 2])))
    rmax = float(np.max(np.linalg.norm(Vall - o, axis=1)))
    # R4-N1: plate points also move horizontally by the plane-change stretch
    # R5-02: material point = O' + R_min R_w (p - o) + (a, b). Its in-plane
    # vector (actual plane) is R_min(pose) [length = pose 3D norm] plus the
    # lift of XY((R_min - I)(p - o)) into the actual plane; that XY part is
    # bounded by the stretch (XY length), its lift by stretch * sec(tilt').
    # The Eulerian height change h (H) is measured at the nominal XY, so
    # d = (dxy, g' dxy) + h e_z exactly: no double count with H.
    sec_a = 1.0 / math.cos(min(plane.tilt + dth, math.radians(89.0))) if MODEL["stretch_lift_sec"] else 1.0
    sig_v = np.array([plane_change_stretch(float(np.linalg.norm(v - o)), plane.tilt, dth, use="stretch_vertex")
                      for v in Vall])
    nrm = nrm + sec_a * sig_v[:, None]
    M = (float(nrm.max()) + w_max ** 2 * rmax / 2 * rem_f(w_max)
         + sec_a * (load_deflection if MODEL["load_deflection"] else 0.0))
    # out-of-plane: dz, tilt_err, h_err computed above ----------------------
    # R3 #3: flatness is inside dz (independent +- f per contact): no
    # separate common-mode term (it would be counted twice)
    Z = h_err * plane.cos + tp.acrylic_t + math.radians(tilt_err) * des.t
    D = tp.acrylic_t + math.radians(tilt_err) * des.t
    return {"M_inplane_mm": round(M, 4), "Z_normal_mm": round(Z, 4),
            "H_vertical_mm": round(h_err, 4), "D_normal_mm": round(D, 4),
            "sin_slope": round(float(plane.slope * plane.cos), 6),
            "rot_max_rad": round(w_max, 6), "pose_vertices": int(len(X)), "unbounded": hit,
            "rotation_remainder_in_constraints_rad": round(w_infl, 8),
            "omega_independent_bound_rad": round(Omega, 8),
            "omega_global_bound_rad": round(Omega_global, 8),
            "omega_directional_branch_used": bool(directional_ok),
            "outer_approximation": "48 exact support half-planes per pin -> SUPERSET of the feasible "
                                   "poses: valid for maxima (play, closure), never used as a fit proof",
            "ribs_centre": centred, "tilt_error_deg": round(tilt_err, 3),
            "height_error_mm": round(h_err + tp.acrylic_t / plane.cos
                                     + (tp.base_flatness if MODEL["common_mode_extra"] else 0.0), 3),
            "seat_dz_mm": [round(v, 4) for v in dz], "load_deflection_mm": round(load_deflection, 5),
            "method": "worst case: exact vertices of the pose polytope (HalfspaceIntersection)"}


def seat_dz_worst(cfg, lib, plane, q, span: float = 0.0, seat_z: float | None = None,
                  slope: float | None = None) -> float:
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
    # R4-03: the slope-dependent terms are increasing in the slope; pass the
    # largest ACTUAL slope (tilt_error_fixed_point) for a provable bound
    s = plane.slope if slope is None else max(slope, plane.slope)
    f = tp.base_flatness
    ls = getattr(tp, "base_local_slope", None)
    if getattr(tp, "base_flatness_def", "plus_minus") == "zone":
        f = f / 2.0  # a zone of total width Z: every point within +-Z/2 of the mid plane
    d_flat = f if ls is None else min(f, ls * span / 2.0)
    if MODEL["flatness"] == "r2":
        L = max(cfg.canvas_w, cfg.canvas_h)
        d_flat = 2.0 * tp.base_flatness * min(span, L) / L
    d_rf = abs(s + 1.0 - math.sqrt(1 + s * s)) * tp.fillet_r
    d_R = s * tp.tol("seat_d") / 2
    if seat_z is None:
        try:
            seat_z = q.seat(lib).z
        except Exception:
            seat_z = lib.z_range[1]
    d_xy = s * pin_pos_error(tp, seat_z) if MODEL["xy_coupling"] else 0.0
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
    # R4-06: the in-plane motion lies in the ACTUAL plate plane, tilted by
    # up to dth from the nominal one: |n . v| <= |v| sin(angle(n, N') ...)
    # <= |v| min(1, par + sin(dth))
    dth = math.radians(env.get("tilt_error_deg", 0.0)) if MODEL["plane_change_stretch"] else 0.0
    par = min(1.0, par + math.sin(dth))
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
            "_e_min": e_min, "_hid_min": hid_min,
            # R4-01: BOTH thresholds independently (hidden >= hide_margin,
            # not >= 0 as in R2/R3 - that silently relaxed the 0.3 target).
            "engaged_ok": bool(e_min >= cfg.pins.engage_min - 1e-9),
            "hidden_ok": bool(hid_min >= cfg.pins.hide_margin - 1e-9)}


# ------------------------------------------------------- Monte Carlo
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


# ---------------------------------------------- R3 #4 / R4-02 tilt windows
def _e_h_min(cfg, lib, seat, head, tilt, tilt_err_deg, t, worst=True):
    """(usable engagement min, hidden min) - worst case over the tolerance
    box (exact corner enumeration, see sku_tilt_table) or nominal."""
    if worst:
        w = worst_head(cfg, lib, seat, head, tilt, tilt_err_deg, t)
        return w["_e_min"], w["_hid_min"]
    from .pins import engagement_raw, hidden_raw
    R, rh, rf = lib.seat_radius(seat), lib.head_radius(seat), lib.r_f
    return (engagement_raw(head, R, rh, rf, tilt) - lib.chamfer_len(head),
            hidden_raw(head, R, rh, rf, tilt, t))


def head_window(cfg, lib, seat, head: float, t: float, tilt_err_deg: float = 0.7,
                worst: bool = True, hi_deg: float = 60.0, tol_deg: float = 1e-7):
    """R4-02: EXACT feasible tilt interval [lo, hi] (deg) of one head, or None.

    e_min(theta) is non-increasing and hidden_min(theta) non-decreasing in
    theta (each corner function is monotone in theta, the tilt-error interval
    [max(theta - d, 0), theta + d] moves monotonically, and a min of
    monotone functions is monotone).  Hence
        {theta : e_min >= engage_min}  = [0, a]   and
        {theta : hidden_min >= hide_margin} = [b, hi_deg],
    and the feasible set is the single interval [b, a] (empty if b > a).
    a and b are found by bisection to tol_deg - no angular sampling."""
    em, hm = cfg.pins.engage_min - 1e-9, cfg.pins.hide_margin - 1e-9

    def e_ok(d):
        return _e_h_min(cfg, lib, seat, head, math.radians(d), tilt_err_deg, t, worst)[0] >= em

    def h_ok(d):
        return _e_h_min(cfg, lib, seat, head, math.radians(d), tilt_err_deg, t, worst)[1] >= hm

    if not e_ok(0.0) or not h_ok(hi_deg):
        return None
    if e_ok(hi_deg):
        a = hi_deg
    else:
        lo_, hi_ = 0.0, hi_deg
        while hi_ - lo_ > tol_deg:
            m = 0.5 * (lo_ + hi_)
            lo_, hi_ = (m, hi_) if e_ok(m) else (lo_, m)
        a = lo_
    if h_ok(0.0):
        b = 0.0
    else:
        lo_, hi_ = 0.0, hi_deg
        while hi_ - lo_ > tol_deg:
            m = 0.5 * (lo_ + hi_)
            lo_, hi_ = (lo_, m) if h_ok(m) else (m, hi_)
        b = hi_
    return (b, a) if b <= a + 1e-12 else None


def tilt_capability(cfg, lib, t: float | None = None, tilt_err_deg: float = 0.7,
                    worst: bool = True, seat=None) -> dict:
    """R4-02: three DIFFERENT quantities, never substituted for each other:
      requested_max_tilt_deg      - the product requirement (cfg.tilt_max_deg)
      max_individually_feasible   - the largest angle where SOME head works
      contiguous_from_zero        - end of the connected component of the
                                    union of head windows that contains 0
    plus the exact windows and the gaps inside [0, requested]."""
    t = cfg.acrylic_t if t is None else t
    seat = seat or lib.seats[len(lib.seats) // 2]
    wins = {h: head_window(cfg, lib, seat, h, t, tilt_err_deg, worst) for h in lib.head_options()}
    iv = sorted(w for w in wins.values() if w)
    comps = []
    for lo, hi in iv:
        if comps and lo <= comps[-1][1] + 1e-9:
            comps[-1][1] = max(comps[-1][1], hi)
        else:
            comps.append([lo, hi])
    contig = comps[0][1] if comps and comps[0][0] <= 1e-9 else None
    req = cfg.tilt_max_deg
    gaps, cur = [], 0.0
    for lo, hi in comps:
        if lo > cur + 1e-9 and cur < req:
            gaps.append([round(cur, 6), round(min(lo, req), 6)])
        cur = max(cur, hi)
    if cur < req:
        gaps.append([round(cur, 6), round(req, 6)])
    return {"t_mm": t, "worst_case": worst, "tilt_err_deg": tilt_err_deg,
            "requested_max_tilt_deg": req,
            "windows_deg": {str(h): (None if w is None else [round(w[0], 6), round(w[1], 6)]) for h, w in wins.items()},
            "max_individually_feasible_deg": round(max((w[1] for w in iv), default=float("nan")), 6) if iv else None,
            "contiguous_from_zero_deg": None if contig is None else round(contig, 6),
            "gaps_below_requested_deg": gaps,
            "meets_requested": bool(contig is not None and contig >= req - 1e-9)}


def sku_tilt_table(cfg, lib, t: float, tilt_err_deg: float = 0.7, step_deg: float = 0.05) -> list[dict]:
    """Per finished SKU (seat x head): EXACT nominal and worst-case tilt
    windows (head_window, bisection) and the minimum usable engagement /
    hidden margin over the worst window.  Thresholds: usable engagement >=
    engage_min AND hidden >= hide_margin, independently (R4-01).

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
    a box at a corner.  Necessary condition for ANY head (h cancels; both
    thresholds hold separately, so their SUM must hold - R4-01):
        t sec th - 2 rh tan th - ch >= engage_min + hide_margin.
    The converse is false (e = hidden = 0.15 has sum 0.3 but fails both),
    so this is only a prefilter; acceptance always checks both."""
    rows = []
    seen = {}
    for s in lib.seats:
        for h in lib.head_options():
            ch = lib.chamfer_len(h)
            key = (round(lib.seat_radius(s), 6), round(lib.head_radius(s), 6), h)
            if key not in seen:  # the tilt window depends on the cross-section only
                nom = head_window(cfg, lib, s, h, t, tilt_err_deg, worst=False)
                wor = head_window(cfg, lib, s, h, t, tilt_err_deg, worst=True)
                emin = hmin = None
                if wor:
                    # e_min is smallest at the upper end, hidden_min at the lower end
                    emin = round(_e_h_min(cfg, lib, s, h, math.radians(wor[1]), tilt_err_deg, t)[0], 4)
                    hmin = round(_e_h_min(cfg, lib, s, h, math.radians(wor[0]), tilt_err_deg, t)[1], 4)
                seen[key] = (nom, wor, emin, hmin)
            nom, wor, emin, hmin = seen[key]
            rows.append({"sku": lib.code(s, h), "seat_z": s.z, "shoulder_d": round(2 * lib.seat_radius(s), 3),
                         "head_d": round(2 * lib.head_radius(s), 3), "head_len": h, "fillet_r": lib.r_f,
                         "chamfer": round(ch, 3), "t_mm": t,
                         "engage_min": cfg.pins.engage_min, "hide_margin": cfg.pins.hide_margin,
                         "nominal_tilt_range_deg": [round(nom[0], 4), round(nom[1], 4)] if nom else None,
                         "worst_tilt_range_deg": [round(wor[0], 4), round(wor[1], 4)] if wor else None,
                         "engagement_usable_worst_min": emin, "hidden_worst_min": hmin,
                         "status": "feasible" if wor else "INFEASIBLE at every tilt (worst case, this catalogue and tolerance profile)"})
    return rows
