"""B4 - base plate: pin holes, keyholes, engraved position codes, checks."""
from __future__ import annotations

import itertools

import numpy as np
from shapely.geometry import Point, Polygon, box

from .model import Design


def base_outline(des: Design) -> Polygon:
    m = des.cfg.base.margin
    return box(-m, -m, des.cfg.canvas_w + m, des.cfg.canvas_h + m)


def pin_hole_d(des: Design) -> float:
    return des.cfg.pins.plug_d + des.cfg.base.hole_fit


def key_rotations(des: Design) -> dict[str, float]:
    """Rotation (deg) of each pin's peg pattern, chosen deterministically
    (pins sorted by id, 5 deg steps) maximising the smallest MARGIN of
    the peg holes over their limits: other base holes (min_web) and the
    plate edge (min_edge). Margins, not raw distances, because the two
    limits differ. Regenerable from design.json."""
    from .pins import sku_key_map
    sig = tuple(sorted(sku_key_map(des)["class"].items())) if des.cfg.pins.key_angles else ()
    cache = getattr(des, "_key_rot", None)
    if cache is not None and set(cache) == set(des.pins) and getattr(des, "_key_rot_sig", None) == sig:
        return cache
    des._key_rot_sig = sig
    from .pins import key_peg_xy, pin_key_class
    c = des.cfg.pins
    out: dict[str, float] = {}
    if not c.key_angles:
        des._key_rot = out
        return out
    fixed = [Point(q.x, q.y).buffer(pin_hole_d(des) / 2, 32) for q in des.pins.values()]
    fixed += [keyhole_shape(des, k) for k in des.keyholes]
    r = c.key_peg_d / 2 + c.key_clear
    for q in sorted(des.pins.values(), key=lambda q: q.id):
        cls = pin_key_class(des, q)
        others = [f for f in fixed if f.distance(Point(q.x, q.y)) > pin_hole_d(des) / 2 + 1e-6]
        best, bd = 0.0, -1e9
        for rot in np.arange(0.0, 360.0, 5.0):
            pts = key_peg_xy(c, cls, rot, (q.x, q.y))
            bc = des.cfg.base
            d = min((Point(*p).buffer(r, 16).distance(o) for p in pts for o in others), default=1e9) - bc.min_web
            d = min(d, min(base_outline(des).exterior.distance(Point(*p)) - r for p in pts) - bc.min_edge)
            if d > bd + 1e-9:
                best, bd = float(rot), d
        out[q.id] = best
        fixed += [Point(*p).buffer(r, 16) for p in key_peg_xy(c, cls, best, (q.x, q.y))]
    des._key_rot = out
    return out


def peg_holes(des: Design, q) -> list[tuple[tuple[float, float], float]]:
    from .pins import key_peg_xy, pin_key_class
    c = des.cfg.pins
    if not c.key_angles:
        return []
    rot = key_rotations(des).get(q.id, 0.0)
    r = c.key_peg_d / 2 + c.key_clear
    return [((float(x), float(y)), r) for x, y in key_peg_xy(c, pin_key_class(des, q), rot, (q.x, q.y))]


def base_hole_poly(des: Design, q) -> Polygon:
    """Plug hole + its peg holes (one region per pin, for ligament checks)."""
    from shapely.ops import unary_union
    parts = [Point(q.x, q.y).buffer(pin_hole_d(des) / 2, 32)]
    parts += [Point(*xy).buffer(r, 16) for xy, r in peg_holes(des, q)]
    return unary_union(parts)


def keyhole_shape(des: Design, k) -> Polygon:
    b = des.cfg.base
    circ = Point(k.x, k.y).buffer(b.keyhole_head_d / 2, 32)
    slot = box(k.x - b.keyhole_slot_w / 2, k.y, k.x + b.keyhole_slot_w / 2, k.y + b.keyhole_slot_len)
    top = Point(k.x, k.y + b.keyhole_slot_len).buffer(b.keyhole_slot_w / 2, 32)
    return circ.union(slot).union(top)


def label_positions(des: Design, size: float) -> dict[str, tuple[float, float]]:
    """Place each pin's engraved code next to its hole, avoiding flanges
    (the flange covers r = flange_d/2) and other holes/labels."""
    fl = des.cfg.pins.flange_d / 2
    taken = [Point(q.x, q.y).buffer(fl + 0.3) for q in des.pins.values()]
    taken += [keyhole_shape(des, k).buffer(0.5) for k in des.keyholes]
    out = {}
    outline = base_outline(des).buffer(-1.0)
    for q in sorted(des.pins.values(), key=lambda q: q.id):
        w = size * 0.62 * len(q.code(des.lib))
        best = None
        for ang in np.radians([0, 180, 90, 270, 45, 135, 225, 315]):
            for r in (fl + 0.6 + w / 2, fl + 2.5 + w / 2):
                cx, cy = q.x + r * np.cos(ang), q.y + r * np.sin(ang)
                b = box(cx - w / 2, cy - size / 2, cx + w / 2, cy + size / 2)
                if not outline.contains(b):
                    continue
                if any(b.intersects(t) for t in taken):
                    continue
                best = (cx, cy, b)
                break
            if best:
                break
        if best:
            out[q.id] = (best[0], best[1])
            taken.append(best[2])
    return out


def check_base(des: Design) -> list[dict]:
    b = des.cfg.base
    d = pin_hole_d(des)
    issues = []
    outline = base_outline(des)
    holes = {q.id: base_hole_poly(des, q) for q in des.pins.values()}
    c = des.cfg.pins
    for q in des.pins.values():
        ph = Point(q.x, q.y).buffer(d / 2, 32)
        for xy, r in peg_holes(des, q):
            w = ph.distance(Point(*xy).buffer(r, 16))
            if w < c.key_web_min:
                issues.append({"type": "base-key-web", "a": q.id, "value": round(w, 3), "limit": c.key_web_min,
                               "severity": "error"})
    for (ia, ha), (ib, hb) in itertools.combinations(holes.items(), 2):
        if ha.distance(hb) < b.min_web:
            issues.append({"type": "base-web", "a": ia, "b": ib, "value": round(ha.distance(hb), 3),
                           "limit": b.min_web, "severity": "error"})
    for i, h in holes.items():
        e = outline.exterior.distance(h)
        if not outline.contains(h) or e < b.min_edge:
            issues.append({"type": "base-edge", "a": i, "value": round(e, 3), "limit": b.min_edge,
                           "severity": "error"})
    for n, k in enumerate(des.keyholes):
        ks = keyhole_shape(des, k)
        for i, h in holes.items():
            if ks.distance(h) < b.min_web:
                issues.append({"type": "base-keyhole", "a": f"keyhole{n}", "b": i, "severity": "error"})
        if outline.exterior.distance(ks) < b.min_edge:
            issues.append({"type": "base-keyhole-edge", "a": f"keyhole{n}", "severity": "error"})
    return issues
