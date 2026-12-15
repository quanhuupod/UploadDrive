"""R4 independent NONLINEAR pose oracle (R4-03, R4-04, R4-05, R4-06).

Nothing here is linearised and nothing reuses the worst-case engine's
envelope algebra. For one plate and one tolerance REALISATION it

1. rebuilds the exact bottom-face plane from the three shoulder contacts
   (support function of a shoulder = disc(R - rf) at z_s - rf  (+)  ball(rf)):
       nx ax + ny ay + (R - rf) sqrt(nx^2 + ny^2) + nz (z_s - rf) + rf = d
   solved with Newton (3 equations, unknowns nx, ny, d);
2. moves the rigid plate onto that plane with an EXACT rotation:
   frame (U', V', N') = Rmin(N -> N') (U, V, N), then an in-plane rotation
   w (cos/sin) and translation (a, b);
3. requires every pin head (vertical cylinder of radius rh_LMC through the
   tilted axis position at head height) to stay inside the vertical
   see-through passage of its actual hole (prism along N', top outline
   enlarged to LMC, position error f_i):  passage = T_xy  n  (T_xy - t n'_xy);
4. returns, for every plate vertex p (top and bottom), the exact
   displacement  d(p) = T_actual(p) - T_nominal(p)  maximised along given
   directions over all feasible (a, b, w).

For fixed w the constraint set in (a, b) is an intersection of convex
polygons (the passages translate linearly with (a, b)) and the objective is
linear, so the optimum is at a vertex: computed exactly with shapely. w is
gridded finely (its effect is smooth); the grid step is reported.
"""
from __future__ import annotations

import math

import numpy as np
from shapely import affinity
from shapely.geometry import MultiPoint, Point, Polygon


def _rmin(a, b):
    """Rotation matrix taking unit vector a to unit vector b (minimal)."""
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(a @ b)
    s = float(np.linalg.norm(v))
    if s < 1e-15:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / (s * s))


def solve_bottom_plane(shoulders, n0, d0, iters=60):
    """shoulders: list of (ax, ay, z_s, R, rf). Returns unit N (nz > 0), d with
    max_{shoulder} N.x = d for all three (plate bottom tangent to each)."""
    x = np.array([n0[0], n0[1], d0], float)

    def F(x):
        nx, ny, d = x
        nz = math.sqrt(max(1e-12, 1 - nx * nx - ny * ny))
        h = math.hypot(nx, ny)
        return np.array([nx * ax + ny * ay + (R - rf) * h + nz * (zs - rf) + rf - d
                         for ax, ay, zs, R, rf in shoulders])

    for _ in range(iters):
        f = F(x)
        if np.max(np.abs(f)) < 1e-13:
            break
        J = np.zeros((3, 3))
        eps = 1e-8
        for k in range(3):
            dx = np.zeros(3)
            dx[k] = eps
            J[:, k] = (F(x + dx) - F(x - dx)) / (2 * eps)
        x = x - np.linalg.solve(J, f)
    nx, ny, d = x
    nz = math.sqrt(1 - nx * nx - ny * ny)
    return np.array([nx, ny, nz]), float(d), float(np.max(np.abs(F(x))))


class PlateOracle:
    """Exact pose oracle of one plate of a built design."""

    def __init__(self, des, p, n_circle: int = 96, ribs_centre: bool | None = None):
        self.des, self.p = des, p
        cfg, lib = des.cfg, des.lib
        self.tp = cfg.tolerances
        self.t = des.t
        self.plane = p.plane
        P0, U, V, N = p.plane.frame()
        self.P0, self.U, self.V, self.N = P0, U, V, N
        self.uv = des.outline_uv(p)
        self.pins = des.own_pins(p)
        self.holes = {h["pin"]: h for h in des.holes_uv(p) if h["kind"] == "seat"}
        self.hole_uv = {}
        for q in self.pins:
            h = self.holes[q.id]
            if h.get("shape") == "poly":
                poly = Polygon(h["poly"])
            else:
                c, A, B, ang = h["center"], h["a"], h["b"], h["angle"]
                th = np.linspace(0, 2 * math.pi, n_circle, endpoint=False)
                e = np.column_stack([A * np.cos(th), B * np.sin(th)])
                rot = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
                poly = Polygon(e @ rot.T / math.cos(math.pi / n_circle) + c)  # circumscribed (actual cut)
            self.hole_uv[q.id] = poly
        self.seat = {q.id: q.seat(lib) for q in self.pins}
        self.R = {q.id: lib.seat_radius(self.seat[q.id]) for q in self.pins}
        self.rf = lib.r_f
        self.rh = {q.id: lib.head_radius(self.seat[q.id]) for q in self.pins}
        self.head_top = {q.id: des.pin_top(q) for q in self.pins}
        # crush-rib centring of A/B heads: follow the engine's assumption
        # unless told otherwise (it is UNVALIDATED - run both)
        from .worstcase import ribs_center
        if ribs_centre is None:
            self.centred = {q.id: ribs_center(cfg, lib, self.seat[q.id]) and q.role in ("A", "B", "U")
                            for q in self.pins}
        else:
            self.centred = {q.id: bool(ribs_centre) and q.role in ("A", "B", "U") for q in self.pins}

    # ------------------------------------------------------------ nominal
    def X_nom(self, uv, w):
        return self.P0 + uv[:, :1] * self.U + uv[:, 1:2] * self.V + w * self.N

    # ------------------------------------------------------- realisation
    def realise(self, rng, extreme=True):
        """Random tolerance realisation (each scalar at +-max if extreme)."""
        tp = self.tp
        pick = (lambda m: m * rng.choice([-1.0, 1.0])) if extreme else (lambda m: m * rng.uniform(-1, 1))
        r = {}
        for q in self.pins:
            ang0, ang1, ang2 = rng.uniform(0, 2 * math.pi, 3)
            e0 = (tp.base_hole_pos + tp.plug_play) * (1.0 if extreme else rng.uniform(0, 1))
            phi = math.radians(tp.perpendicularity_deg) * (1.0 if extreme else rng.uniform(0, 1))
            f = tp.hole_pos * (1.0 if extreme else rng.uniform(0, 1))
            r[q.id] = {"e0": e0 * np.array([math.cos(ang0), math.sin(ang0)]),
                       "tilt": math.tan(phi) * np.array([math.cos(ang1), math.sin(ang1)]),
                       "dz": pick(tp.shoulder_z) + pick(tp.base_flatness),
                       "dR": pick(tp.tol("seat_d") / 2), "drf": pick(tp.fillet_r),
                       "f": f * np.array([math.cos(ang2), math.sin(ang2)])}
        return r

    def zero(self):
        return {q.id: {"e0": np.zeros(2), "tilt": np.zeros(2), "dz": 0.0, "dR": 0.0, "drf": 0.0,
                       "f": np.zeros(2)} for q in self.pins}

    # ------------------------------------------------------------- solve
    def actual_plane(self, r):
        sh = []
        for q in self.pins:
            s, e = self.seat[q.id], r[q.id]
            zs = s.z + e["dz"]
            axy = np.asarray(q.xy, float) + e["e0"] + zs * e["tilt"]
            sh.append((axy[0], axy[1], zs, self.R[q.id] + e["dR"], max(self.rf + e["drf"], 0.0)))
        Nb = self.N
        db = float(Nb @ (self.P0 - self.t * self.N))
        Nn, d, res = solve_bottom_plane(sh, Nb[:2], db)
        return Nn, d, res

    def pose_problem(self, r, Nn, d, w, lmc=True, skip=(), slack=None):
        """For in-plane rotation w: affine maps of the plate under (a, b) and
        the feasible (a, b) polygon (None if empty)."""
        Rm = _rmin(self.N, Nn)
        U1, V1 = Rm @ self.U, Rm @ self.V
        # origin on the actual TOP plane, vertically above/below P0
        dtop = d + self.t
        z0 = (dtop - Nn[0] * self.P0[0] - Nn[1] * self.P0[1]) / Nn[2]
        O1 = np.array([self.P0[0], self.P0[1], z0])
        cw, sw = math.cos(w), math.sin(w)
        Ux = cw * U1 + sw * V1      # image of plate axis u
        Vx = -sw * U1 + cw * V1     # image of plate axis v
        T = np.column_stack([U1[:2], V1[:2]])  # XY effect of (a, b)
        tp = self.tp
        grow = (tp.hole_d / 2 + tp.hole_taper / 2) if lmc else 0.0
        feas = None
        sets = []
        for q in self.pins:
            if q.id in skip or q.role in skip:
                continue
            e = r[q.id]
            hp = affinity.translate(self.hole_uv[q.id], *e["f"])
            if grow:
                hp = hp.buffer(grow, 8)
            huv = np.asarray(hp.exterior.coords)[:-1]
            top = O1 + huv[:, :1] * Ux + huv[:, 1:2] * Vx
            Txy = Polygon(top[:, :2])
            shift = self.t * Nn[:2]
            pas = Txy.intersection(affinity.translate(Txy, -shift[0], -shift[1]))
            if self.centred[q.id]:
                # ribs centre the head: axis on the medial set of the passage
                # (centre point of a round passage, centre segment of a slot)
                from shapely.ops import polylabel
                r_in = pas.exterior.distance(polylabel(pas, 1e-4))
                Kxy = pas.buffer(-(r_in - 2e-4), 8).convex_hull
                if tp.rib_centering_error > 0:   # R5-13 bounded centring error
                    fit = pas.buffer(-(self.rh[q.id] - (tp.tol("head_d") / 2 if lmc else 0.0)), 16)
                    Kxy = Kxy.buffer(tp.rib_centering_error, 16)
                    if not fit.is_empty:
                        Kxy = Kxy.intersection(fit)
            else:
                rh = self.rh[q.id] - (tp.tol("head_d") / 2 if lmc else 0.0)
                Kxy = pas.buffer(-rh, 16)
            if Kxy.is_empty:
                if slack is not None and self.centred[q.id]:
                    from shapely.ops import polylabel
                    Kxy = polylabel(pas, 1e-4).buffer(1e-9, 4)  # degenerate passage: its pole
                else:
                    return None
            axy = np.asarray(q.xy, float) + e["e0"] + self.head_top[q.id] * e["tilt"]
            # axis must lie in Kxy + T (a, b)  <=>  T (a, b) in axy - Kxy
            Tinv = np.linalg.inv(T)
            pts = np.asarray(Kxy.exterior.coords)[:-1]
            ab = (axy - pts) @ Tinv.T
            Pab = MultiPoint([tuple(x) for x in ab]).convex_hull  # K convex -> exact
            if slack is not None:
                sets.append(Pab)
                continue
            feas = Pab if feas is None else feas.intersection(Pab)
            if feas.is_empty:
                return None
        if slack is not None:
            return {"O1": O1, "Ux": Ux, "Vx": Vx, "U1": U1, "V1": V1, "N1": Nn, "sets": sets}
        return {"O1": O1, "Ux": Ux, "Vx": Vx, "U1": U1, "V1": V1, "N1": Nn, "feas": feas}

    @staticmethod
    def _violation(sets, hi=1.0, tol=1e-7):
        """Smallest s >= 0 with  intersection_i (P_i + s*disc)  non-empty
        (bisection; P_i convex)."""
        def ok(s):
            acc = None
            for P in sets:
                Q = P.buffer(s, 32) if s > 0 else P
                acc = Q if acc is None else acc.intersection(Q)
                if acc.is_empty:
                    return False
            return True
        if ok(0.0):
            return 0.0
        lo = 0.0
        while not ok(hi):
            hi *= 2
            if hi > 100:
                return math.inf
        while hi - lo > tol:
            m = 0.5 * (lo + hi)
            lo, hi = (lo, m) if ok(m) else (m, hi)
        return hi

    def exact_pose(self, r, Nn, d, w_max, lmc=True, n_w=121, tol=2e-5, starts=3):
        """Pose for rigidly-centred heads, where the feasible set can be a
        single rotation w* (A on a point, B on a line): minimise the
        violation s(w) over w (grid, then bounded Brent from the `starts`
        best grid minima). Returns ((w, pp), v) with an EXACT WITNESS when
        v <= tol mm, else (None, v). R5-07: None means 'no witness found by
        this LOCAL search' = UNKNOWN, never geometric infeasibility."""
        from scipy.optimize import minimize_scalar

        def f(w):
            pp = self.pose_problem(r, Nn, d, w, lmc, slack=True)
            return math.inf if pp is None else self._violation(pp["sets"])
        ws = np.linspace(-w_max, w_max, n_w)
        vs = np.array([f(w) for w in ws])
        loc = [k for k in range(n_w) if vs[k] <= vs[max(k - 1, 0)] and vs[k] <= vs[min(k + 1, n_w - 1)]]
        loc = sorted(loc, key=lambda k: vs[k])[:starts] or [int(np.argmin(vs))]
        w_best, v_best = float(ws[loc[0]]), float(vs[loc[0]])
        for k in loc:
            a, b = ws[max(k - 1, 0)], ws[min(k + 1, n_w - 1)]
            res = minimize_scalar(f, bounds=(a, b), method="bounded", options={"xatol": 1e-9})
            if res.fun < v_best:
                w_best, v_best = float(res.x), float(res.fun)
        if v_best > tol:
            return None, v_best
        pp = self.pose_problem(r, Nn, d, w_best, lmc, slack=True)
        acc = None
        for P in pp["sets"]:
            Q = P.buffer(v_best + 1e-7, 32)
            acc = Q if acc is None else acc.intersection(Q)
        pp["feas"] = acc
        return (w_best, pp), v_best

    def max_displacement(self, r, dirs_fn, w_max=0.03, n_w=121, lmc=True):
        """max over feasible poses of n . d(p) for every plate vertex p (top
        and bottom) and every direction n = dirs_fn(N_nominal).
        Returns dict with 'max_proj' (nv x nd), 'max_norm' (nv), feasibility."""
        Nn, d, res = self.actual_plane(r)
        uv = self.uv
        Xn = np.vstack([self.X_nom(uv, 0.0), self.X_nom(uv, -self.t)])
        ws = np.concatenate([[0.0], np.linspace(-w_max, w_max, n_w)])
        dirs = dirs_fn(self.N)
        best = np.full((len(Xn), len(dirs)), -np.inf)
        bnorm = np.zeros(len(Xn))
        feasible_w = []
        for w in ws:
            pp = self.pose_problem(r, Nn, d, w, lmc)
            if pp is None:
                continue
            feasible_w.append(w)
            fe = pp["feas"]
            V = np.asarray(fe.exterior.coords)[:-1] if fe.geom_type == "Polygon" else np.asarray(fe.coords)
            cw, sw = math.cos(w), math.sin(w)
            base_t = pp["O1"] + uv[:, :1] * pp["Ux"] + uv[:, 1:2] * pp["Vx"]
            Xa0 = np.vstack([base_t, base_t - self.t * pp["N1"]])
            for ab in V:
                Xa = Xa0 + ab[0] * pp["U1"] + ab[1] * pp["V1"]
                D = Xa - Xn
                best = np.maximum(best, D @ np.asarray(dirs).T)
                bnorm = np.maximum(bnorm, np.linalg.norm(D, axis=1))
        exact_v = None
        if not feasible_w and any(self.centred.values()):
            sol, exact_v = self.exact_pose(r, Nn, d, w_max, lmc)
            if sol is not None:
                w, pp = sol
                feasible_w.append(w)
                fe = pp["feas"]
                V = np.asarray(fe.exterior.coords)[:-1]
                base_t = pp["O1"] + uv[:, :1] * pp["Ux"] + uv[:, 1:2] * pp["Vx"]
                Xa0 = np.vstack([base_t, base_t - self.t * pp["N1"]])
                for ab in V:
                    D = Xa0 + ab[0] * pp["U1"] + ab[1] * pp["V1"] - Xn
                    best = np.maximum(best, D @ np.asarray(dirs).T)
                    bnorm = np.maximum(bnorm, np.linalg.norm(D, axis=1))
        ok = len(feasible_w) > 0
        # R5-07: "feasible" = an exact witness pose exists (grid point or
        # exact_pose); otherwise UNKNOWN (local search), not "infeasible"
        status = "witness" if ok else "unknown_no_witness"
        edge = ok and (max(abs(min(feasible_w)), abs(max(feasible_w))) >= w_max * 0.999)
        return {"feasible": ok, "max_proj": best, "max_norm": bnorm, "plane_residual": res,
                "N_actual": Nn, "w_range": (min(feasible_w), max(feasible_w)) if ok else None,
                "w_grid_step": 2 * w_max / (n_w - 1), "w_hit_grid_edge": bool(edge),
                "exact_violation_mm": exact_v, "status": status}


def default_dirs(N):
    ez = np.array([0.0, 0.0, 1.0])
    U = np.array([1.0, 0.0, 0.0]) - N[0] * N
    U /= np.linalg.norm(U)
    V = np.cross(N, U)
    out = []
    for v in (U, V, N, ez, (U + N) / math.sqrt(2), (V + N) / math.sqrt(2),
              (U + V) / math.sqrt(2), (U - V) / math.sqrt(2)):
        out += [v, -v]
    return out
