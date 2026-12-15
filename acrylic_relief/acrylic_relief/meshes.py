"""Solid models (manifold3d) of plates and pins, derived from the Design.
The SAME functions feed the collision checker, the GLB/OBJ preview and the
STL/3MF print files."""
from __future__ import annotations

import math

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

from .model import Design, Piece, PinInst
from .pins import PinLibrary, Seat


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mm = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)


def piece_manifold(des: Design, p: Piece, hole_segments: int = 64, mode: str = "solid") -> Manifold:
    """mode="solid": holes are INSCRIBED polygons (more material than the real
    plate -> conservative for collision). mode="cut": circumscribed (what the
    laser cuts; used for previews)."""
    t = des.t
    outline = des.outline_uv(p)
    holes = des.hole_polys_uv(p, hole_segments, mode=mode)
    from .geometry import ensure_ccw
    cs = CrossSection([ensure_ccw(outline).tolist()] + [ensure_ccw(np.asarray(h))[::-1].tolist() for h in holes])
    m = cs.extrude(t)  # local w' in [0, t]
    P0, U, V, N = p.plane.frame()
    M = np.column_stack([U, V, N, P0 - t * N])  # w = w' - t -> top face at w = 0
    return m.transform(M)


def pin_manifold(lib: PinLibrary, seat: Seat, base_t: float, xy=(0.0, 0.0), conservative: bool = False,
                 print_features: bool = False, segments: int | None = None, head: float | None = None,
                 retention: str | None = None, key_cls: int | None = -1) -> Manifold:
    """Solid of revolution of the real pin profile (shoulder fillet, root
    fillet, tip chamfer). conservative=True: circumscribed polygon (never
    smaller than the true pin) for collision checks.
    print_features=True adds the retention feature (crush ribs / snap prongs
    / cap boss) and the plug slit."""
    n = segments or lib.cfg.segments
    c = lib.cfg
    k = 1.0 / math.cos(math.pi / n) if conservative else 1.0
    h = c.tip_len if head is None else head
    retention = retention or c.retention
    if print_features and retention == "cap":
        h = h + c.cap_len if hasattr(c, "cap_len") else h + 2.5
    prof = lib.profile_rz(seat, base_t, h, scale_r=k)
    m = CrossSection([prof.tolist()]).revolve(n)
    if print_features:
        z_seat = seat.z
        rh = lib.head_radius(seat)
        if retention == "ribs":
            m = m + rib_manifold(lib, seat, h)
        elif retention == "snap":
            # split head with a barb that catches the top face (visible lip)
            slit = Manifold.cube((2 * rh + 1, 0.8, h - 0.5)).translate((-(rh + 0.5), -0.4, z_seat + 0.5 + 0.01))
            barb = Manifold.cylinder(0.6, rh + 0.35, rh, n).translate((0, 0, z_seat + h - 0.6))
            m = (m + barb) - slit
        plug_len = base_t + c.plug_extra
        from .pins import key_class, key_peg_xy
        kc = key_class(c, seat.z) if key_cls == -1 else key_cls  # -1: library fallback (no design)
        for px, py in key_peg_xy(c, kc):  # poka-yoke pegs (R2 #32, R3 #9: per-design SKU class)
            m = m + Manifold.cylinder(c.key_peg_len, c.key_peg_d / 2, c.key_peg_d / 2, 24).translate(
                (px, py, -c.key_peg_len))
        if c.plug_slit and c.plug_d >= 3.0:
            slit = Manifold.cube((c.plug_d + 1, 0.8, plug_len * 0.8)).translate(
                (-(c.plug_d + 1) / 2, -0.4, -plug_len - 0.01))
            m = m - slit
    return m.translate((float(xy[0]), float(xy[1]), 0.0))


def rib_manifold(lib: PinLibrary, seat: Seat, head: float, xy=(0.0, 0.0)) -> Manifold:
    """Compliant crush ribs only (R2 #24: rigid core / compliant rib /
    bearing surface are separate bodies). Outer radius = rho_A + interference
    (protrusion above the head = hole_clearance + rib_interference)."""
    c = lib.cfg
    rh = lib.head_radius(seat)
    rib_r = lib.rho(seat) + c.rib_interference
    L = math.sqrt(rib_r ** 2 - (c.rib_width / 2) ** 2) - (rh - 0.2)  # corners on r = rib_r
    hz = max(head - c.head_chamfer - 0.3, 0.3)
    parts = []
    for i in range(c.rib_count):
        rib = Manifold.cube((L, c.rib_width, hz)).translate((rh - 0.2, -c.rib_width / 2, seat.z + 0.3))
        parts.append(rib.rotate((0, 0, 360.0 * i / c.rib_count)))
    from manifold3d import OpType
    core = Manifold.cylinder(hz + 1, rh, rh, c.segments).translate((0, 0, seat.z))
    m = Manifold.batch_boolean(parts, OpType.Add) - core
    return m.translate((float(xy[0]), float(xy[1]), 0.0))


def cap_manifold(lib: PinLibrary, seat: Seat, n: int = 64) -> Manifold:
    """Retention option B: clear push-on cap over a protruding head."""
    rh = lib.head_radius(seat)
    ri = rh - 0.08  # interference on the head
    outer = Manifold.cylinder(2.5, rh + 1.2, rh + 1.0, n)
    inner = Manifold.cylinder(2.0, ri, ri, n).translate((0, 0, -0.01))
    return outer - inner


def _union_op():
    from manifold3d import OpType
    return OpType.Add


def pin_instance_manifold(des: Design, pin: PinInst, conservative=False, segments=None) -> Manifold:
    return pin_manifold(des.lib, pin.seat(des.lib), des.cfg.base.thickness, pin.xy, conservative,
                        segments=segments, head=des.pin_head(pin))


def keyhole_keepout_manifold(des: Design, k) -> Manifold:
    c, r = keyhole_keepout(des, k)
    return Manifold.cylinder(des.cfg.base.keyhole_keepout_h, r, r, 48).translate((c[0], c[1], 0.0))


def keyhole_keepout(des: Design, k):
    """Circle (centre, radius) covering every position of the wall-screw head
    while the base slides from the entry circle to the end of the slot."""
    b = des.cfg.base
    return np.array([k.x, k.y + b.keyhole_slot_len / 2]), b.keyhole_head_d / 2 + b.keyhole_slot_len / 2 + 0.5


def base_manifold(des: Design) -> Manifold:
    b = des.cfg.base
    W, H, m = des.cfg.canvas_w, des.cfg.canvas_h, b.margin
    plate = Manifold.cube((W + 2 * m, H + 2 * m, b.thickness)).translate((-m, -m, -b.thickness))
    holes = []
    from .baseplate import peg_holes
    for q in des.pins.values():
        d = des.cfg.pins.plug_d + b.hole_fit
        holes.append(Manifold.cylinder(b.thickness + 2, d / 2, d / 2, 32).translate((q.x, q.y, -b.thickness - 1)))
        for (x, y), r in peg_holes(des, q):
            holes.append(Manifold.cylinder(b.thickness + 2, r, r, 24).translate((x, y, -b.thickness - 1)))
    for k in des.keyholes:
        holes.append(Manifold.cylinder(b.thickness + 2, b.keyhole_head_d / 2, b.keyhole_head_d / 2, 32)
                     .translate((k.x, k.y, -b.thickness - 1)))
        holes.append(Manifold.cube((b.keyhole_slot_w, b.keyhole_slot_len, b.thickness + 2))
                     .translate((k.x - b.keyhole_slot_w / 2, k.y, -b.thickness - 1)))
    if holes:
        plate = plate - Manifold.batch_boolean(holes, _union_op())
    return plate
