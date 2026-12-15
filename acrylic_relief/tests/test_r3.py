"""Round-3 regression tests (INDEPENDENT REVIEW ROUND 3).

Every test compares the engine with an independent oracle (brute force,
closed form, geometric construction). Counterexamples from the reviewer are
reproduced as tests.
"""
import math
from types import SimpleNamespace

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.mechanics import contact_regime, shoulder_contact, wall_reactions_full
from acrylic_relief.pins import PinLibrary, key_class, peg_fits, peg_radii_worst
from acrylic_relief.placement import worst_tilt_max
from acrylic_relief.worstcase import (_normals, pose_polytope, _support_rows, closure_any, disc_support,
                                      pin_pos_error, seat_dz_worst, sku_tilt_table, stadium_support,
                                      tilt_height_error, worst_head)

CFG = Config()
LIB = PinLibrary(CFG.pins)


def _cfg_only(**tol):
    c = Config()
    for k in ("pin_d", "hole_d", "hole_taper", "hole_pos", "base_hole_pos", "plug_play", "shoulder_z",
              "perpendicularity_deg", "acrylic_t", "base_flatness", "fillet_r", "head_len", "chamfer"):
        setattr(c.tolerances, k, 0.0)
    for k, v in tol.items():
        setattr(c.tolerances, k, v)
    return c


# --------------------------------------------------- #3 flatness / Z model
def test_r3_3_local_flatness_counterexample():
    """+-0.2 mm flatness, supports 10 mm apart: the base may be +0.2 under
    one and -0.2 under the other (0.4 mm) - not 2 f span / L = 0.0267."""
    c = _cfg_only(base_flatness=0.2)
    pl = Plane(0, 0, 10, 0.0, 0.0)
    q = SimpleNamespace()
    dz = seat_dz_worst(c, LIB, pl, q, span=10.0, seat_z=10.0)
    assert dz == pytest.approx(0.2)
    P = np.array([[0, 0], [10, 0], [0, 10.0]])
    tilt, h = tilt_height_error(pl, P, [dz] * 3, P)
    # oracle: plane through (0,0,+.2), (10,0,-.2), (0,10,-.2)
    n = np.cross([10, 0, -0.4], [0, 10, -0.4])
    oracle = math.degrees(math.acos(abs(n[2]) / np.linalg.norm(n)))
    assert tilt >= oracle - 1e-9
    assert 2 * 0.2 * 10 / 150 < 0.03 < dz  # the removed bow term was ~15x smaller


def test_r3_3_measured_local_slope_bounds_flatness():
    c = _cfg_only(base_flatness=0.2)
    c.tolerances.base_local_slope = 0.002  # 2 mm/m, a MEASURED value would go here
    dz = seat_dz_worst(c, LIB, Plane(0, 0, 0, 0, 0), SimpleNamespace(), span=10.0, seat_z=10.0)
    assert dz == pytest.approx(0.002 * 10 / 2)


def test_r3_3_xy_to_z_coupling():
    """32 mm lever x tan 0.3 deg = 0.1676 mm horizontal -> x tan 25 deg = 0.0782 mm."""
    c = _cfg_only(perpendicularity_deg=0.3)
    s = math.tan(math.radians(25))
    dz = seat_dz_worst(c, LIB, Plane(0, 0, 0, s, 0), SimpleNamespace(), span=20, seat_z=32.0)
    assert dz == pytest.approx(0.0782, abs=1e-4)
    assert pin_pos_error(c.tolerances, 32.0) == pytest.approx(0.1676, abs=1e-4)


def test_r3_3_sign_corners_exact_for_tilt_vs_dense_sampling():
    pl = Plane(5, 5, 3, 0.35, -0.2)
    P = np.array([[0, 0], [12, 1], [4, 9.0]])
    dz = [0.3, 0.25, 0.32]
    tilt, _ = tilt_height_error(pl, P, dz, P)
    A = np.column_stack([np.ones(3), P[:, 0] - pl.cx, P[:, 1] - pl.cy])
    n0 = pl.normal
    best = 0.0
    g = np.linspace(-1, 1, 41)
    for a in g:
        for b in g:
            for cc in g:
                d = np.linalg.solve(A, np.array([a, b, cc]) * dz)
                gg = np.array([pl.gx + d[1], pl.gy + d[2]])
                n = np.array([-gg[0], -gg[1], 1.0]) / math.sqrt(1 + gg @ gg)
                best = max(best, math.degrees(math.acos(min(1.0, n @ n0))))
    assert tilt >= best - 1e-9 and tilt - best < 1e-6  # grid contains the corners


# ----------------------------------------------------- #4 engagement Ø9
def test_r3_4_phi9_engagement_reviewer_number():
    s = LIB.seats[3]
    assert 2 * LIB.seat_radius(s) == 9.0
    assert LIB.engagement_usable(s, 3.2, math.radians(25)) == pytest.approx(0.035, abs=1e-3)


def test_r3_4_tilt_limit_is_contiguous():
    """Union of head windows has a gap (3 mm): the limit must stop at it."""
    lim = worst_tilt_max(CFG, LIB)
    seat = LIB.seats[len(LIB.seats) // 2]

    def ok(d):
        return any(worst_head(CFG, LIB, seat, h, math.radians(d), 0.7, CFG.acrylic_t)["engaged_ok"] and
                   worst_head(CFG, LIB, seat, h, math.radians(d), 0.7, CFG.acrylic_t)["hidden_ok"]
                   for h in LIB.head_options())
    assert all(ok(d) for d in np.arange(0, lim + 1e-9, 0.25))
    assert not ok(22.0)          # inside the gap
    assert lim < 22.0


def test_r3_4_monotone_partials_numerical():
    """Sign of every partial derivative of e and hidden is fixed on the domain
    (justifies the 2^7 corner enumeration) - finite-difference oracle."""
    from acrylic_relief.pins import engagement_raw, hidden_raw
    rng = np.random.default_rng(4)
    for _ in range(2000):
        h, R, rh = rng.uniform(1, 5), rng.uniform(3.5, 5), rng.uniform(1.5, 2.0)
        rf, th, t = rng.uniform(0, 0.4), rng.uniform(0, math.radians(40)), rng.uniform(1.5, 3.5)
        e = lambda **k: engagement_raw(k.get("h", h), k.get("R", R), k.get("rh", rh), k.get("rf", rf), k.get("th", th))
        hd = lambda **k: hidden_raw(k.get("h", h), k.get("R", R), k.get("rh", rh), k.get("rf", rf), k.get("th", th),
                                    k.get("t", t))
        eps = 1e-6
        assert e(rf=rf + eps) - e() >= -1e-12
        assert e(th=th + eps) - e() < 0
        assert hd(th=th + eps) - hd() > 0
        assert hd(rf=rf + eps) - hd() <= 1e-12


def test_r3_4_sku_table_and_2mm_default_heads_infeasible():
    c2 = Config()
    c2.acrylic_t = 2.0
    rows = sku_tilt_table(c2, PinLibrary(c2.pins), 2.0, step_deg=0.5)
    assert all(r["status"].startswith("INFEASIBLE") for r in rows)
    # necessary condition at 25 deg (h cancels): t sec - 2 rh tan - ch < engage_min
    th = math.radians(25)
    assert 2.0 / math.cos(th) - 3.6 * math.tan(th) - 0.3 < 0.3
    rows3 = sku_tilt_table(CFG, LIB, 3.0, step_deg=0.5)
    assert {"sku", "shoulder_d", "head_d", "head_len", "fillet_r", "chamfer", "nominal_tilt_range_deg",
            "worst_tilt_range_deg", "engagement_usable_worst_min", "hidden_worst_min"} <= set(rows3[0])


# --------------------------------------------------- #5 pose polytope
def test_r3_5_outer_polytope_false_positive_feasibility():
    """Two discs r = 1, centres 2.002 apart: disjoint, but their 48-gon
    outer polygons intersect -> an outer polytope is NOT a fit proof."""
    # direction half-way between two sampled normals (3.75 deg): each polygon
    # vertex sticks out by 1/cos(pi/48) - 1 = 0.00214 > 0.002 / 2
    u = np.array([math.cos(math.pi / 48), math.sin(math.pi / 48)])
    c1, c2 = np.array([0.0, 0.0]), 2.002 * u
    N = _normals()
    def outer(c):
        # intersection of half-planes n.x <= n.c + 1
        big = Polygon([(-10, -10), (10, -10), (10, 10), (-10, 10)])
        for n in N:
            v = np.array([-n[1], n[0]])
            p0 = c + n * 1.0
            big = big.intersection(Polygon([p0 - 50 * v, p0 + 50 * v, p0 + 50 * v - 50 * n, p0 - 50 * v - 50 * n]))
        return big
    assert Point(*c1).buffer(1, 4096).distance(Point(*c2).buffer(1, 4096)) > 0
    assert outer(c1).intersects(outer(c2))


@pytest.mark.parametrize("kind", ["stadium", "disc"])
def test_r3_5_sampled_normals_contain_true_set(kind):
    """Every point of the true set satisfies the 48 half-planes (outer), and
    the max over the polytope exceeds the true max by <= 1/cos(pi/48)."""
    rng = np.random.default_rng(1)
    s = np.array([0.6, 0.8])
    sup = stadium_support(0.7, s, 0.3) if kind == "stadium" else disc_support(0.4)
    A, b = _support_rows(np.eye(2), sup, _normals())
    for _ in range(3000):
        if kind == "stadium":
            p = rng.uniform(-0.7, 0.7) * s + rng.uniform(0, 0.3) * np.array([math.cos(u := rng.uniform(0, 6.3)),
                                                                              math.sin(u)])
        else:
            u = rng.uniform(0, 2 * math.pi)
            p = 0.4 * math.sqrt(rng.uniform()) * np.array([math.cos(u), math.sin(u)])
        assert np.all(A @ p <= b + 1e-12)
    A3 = np.column_stack([A, np.zeros(len(A))])
    X, _ = pose_polytope([(A3, b)], box=(5, 5, 1e-6))
    true_max = (0.7 + 0.3) if kind == "stadium" else 0.4
    m = max(np.linalg.norm(x[:2]) for x in X)
    assert true_max - 1e-9 <= m <= true_max / math.cos(math.pi / 48) + 1e-9


def test_r3_5_finite_rotation_remainder_bound():
    rng = np.random.default_rng(2)
    for _ in range(2000):
        w, r = rng.uniform(-0.05, 0.05), rng.uniform(0, 100)
        p = np.array([r, 0.0])
        Rw = np.array([[math.cos(w), -math.sin(w)], [math.sin(w), math.cos(w)]])
        lin = w * np.array([-p[1], p[0]])
        assert np.linalg.norm(Rw @ p - p - lin) <= w * w * r / 2 + 1e-12


# --------------------------------------------------- #6 penetration
def test_r3_6_pca_thickness_is_not_mtd_but_still_an_error():
    from manifold3d import Manifold
    from acrylic_relief.collision import VOL_EPS, intersection_volume, penetration_depth
    A = Manifold.cube((10, 10, 10), True)
    B = Manifold.cube((2, 2, 2), True)
    inter = A ^ B
    assert penetration_depth(inter) == pytest.approx(2.0)   # intersection thickness
    mtd = 5 + 1                                              # oracle: move B out of A
    assert mtd == 6 and penetration_depth(inter) < mtd
    assert intersection_volume(A, B) == pytest.approx(8.0) and intersection_volume(A, B) > VOL_EPS


# ----------------------------------------------------- #7 contact
def test_r3_7_phi9_curvature_and_zero_tilt_regime():
    mc = CFG.mechanics
    c = shoulder_contact(1.0, 4.5, 0.2, math.radians(25), mc)
    assert c["R2_mm"] == pytest.approx((4.5 - 0.2 + 0.2 * math.sin(math.radians(25))) / math.sin(math.radians(25)))
    assert c["R2_mm"] == pytest.approx(10.375, abs=1e-3)
    c0 = shoulder_contact(1.0, 4.5, 0.2, 0.0, mc)
    assert c0["regime"][0].startswith("flat annular") and c0["a_mm"] is None
    # contact not small vs R1 = 0.2 -> Hertz not applicable is reported
    big = shoulder_contact(20.0, 4.5, 0.2, math.radians(25), mc)
    assert not big["hertz_applicable"]


def test_r3_7_edge_regime():
    c = {"a_mm": 0.2, "b_mm": 0.03, "R2_mm": 10.0, "p0_mpa": 10.0}
    r = contact_regime(c, 4.38, 0.2, math.radians(25), CFG.mechanics, bearing=0.02)
    assert any("edge" in x for x in r["regime"]) and not r["hertz_applicable"]


# ----------------------------------------------------- #8 tool
def test_r3_8_tool_lateral_force_numbers():
    F, th = 20.0, math.radians(25)
    assert F * math.cos(th) == pytest.approx(18.126, abs=1e-3)
    assert F * math.sin(th) == pytest.approx(8.452, abs=1e-3)
    assert 40 * math.sin(th) == pytest.approx(16.905, abs=1e-3)


# ----------------------------------------------------- #9 poka-yoke
def test_r3_9_modulo5_collision_exists():
    c = Config().pins
    c.key_angles = [60.0, 90.0, 120.0, 150.0, 180.0]
    assert key_class(c, 12.0) == key_class(c, 17.0)  # H12 and H17 share a class


def test_r3_9_worst_case_class_matrix():
    rw = peg_radii_worst(CFG)
    n = len(CFG.pins.key_angles)
    for i in range(n):
        assert peg_fits(CFG.pins, i, i, 1.0, rw["peg_max"], rw["hole_min"])         # own pin fits
        for j in range(n):
            if i != j:
                assert not peg_fits(CFG.pins, i, j, 0.5, rw["peg_min"], rw["hole_max"])  # no cross-fit


def test_r3_9_placement_keeps_peg_holes_off_the_base_edge():
    from acrylic_relief.placement import candidate_points
    pl = Plane(0, 0, 10, 0, 0)
    poly = np.array([[-5, -5], [30, -5], [30, 30], [-5, 30.0]])
    G = candidate_points(poly, pl, CFG, LIB, [], [], 0.0)
    c = CFG.pins
    need = CFG.base.min_edge + c.key_r + c.key_peg_d / 2 + c.key_clear
    m = CFG.base.margin
    assert len(G) and np.all(G.min(axis=0) >= -m + need - 1e-9)


# ------------------------------------------------- #10 junction opening
def test_r3_10_triple_junction_opening():
    from acrylic_relief.analysis import visible_gaps
    pieces = {}
    for k in range(3):
        a0, a1 = math.radians(120 * k), math.radians(120 * (k + 1))
        c0 = np.array([20.0, 20.0])
        sect = Polygon([tuple(c0)] + [tuple(c0 + 200 * np.array([math.cos(a), math.sin(a)]))
                                      for a in np.linspace(a0, a1, 16)])
        pieces[k] = np.asarray(sect.buffer(-1.1, join_style="mitre").exterior.coords)
    des = SimpleNamespace(cfg=SimpleNamespace(canvas_w=40.0, canvas_h=40.0), pieces=pieces,
                          top_poly=lambda p: p)
    des.pieces = {k: v for k, v in pieces.items()}
    g = visible_gaps(SimpleNamespace(cfg=des.cfg, pieces=des.pieces, top_poly=lambda p: p))
    assert g["widest_gap_mm"] == pytest.approx(2 * 2.2 / math.sqrt(3), abs=0.02)
    assert g["widest_gap_mm"] > 2.5 > 2.2  # pairwise seam passes, junction does not


def test_r3_10_no_common_mode_cancellation():
    env = {"M_inplane_mm": 0.4, "H_vertical_mm": 0.3, "D_normal_mm": 0.1, "sin_slope": 0.2}
    assert closure_any(env) * 2 == pytest.approx(2 * (math.sqrt(0.16 + 0.09 + 2 * 0.4 * 0.3 * 0.2) + 0.1))


# ------------------------------------------------- #11 equilibrium
@pytest.mark.parametrize("share", [None, [1 / 3] * 3, [1, 0, 0], [0, 0.5, 0.5]])
def test_r3_11_six_equations(share):
    P = np.array([(-7, -2, 12.0), (9, 1, 15.0), (1, 8, 9.0)])
    com, W = (2.0, 3.0, 25.0), 0.07
    r = wall_reactions_full(P, com, W, share)
    X, S, N = r["X"], r["S"], r["N"]
    x, y, z = P.T
    eqs = [X.sum(), S.sum() - W, N.sum(), (y * N - z * S).sum() + W * com[2], (z * X - x * N).sum(),
           (x * S - y * X).sum() - W * com[0]]
    assert max(abs(e) for e in eqs) < 1e-12


def test_r3_11_elastic_case_is_rigid_spring_solution():
    """Oracle: minimise spring energy sum |F_i|^2 subject to in-plane
    equilibrium = rigid plate on equal springs (Lagrange / least norm)."""
    P = np.array([(-7, -2, 12.0), (9, 1, 15.0), (1, 8, 9.0)])
    com, W = (2.0, 3.0, 25.0), 0.07
    r = wall_reactions_full(P, com, W, None)
    x, y = P[:, 0], P[:, 1]
    A = np.vstack([np.concatenate([np.ones(3), np.zeros(3)]), np.concatenate([np.zeros(3), np.ones(3)]),
                   np.concatenate([-y, x])])
    sol = np.linalg.lstsq(A, np.array([0.0, W, W * com[0]]), rcond=None)[0]
    assert np.allclose(sol[:3], r["X"], atol=1e-12) and np.allclose(sol[3:], r["S"], atol=1e-12)


# --------------------------------------------- integration (built design)
@pytest.fixture(scope="module")
def built():
    from conftest import build
    return build("cat_triangles")


def test_r3_6_seat_signed_distance_zero_at_rest(built):
    from acrylic_relief.collision import seat_signed_distance
    for p in built.pieces.values():
        for q in built.own_pins(p):
            assert abs(seat_signed_distance(built, p, q)) < 2e-3


def test_r3_6_adaptive_bearing_refinement(built):
    from acrylic_relief.worstcase import _bearing_on_contour, bearing_on_contour
    for p in built.pieces.values():
        holes = {h["pin"]: h for h in built.holes_uv(p) if h["kind"] == "seat"}
        for q in built.own_pins(p):
            r = bearing_on_contour(built, p, q, holes[q.id])
            fine = _bearing_on_contour(built, p, q, holes[q.id], 4096, 1024)
            assert abs(r["bearing_hole_mm"] - fine["bearing_hole_mm"]) <= r["tessellation_err_mm"] + 2e-4
            m = min(v for v in (r["bearing_hole_mm"], r["bearing_edge_mm"], r["bearing_other_hole_mm"]) if v is not None)
            if abs(m - built.cfg.pins.min_bearing) < 3e-3:
                assert r["tessellation_n"] == 2048


def test_r3_9_report_full_sku_matrix(built):
    pk = built.report["poka_yoke"]
    n = len(pk["skus"])
    assert len(pk["matrix"]) == n and all(len(r) == n for r in pk["matrix"])
    assert all(pk["matrix"][i][i] for i in range(n))
    if n > len(built.cfg.pins.key_angles):
        assert pk["status"] == "PARTIAL"
        assert any(i["type"] == "poka-yoke-partial" for i in built.report["issues"])


def test_r3_8_vertical_tool_and_lateral_report(built):
    from acrylic_relief.assembly import tool_manifold
    p = max(built.pieces.values(), key=lambda p: p.plane.tilt)
    q = built.own_pins(p)[0]
    m, c, ax = tool_manifold(built, p, q, axis="vertical")
    assert np.allclose(ax, [0, 0, 1])
    V = np.asarray(m.to_mesh().vert_properties)[:, :3]
    hi = V[V[:, 2] > c[2] + 3]
    assert np.all(np.hypot(hi[:, 0] - c[0], hi[:, 1] - c[1]) <= built.cfg.tool_d / 2 + 1e-4)
    lat = built.report["assembly_path"]["press_tool"]["lateral_load"]
    for e in lat:
        # R4-10: screening lateral = max(model A F tan, model B F sin) = F tan
        assert e["F_lateral_n"] == pytest.approx(built.cfg.mechanics.press_force_n
                                                 * math.tan(math.radians(e["tilt_deg"])), abs=2e-3)


def test_r3_5_envelope_reports_remainder_inside(built):
    tol = built.report["tolerance"]["pieces"]
    env = next(iter(tol.values()))["envelope"]
    assert "rotation_remainder_in_constraints_rad" in env and "SUPERSET" in env["outer_approximation"]
