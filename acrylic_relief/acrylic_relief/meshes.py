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


def piece_manifold(des: Design, p: Piece, hole_segments: int = 64) -> Manifold:
    t = des.t
    outline = des.outline_uv(p)
    holes = des.hole_polys_uv(p, hole_segments)
    cs = CrossSection([outline.tolist()] + [h[::-1].tolist() for h in holes])
    m = cs.extrude(t)  # local w' in [0, t]
    P0, U, V, N = p.plane.frame()
    M = np.column_stack([U, V, N, P0 - t * N])  # w = w' - t -> top face at w = 0
    return m.transform(M)


def pin_manifold(lib: PinLibrary, seat: Seat, base_t: float, xy=(0.0, 0.0), conservative: bool = False,
                 print_features: bool = False, segments: int | None = None) -> Manifold:
    """conservative=True: circumscribed polygons (never smaller than the true
    cylinder) for collision checks. print_features=True adds press-fit ribs
    and a lead-in chamfer on the tip, and a split + lip on the plug."""
    n = segments or lib.cfg.segments
    k = 1.0 / math.cos(math.pi / n) if conservative else 1.0
    parts = []
    segs = lib.profile(seat, base_t)
    for i, (z0, z1, r) in enumerate(segs):
        h = z1 - z0
        if h <= 1e-9:
            continue
        is_tip = i == len(segs) - 1
        if print_features and is_tip and h > 0.6:
            body = Manifold.cylinder(h - 0.4, r * k, r * k, n).translate((0, 0, z0))
            cone = Manifold.cylinder(0.4, r * k, max(r - 0.3, 0.3) * k, n).translate((0, 0, z1 - 0.4))
            parts += [body, cone]
        else:
            parts.append(Manifold.cylinder(h, r * k, r * k, n).translate((0, 0, z0)))
    m = Manifold.batch_boolean(parts, _union_op()) if len(parts) > 1 else parts[0]
    if print_features:
        c = lib.cfg
        z0, z1, r = segs[-1]
        rib_r = lib.rho(seat) + c.rib_interference
        w = 0.6
        for i in range(c.rib_count):
            ang = 2 * math.pi * i / c.rib_count
            L = max(rib_r - r + 0.3, 0.1)
            rib = Manifold.cube((L, w, max(z1 - z0 - 0.5, 0.2))).translate((r - 0.3, -w / 2, z0))
            rib = rib.rotate((0, 0, math.degrees(ang)))
            m = m + rib
        # plug: axial slit for snap-in compliance
        plug_len = base_t + c.plug_extra
        if c.plug_d >= 3.0:
            slit = Manifold.cube((c.plug_d + 1, 0.8, plug_len * 0.8)).translate(
                (-(c.plug_d + 1) / 2, -0.4, -plug_len - 0.01))
            m = m - slit
    return m.translate((float(xy[0]), float(xy[1]), 0.0))


def _union_op():
    from manifold3d import OpType
    return OpType.Add


def pin_instance_manifold(des: Design, pin: PinInst, conservative=False) -> Manifold:
    return pin_manifold(des.lib, pin.seat(des.lib), des.cfg.base.thickness, pin.xy, conservative)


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
    for q in des.pins.values():
        d = des.cfg.pins.plug_d + b.hole_fit
        holes.append(Manifold.cylinder(b.thickness + 2, d / 2, d / 2, 32).translate((q.x, q.y, -b.thickness - 1)))
    for k in des.keyholes:
        holes.append(Manifold.cylinder(b.thickness + 2, b.keyhole_head_d / 2, b.keyhole_head_d / 2, 32)
                     .translate((k.x, k.y, -b.thickness - 1)))
        holes.append(Manifold.cube((b.keyhole_slot_w, b.keyhole_slot_len, b.thickness + 2))
                     .translate((k.x - b.keyhole_slot_w / 2, k.y, -b.thickness - 1)))
    if holes:
        plate = plate - Manifold.batch_boolean(holes, _union_op())
    return plate
