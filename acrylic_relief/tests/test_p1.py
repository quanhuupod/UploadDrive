"""P1 / consistency regression groups (independent oracles)."""
import itertools
import math

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane, ellipse_points, offset_polygon_edges
from acrylic_relief.pins import PinLibrary
from acrylic_relief.placement import (choose_head_worst, DegenerateSupport, _contact_plane, analytic_contact_plane,
                                      effective_tilt_max, solve_seats)

from conftest import build
from helpers import tilted


# ------------------------------------------------ P1.1 analytic vs oracle
def test_p11_analytic_equals_fixed_point_random():
    cfg = Config()
    lib = PinLibrary(cfg.pins)
    rng = np.random.default_rng(11)
    n = 0
    while n < 40:
        pins = [rng.uniform(0, 50, 2) for _ in range(3)]
        u, v = pins[1] - pins[0], pins[2] - pins[0]
        if abs(u[0] * v[1] - u[1] * v[0]) < 400:
            continue
        seats = [lib.seats[i] for i in rng.integers(0, len(lib.seats), 3)]
        try:
            pa = analytic_contact_plane(pins, [s.z for s in seats], [lib.seat_radius(s) for s in seats], 3.0,
                                        25, 25, lib.r_f)
        except DegenerateSupport:
            continue
        if pa.tilt > math.radians(30):
            continue
        pf = _contact_plane(pins, seats, lib, 25, 25, 3.0, Plane(25, 25, 20, 0, 0))
        assert abs(pa.zc - pf.zc) < 1e-7 and abs(pa.gx - pf.gx) < 1e-9 and abs(pa.gy - pf.gy) < 1e-9
        n += 1


# ----------------------------------------------------- G20 near-collinear
@pytest.mark.parametrize("offset", [0.0, 0.5, 1.9])
def test_g20_near_collinear_rejected(offset):
    pins = [np.array([0.0, 0.0]), np.array([30.0, 0.0]), np.array([15.0, offset])]
    with pytest.raises(DegenerateSupport):
        analytic_contact_plane(pins, [10, 11, 12], [4, 4, 4], 3.0, 15, 0)
    # a proper triangle is accepted
    analytic_contact_plane([pins[0], pins[1], np.array([15.0, 12.0])], [10, 11, 12], [4, 4, 4], 3.0, 15, 4)


# ----------------------------------------------------- G19 snap expansion
def test_g19_snap_expansion_matches_exhaustive_search():
    """Sparse 2 mm library: pure nearest-seat snapping (k=1) is worse than
    the adaptive 3/5/7 search, which equals an EXHAUSTIVE search done with
    the independent fixed-point solver."""
    cfg = Config()
    cfg.pins.shank_lengths = [8.0, 10.0, 12.0, 14.0, 16.0]
    lib = PinLibrary(cfg.pins)
    poly = np.array([[-8, -8], [18, -8], [18, 17], [-8, 17]], float)
    pins = [np.array([0.0, 0.0]), np.array([10.0, 0.0]), np.array([5.0, 9.0])]
    art = Plane(5, 3, 17.2, 0.8, 0.0)  # 38.7 deg asked, limit 25
    p1, s1, i1 = solve_seats(poly, art, pins, cfg, lib, levels=(1,))
    pa, sa, ia = solve_seats(poly, art, pins, cfg, lib)
    # R2: heads are chosen by the WORST-CASE usable engagement; nearest-seat
    # snapping (k=1) now gives an infeasible plane (violation > 0), so the
    # comparison is on the (violation, rms) ranking key the solver uses
    assert (ia["violation"], ia["rms_to_art"]) < (i1["violation"], i1["rms_to_art"])
    assert ia["violation"] == 0 and math.degrees(pa.tilt) <= cfg.tilt_max_deg
    # exhaustive oracle
    V = poly
    zd = art.z(V[:, 0], V[:, 1])
    tmax = math.tan(math.radians(effective_tilt_max(cfg, lib)))
    best = None
    for combo in itertools.product(lib.seats, repeat=3):
        pl = _contact_plane(pins, list(combo), lib, art.cx, art.cy, 3.0, art)
        top = pl.z(V[:, 0], V[:, 1])
        if pl.slope > tmax + 1e-9 or (top - 3 * pl.normal[2]).min() < cfg.h_min or top.max() > cfg.h_max:
            continue
        if any(h is None for h in choose_head_worst(cfg, lib, pl, pins, list(combo), 3.0)):
            continue
        c = float(np.sqrt(np.mean((top - zd) ** 2)))
        if best is None or c < best:
            best = c
    assert ia["rms_to_art"] == pytest.approx(best, abs=1e-6)


# ------------------------------------------------- P0.5 derived tilt limit
def test_tilt_limit_derived_per_thickness():
    """R2 #5/#6: the limit is derived from the WORST-CASE usable engagement
    (e - chamfer) and hiding, over the tolerance box (incl. a tilt error)."""
    from acrylic_relief.placement import worst_tilt_max
    from acrylic_relief.worstcase import worst_head
    c3 = Config()
    lib3 = PinLibrary(c3.pins)
    c2 = Config.load("configs/prototype_150_t2.json")
    lib2 = PinLibrary(c2.pins)
    t3 = effective_tilt_max(c3, lib3)
    t2 = effective_tilt_max(c2, lib2)
    # R3 #4: 25.0 was wrong - no head fits between ~19.9 and ~24.8 deg (worst
    # case), so the usable limit is the contiguous range from 0.  Verified
    # independently below with the corner enumeration for the 3 mm config.
    assert t3 == pytest.approx(min(c3.tilt_max_deg, worst_tilt_max(c3, lib3)), abs=1e-9)
    assert t3 < 25.0
    s3 = lib3.seats[len(lib3.seats) // 2]

    def ok3(deg):
        return [h for h in lib3.head_options()
                if all(worst_head(c3, lib3, s3, h, math.radians(deg), 0.7, c3.acrylic_t)[k]
                       for k in ("engaged_ok", "hidden_ok"))]
    assert ok3(t3 - 0.05)
    assert not ok3(22.0)                      # the gap that made 25.0 invalid
    assert t2 < t3                            # head geometry binds for 2 mm
    assert t2 == pytest.approx(min(c2.tilt_max_deg, worst_tilt_max(c2, lib2)), abs=1e-9)
    # independent check at the derived limit with the corner enumeration
    s = lib2.seats[len(lib2.seats) // 2]

    def ok(deg):
        return [h for h in lib2.head_options()
                if all(worst_head(c2, lib2, s, h, math.radians(deg), 0.7, c2.acrylic_t)[k]
                       for k in ("engaged_ok", "hidden_ok"))]
    assert ok(t2 - 0.05)
    # R4-02: the contiguous limit ends at a GAP, not at the last feasible
    # tilt - windows of longer heads can reopen above it (t2 config: head 1.5
    # at 3.19-5.59 deg). Check inside the exact first gap (head_window).
    from acrylic_relief.worstcase import tilt_capability
    cap2 = tilt_capability(c2, lib2, c2.acrylic_t, 0.7, worst=True)
    if cap2["gaps_below_requested_deg"]:
        g0, g1 = cap2["gaps_below_requested_deg"][0]
        assert g0 == pytest.approx(t2, abs=1e-6) or t2 == pytest.approx(c2.tilt_max_deg)
        assert not ok(0.5 * (g0 + g1))
    else:
        assert not ok(t2 + 0.5)


# ------------------------------------------------------ G23 ellipse kerf
def test_g23_ellipse_kerf_is_normal_offset_not_scaled():
    """Laser path for an elliptic hole must be the inward PARALLEL curve
    (every path point kerf/2 from the true ellipse), not a scaled ellipse."""
    k = 0.15
    a, b = 3.2, 2.1
    hole = ellipse_points((0, 0), a, b, 0.4, 256, circumscribed=True)
    plate = Polygon([(-10, -10), (10, -10), (10, 10), (-10, 10)], [hole[::-1]])
    cut = plate.buffer(k / 2, join_style="mitre", mitre_limit=4.0, quad_segs=16)
    ring = cut.interiors[0]
    true = LineString(np.vstack([ellipse_points((0, 0), a, b, 0.4, 20000), ellipse_points((0, 0), a, b, 0.4, 1)]))
    d = [true.distance(ring.interpolate(s)) for s in np.linspace(0, ring.length, 400)]
    assert max(d) < k / 2 + 0.003 and min(d) > k / 2 - 0.003
    # a uniformly SCALED ellipse is not a parallel curve: its distance to
    # the true ellipse varies by > 0.03 mm (would mis-size the hole)
    f = 1 - k / (a + b)
    sc = ellipse_points((0, 0), a * f, b * f, 0.4, 2000)
    ds = [true.distance(Point(p)) for p in sc]
    assert max(ds) - min(ds) > 0.03


def test_kerf_not_applied_twice():
    from acrylic_relief.export import effective_kerf
    c = Config()
    assert effective_kerf(c) == c.kerf
    c.kerf_mode = "machine"
    assert effective_kerf(c) == 0.0


# --------------------------------------------------- G24 concave offset
def test_g24_concave_polygon_edge_offsets():
    L = np.array([[0, 0], [30, 0], [30, 10], [10, 10], [10, 30], [0, 30]], float)  # concave L, CCW
    offs = [-0.4, -0.25, -0.6, -0.3, -0.5, -0.2]
    out = offset_polygon_edges(L, offs)
    for i in range(len(L)):
        a, b = L[i], L[(i + 1) % len(L)]
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([d[1], -d[0]])
        for q in (out[i], out[(i + 1) % len(L)]):
            assert abs(np.dot(q - a, n) - offs[i]) < 1e-9  # independent: signed distance to the edge line
    assert Polygon(out).is_valid and Polygon(L).contains(Polygon(out))


# ----------------------------------------- G25 merge aesthetic deviation
def test_g25_merge_records_color_and_geometry_change():
    des = build("cat_triangles")
    merged = [n for n in des.report["build_notes"] if n["type"] == "merged"]
    assert merged
    for n in merged:
        for k in ("color_changed", "color_distance", "colors", "kept_color", "art_residual_before_mm",
                  "art_residual_after_mm", "reason"):
            assert k in n
        assert n["color_changed"] == (n["colors"][0] != n["colors"][1])
    # per-piece artistic deviation equals an independent recomputation
    for p in des.pieces.values():
        dev = des.artistic_deviation(p)
        zm = p.plane.z(p.design_poly[:, 0], p.design_poly[:, 1])
        assert dev["max_abs_mm"] == pytest.approx(float(np.max(np.abs(zm - np.asarray(p.art_z)))), abs=1e-4)


# ------------------------------------ G26 preview / solid / manufacturing
def test_g26_preview_solid_manufacturing_consistency():
    from acrylic_relief.export import piece_cut_geometry
    from acrylic_relief.meshes import piece_manifold
    des = build("portrait_voronoi")
    for p in list(des.pieces.values())[:8]:
        nom, _ = piece_cut_geometry(des, p, kerf=0.0)
        prev = piece_manifold(des, p, mode="cut")       # preview / GLB
        solid = piece_manifold(des, p, mode="solid")    # collision
        # preview volume = laser part area x thickness (same polygons)
        assert prev.volume() == pytest.approx(nom.area * des.t, rel=1e-6)
        # collision solid is never smaller than the real part
        assert solid.volume() >= prev.volume() - 1e-9
        assert solid.volume() - prev.volume() < 0.01 * prev.volume()
        # top face of the preview = model top polygon (same source)
        V = np.asarray(prev.to_mesh().vert_properties)[:, :3]
        T = des.top_vertices3d(p)
        for v in T:
            assert np.min(np.linalg.norm(V - v, axis=1)) < 1e-4
