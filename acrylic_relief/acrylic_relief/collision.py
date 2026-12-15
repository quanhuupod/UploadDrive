"""A4 / B2 / P0.9 / P0.11 - full-volume collision and clearance checks.

Broad phase : AABB, then FCL (BVH on the exact meshes) for distances.
Narrow phase: manifold3d boolean INTERSECTION VOLUME for every pair whose
              boxes overlap. FCL alone tests surfaces only and misses one solid
              fully inside another (cube 2^3 inside cube 10^3: FCL says no
              collision, distance 4); the boolean volume (8 mm^3) does not.
Result kinds: penetration (volume > VOL_EPS) | touching (volume ~0 but FCL
              contact) | clearance too small | ok.
Conservative tessellation: pins are CIRCUMSCRIBED polygons (bigger), plate
holes are INSCRIBED polygons (smaller, i.e. more material) - see
tessellation_bounds(). Every body is checked to be a valid, watertight,
positively oriented solid.

Clearance limits are WORST-CASE (R2 #11/#12, worstcase.py): two plates
must keep   nominal_gap >= residual_gap + closure_P(n) + closure_Q(-n)
(closure = M |n_par| + H |n_z| + D |n.N| along the separating direction
n for convex outlines, see worstcase.closure; direction-free bound on the
displacement magnitude |d| for non-convex outlines, worstcase.closure_any) and never less than gap_min (laser web). residual_gap =
gap_touch. Penetration is also judged by DEPTH, not only by VOL_EPS (R2 #26).

Seat contact (P0.11) is split into: penetration of the own pin (must be 0),
rest distance (plate within eps of the pin), and LOCATION of the nearest
point (must be on the shoulder fillet on the downhill side, not on the head,
the root fillet or the hole wall).
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import fcl
import numpy as np
from manifold3d import Manifold

from .meshes import keyhole_keepout_manifold, piece_manifold, pin_manifold, to_trimesh
from .model import Design

VOL_EPS = 1e-4  # mm^3
DEPTH_EPS = 2e-3  # mm: penetration depth below the tessellation error is numerical noise


@dataclass
class Body:
    name: str
    kind: str  # piece | pin | keepout
    ref: object
    obj: fcl.CollisionObject
    lo: np.ndarray
    hi: np.ndarray
    man: Manifold
    volume: float


def _fcl(mesh):
    bvh = fcl.BVHModel()
    bvh.beginModel(len(mesh.vertices), len(mesh.faces))
    bvh.addSubModel(np.asarray(mesh.vertices, float), np.asarray(mesh.faces, np.int32))
    bvh.endModel()
    return fcl.CollisionObject(bvh, fcl.Transform())


def solid_issues(name: str, m: Manifold) -> list[str]:
    """Validity of a solid: manifold status, watertight, oriented, volume > 0."""
    out = []
    from manifold3d import Error
    if m.status() != Error.NoError:
        out.append(f"{name}: manifold status {m.status()}")
    tm = to_trimesh(m)
    if not tm.is_watertight:
        out.append(f"{name}: not watertight")
    if not tm.is_winding_consistent:
        out.append(f"{name}: inconsistent face orientation")
    if m.volume() <= 0:
        out.append(f"{name}: non-positive volume (inverted)")
    return out


def _body(name, kind, ref, manifold):
    tm = to_trimesh(manifold)
    return Body(name, kind, ref, _fcl(tm), tm.bounds[0], tm.bounds[1], manifold, float(manifold.volume()))


def intersection_volume(a: Manifold, b: Manifold) -> float:
    return float((a ^ b).volume())


def collide(a: Body, b: Body) -> bool:
    req = fcl.CollisionRequest(num_max_contacts=1, enable_contact=False)
    res = fcl.CollisionResult()
    fcl.collide(a.obj, b.obj, req, res)
    return bool(res.is_collision)


def fcl_distance(a: Body, b: Body, nearest=False):
    req = fcl.DistanceRequest(enable_nearest_points=nearest)
    res = fcl.DistanceResult()
    d = float(fcl.distance(a.obj, b.obj, req, res))
    return (d, res.nearest_points) if nearest else d


def penetration_depth(m: Manifold) -> float:
    """INTERSECTION THICKNESS: the smallest extent of the intersection solid
    along its principal axes. R3 #6: this is NOT the minimum translation
    distance (a 2 mm cube inside a 10 mm cube: thickness 2, MTD 6) and is
    never used to ACCEPT a contact: any intersection volume > VOL_EPS is an
    error whatever its thickness; the thickness only promotes tiny-volume
    slivers to errors. Seat contacts use the analytic signed distance
    (seat_signed_distance)."""
    if m.is_empty():
        return 0.0
    V = np.asarray(m.to_mesh().vert_properties)[:, :3]
    if len(V) < 4:
        return 0.0
    C = V - V.mean(axis=0)
    _, _, Wt = np.linalg.svd(C, full_matrices=False)
    ext = (C @ Wt.T).max(axis=0) - (C @ Wt.T).min(axis=0)
    return float(ext.min())


def seat_signed_distance(des, p, q, n: int = 7200) -> float:
    """Signed distance (mm) between the shoulder fillet torus of pin q and
    the bottom half-space of plate p: min over the torus core circle of the
    distance to the bottom plane, minus r_f. 0 = tangent (seated), < 0 =
    penetration depth along the plate normal."""
    lib = des.lib
    seat = q.seat(lib)
    rf = lib.r_f
    Re = lib.seat_radius(seat) - rf
    ph = np.linspace(0, 2 * math.pi, n, endpoint=False)
    P = np.column_stack([q.xy[0] + Re * np.cos(ph), q.xy[1] + Re * np.sin(ph), np.full(n, seat.z - rf)])
    top = p.plane.lift(np.array([q.xy]))[0]
    N = p.plane.normal
    dist = (top - P) @ N - des.t   # >0: core point below the bottom face
    return float(dist.min() - rf)


def classify(a: Body, b: Body) -> tuple[str, float, float]:
    """(kind, signed distance, intersection volume). Distance < 0 means
    penetration (value = -depth); 0 means touching."""
    if _aabb_gap(a, b) <= 0:
        inter = a.man ^ b.man
        vol = float(inter.volume())
    else:
        inter, vol = None, 0.0
    if vol > VOL_EPS:
        return "penetration", -max(penetration_depth(inter), 1e-6), vol
    if inter is not None and vol > 1e-12:
        dep = penetration_depth(inter)
        if dep > DEPTH_EPS:
            return "penetration", -dep, vol
        # R4-09: a non-zero overlap below both thresholds is NOT proven to be
        # a harmless touch (thickness is not penetration depth): it is
        # classified as unresolved and reported, never silently accepted
        return "overlap-unresolved", 0.0, vol
    if collide(a, b):
        return "touching", 0.0, vol
    return "separate", fcl_distance(a, b), vol


def distance(a: Body, b: Body) -> float:
    return classify(a, b)[1]


def _aabb_gap(a: Body, b: Body) -> float:
    d = np.maximum(0, np.maximum(a.lo - b.hi, b.lo - a.hi))
    return float(np.linalg.norm(d))


def tessellation_bounds(des: Design) -> dict:
    """Max chordal error of every tessellated curve and its direction."""
    n = des.cfg.pins.segments
    rmax = max(des.cfg.pins.tier_diams + [des.cfg.pins.flange_d]) / 2
    amax = 0.0
    for p in des.pieces.values():
        for h in des.holes_uv(p):
            amax = max(amax, h.get("a", 0.0), h.get("rho", 0.0) + h.get("slot_half", 0.0))
    return {"pin_outward_max_mm": round(rmax * (1 / math.cos(math.pi / n) - 1), 5),
            "hole_inward_max_mm": round(amax * (1 - math.cos(math.pi / 64)), 5),
            "direction": "pins circumscribed (bigger), holes inscribed (smaller): both conservative"}


class Checker:
    def __init__(self, des: Design, play_aware: bool = True):
        self.des = des
        self.bodies: dict[str, Body] = {}
        self.play_aware = play_aware
        self.unc: dict[int, float] = {}
        self.pin_err: dict[str, float] = {}
        self.solid_problems: list[str] = []
        self.rib_overlap: dict[str, float] = {}
        self.seat_sd: dict[str, float] = {}
        self.rebuild()

    def _env(self, pid) -> dict:
        """Worst-case motion envelope of a piece (worstcase.piece_envelope)."""
        if not self.play_aware:
            return {"M_inplane_mm": 0.0, "Z_normal_mm": 0.0}
        if pid not in self.unc:
            from .tolerance import _load_deflection
            from .worstcase import piece_envelope
            p = self.des.pieces[pid]
            env = piece_envelope(self.des, p, load_deflection=_load_deflection(self.des, p)) or \
                {"M_inplane_mm": 0.0, "Z_normal_mm": 0.0}
            from shapely.geometry import Polygon
            P = Polygon(self.des.top_poly(p))
            env["convex"] = bool(P.is_valid and P.convex_hull.area - P.area <= 1e-6 * P.area)
            self.unc[pid] = env
        return self.unc[pid]

    def _uncertainty(self, pid):
        """(direction-free closure, 0) kept for callers of the old API."""
        from .worstcase import closure_any
        return closure_any(self._env(pid)), 0.0

    def _closure(self, pid, n):
        from .worstcase import closure, closure_any
        env = self._env(pid)
        if n is None or not env.get("convex", False):
            return closure_any(env)
        return closure(env, self.des.pieces[pid].plane.normal, n)

    def rebuild(self, piece_ids=None):
        des = self.des
        ids = des.pieces.keys() if piece_ids is None else piece_ids
        for pid in ids:
            p = des.pieces[pid]
            self.unc.pop(pid, None)
            m = piece_manifold(des, p, mode="solid")
            self.bodies[f"piece:{pid}"] = _body(f"piece:{pid}", "piece", p, m)
        if piece_ids is None:
            from .tolerance import pos_error_pin
            for q in des.pins.values():
                m = pin_manifold(des.lib, q.seat(des.lib), des.cfg.base.thickness, q.xy, conservative=True,
                                 head=des.pin_head(q))
                self.bodies[f"pin:{q.id}"] = _body(f"pin:{q.id}", "pin", q, m)
                self.pin_err[q.id] = pos_error_pin(des.cfg.tolerances, des.pin_top(q)) if self.play_aware else 0
            for i, k in enumerate(des.keyholes):
                self.bodies[f"keepout:{i}"] = _body(f"keepout:{i}", "keepout", k, keyhole_keepout_manifold(des, k))

    def validate_solids(self) -> list[dict]:
        out = []
        for b in self.bodies.values():
            for msg in solid_issues(b.name, b.man):
                out.append({"type": "solid-invalid", "a": b.name, "severity": "error", "what": msg})
        return out

    # --------------------------------------------------------------- pairs
    def limit(self, a: Body, b: Body, n=None):
        """Required nominal clearance. n: unit separating direction a -> b
        (from the nearest points); None -> direction-free (conservative)."""
        cfg = self.des.cfg
        kinds = {a.kind, b.kind}
        if kinds == {"piece"}:
            ca = self._closure(a.ref.id, None if n is None else n)
            cb = self._closure(b.ref.id, None if n is None else -np.asarray(n))
            return max(cfg.gap_min, cfg.gap_touch + ca + cb), "piece-piece"
        if kinds == {"pin", "piece"}:
            pin, piece = (a, b) if a.kind == "pin" else (b, a)
            if pin.ref.piece_id == piece.ref.id:
                return None, None  # own pin: checked separately
            npc = None if n is None else (np.asarray(n) if a is piece else -np.asarray(n))
            cp = self._closure(piece.ref.id, npc)
            return max(cfg.pin_piece_clearance, cfg.gap_touch + cp + self.pin_err.get(pin.ref.id, 0.0)), "pin-piece"
        if kinds == {"pin"}:
            return 0.3 + sum(self.pin_err.get(x.ref.id, 0.0) for x in (a, b)), "pin-pin"
        if "keepout" in kinds and kinds != {"keepout"}:
            return 0.2, "keepout"
        return None, None

    def pair_issue(self, a: Body, b: Body):
        lim, typ = self.limit(a, b)
        if lim is None or _aabb_gap(a, b) >= lim:
            return None
        kind, d, vol = classify(a, b)
        if kind == "separate":
            d, (pa, pb) = fcl_distance(a, b, nearest=True)
            n = (np.asarray(pb) - np.asarray(pa)) / max(d, 1e-12)
            lim, typ = self.limit(a, b, n)
        if d < lim:
            return {"type": typ, "a": a.name, "b": b.name, "distance": round(d, 4), "limit": round(lim, 4),
                    "residual_required": self.des.cfg.gap_touch,
                    "volume_mm3": round(vol, 5), "severity": "error", "gate": "nominal_collision"
                    if kind != "separate" else "worst_case_tolerance",
                    "what": {"penetration": "solid intersection", "touching": "touching (zero clearance)",
                             "overlap-unresolved": "overlap below VOL_EPS and thickness below DEPTH_EPS: "
                                                   "not classified, treated as contact (R4-09)"}.get(
                        kind, "nominal gap < residual gap + worst-case closure")}
        return None

    def check_pairs(self, names=None):
        issues = []
        bodies = list(self.bodies.values())
        if names is None:
            pairs = itertools.combinations(bodies, 2)
        else:
            sel = [self.bodies[n] for n in names]
            pairs = {tuple(sorted((a.name, b.name))): (a, b) for a in sel for b in bodies if a is not b}.values()
        for a, b in pairs:
            it = self.pair_issue(a, b)
            if it:
                issues.append(it)
        return issues

    def check_own_pins(self, eps: float = 0.01):
        """P0.11: penetration / rest distance / contact location."""
        des, lib = self.des, self.des.lib
        issues, worst = [], 0.0
        for p in des.pieces.values():
            pb = self.bodies[f"piece:{p.id}"]
            dh = p.plane.downhill()
            for q in des.own_pins(p):
                seat = q.seat(lib)
                m = pin_manifold(lib, seat, des.cfg.base.thickness, q.xy, conservative=True,
                                 head=des.pin_head(q))
                low = _body("tmp", "pin", q, m.translate((0, 0, -eps)))
                vol = intersection_volume(pb.man, low.man)
                if 1e-12 < vol <= VOL_EPS:
                    # R4-09: below VOL_EPS is not automatically safe
                    dep = penetration_depth(pb.man ^ low.man)
                    kind = "error" if dep > DEPTH_EPS else "warning"
                    issues.append({"type": "own-pin-overlap-small" if kind == "error" else "overlap-unresolved",
                                   "a": pb.name, "b": f"pin:{q.id}", "volume_mm3": round(vol, 7),
                                   "thickness_mm": round(dep, 5), "severity": kind, "gate": "nominal_collision",
                                   "what": "own pin overlaps its plate below VOL_EPS; thickness "
                                           + ("above DEPTH_EPS -> penetration" if kind == "error" else
                                              "below DEPTH_EPS -> UNRESOLVED (not proven to be a touch)")})
                if vol > VOL_EPS:
                    issues.append({"type": "own-pin", "a": pb.name, "b": f"pin:{q.id}", "distance": -1.0,
                                   "volume_mm3": round(vol, 5), "severity": "error",
                                   "what": "pin interferes with its own plate (hole too small?)"})
                    continue
                # R2 #24: compliant ribs are a separate body: their overlap with the
                # plate is the intended interference and must stay within its bound
                if des.cfg.pins.retention == "ribs" and q.role in ("A", "B", "U"):
                    from .meshes import rib_manifold
                    from .worstcase import rib_worst_interference
                    rib = rib_manifold(lib, seat, des.pin_head(q), q.xy)
                    rv = intersection_volume(pb.man, rib)
                    rb = rib_worst_interference(des.cfg, lib, seat)
                    hz = max(des.pin_head(q) - des.cfg.pins.head_chamfer - 0.3, 0.3)
                    bound = des.cfg.pins.rib_count * des.cfg.pins.rib_width * hz * max(rb["interference_max"], 0) * 1.5
                    self.rib_overlap[q.id] = round(rv, 5)
                    if rv > bound + 1e-6:
                        issues.append({"type": "rib-overlap", "a": pb.name, "b": f"pin:{q.id}",
                                       "volume_mm3": round(rv, 5), "limit": round(bound, 5), "severity": "error",
                                       "gate": "nominal_collision",
                                       "what": "rib/plate overlap larger than the rib interference allows"})
                # R3 #6: ANALYTIC signed distance of the shoulder fillet torus to
                # the plate bottom half-space (exact, no tessellation): negative
                # = penetration (along the plate normal, i.e. the minimum
                # translation for this pair of primitives)
                sd = seat_signed_distance(des, p, q)
                self.seat_sd[q.id] = round(sd, 6)
                if sd < -DEPTH_EPS:
                    issues.append({"type": "own-pin", "a": pb.name, "b": f"pin:{q.id}", "distance": round(sd, 5),
                                   "severity": "error", "gate": "nominal_collision",
                                   "what": "analytic: shoulder fillet penetrates the plate bottom"})
                    continue
                d, (pa, pp) = fcl_distance(pb, low, nearest=True)
                worst = max(worst, d)
                if d > eps + 0.05:
                    issues.append({"type": "own-pin", "a": pb.name, "b": f"pin:{q.id}", "distance": round(d, 4),
                                   "severity": "error", "what": "plate does not rest on the pin shoulder"})
                    continue
                # contact location on the pin (undo the eps shift)
                c = np.asarray(pp, float) + np.array([0, 0, eps])
                rad = c[:2] - q.xy
                r = float(np.linalg.norm(rad))
                R, rf = lib.seat_radius(seat), lib.r_f
                ok_z = seat.z - rf - 0.06 <= c[2] <= seat.z + 0.06
                rmax = R / math.cos(math.pi / des.cfg.pins.segments) + 0.03
                if p.plane.tilt < math.radians(1.0):
                    # (near-)flat plate: bears on the whole shoulder annulus
                    ok_r = lib.head_radius(seat) + des.cfg.pins.root_fillet <= r <= rmax
                    ok_dir = True
                else:
                    ok_r = R - rf - 0.12 <= r <= rmax
                    ok_dir = float(np.dot(rad / max(r, 1e-9), dh)) > 0.8
                if not (ok_z and ok_r and ok_dir):
                    issues.append({"type": "seat-contact-location", "a": pb.name, "b": f"pin:{q.id}",
                                   "severity": "error", "contact": np.round(c, 3).tolist(),
                                   "what": "nearest point is not on the downhill shoulder edge"})
        return issues, worst

    def check_analytic(self):
        des, cfg = self.des, self.des.cfg
        issues = []
        for p in des.pieces.values():
            bot = des.bottom_vertices3d(p)[:, 2]
            if bot.min() < cfg.h_min - 1e-6:
                issues.append({"type": "piece-base", "a": f"piece:{p.id}", "value": round(float(bot.min()), 3),
                               "limit": cfg.h_min, "severity": "error", "what": "plate too close to base"})
            top = des.top_vertices3d(p)[:, 2]
            if top.max() > cfg.h_max + 1e-6:
                issues.append({"type": "height", "a": f"piece:{p.id}", "value": round(float(top.max()), 3),
                               "limit": cfg.h_max, "severity": "error", "what": "plate above h_max"})
            if np.degrees(p.plane.tilt) > cfg.tilt_max_deg + 1e-6:
                issues.append({"type": "tilt", "a": f"piece:{p.id}", "value": round(float(np.degrees(p.plane.tilt)), 3),
                               "limit": cfg.tilt_max_deg, "severity": "error", "what": "tilt above max"})
            for q in des.own_pins(p):
                s = q.seat(des.lib)
                head = des.pin_head(q)
                e = des.lib.engagement(s, head, p.plane.tilt)
                hm = des.lib.hidden_margin(s, head, p.plane.tilt, des.t)
                if e < cfg.pins.engage_min - 1e-6:
                    issues.append({"type": "head-engagement", "a": f"pin:{q.id}", "value": round(e, 3),
                                   "limit": cfg.pins.engage_min,
                                   "severity": "error" if des.lib.single else "warning",
                                   "what": "head does not reach the uphill hole wall: plate can slide downhill off the pin"})
                if hm < cfg.pins.hide_margin - 1e-6:
                    sev = "warning" if cfg.pins.retention in ("cap", "snap") else "error"
                    if not des.lib.single:
                        sev = "warning"
                    issues.append({"type": "pin-tip", "a": f"pin:{q.id}", "value": round(hm, 3),
                                   "severity": sev, "what": "pin tip reaches/near the visible face"})
        return issues

    def run_all(self):
        issues = self.validate_solids()
        issues += self.check_pairs()
        own, worst = self.check_own_pins()
        issues += own + self.check_analytic()
        return issues, {"own_pin_contact_max_distance": round(worst, 4)}


def min_piece_distances(des: Design, checker: Checker) -> dict:
    """Minimum 3D distance from each piece to any other piece (diagnostics)."""
    out = {}
    pcs = [b for b in checker.bodies.values() if b.kind == "piece"]
    for a, b in itertools.combinations(pcs, 2):
        if _aabb_gap(a, b) > 5:
            continue
        d = distance(a, b)
        for n in (a.name, b.name):
            out[n] = min(out.get(n, 1e9), d)
    return out
