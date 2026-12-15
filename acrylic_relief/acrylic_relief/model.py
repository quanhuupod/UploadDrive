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

SCHEMA = "acrylic_relief.design/2"


@dataclass
class PinInst:
    id: str
    piece_id: int
    x: float
    y: float
    shank: float
    tier: int
    role: str = "U"            # A (locating) | B (slot along AB) | C (loose) | U (uniform)
    head: float | None = None  # head length (None = library default tip_len)

    def seat(self, lib: PinLibrary) -> Seat:
        return lib.seat_by_code(self.shank, self.tier)

    def code(self, lib: PinLibrary) -> str:
        return lib.code(self.seat(lib), self.head)

    @property
    def xy(self) -> np.ndarray:
        return np.array([self.x, self.y])

    def to_dict(self):
        return {"id": self.id, "piece_id": self.piece_id, "x": self.x, "y": self.y,
                "shank": self.shank, "tier": self.tier, "role": self.role, "head": self.head}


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
    art_z: list[float] | None = None   # ARTISTIC target height per design vertex (P0.1)
    layer: int = 0                     # layered mode: 1 = bottom (0 = single-layer mode)

    def to_dict(self):
        return {"id": self.id, "label": self.label, "color": self.color,
                "design_poly": self.design_poly.tolist(),   # full precision: exact regeneration
                "plane": self.plane.to_dict(), "edge_offsets": [float(o) for o in self.edge_offsets],
                "edge_neighbors": self.edge_neighbors, "pin_ids": self.pin_ids,
                "clearance_pin_ids": self.clearance_pin_ids, "source": self.source, "order": self.order,
                "art_z": None if self.art_z is None else [float(z) for z in self.art_z],
                "layer": self.layer}

    @classmethod
    def from_dict(cls, d):
        return cls(id=int(d["id"]), label=d["label"], color=d["color"],
                   design_poly=np.asarray(d["design_poly"], float), plane=Plane.from_dict(d["plane"]),
                   edge_offsets=[float(x) for x in d["edge_offsets"]],
                   edge_neighbors=d["edge_neighbors"], pin_ids=list(d.get("pin_ids", [])),
                   clearance_pin_ids=list(d.get("clearance_pin_ids", [])),
                   source=list(d.get("source", [])), order=int(d.get("order", 0)),
                   art_z=None if d.get("art_z") is None else [float(z) for z in d["art_z"]],
                   layer=int(d.get("layer", 0)))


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

    def pin_head(self, pin: PinInst) -> float:
        return self.cfg.pins.tip_len if pin.head is None else pin.head

    def holes_uv(self, p: Piece) -> list[dict]:
        """All holes of a piece in its local frame: seat holes (sized by role
        and the tolerance budget, P0.7) + clearance holes."""
        from .pins import hole_from_passage, stadium
        from .tolerance import hole_allowances

        out = []
        pins = self.own_pins(p)
        if pins:
            seats = [q.seat(self.lib) for q in pins]
            allow = hole_allowances(self.cfg, self.lib, [q.xy for q in pins], seats,
                                    [self.pin_head(q) for q in pins], [q.role for q in pins], cos=p.plane.cos,
                                    plane=p.plane)
        for pin, seat, al in zip(pins, seats if pins else [], allow if pins else []):
            rho = self.lib.rho(seat, al["extra"])
            h = {"kind": "seat", "pin": pin.id, "role": pin.role, "rho": rho, "code": pin.code(self.lib),
                 "extra": al["extra"], "need": al.get("need"),
                 "slot_half": al["slot_half"], "slot_dir": al["slot_dir"]}
            if pin.role in ("A", "B"):
                # exact minimal hole: passage == the required region, so the
                # crush ribs see the same radial gap at every azimuth (P0.2/P0.4)
                D = stadium(pin.xy, rho, al["slot_half"], al["slot_dir"] if al["slot_dir"] is not None else (1, 0))
                h.update(shape="poly", poly=hole_from_passage(p.plane, self.t, D),
                         poly_cut=hole_from_passage(p.plane, self.t, D, 1.0 / math.cos(math.pi / 128)))
                c = h["poly"].mean(axis=0)
                h.update(center=c, a=0.0, b=0.0, angle=0.0)
            else:
                c, A, B, ang = ellipse_hole(p.plane, self.t, pin.xy, rho)
                h.update(shape="ellipse", center=c, a=A, b=B, angle=ang)
            out.append(h)
        for pid in p.clearance_pin_ids:
            pin = self.pins[pid]
            seat = pin.seat(self.lib)
            zb = self.piece_min_bottom_near(p, pin.xy, self.lib.cfg.flange_d)
            r = (self.lib.max_radius_above(seat, zb, self.pin_head(pin)) + 2 * self.cfg.tolerance
                 + self.cfg.pin_piece_clearance)
            c, A, B, ang = ellipse_hole(p.plane, self.t, pin.xy, r)
            out.append({"kind": "clearance", "pin": pin.id, "role": "-", "rho": r, "shape": "ellipse",
                        "center": c, "a": A, "b": B, "angle": ang, "code": "", "slot_half": 0.0,
                        "slot_dir": None})
        return out

    def piece_min_bottom_near(self, p: Piece, xy, radius) -> float:
        pts = np.asarray(xy) + radius * np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [0, 0]])
        return float(np.min(p.plane.bottom_z(pts[:, 0], pts[:, 1], self.t)))

    def hole_polys_uv(self, p: Piece, n: int = 64, mode: str = "cut") -> list[np.ndarray]:
        """mode="cut": polygons OUTSIDE the true hole (laser path never makes
        the hole smaller). mode="solid": polygons INSIDE the true hole (the
        collision solid has at least the real material - conservative, P0.9)."""
        out = []
        for h in self.holes_uv(p):
            if h["shape"] == "poly":
                out.append(h["poly_cut"] if mode == "cut" else h["poly"])
            else:
                out.append(ellipse_points(h["center"], h["a"], h["b"], h["angle"], n,
                                          circumscribed=(mode == "cut")))
        return out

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
        return self.lib.top_z(pin.seat(self.lib), self.pin_head(pin))

    def artistic_deviation(self, p: Piece) -> dict | None:
        """P0.1: Artistic geometry (per-vertex target heights, may be
        non-planar) vs Manufacturing geometry (always a plane). Deviation is
        measured on the top face at the design vertices."""
        if p.art_z is None:
            return None
        za = np.asarray(p.art_z, float)
        V = p.design_poly
        zm = p.plane.z(V[:, 0], V[:, 1])
        d = zm - za
        A = np.column_stack([np.ones(len(V)), V[:, 0], V[:, 1]])
        sol, *_ = np.linalg.lstsq(A, za, rcond=None)
        res = za - A @ sol
        return {"max_abs_mm": round(float(np.max(np.abs(d))), 4),
                "rms_mm": round(float(np.sqrt(np.mean(d ** 2))), 4),
                "art_nonplanarity_max_mm": round(float(np.max(np.abs(res))), 4),
                "per_vertex_mm": np.round(d, 4).tolist()}

    def _hole_json(self, h):
        d = {"kind": h["kind"], "pin": h["pin"], "role": h["role"], "shape": h["shape"],
             "passage_radius": round(h["rho"], 4), "center_uv": np.round(h["center"], 4).tolist()}
        if h["shape"] == "ellipse":
            d.update(semi_axis_a=round(h["a"], 4), semi_axis_b=round(h["b"], 4),
                     angle_deg=round(math.degrees(h["angle"]), 4))
        else:
            d.update(slot_half_len=round(h["slot_half"], 4), outline_uv=np.round(h["poly"], 4).tolist())
        return d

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
                "holes": [self._hole_json(h) for h in self.holes_uv(p)],
                "mounting_points": [{"pin": q.id, "role": q.role, "axis_xy": [round(q.x, 4), round(q.y, 4)],
                                     "seat_z": q.seat(self.lib).z, "pin_code": q.code(self.lib)}
                                    for q in self.own_pins(p)],
                "artistic_deviation": self.artistic_deviation(p),
            })
        pins = []
        for q in sorted(self.pins.values(), key=lambda q: q.id):
            s = q.seat(self.lib)
            pins.append({"id": q.id, "piece": q.piece_id, "role": q.role,
                         "axis_xy": [round(q.x, 4), round(q.y, 4)],
                         "code": q.code(self.lib), "sku": s.sku, "seat_z": s.z, "seat_tier": s.tier,
                         "head_len": self.pin_head(q), "tip_z": round(self.pin_top(q), 4),
                         "head_d": 2 * self.lib.head_radius(s),
                         "seat_d": self.cfg.pins.tier_diams[s.tier]})
        return {"pieces": pieces, "pins": pins}

    def save(self, path: str):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=1)

    @classmethod
    def from_dict(cls, d: dict) -> "Design":
        if d.get("schema") not in (SCHEMA, "acrylic_relief.design/1"):
            raise ValueError(f"unsupported schema {d.get('schema')}")
        des = cls(Config.from_dict(d["config"]))
        des.meta = d.get("meta", {})
        for pd in d["pieces"]:
            p = Piece.from_dict(pd)
            p.design_poly = ensure_ccw(p.design_poly)
            des.pieces[p.id] = p
        for qd in d["pins"]:
            q = PinInst(id=qd["id"], piece_id=int(qd["piece_id"]), x=float(qd["x"]), y=float(qd["y"]),
                        shank=float(qd["shank"]), tier=int(qd["tier"]), role=qd.get("role", "U"),
                        head=None if qd.get("head") is None else float(qd["head"]))
            des.pins[q.id] = q
        des.keyholes = [Keyhole(**k) for k in d.get("keyholes", [])]
        des.report = d.get("report", {})
        des.canonicalize()
        return des

    @classmethod
    def load(cls, path: str) -> "Design":
        with open(path, encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))
