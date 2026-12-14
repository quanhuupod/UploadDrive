"""Single source of truth: the Design.

Primary data (persisted in design.json and sufficient to regenerate every
output): config, per-piece design polygon / colour / top plane / per-edge
offsets, per-pin axis position and seat (shank, tier), base keyholes.
Everything else (3D vertices, cut paths, holes, meshes, BOM...) is DERIVED
by the functions here, so previews and production files cannot diverge.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from shapely.geometry import Polygon

from .config import Config
from .geometry import Plane, ellipse_points, ensure_ccw, offset_polygon_edges
from .pins import PinLibrary, Seat, ellipse_hole

SCHEMA = "acrylic_relief.design/1"


@dataclass
class PinInst:
    id: str
    piece_id: int
    x: float
    y: float
    shank: float
    tier: int

    def seat(self, lib: PinLibrary) -> Seat:
        return lib.seat_by_code(self.shank, self.tier)

    @property
    def xy(self) -> np.ndarray:
        return np.array([self.x, self.y])

    def to_dict(self):
        return {"id": self.id, "piece_id": self.piece_id, "x": self.x, "y": self.y,
                "shank": self.shank, "tier": self.tier}


@dataclass
class Piece:
    id: int
    label: str
    color: str
    design_poly: np.ndarray            # CCW, XY, mm (front-view art polygon)
    plane: Plane
    edge_offsets: list[float]          # per design edge, + outward
    edge_neighbors: list[int | None]   # neighbour piece id per edge (None = border)
    pin_ids: list[str] = field(default_factory=list)
    clearance_pin_ids: list[str] = field(default_factory=list)
    source: list[str] = field(default_factory=list)   # input polygon ids (merge/split trace)
    order: int = 0                     # assembly step

    def to_dict(self):
        return {"id": self.id, "label": self.label, "color": self.color,
                "design_poly": self.design_poly.tolist(),   # full precision: exact regeneration
                "plane": self.plane.to_dict(), "edge_offsets": [float(o) for o in self.edge_offsets],
                "edge_neighbors": self.edge_neighbors, "pin_ids": self.pin_ids,
                "clearance_pin_ids": self.clearance_pin_ids, "source": self.source, "order": self.order}

    @classmethod
    def from_dict(cls, d):
        return cls(id=int(d["id"]), label=d["label"], color=d["color"],
                   design_poly=np.asarray(d["design_poly"], float), plane=Plane.from_dict(d["plane"]),
                   edge_offsets=[float(x) for x in d["edge_offsets"]],
                   edge_neighbors=d["edge_neighbors"], pin_ids=list(d.get("pin_ids", [])),
                   clearance_pin_ids=list(d.get("clearance_pin_ids", [])),
                   source=list(d.get("source", [])), order=int(d.get("order", 0)))


@dataclass
class Keyhole:
    x: float
    y: float

    def to_dict(self):
        return {"x": self.x, "y": self.y}


@dataclass
class Design:
    cfg: Config
    pieces: dict[int, Piece] = field(default_factory=dict)
    pins: dict[str, PinInst] = field(default_factory=dict)
    keyholes: list[Keyhole] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    report: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.lib = PinLibrary(self.cfg.pins)

    def canonicalize(self):
        """Deterministic ordering so exports are byte-identical after a JSON round trip."""
        self.pieces = dict(sorted(self.pieces.items()))
        self.pins = dict(sorted(self.pins.items()))

    # ============================================================ derived
    @property
    def t(self) -> float:
        return self.cfg.acrylic_t

    def top_poly(self, p: Piece) -> np.ndarray:
        return offset_polygon_edges(p.design_poly, p.edge_offsets)

    def top_vertices3d(self, p: Piece) -> np.ndarray:
        return p.plane.lift(self.top_poly(p))

    def bottom_vertices3d(self, p: Piece) -> np.ndarray:
        return self.top_vertices3d(p) - self.t * p.plane.normal

    def outline_uv(self, p: Piece) -> np.ndarray:
        """Laser cut outline in the plate's own frame (exact isometry)."""
        return p.plane.to_local(self.top_vertices3d(p))

    def own_pins(self, p: Piece) -> list[PinInst]:
        return [self.pins[i] for i in p.pin_ids]

    def holes_uv(self, p: Piece) -> list[dict]:
        """All holes of a piece in its local frame: seat holes + clearance holes."""
        out = []
        for pin in self.own_pins(p):
            seat = pin.seat(self.lib)
            c, A, B, ang = ellipse_hole(p.plane, self.t, pin.xy, self.lib.rho(seat))
            out.append({"kind": "seat", "pin": pin.id, "center": c, "a": A, "b": B, "angle": ang,
                        "code": seat.code})
        for pid in p.clearance_pin_ids:
            pin = self.pins[pid]
            seat = pin.seat(self.lib)
            zb = self.piece_min_bottom_near(p, pin.xy, self.lib.cfg.flange_d)
            r = self.lib.max_radius_above(seat, zb) + 2 * self.cfg.tolerance + self.cfg.pin_piece_clearance
            c, A, B, ang = ellipse_hole(p.plane, self.t, pin.xy, r)
            out.append({"kind": "clearance", "pin": pin.id, "center": c, "a": A, "b": B, "angle": ang,
                        "code": ""})
        return out

    def piece_min_bottom_near(self, p: Piece, xy, radius) -> float:
        pts = np.asarray(xy) + radius * np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [0, 0]])
        return float(np.min(p.plane.bottom_z(pts[:, 0], pts[:, 1], self.t)))

    def hole_polys_uv(self, p: Piece, n: int = 64) -> list[np.ndarray]:
        return [ellipse_points(h["center"], h["a"], h["b"], h["angle"], n, circumscribed=True)
                for h in self.holes_uv(p)]

    def cut_polygon_uv(self, p: Piece) -> Polygon:
        return Polygon(self.outline_uv(p), [h[::-1] for h in self.hole_polys_uv(p)])

    def piece_area(self, p: Piece) -> float:
        return float(self.cut_polygon_uv(p).area)

    def piece_mass_g(self, p: Piece) -> float:
        return self.piece_area(p) * self.t * self.cfg.acrylic_density

    def piece_com(self, p: Piece) -> np.ndarray:
        """Centre of mass (3D) of the plate."""
        poly = self.cut_polygon_uv(p)
        c = np.array(poly.centroid.coords[0])
        return p.plane.to_world(c, -self.t / 2)

    def pin_top(self, pin: PinInst) -> float:
        return self.lib.top_z(pin.seat(self.lib))

    # ============================================================ JSON
    def to_dict(self, include_derived: bool = True) -> dict:
        d = {"schema": SCHEMA, "units": "mm",
             "frame": "X right, Y up (image up), Z toward viewer; z=0 = top of base plate",
             "config": self.cfg.to_dict(), "meta": self.meta,
             "pieces": [p.to_dict() for p in sorted(self.pieces.values(), key=lambda q: q.id)],
             "pins": [q.to_dict() for q in sorted(self.pins.values(), key=lambda q: q.id)],
             "keyholes": [k.to_dict() for k in self.keyholes]}
        if include_derived:
            d["derived"] = self.derived_dict()
            d["report"] = self.report
        return d

    def derived_dict(self) -> dict:
        pieces = []
        for p in sorted(self.pieces.values(), key=lambda q: q.id):
            top3 = self.top_vertices3d(p)
            uv = self.outline_uv(p)
            minx, miny = uv.min(0)
            maxx, maxy = uv.max(0)
            rx, ry, rz = p.plane.rotation_xyz_deg()
            com = self.piece_com(p)
            pieces.append({
                "id": p.id, "label": p.label, "color": p.color,
                "original_polygon_2d": np.round(p.design_poly, 4).tolist(),
                "top_polygon_xy": np.round(self.top_poly(p), 4).tolist(),
                "vertices_3d_top": np.round(top3, 4).tolist(),
                "vertices_3d_bottom": np.round(self.bottom_vertices3d(p), 4).tolist(),
                "position_xyz": np.round(com, 4).tolist(),
                "rotation_xyz_deg": [round(rx, 4), round(ry, 4), round(rz, 4)],
                "rotation_convention": "R = Rz @ Ry @ Rx (extrinsic), maps world axes to plate (U,V,N)",
                "surface_normal": np.round(p.plane.normal, 6).tolist(),
                "tilt_deg": round(math.degrees(p.plane.tilt), 4),
                "thickness": self.t,
                "cut_outline_uv": np.round(uv, 4).tolist(),
                "cut_bbox": [round(maxx - minx, 3), round(maxy - miny, 3)],
                "area_mm2": round(self.piece_area(p), 3),
                "mass_g": round(self.piece_mass_g(p), 3),
                "holes": [{"kind": h["kind"], "pin": h["pin"], "center_uv": np.round(h["center"], 4).tolist(),
                           "semi_axis_a": round(h["a"], 4), "semi_axis_b": round(h["b"], 4),
                           "angle_deg": round(math.degrees(h["angle"]), 4)} for h in self.holes_uv(p)],
                "mounting_points": [{"pin": q.id, "axis_xy": [round(q.x, 4), round(q.y, 4)],
                                     "seat_z": q.seat(self.lib).z, "pin_code": q.seat(self.lib).code}
                                    for q in self.own_pins(p)],
            })
        pins = []
        for q in sorted(self.pins.values(), key=lambda q: q.id):
            s = q.seat(self.lib)
            pins.append({"id": q.id, "piece": q.piece_id, "axis_xy": [round(q.x, 4), round(q.y, 4)],
                         "code": s.code, "sku": s.sku, "seat_z": s.z, "seat_tier": s.tier,
                         "tip_z": round(self.pin_top(q), 4),
                         "hole_passage_d": round(2 * self.lib.rho(s), 4),
                         "seat_d": self.cfg.pins.tier_diams[s.tier]})
        return {"pieces": pieces, "pins": pins}

    def save(self, path: str):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=1)

    @classmethod
    def from_dict(cls, d: dict) -> "Design":
        if d.get("schema") != SCHEMA:
            raise ValueError(f"unsupported schema {d.get('schema')}")
        des = cls(Config.from_dict(d["config"]))
        des.meta = d.get("meta", {})
        for pd in d["pieces"]:
            p = Piece.from_dict(pd)
            p.design_poly = ensure_ccw(p.design_poly)
            des.pieces[p.id] = p
        for qd in d["pins"]:
            q = PinInst(id=qd["id"], piece_id=int(qd["piece_id"]), x=float(qd["x"]), y=float(qd["y"]),
                        shank=float(qd["shank"]), tier=int(qd["tier"]))
            des.pins[q.id] = q
        des.keyholes = [Keyhole(**k) for k in d.get("keyholes", [])]
        des.report = d.get("report", {})
        des.canonicalize()
        return des

    @classmethod
    def load(cls, path: str) -> "Design":
        with open(path, encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))
