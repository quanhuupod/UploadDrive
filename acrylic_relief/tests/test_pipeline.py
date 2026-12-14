"""A4/B2/B4/section 6: full designs on >= 3 different datasets."""
import math

import numpy as np
from shapely.geometry import Polygon

from acrylic_relief.analysis import assembly_sequence, slab_projection
from acrylic_relief.baseplate import check_base
from acrylic_relief.collision import Checker


def test_no_errors(design):
    s = design.report["summary"]
    errs = [i for i in design.report["issues"] if i["severity"] == "error"]
    assert errs == [], errs
    assert s["software_verdict"] == "PASS"
    assert 18 <= s["pieces"] <= 32


def test_every_piece_planar_and_within_limits(design):
    cfg = design.cfg
    for p in design.pieces.values():
        T = design.top_vertices3d(p)
        assert np.allclose(T[:, 2], p.plane.z(T[:, 0], T[:, 1]), atol=1e-9)
        B = design.bottom_vertices3d(p)
        d = (T - B) @ p.plane.normal
        assert np.allclose(d, cfg.acrylic_t, atol=1e-9)
        assert math.degrees(p.plane.tilt) <= cfg.tilt_max_deg + 1e-9
        assert B[:, 2].min() >= cfg.h_min - 1e-9
        assert len(p.pin_ids) == cfg.pins_per_piece


def test_cut_outline_preserves_3d_edge_lengths(design):
    for p in design.pieces.values():
        T = design.top_vertices3d(p)
        uv = design.outline_uv(p)
        e3 = np.linalg.norm(np.roll(T, -1, 0) - T, axis=1)
        e2 = np.linalg.norm(np.roll(uv, -1, 0) - uv, axis=1)
        assert np.allclose(e3, e2, atol=1e-9)
        # cut area > front projection area unless flat
        a_cut = Polygon(uv).area
        a_proj = Polygon(T[:, :2]).area
        assert abs(a_cut * p.plane.cos - a_proj) < 1e-6


def test_independent_collision_recheck(design):
    """Re-run the full solid check from scratch (not the solver's cache)."""
    issues, extra = Checker(design).run_all()
    assert [i for i in issues if i["severity"] == "error"] == []
    assert extra["own_pin_contact_max_distance"] <= 0.06


def test_pins_inside_their_piece_and_spaced(design):
    cfg = design.cfg
    pins = list(design.pins.values())
    for q in pins:
        P = Polygon(design.top_poly(design.pieces[q.piece_id]))
        assert P.contains(Polygon([(q.x + .1, q.y), (q.x, q.y + .1), (q.x - .1, q.y)]))
    for i, a in enumerate(pins):
        for b in pins[i + 1:]:
            assert np.hypot(a.x - b.x, a.y - b.y) >= cfg.pins.flange_d + cfg.pin_pin_gap - 1e-6


def test_base_holes_match_pins(design):
    assert check_base(design) == []
    from acrylic_relief.export import base_drawing
    d = base_drawing(design)
    holes = sorted((round(x, 6), round(y, 6)) for lay, x, y, r in d.circles if lay == "CUT_NOMINAL")
    axes = sorted((round(q.x, 6), round(q.y, 6)) for q in design.pins.values())
    assert holes == axes


def test_assembly_order_respects_stacking(design):
    order, issues = assembly_sequence(design)
    assert issues == []
    pos = {pid: i for i, pid in enumerate(order)}
    fp = {pid: slab_projection(design, p) for pid, p in design.pieces.items()}
    for a in design.pieces:
        for b in design.pieces:
            if a >= b:
                continue
            inter = fp[a].intersection(fp[b])
            if inter.is_empty or inter.area < 1e-3:
                continue
            c = inter.representative_point()
            za, zb = design.pieces[a].plane.z(c.x, c.y), design.pieces[b].plane.z(c.x, c.y)
            lower, upper = (a, b) if za < zb else (b, a)
            assert pos[lower] < pos[upper]


def test_collision_checker_catches_injected_fault(design):
    """Negative test: drop one plate 4 mm into its neighbour -> must be flagged."""
    from acrylic_relief.model import Design

    d2 = Design.from_dict(design.to_dict(include_derived=False))
    p = next(p for p in d2.pieces.values() if any(n is not None for n in p.edge_neighbors))
    nb = next(n for n in p.edge_neighbors if n is not None)
    q = d2.pieces[nb]
    # tilt p strongly and widen it over q
    p.edge_offsets = [o + 4.0 if n == nb else o for o, n in zip(p.edge_offsets, p.edge_neighbors)]
    from acrylic_relief.geometry import Plane
    p.plane = Plane.from_dict(q.plane.to_dict())  # same plane as the neighbour -> overlap must intersect
    issues = Checker(d2).check_pairs([f"piece:{p.id}"])
    assert any(i["type"] in ("piece-piece", "pin-piece") for i in issues)
