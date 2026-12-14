"""A4 / B2 - full-volume collision and clearance checks (FCL on exact solids).

Bodies: every plate (full thickness, with its holes), every pin (circumscribed
polygons = conservative), keyhole screw-head keep-outs.
Checks:
  piece-piece    : intersection, 3D clearance < gap_min
  pin-piece      : intersection / clearance < pin_piece_clearance (non-own pins)
  own pin-piece  : pin lowered by eps must NOT intersect (no interference) and
                   must be within eps+0.05 (it really touches = seated)
  pin-pin        : intersection / clearance < 0.3
  keepout-*      : screw head volume must be free
  piece-base     : lowest point of every plate >= h_min
  pin tip        : tip must stay below the plate's top face (hidden, no snag)
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import fcl
import numpy as np

from .meshes import keyhole_keepout_manifold, piece_manifold, pin_manifold, to_trimesh
from .model import Design


@dataclass
class Body:
    name: str
    kind: str  # piece | pin | keepout
    ref: object
    obj: fcl.CollisionObject
    lo: np.ndarray
    hi: np.ndarray


def _fcl(mesh):
    bvh = fcl.BVHModel()
    bvh.beginModel(len(mesh.vertices), len(mesh.faces))
    bvh.addSubModel(np.asarray(mesh.vertices, float), np.asarray(mesh.faces, np.int32))
    bvh.endModel()
    return fcl.CollisionObject(bvh, fcl.Transform())


def _body(name, kind, ref, manifold):
    tm = to_trimesh(manifold)
    return Body(name, kind, ref, _fcl(tm), tm.bounds[0], tm.bounds[1])


def collide(a: Body, b: Body) -> bool:
    req = fcl.CollisionRequest(num_max_contacts=1, enable_contact=False)
    res = fcl.CollisionResult()
    fcl.collide(a.obj, b.obj, req, res)
    return bool(res.is_collision)


def distance(a: Body, b: Body) -> float:
    if collide(a, b):
        return -1.0
    req = fcl.DistanceRequest(enable_nearest_points=False)
    res = fcl.DistanceResult()
    return float(fcl.distance(a.obj, b.obj, req, res))


def _aabb_gap(a: Body, b: Body) -> float:
    d = np.maximum(0, np.maximum(a.lo - b.hi, b.lo - a.hi))
    return float(np.linalg.norm(d))


class Checker:
    def __init__(self, des: Design):
        self.des = des
        self.bodies: dict[str, Body] = {}
        self.rebuild()

    def rebuild(self, piece_ids=None):
        des = self.des
        ids = des.pieces.keys() if piece_ids is None else piece_ids
        for pid in ids:
            p = des.pieces[pid]
            self.bodies[f"piece:{pid}"] = _body(f"piece:{pid}", "piece", p, piece_manifold(des, p))
        if piece_ids is None:
            for q in des.pins.values():
                m = pin_manifold(des.lib, q.seat(des.lib), des.cfg.base.thickness, q.xy, conservative=True)
                self.bodies[f"pin:{q.id}"] = _body(f"pin:{q.id}", "pin", q, m)
            for i, k in enumerate(des.keyholes):
                self.bodies[f"keepout:{i}"] = _body(f"keepout:{i}", "keepout", k, keyhole_keepout_manifold(des, k))

    # --------------------------------------------------------------- pairs
    def pair_issue(self, a: Body, b: Body):
        cfg = self.des.cfg
        kinds = {a.kind, b.kind}
        if kinds == {"piece"}:
            lim, typ = cfg.gap_min, "piece-piece"
        elif kinds == {"pin", "piece"}:
            pin, piece = (a, b) if a.kind == "pin" else (b, a)
            if pin.ref.piece_id == piece.ref.id:
                return None  # own pin: checked separately
            lim, typ = cfg.pin_piece_clearance, "pin-piece"
        elif kinds == {"pin"}:
            lim, typ = 0.3, "pin-pin"
        elif "keepout" in kinds:
            if kinds == {"keepout"}:
                return None
            lim, typ = 0.2, "keepout"
        else:
            return None
        if _aabb_gap(a, b) >= lim:
            return None
        d = distance(a, b)
        if d < lim:
            return {"type": typ, "a": a.name, "b": b.name, "distance": round(d, 4), "limit": lim,
                    "severity": "error", "what": "intersection" if d < 0 else "clearance too small"}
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
        des = self.des
        issues, worst = [], 0.0
        for p in des.pieces.values():
            pb = self.bodies[f"piece:{p.id}"]
            for q in des.own_pins(p):
                m = pin_manifold(des.lib, q.seat(des.lib), des.cfg.base.thickness, q.xy, conservative=True)
                low = _body("tmp", "pin", q, m.translate((0, 0, -eps)))
                d = distance(pb, low)
                worst = max(worst, d)
                if d < 0:
                    issues.append({"type": "own-pin", "a": pb.name, "b": f"pin:{q.id}", "distance": d,
                                   "severity": "error", "what": "pin interferes with its own plate (hole too small?)"})
                elif d > eps + 0.05:
                    issues.append({"type": "own-pin", "a": pb.name, "b": f"pin:{q.id}", "distance": round(d, 4),
                                   "severity": "error", "what": "plate does not rest on the pin shoulder"})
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
                r = des.lib.radius(s.tier + 1)
                ring = q.xy + r * np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [.7071, .7071], [-.7071, -.7071],
                                            [.7071, -.7071], [-.7071, .7071]])
                topmin = float(np.min(p.plane.z(ring[:, 0], ring[:, 1])))
                tip = des.pin_top(q)
                if tip > topmin - 0.05:
                    issues.append({"type": "pin-tip", "a": f"pin:{q.id}", "value": round(tip - topmin, 3),
                                   "severity": "warning", "what": "pin tip reaches the visible face"})
        return issues

    def run_all(self):
        issues = self.check_pairs()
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
