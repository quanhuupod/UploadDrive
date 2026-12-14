"""All tunable parameters. Units: millimetres, degrees, grams, newtons, MPa.

Every parameter here is serialised into design.json so a design can be
regenerated bit-for-bit from that file alone.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from typing import Any


@dataclass
class PinLibraryConfig:
    """Standard stepped ("terraced") pin family.

    A pin is axisymmetric (no anti-rotation needed). From bottom to top:
    plug (through base plate) | flange (sits on base) | shank (length S) |
    tiers 0..N-1, each `tier_pitch` tall, diameters decreasing upward.
    A piece hole is sized to PASS tier j+1 and REST on the shoulder of tier j,
    so the hole size selects the seat height (poka-yoke) and the shank length
    selects the height window. Seat height:
        z_seat(S, j) = flange_t + S + (j + 1) * tier_pitch
    Above the seat only a short "tip" of tier j+1 (length tip_len) is kept; it
    locates the piece laterally and carries the press-fit ribs.
    """

    tier_pitch: float = 2.0
    tier_diams: list[float] = field(default_factory=lambda: [6.6, 5.8, 5.0, 4.2, 3.4, 2.6])
    # Two interleaved families offset by 1 mm give 1 mm height resolution
    # with a 2 mm tier pitch.
    shank_lengths: list[float] = field(default_factory=lambda: [0.0, 1.0, 10.0, 11.0, 20.0, 21.0])
    tip_len: float = 1.8          # length of pass-through tier kept above the seat
    flange_d: float = 8.0
    flange_t: float = 1.0
    plug_d: float = 3.6           # plug that goes through the base plate
    plug_extra: float = 0.0       # plug length beyond base thickness (snap lip)
    hole_clearance: float = 0.10  # radial clearance hole <-> pass-through tier
    min_bearing: float = 0.25     # radial shoulder overlap that must remain under the piece
    rib_interference: float = 0.08  # radial interference of press-fit ribs (STL only)
    rib_count: int = 3
    segments: int = 64            # facets of printed/simulated cylinders


@dataclass
class ElevationConfig:
    method: str = "procedural"    # procedural | depth_map | luminance | flat
    depth_map: str | None = None  # path to grayscale PNG (white = near) for depth_map
    top_min: float = 9.0          # target range of top-surface heights (before snapping)
    top_max: float = 24.0
    w_dome: float = 0.55          # weight of smooth dome relief
    w_luminance: float = 0.25     # weight of colour luminance (lighter = nearer)
    w_depth: float = 1.0          # weight of depth map (depth_map method)
    jitter: float = 0.20          # per-vertex random facet jitter (fraction of range)
    dome_center: list[float] | None = None  # default canvas centre
    dome_radius: float | None = None        # default 0.75 * max(canvas)
    seed: int = 7
    coplanar_tol: float = 0.6     # mm: vertex residual allowed before reporting non-coplanar
    split_tol: float = 2.5        # mm: residual above which a polygon is split


@dataclass
class BaseConfig:
    thickness: float = 5.0
    margin: float = 0.0            # base extends beyond the canvas by this amount
    hole_fit: float = 0.05         # base hole dia = plug_d + hole_fit (press fit for FDM plug)
    min_web: float = 3.0           # min material between two base holes
    min_edge: float = 4.0          # min material between hole and plate edge
    keyholes: bool = True
    keyhole_head_d: float = 8.0    # screw head clearance circle
    keyhole_slot_w: float = 4.2    # screw shank slot
    keyhole_slot_len: float = 8.0
    keyhole_from_top: float = 14.0
    keyhole_keepout_h: float = 3.5  # screw head protrudes this much above base top
    label_height: float = 2.2      # engraved text height


@dataclass
class Config:
    canvas_w: float = 150.0
    canvas_h: float = 150.0
    acrylic_t: float = 3.0
    acrylic_density: float = 1.19e-3  # g/mm^3 (PMMA)

    h_min: float = 4.0            # min height of any piece bottom above base top
    h_max: float = 36.0           # max height of any piece top above base top
    tilt_max_deg: float = 25.0

    seam: float = 0.5             # nominal visible seam between butt-jointed pieces
    gap_min: float = 0.4          # min 3D clearance piece<->piece
    gap_max_visible: float = 2.5  # max visible background gap in front view
    pin_piece_clearance: float = 0.3  # min 3D clearance pin <-> non-own piece
    pin_pin_gap: float = 1.0      # min XY gap between flanges of different pins

    min_piece_area: float = 120.0
    hole_edge_margin: float = 2.5  # acrylic web between hole edge and piece edge
    pins_per_piece: int = 3
    allow_two_pin_flat: bool = False

    tolerance: float = 0.10       # general manufacturing tolerance (laser + print)
    kerf: float = 0.15            # laser kerf width (full width)

    merge_small: bool = True      # auto-merge pieces too small to host pins
    max_fix_iterations: int = 6

    sheet_w: float = 300.0        # acrylic sheet for nesting (simple shelf packing)
    sheet_h: float = 200.0
    sheet_spacing: float = 3.0

    pin_material: str = "PETG"
    pin_yield_mpa: float = 45.0
    pin_safety_factor: float = 4.0

    pins: PinLibraryConfig = field(default_factory=PinLibraryConfig)
    elevation: ElevationConfig = field(default_factory=ElevationConfig)
    base: BaseConfig = field(default_factory=BaseConfig)

    # ------------------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Config":
        d = dict(d or {})
        sub = {"pins": PinLibraryConfig, "elevation": ElevationConfig, "base": BaseConfig}
        kw: dict[str, Any] = {}
        names = {f.name for f in fields(cls)}
        for k, v in d.items():
            if k not in names:
                raise KeyError(f"unknown config key: {k}")
            if k in sub:
                sn = {f.name for f in fields(sub[k])}
                bad = set(v) - sn
                if bad:
                    raise KeyError(f"unknown {k} keys: {sorted(bad)}")
                kw[k] = sub[k](**v)
            else:
                kw[k] = v
        return cls(**kw)

    @classmethod
    def load(cls, path: str | None) -> "Config":
        if not path:
            return cls()
        with open(path, encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)
