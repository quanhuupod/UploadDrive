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
    """Pin family.

    style = "single" (default since v0.2, see docs/TECHNICAL.md §P0):
        one seat post of diameter tier_diams[0] (flat shoulder with an edge
        fillet) and one locating head of diameter tier_diams[1]. The post
        length selects the seat height (finished SKU, 1 mm grid by default),
        the head length is chosen per pin from `head_lengths` so that the head
        both ENGAGES the hole wall at the plate's tilt and stays HIDDEN below
        the top face (P0.5). Bearing = R_seat - rho is large (~1.4 mm) and
        independent of tilt (P0.3/P0.6).
    style = "stepped" (v0.1 baseline, kept for comparison / rollback):
        tiers 0..N-1 each `tier_pitch` tall; a hole passes tier j+1 and rests on
        the shoulder of tier j, z_seat(S, j) = flange_t + S + (j + 1) * tier_pitch.
        Tolerance analysis shows its 0.1 mm clearance / 0.3 mm bearing do not
        survive the FDM + laser tolerance stack (reports/audit).
    In both styles z_seat(S, j) = flange_t + S + (j + 1) * tier_pitch; for
    "single" j = 0 and tier_pitch is the length of the post above the shank.
    """

    style: str = "single"
    tier_pitch: float = 1.0
    tier_diams: list[float] = field(default_factory=lambda: [9.0, 3.6])  # R2: 9 mm post (worst-case C bearing)
    shank_lengths: list[float] = field(default_factory=lambda: [float(x) for x in range(0, 31)])
    tip_len: float = 2.4          # default head length (stepped: kept tip above the seat)
    head_lengths: list[float] = field(default_factory=lambda: [2.4, 3.2, 4.0])  # single: per-pin choice (R2: worst-case engagement)
    flange_d: float = 9.0         # flange face seats flat on the base -> defines perpendicularity
    flange_t: float = 1.0
    plug_d: float = 3.6           # plug that goes through the base plate
    plug_extra: float = 0.0       # plug length beyond base thickness (snap lip)
    plug_slit: bool = True        # axial slit in the plug (compliance; weakens it in bending)
    hole_clearance: float = 0.22  # nominal radial clearance of the locating (A) hole <-> head
    min_bearing: float = 0.25     # radial shoulder overlap that must remain under the piece at LMC
    seat_fillet: float = 0.2      # outer edge fillet of the shoulder (contact on this torus)
    root_fillet: float = 0.05     # concave fillet head -> shoulder (hole must clear it)
    head_chamfer: float = 0.3     # lead-in chamfer on the head tip
    engage_min: float = 0.3       # head must overlap the hole wall by this much (P0.5)
    hide_margin: float = 0.3      # head tip stays this far below the top face
    retention: str = "ribs"       # ribs | cap | snap | adhesive | none (P0.4)
    rib_interference: float = 0.16  # radial interference of crush ribs vs the NOMINAL A-hole passage:
    #   rib outer radius = r_head + hole_clearance + rib_interference (= 2.18 mm for the defaults).
    #   Chosen so the ribs still touch at LMC (pin -0.075, hole +0.05, taper +0.03 radial).
    #   => rib PROTRUSION above the head surface = hole_clearance + rib_interference (0.38 mm).
    rib_count: int = 3
    rib_width: float = 0.5
    # poka-yoke (R2 #32, R3 #9): two pegs under the flange whose angular SEPARATION
    # is a key class; the base has two matching peg holes next to the (round) plug
    # hole. Classes are assigned PER DESIGN to the full SKU (seat height AND head
    # variant, pins.sku_key_map); with more SKUs than classes some SKUs share a class
    # and the report says the poka-yoke is PARTIAL (lists the pairs). The library
    # export (no design) falls back to round(seat_z) mod n. [] disables keying.
    key_angles: list[float] = field(default_factory=lambda: [float(a) for a in range(40, 181, 20)])
    #   20 deg step: at worst-case radii two classes must differ by > 16.1 deg
    #   (2 key_r sin(d/2) > hole_max - peg_min, both pegs sharing the offset)
    key_r: float = 3.6            # peg axis radius from the pin axis
    key_peg_d: float = 1.2
    key_peg_len: float = 1.5
    key_clear: float = 0.25       # radial peg-hole clearance; >= 0.225 so the OWN pin fits at worst case (R3 #9)
    key_web_min: float = 0.8      # min acrylic between a peg hole and its own plug hole
    locating: str = "ABC"         # ABC (A tight, B slot along AB, C loose) | uniform (P0.7)
    segments: int = 64            # facets of printed/simulated cylinders


@dataclass
class ToleranceProfile:
    """Manufacturing tolerances (mm, deg). DEFAULTS ARE ASSUMPTIONS until the
    physical validation kit has been measured (kit/measurements/*.csv ->
    `acrylic-relief calibrate`)."""

    source: str = "assumed (not measured)"
    pin_d: float = 0.15           # +- on printed diameters (head, post)
    hole_d: float = 0.10          # +- on laser-cut hole size
    hole_taper: float = 0.06      # laser cone: bottom vs top width difference (diameter)
    hole_pos: float = 0.05        # radial position error of a hole in the piece
    base_hole_pos: float = 0.05   # radial position error of a pin hole in the base (laser, same machine as pieces)
    plug_play: float = 0.03       # radial play of the plug in the base hole
    shoulder_z: float = 0.10      # +- seat height of a printed pin
    perpendicularity_deg: float = 0.3   # pin axis tilt after pressing in (flange face seated on the base)
    acrylic_t: float = 0.20       # +- sheet thickness
    base_flatness: float = 0.20   # +- bound of every base point about the nominal plane (P-V = 2x)
    # R4-04: how base_flatness is defined. "plus_minus": every base point within
    # +-base_flatness of the nominal plane (zone 2x); "zone": total P-V zone of
    # width base_flatness (every point within +-base_flatness/2 of the mid
    # plane). Rigid translation / tilt of the whole base is a DATUM question:
    # it does not change gaps or relative tilt, only absolute pose (see report).
    base_flatness_def: str = "plus_minus"
    base_local_slope: float | None = None  # MEASURED max local slope of the base (mm/mm); None = unknown
    rib_crush_max: float = 0.35   # REQUIREMENT on the rib design (to verify with kit A): max radial
    #                               interference a rib crushes without cracking / crazing the acrylic
    kerf: float = 0.03            # +- on kerf after calibration
    # R2 #14: per-feature tolerances of the printed pin (None -> pin_d for diameters)
    head_d: float | None = None   # +- head diameter
    seat_d: float | None = None   # +- shoulder (post) diameter
    plug_dia: float | None = None  # +- plug diameter
    head_len: float = 0.10        # +- head length above the shoulder
    rib_h: float = 0.075          # +- on the rib TIP radius (absolute, not added to head_d)
    fillet_r: float = 0.10        # +- shoulder fillet radius
    chamfer: float = 0.10         # +- head chamfer length
    plug_slit_w: float = 0.10     # +- plug slit width
    # R2 #8: guaranteed fit / bearing / non-penetration / assembly use WORST case.
    # "rss" is only allowed for statistical PREDICTIONS (Monte Carlo, reports).
    stack: str = "worst"
    # A/B crush ribs are assumed to CENTRE the pin when their worst-case
    # interference is >= 0. Rib stiffness / creep is UNVALIDATED (kit A6, B2).
    assume_rib_centering: bool = True
    # R5-13: radial bound of the A/B axis offset from the passage centre when
    # the ribs "centre" the head. 0.0 = IDEALISED rigid-centring baseline.
    # Elastic ribs are not exact centring: two opposing springs with
    # interference I give x = I (k2 - k1) / (k1 + k2) (I = 0.16, k2 = 2 k1 ->
    # 0.053 mm). Rib stiffness is NOT measured -> any nonzero value is a
    # sensitivity assumption, UNVALIDATED (measure the centre shift before /
    # after insertion, kit A17 / A20).
    rib_centering_error: float = 0.0

    def tol(self, name: str) -> float:
        v = getattr(self, name)
        return self.pin_d if v is None else v


@dataclass
class MechanicsConfig:
    """Material data for the analytical mechanics module (P0.8). All values
    are literature/assumed values, NOT measured on our prints."""

    pin_material: str = "PETG (FDM)"
    pin_E_mpa: float = 2000.0
    pin_nu: float = 0.40
    pin_yield_mpa: float = 45.0
    fdm_interlayer_factor: float = 0.5   # z-direction (interlayer) strength / bulk strength
    creep_factor: float = 0.30           # sustained-load fraction of short-term strength
    safety_factor: float = 2.0
    acrylic_E_mpa: float = 3000.0
    acrylic_nu: float = 0.37
    acrylic_craze_mpa: float = 15.0      # sustained local stress that may craze laser-cut PMMA (assumed)
    press_force_n: float = 20.0          # assumed hand force pressing one piece down
    stress_concentration: float = 2.0    # Kt at flange -> plug step (r/d ~ 0.05, Peterson)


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

    # Layered (stacked / shingle) mode, as in the reference video: plates sit on
    # `layers` height levels; a plate extends `layer_overlap` mm UNDER every
    # neighbour of a higher layer (no visible seam there) and the pins of upper
    # plates pass through clearance holes of lower plates. layers = 1 keeps the
    # single-layer butt-joint mode. Design parameters, not measured data.
    layers: int = 1
    layer_pitch: float = 6.5      # vertical distance between layer levels (top face to top face)
    layer_overlap: float = 3.0    # extension of a lower plate under a higher neighbour
    layer_gap: float = 3.0        # nominal vertical gap lower top -> upper bottom (must cover worst-case closure)
    layer_max_rise: float | None = None  # max height change across a plate (default: pitch - t - layer_gap)
    layer_method: str = "height"  # height (art height -> layer) | input (polygon "layer" field, else height)

    merge_small: bool = True      # auto-merge pieces too small to host pins
    max_fix_iterations: int = 6

    sheet_w: float = 300.0        # acrylic sheet for nesting (simple shelf packing)
    sheet_h: float = 200.0
    sheet_spacing: float = 3.0

    pin_material: str = "PETG"
    pin_yield_mpa: float = 45.0
    pin_safety_factor: float = 4.0

    gap_touch: float = 0.05       # min clearance left at the worst play/position extreme (P0.7)
    kerf_mode: str = "software"   # software (CUT layer offset by kerf/2) | machine (nominal only; laser compensates)
    tool_d: float = 10.0          # press tool outer diameter (R2 #25)
    tool_id: float = 0.0          # press tool inner diameter (0 = solid punch)
    tool_len: float = 40.0        # press tool length above the plate top
    tool_pad_t: float = 1.0       # soft pad on the tool face (contact on the acrylic)
    tool_axis: str = "vertical"   # R3 #8: 'vertical' (force line -Z = assembly path, self-aligning pad) | 'normal'
    tilt_target_deg: float = 1.0      # dimensional-accuracy gate (R2 #27, E)
    height_target_mm: float = 0.3
    drift_target_mm: float = 0.2
    mc_samples: int = 2000        # Monte Carlo per piece (statistical prediction only)
    mc_seed: int = 1

    pins: PinLibraryConfig = field(default_factory=PinLibraryConfig)
    tolerances: ToleranceProfile = field(default_factory=ToleranceProfile)
    mechanics: MechanicsConfig = field(default_factory=MechanicsConfig)
    elevation: ElevationConfig = field(default_factory=ElevationConfig)
    base: BaseConfig = field(default_factory=BaseConfig)

    # ------------------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Config":
        d = dict(d or {})
        sub = {"pins": PinLibraryConfig, "elevation": ElevationConfig, "base": BaseConfig,
               "tolerances": ToleranceProfile, "mechanics": MechanicsConfig}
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
