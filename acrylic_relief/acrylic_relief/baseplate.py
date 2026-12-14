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
        w = size * 0.62 * len(q.seat(des.lib).code)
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
    holes = {q.id: Point(q.x, q.y).buffer(d / 2, 32) for q in des.pins.values()}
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
