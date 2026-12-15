"""R4 regression tests with INDEPENDENT oracles.

Markers (pyproject): derived = derived mathematical quantity; validator =
the engine must reject a bad case; product = product capability acceptance
(may FAIL while the product does not meet its requirement - never edited to
pass).
"""
import itertools
import math

import numpy as np
import pytest
from scipy.optimize import minimize

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.pins import (PinLibrary, Seat, engagement_raw, hidden_raw, key_clearance_budget,
                                 key_fit_exact, seat_height_needed)
from acrylic_relief.worstcase import (_e_h_min, head_window, plane_change_stretch, seat_dz_worst,
                                      tilt_capability, tilt_height_error, worst_head)

derived = pytest.mark.derived
validator = pytest.mark.validator
product = pytest.mark.product


# ------------------------------------------------------------- R4-01
@derived
def test_r4_01_both_thresholds_independent():
    """e = hidden = 0.15 has sum 0.3 but fails both 0.3 thresholds: the sum
    condition is only necessary; worst_head checks both separately."""
    c = Config()
    assert c.pins.engage_min == pytest.approx(0.3) and c.pins.hide_margin == pytest.approx(0.3)
    e, h = 0.15, 0.15
    assert e + h >= c.pins.engage_min - 1e-12
    assert not (e >= c.pins.engage_min and h >= c.pins.hide_margin)
    lib = PinLibrary(c.pins)
    s = lib.seats[len(lib.seats) // 2]
    for d in np.arange(0.0, 40.0, 0.5):
        for hd in lib.head_options():
            w = worst_head(c, lib, s, hd, math.radians(d), 0.7, c.acrylic_t)
            assert w["hidden_ok"] == (w["_hid_min"] >= c.pins.hide_margin - 1e-9)
            assert w["engaged_ok"] == (w["_e_min"] >= c.pins.engage_min - 1e-9)


@derived
def test_r4_01_necessary_condition_sum_06_plus_chamfer():
    """If both hold nominally then t sec - 2 rh tan - ch >= 0.6 (= 0.3 + 0.3)."""
    c = Config()
    lib = PinLibrary(c.pins)
    s = lib.seats[0]
    R, rh, rf, t = lib.seat_radius(s), lib.head_radius(s), lib.r_f, c.acrylic_t
    for hd in lib.head_options():
        ch = lib.chamfer_len(hd)
        for d in np.arange(0.0, 45.0, 0.25):
            th = math.radians(d)
            e = engagement_raw(hd, R, rh, rf, th) - ch
            hid = hidden_raw(hd, R, rh, rf, th, t)
            if e >= 0.3 and hid >= 0.3:
                assert t / math.cos(th) - 2 * rh * math.tan(th) - ch >= 0.6 - 1e-9


# ------------------------------------------------------------- R4-02
@derived
def test_r4_02_reviewer_nominal_4mm_head_25deg():
    e = engagement_raw(4.0, 4.5, 1.8, 0.2, math.radians(25)) - 0.3
    h = hidden_raw(4.0, 4.5, 1.8, 0.2, math.radians(25), 3.0)
    assert e == pytest.approx(0.835, abs=2e-3)
    assert h == pytest.approx(0.496, abs=2e-3)


def _box_min_continuous(c, lib, s, hd, th, terr, t):
    """INDEPENDENT of the corner enumeration: continuous minimisation of e
    and hidden over the tolerance box (L-BFGS-B, many starts)."""
    tp = c.tolerances
    R, rh, rf, ch = lib.seat_radius(s), lib.head_radius(s), lib.r_f, lib.chamfer_len(hd)
    dth = math.radians(terr)
    lo = np.array([hd - tp.head_len, R - tp.tol("seat_d") / 2, rh - tp.tol("head_d") / 2,
                   max(rf - tp.fillet_r, 0), max(ch - tp.chamfer, 0), max(th - dth, 0), t - tp.acrylic_t])
    hi = np.array([hd + tp.head_len, R + tp.tol("seat_d") / 2, rh + tp.tol("head_d") / 2,
                   rf + tp.fillet_r, ch + tp.chamfer, th + dth, t + tp.acrylic_t])
    fe = lambda v: engagement_raw(v[0], v[1], v[2], v[3], v[5]) - v[4]  # noqa: E731
    fh = lambda v: hidden_raw(v[0], v[1], v[2], v[3], v[5], v[6])  # noqa: E731
    rng = np.random.default_rng(3)
    out = []
    for f in (fe, fh):
        best = math.inf
        for _ in range(12):
            x0 = lo + rng.uniform(0, 1, 7) * (hi - lo)
            r = minimize(f, x0, method="L-BFGS-B", bounds=list(zip(lo, hi)))
            best = min(best, float(r.fun))
        out.append(best)
    return out


@derived
def test_r4_02_exact_window_endpoints_independent_oracle():
    c = Config()
    lib = PinLibrary(c.pins)
    s = lib.seats[len(lib.seats) // 2]
    for hd in lib.head_options():
        w = head_window(c, lib, s, hd, c.acrylic_t, 0.7, worst=True)
        if w is None:
            continue
        for end, side in ((w[0], -1), (w[1], +1)):
            if end <= 1e-6 or end >= 60 - 1e-6:
                continue
            for d, inside in ((end - side * 2e-4, True), (end + side * 2e-4, False)):
                e, h = _box_min_continuous(c, lib, s, hd, math.radians(d), 0.7, c.acrylic_t)
                ok = e >= c.pins.engage_min - 1e-7 and h >= c.pins.hide_margin - 1e-7
                assert ok == inside, (hd, end, d, e, h)


@derived
def test_r4_02_three_quantities_and_gaps():
    c = Config()
    lib = PinLibrary(c.pins)
    cap = tilt_capability(c, lib, 3.0, 0.7, worst=True)
    assert cap["requested_max_tilt_deg"] == pytest.approx(25.0)   # requirement unchanged
    assert cap["contiguous_from_zero_deg"] < cap["max_individually_feasible_deg"] < 25.0
    assert cap["gaps_below_requested_deg"] and not cap["meets_requested"]
    # gaps are really infeasible for every head (independent check, continuous oracle)
    g0 = cap["gaps_below_requested_deg"][0]
    mid = 0.5 * (g0[0] + g0[1])
    s = lib.seats[len(lib.seats) // 2]
    for hd in lib.head_options():
        e, h = _box_min_continuous(c, lib, s, hd, math.radians(mid), 0.7, 3.0)
        assert not (e >= 0.3 - 1e-7 and h >= 0.3 - 1e-7)
    # nominal 4.0 mm head works at 25 deg (reviewer), worst case it does not
    nom = head_window(c, lib, s, 4.0, 3.0, 0.7, worst=False)
    assert nom[0] <= 25.0 <= nom[1]
    assert head_window(c, lib, s, 4.0, 3.0, 0.7, worst=True) is None


@derived
def test_r4_02_t2_feasible_with_short_head_nominal():
    """2 mm acrylic is NOT geometrically infeasible in general: head 1.5 at
    theta = 0: e_use = 1.5 - 0.3 = 1.2, hidden = 2 - 1.5 = 0.5."""
    assert engagement_raw(1.5, 4.5, 1.8, 0.2, 0.0) - 0.3 == pytest.approx(1.2)
    assert hidden_raw(1.5, 4.5, 1.8, 0.2, 0.0, 2.0) == pytest.approx(0.5)


@product
def test_product_tilt_capability_meets_requested_25deg():
    """PRODUCT ACCEPTANCE: the requested 25 deg must be reachable contiguously
    in the worst case with the default catalogue. Currently FAILS (13.4 deg,
    gaps) - kept failing on purpose; the requirement is not edited."""
    c = Config()
    cap = tilt_capability(c, PinLibrary(c.pins), 3.0, 0.7, worst=True)
    assert cap["meets_requested"], cap


# ------------------------------------------------------------- R4-03
def _shoulder_plane(xy, zs, R, rf, n0, d0):
    from acrylic_relief.oracle import solve_bottom_plane
    sh = [(x[0], x[1], z, r, f) for x, z, r, f in zip(xy, zs, R, rf)]
    return solve_bottom_plane(sh, n0, d0)


@derived
def test_r4_03_nonlinear_reconstruction_inside_engine_bound():
    """Exact nonlinear plane from perturbed shoulders (XY, heights, radii,
    fillets, axis tilt) vs the engine's tilt-error bound."""
    c = Config()
    lib = PinLibrary(c.pins)
    tp = c.tolerances
    t = 3.0
    rng = np.random.default_rng(7)
    worst_ratio = 0.0
    n_cases = 0
    for case in range(25):
        xy = [np.array(v, float) for v in rng.uniform(0, 40, (3, 2))]
        u, v = xy[1] - xy[0], xy[2] - xy[0]
        a2 = abs(u[0] * v[1] - u[1] * v[0])
        if a2 < 150:
            continue
        g = rng.uniform(-0.45, 0.45, 2)
        plane = Plane(20.0, 20.0, 40.0, float(g[0]), float(g[1]))
        R0, rf0 = 4.5, lib.r_f
        zs0 = [seat_height_needed(plane, t, p, R0, rf0) for p in xy]
        N = plane.normal
        d0 = float(N @ np.r_[20.0, 20.0, plane.z(20, 20) - t / plane.cos])
        n_nom, d_nom, _ = _shoulder_plane(xy, zs0, [R0] * 3, [rf0] * 3, N[:2], d0)
        assert np.allclose(n_nom, N, atol=1e-9)
        span = max(np.linalg.norm(a - b) for a, b in itertools.combinations(xy, 2))

        class Q:
            pass
        n_cases += 1
        dz = [seat_dz_worst(c, lib, plane, Q(), span, seat_z=z) for z in zs0]
        terr, _ = tilt_height_error(plane, xy, dz, np.array(xy))
        for _ in range(40):
            e0 = [rng.normal(size=2) for _ in range(3)]
            e0 = [v / np.linalg.norm(v) * (tp.base_hole_pos + tp.plug_play) for v in e0]
            tl = [rng.normal(size=2) for _ in range(3)]
            tl = [v / np.linalg.norm(v) * math.tan(math.radians(tp.perpendicularity_deg)) for v in tl]
            sg = lambda: rng.choice([-1.0, 1.0])  # noqa: E731
            zs = [z + sg() * tp.shoulder_z + sg() * tp.base_flatness for z in zs0]
            P = [p + e + z * tv for p, e, z, tv in zip(xy, e0, zs, tl)]
            Rr = [R0 + sg() * tp.tol("seat_d") / 2 for _ in range(3)]
            ff = [rf0 + sg() * tp.fillet_r for _ in range(3)]
            n1, _, res = _shoulder_plane(P, zs, Rr, ff, N[:2], d0)
            assert res < 1e-9
            ang = math.degrees(math.acos(min(1.0, float(n1 @ N))))
            worst_ratio = max(worst_ratio, ang / terr)
    print('RATIO',worst_ratio, 'cases', n_cases)
    assert worst_ratio <= 1.0 + 1e-6, worst_ratio


@derived
def test_r4_03_reviewer_span_counterexample_slope():
    assert 2.2 / 9.8 != pytest.approx(2.2 / 10, abs=1e-3)
    assert 2.2 / 9.8 == pytest.approx(0.22449, abs=1e-5)


# ------------------------------------------------------------- R4-04
@derived
def test_r4_04_common_mode_kept_in_absolute_height():
    plane = Plane(0, 0, 10, 0.2, 0.1)
    xy = [np.array([0.0, 0.0]), np.array([30.0, 0.0]), np.array([0.0, 30.0])]
    A = np.column_stack([np.ones(3), [p[0] for p in xy], [p[1] for p in xy]])
    d = np.linalg.solve(A, np.array([0.2, 0.2, 0.2]))
    assert np.allclose(d, [0.2, 0, 0])               # pure translation: tilt 0
    te, he = tilt_height_error(plane, xy, [0.2] * 3, np.array(xy))
    assert he >= 0.2 - 1e-12                          # absolute height keeps 0.2


@derived
def test_r4_04_flatness_zone_vs_plus_minus():
    c = Config()
    lib = PinLibrary(c.pins)
    plane = Plane(0, 0, 10, 0.0, 0.0)

    class Q:
        pass
    a = seat_dz_worst(c, lib, plane, Q(), 30.0, seat_z=10.0)
    c.tolerances.base_flatness_def = "zone"
    b = seat_dz_worst(c, lib, plane, Q(), 30.0, seat_z=10.0)
    assert a - b == pytest.approx(c.tolerances.base_flatness / 2)


@derived
def test_r4_04_pure_translation_material_point_identity():
    """Exact identity d = (dxy, g'.dxy) + h e_z with h the height-field change
    at FIXED XY. Pure XY translation delta of the plate and its supports:
    h = -g.delta and d = (delta, 0): the two terms cancel in z (the bound
    M|n_par| + H|n_z| does not exploit this - conservative, not double
    counted in the identity)."""
    g = np.array([0.3, -0.1])
    delta = np.array([0.12, -0.05])
    z = lambda x: 5.0 + g @ x  # noqa: E731
    z2 = lambda x: z(x - delta)  # noqa: E731  plane after the translation
    p = np.array([10.0, 4.0])
    d_true = np.r_[delta, z2(p + delta) - z(p)]
    h = z2(p) - z(p)
    d_dec = np.r_[delta, g @ delta] + np.r_[0, 0, h]
    assert np.allclose(d_true, d_dec) and np.allclose(d_true, np.r_[delta, 0.0])
    assert h == pytest.approx(-g @ delta)


# ------------------------------------------------------------- R4-05
@derived
def test_r4_05_remainder_bound_exact_rotation():
    for w in np.linspace(1e-4, 0.6, 400):
        exact = math.sqrt((1 - math.cos(w)) ** 2 + (w - math.sin(w)) ** 2)
        assert exact <= w * w / 2 * math.sqrt(1 + w * w / 9) + 1e-15


@derived
def test_r4_05_independent_rotation_bound_two_discs():
    """Two pins L apart in disc sets of radius cA, cB: the exact maximal
    rotation of a rigid pair (brute force over translations) equals
    asin((cA + cB) / L) (both points on the perpendicular)."""
    L, cA, cB = 40.0, 0.3, 0.2
    Om = math.asin((cA + cB) / L)
    a, b = np.array([-L / 2, 0.0]), np.array([L / 2, 0.0])

    def feasible(w):
        R = np.array([[math.cos(w), -math.sin(w)], [math.sin(w), math.cos(w)]])
        # displacement of a and b for rotation about origin; translation t
        da, db = R @ a - a, R @ b - b
        # need |da + t| <= cA and |db + t| <= cB: two discs in t intersect
        return np.linalg.norm(da - db) <= cA + cB + 1e-12
    assert feasible(Om * 0.999) and not feasible(Om * 1.001)


# ------------------------------------------------------------- R4-06
@derived
def test_r4_06_out_of_plane_rotation_numbers_and_bound():
    r, b = 25.0, math.radians(5)
    n_comp, ip_comp = r * math.sin(b), r * (1 - math.cos(b))
    assert n_comp == pytest.approx(2.179, abs=1e-3)
    assert ip_comp == pytest.approx(0.0951, abs=1e-4)
    assert math.hypot(n_comp, ip_comp) == pytest.approx(2.181, abs=1e-3)
    # R4-N1 stretch bound vs exact chord rotation (random in-plane axes)
    rng = np.random.default_rng(2)
    for _ in range(300):
        tilt = rng.uniform(0, 0.5)
        pl = Plane(0, 0, 0, math.tan(tilt), 0.0)
        _, U, V, N = pl.frame()
        c3 = 30.0 * (math.cos(a := rng.uniform(0, 6.3)) * U + math.sin(a) * V)
        ax = math.cos(bb := rng.uniform(0, 6.3)) * U + math.sin(bb) * V
        beta = rng.uniform(0, 0.1)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rb = np.eye(3) + math.sin(beta) * K + (1 - math.cos(beta)) * K @ K
        dxy = np.linalg.norm((Rb @ c3 - c3)[:2])
        assert dxy <= plane_change_stretch(30.0, tilt, beta) + 1e-12


# ------------------------------------------------------------- R4-07
@derived
def test_r4_07_unequal_stiffness_oracle():
    from acrylic_relief.mechanics import wall_reactions_stiffness
    P = np.array([[0, 0, 0], [30, 0, 0], [0, 30, 0]], float)
    k = np.array([10.0, 1.0, 1.0])
    c = (k[:, None] * P).sum(0) / k.sum()
    r = wall_reactions_stiffness(P, c, 1.0, k, k)
    assert np.allclose(r["S"], k / k.sum(), atol=1e-12)          # 10/12, 1/12, 1/12
    assert max(abs(v) for v in r["residuals"]) < 1e-12
    # equal stiffness, load at the centroid -> W/3 each
    r2 = wall_reactions_stiffness(P, P.mean(0), 1.0, [1, 1, 1], [1, 1, 1])
    assert np.allclose(r2["S"], 1 / 3)
    # beam stiffness ratio 10 mm vs 30 mm: (30/10)^3 = 27
    assert (30 / 10) ** 3 == 27


@validator
def test_r4_07_lost_pin_is_reported_as_mechanism():
    from acrylic_relief.mechanics import wall_reactions_stiffness
    P = np.array([[0, 0, 0], [30, 0, 0]], float)
    with pytest.raises(np.linalg.LinAlgError):
        wall_reactions_stiffness(P, [10, 10, 0], 1.0, [1, 1], [1, 1])


# ------------------------------------------------------------- R4-08
@derived
def test_r4_08_symmetric_rotation_formula_exact():
    c = Config().pins
    for D in (20.0, 16.1):
        r = key_fit_exact(c, 100.0, 100.0 + D, 0.0, 0.0, step_deg=0.01)
        assert r["c_star"] == pytest.approx(2 * c.key_r * math.sin(math.radians(D / 4)), abs=r["grid_err"] + 1e-6)
    thr = lambda ce: 4 * math.degrees(math.asin(ce / (2 * c.key_r)))  # noqa: E731
    assert thr(0.25) == pytest.approx(7.96, abs=0.01)
    assert thr(0.50) == pytest.approx(15.93, abs=0.01)


@validator
def test_r4_08_current_classes_no_cross_fit_own_fit_worst():
    c = Config()
    b = key_clearance_budget(c)
    assert b["c_cross"] == pytest.approx(0.505) and b["c_own"] == pytest.approx(0.025)
    angs = c.pins.key_angles
    # adjacent classes and the near-180 pairs are the critical ones
    pairs = [(a, b2) for a in angs for b2 in angs if a != b2 and abs(a - b2) <= 20]
    for a, h in pairs:
        r = key_fit_exact(c.pins, a, h, b["c_cross"], b["plug_translation"], step_deg=0.02)
        assert not r["fits"] and r["margin"] < -r["grid_err"], (a, h, r)
    for a in angs:
        assert key_fit_exact(c.pins, a, a, b["c_own"], 0.0, step_deg=0.05)["fits"]


# ------------------------------------------------------------- R4-09
@validator
def test_r4_09_tiny_volume_deep_overlap_is_not_safe():
    from manifold3d import Manifold

    from acrylic_relief.collision import VOL_EPS, Body, classify
    a = Manifold.cube((1.0, 1.0, 1.0))
    # 0.02 x 0.02 x 0.2 = 8e-5 mm^3 < VOL_EPS, thickness 0.02 > DEPTH_EPS
    b = Manifold.cube((0.02, 0.02, 0.2)).translate((0.49, 0.49, 0.9))
    assert 0.0 < (a ^ b).volume() < VOL_EPS

    def body(m, nm):
        from acrylic_relief.collision import _body
        return _body(nm, "x", None, m)
    kind, d, v = classify(body(a, "a"), body(b, "b"))
    assert kind == "penetration" and d < 0
    # thin sliver: below both thresholds -> UNRESOLVED, never "touching"/"separate"
    c2 = Manifold.cube((0.5, 0.1, 0.001)).translate((0.2, 0.2, 0.9995))
    kind2, _, v2 = classify(body(a, "a"), body(c2, "c"))
    assert 0 < v2 < VOL_EPS and kind2 == "overlap-unresolved"
    assert Body  # imported for type


# ------------------------------------------------------------- R4-10
@derived
def test_r4_10_press_force_models():
    F, th = 20.0, math.radians(25)
    assert F * math.tan(th) == pytest.approx(9.326, abs=1e-3)
    assert F * math.sin(th) == pytest.approx(8.452, abs=1e-3)
    assert F * math.cos(th) == pytest.approx(18.126, abs=1e-3)
    assert F * math.tan(th) >= F * math.sin(th)


# ------------------------------------------------------------- R4-13..16
@derived
def test_r4_13_junction_and_span_limits():
    assert 2 * 2.165 / math.sqrt(3) == pytest.approx(2.5, abs=1e-3)
    assert 0.4 / math.tan(math.radians(1)) == pytest.approx(22.92, abs=0.01)


# ------------------------------------------------- integration (built design)
@pytest.fixture(scope="module")
def built():
    from conftest import build
    return build("cat_triangles")


@derived
def test_r4_09_bearing_convergence_stadium_ellipse(built):
    """Adaptive convergence on the real contours (A/B stadium passages, C
    ellipses): the error vs a 4096-gon reference stays inside the reported
    tessellation bound at every n and does not grow with n."""
    from acrylic_relief.worstcase import _bearing_on_contour
    seen = set()
    for p in list(built.pieces.values())[:4]:
        holes = {h["pin"]: h for h in built.holes_uv(p) if h["kind"] == "seat"}
        for q in built.own_pins(p):
            ref = _bearing_on_contour(built, p, q, holes[q.id], 4096, 1024)["bearing_hole_mm"]
            errs = []
            for n in (128, 256, 512, 1024):
                r = _bearing_on_contour(built, p, q, holes[q.id], n, max(64, n // 4))
                err = abs(r["bearing_hole_mm"] - ref)
                assert err <= r["tessellation_err_mm"] + 2e-4
                errs.append(err)
            assert errs[-1] <= errs[0] + 2e-4
            seen.add(holes[q.id].get("shape"))
    assert {"poly", "ellipse"} <= seen


@validator
def test_r4_02_release_gate_tilt_capability(built):
    g = built.report["gates"]["tilt_capability"]
    assert g["requested_max_tilt_deg"] == pytest.approx(25.0)
    assert g["status"] == ("PASS" if g["contiguous_from_zero_deg"] >= 25.0 - 1e-9 else "FAIL")


@derived
def test_r4_07_report_has_stiffness_cases(built):
    found = []

    def walk(d):
        if isinstance(d, dict):
            if "wall_reactions_n" in d:
                found.append(d)
            for v in d.values():
                walk(v)
    walk(built.report["loads"])
    assert found
    for any_p in found:
        assert any(k.startswith("k_stiff_") for k in any_p["wall_reactions_n"])
        assert "SCREENING" in any_p["reaction_cases_status"]


@derived
def test_r4_05_proven_omega_box_is_not_unbounded():
    """Clipping w by the PROVEN independent bound Omega is exact; only a
    safety-box touch means "unbounded" (regression: R4 first run flagged every
    piece as tolerance-pose-unbounded)."""
    from acrylic_relief.worstcase import pose_polytope
    # |a|,|b| <= 0.1 bounded by constraints, w unconstrained by rows
    A = np.array([[1.0, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0]])
    rows = [(A, np.full(4, 0.1))]
    X, hit = pose_polytope(rows, box=(5.0, 5.0, 0.01), proven=(False, False, True))
    assert not hit and np.isclose(np.abs(X[:, 2]).max(), 0.01)
    X, hit = pose_polytope(rows, box=(5.0, 5.0, 0.01))
    assert hit
    # a unbounded by the rows -> still flagged even with a proven w bound
    rows2 = [(A[2:], np.full(2, 0.1))]
    _, hit = pose_polytope(rows2, box=(5.0, 5.0, 0.01), proven=(False, False, True))
    assert hit
