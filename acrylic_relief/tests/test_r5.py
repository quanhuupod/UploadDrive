"""R5 regression tests with INDEPENDENT oracles (exact rotations, closed
forms, brute force). Markers as in test_r4: derived / validator / product."""
import math

import numpy as np
import pytest

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.pins import PinLibrary, key_clearance_budget, key_fit_exact, seat_height_needed
from acrylic_relief.worstcase import MODEL, certified_supersolution, plane_change_stretch

derived = pytest.mark.derived
validator = pytest.mark.validator
product = pytest.mark.product


def _rot(axis, ang):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def _rmin(N, N2):
    k = np.cross(N, N2)
    s = np.linalg.norm(k)
    if s < 1e-15:
        return np.eye(3)
    return _rot(k, math.atan2(s, float(N @ N2)))


# ------------------------------------------------------------- R5-01
@derived
def test_r5_01_reviewer_benchmark_numbers():
    L, t, d = 20.0, math.radians(20), math.radians(5)
    exact_slope = L * abs(math.cos(t + d) - math.cos(t))
    assert exact_slope == pytest.approx(0.668, abs=1e-3)
    assert plane_change_stretch(L, t, d) == pytest.approx(0.672, abs=1e-3)
    old = MODEL["stretch_formula"]
    try:
        MODEL["stretch_formula"] = "r4"
        assert plane_change_stretch(L, t, d) == pytest.approx(0.813, abs=1e-3)
    finally:
        MODEL["stretch_formula"] = old


@derived
def test_r5_01_rodrigues_bound_vs_exact_minimal_rotation():
    """Oracle: exact minimal rotation R(N -> N') for random actual normals
    with angle(N, N') <= delta (any direction, not only along the slope);
    the XY image of (R - I) u for every unit u of the plate plane must stay
    within the bound, and the bound must be nearly attained (tight)."""
    rng = np.random.default_rng(5)
    worst_ratio = 0.0
    for _ in range(400):
        tilt = rng.uniform(0, math.radians(30))
        az = rng.uniform(0, 2 * math.pi)
        pl = Plane(0, 0, 0, math.tan(tilt) * math.cos(az), math.tan(tilt) * math.sin(az))
        _, U, V, N = pl.frame()
        delta = rng.uniform(0, math.radians(7))
        phi = rng.uniform(0, 2 * math.pi)
        k = math.cos(phi) * U + math.sin(phi) * V            # any in-plane axis
        N2 = _rot(k, delta) @ N
        R = _rmin(N, N2)
        bound = plane_change_stretch(1.0, tilt, delta)
        for a in np.linspace(0, 2 * math.pi, 73):
            u = math.cos(a) * U + math.sin(a) * V
            dxy = np.linalg.norm(((R - np.eye(3)) @ u)[:2])
            assert dxy <= bound + 1e-12
            if bound > 1e-6:
                worst_ratio = max(worst_ratio, dxy / bound)
    assert worst_ratio > 0.97     # tight, not just valid


@derived
def test_r5_01_delta_is_angle_between_normals_not_tilt_difference():
    """Two 20 deg planes whose downhill directions differ by 90 deg: scalar
    tilt difference 0, angle between normals ~28 deg. The engine's tilt
    error (tilt_height_error) is acos(n . n0) - the angle between normals."""
    s = math.tan(math.radians(20))
    n1 = Plane(0, 0, 0, s, 0).normal
    n2 = Plane(0, 0, 0, 0, s).normal
    ang = math.degrees(math.acos(float(n1 @ n2)))
    assert ang == pytest.approx(27.8, abs=0.3)
    from acrylic_relief.worstcase import tilt_height_error
    P = np.array([[0, 0], [30, 0], [0, 30]], float)
    pl = Plane(0, 0, 0, s, 0)
    # dz that rotates the gradient by 90 deg: z' = s y instead of s x
    dz = [abs(s * (p[1] - p[0])) for p in P]
    te, _ = tilt_height_error(pl, P, dz, P)
    assert te >= ang - 1e-6


# ------------------------------------------------------------- R5-04
@derived
def test_r5_04_certified_supersolution_1d_benchmark():
    a, L, d = 2.0, 10.0, 0.5
    q_star = a / (L - d)
    assert q_star == pytest.approx(0.2105263158, abs=1e-10)
    f = lambda q: (a + d * q) / L  # noqa: E731
    q = 0.0
    for _ in range(3):              # plain iteration from below stops UNDER q*
        q = f(q)
    assert q < q_star
    U, info = certified_supersolution(f, 0.0, iters=3)
    assert info["certified"] and f(U) < U and U >= q_star


@validator
def test_r5_04_no_supersolution_is_numerical_failure_not_infeasible():
    with pytest.raises(ArithmeticError, match="numerical"):
        certified_supersolution(lambda x: x + 1.0, 0.0, iters=5, x_max=50.0)


# ------------------------------------------------------------- R5-05
@derived
def test_r5_05_sine_branch_counterexample_and_global_chord_bound():
    k = 0.05
    w = math.radians(179)
    assert abs(math.sin(w)) <= k and abs(w) > math.asin(k)     # asin branch alone is wrong
    # the global inequality used: |XY((R_w - I) c)| >= cos(tilt) 2 L |sin(w/2)|
    rng = np.random.default_rng(1)
    for _ in range(300):
        tilt = rng.uniform(0, math.radians(30))
        pl = Plane(0, 0, 0, math.tan(tilt) * math.cos(1.1), math.tan(tilt) * math.sin(1.1))
        _, U, V, N = pl.frame()
        a = rng.uniform(0, 2 * math.pi)
        c = 25.0 * (math.cos(a) * U + math.sin(a) * V)
        w = rng.uniform(-math.pi, math.pi)
        lhs = np.linalg.norm(((_rot(N, w) - np.eye(3)) @ c)[:2])
        assert lhs >= math.cos(tilt) * 2 * 25.0 * abs(math.sin(w / 2)) - 1e-9


# ------------------------------------------------------------- R5-06
@derived
def test_r5_06_taylor_remainder_is_valid_and_tighter():
    for w in np.linspace(-math.pi, math.pi, 2001):
        exact = math.sqrt((1 - math.cos(w)) ** 2 + (w - math.sin(w)) ** 2)
        assert exact <= w * w / 2 + 1e-12
        assert w * w / 2 <= (w * w / 2) * math.sqrt(1 + w * w / 9) + 1e-15


# ------------------------------------------------------------- R5-03
@derived
def test_r5_03_eulerian_vs_lagrangian_counterexample():
    """z_nom = 0.5 x, pure XY translation 0.4: Eulerian h = -0.2 at fixed x,
    g' dxy = +0.2, material-point vertical displacement 0. The engine bounds
    |g' dxy| and |h| separately (no cancellation credited): conservative."""
    g, dx = 0.5, 0.4
    h = 0.5 * (1.0 - dx) - 0.5 * 1.0
    assert h == pytest.approx(-0.2)
    assert g * dx + h == pytest.approx(0.0)        # exact Lagrangian
    assert abs(g * dx) + abs(h) == pytest.approx(0.4)  # engine-style bound >= exact


# ------------------------------------------------------------- R5-08 / R5-10
@derived
def test_r5_08_clamp_benchmark_30mm():
    d = 30.0 * (math.tan(math.radians(25)) - math.tan(math.radians(13.4159)))
    assert d == pytest.approx(6.833, abs=1e-3)


@derived
def test_r5_10_pure_three_point_geometry_keeps_24deg():
    """Pure geometry (no catalogue, no manufacturing limits): continuous
    seat heights computed for a 24 deg plane give back exactly 24 deg."""
    from acrylic_relief.placement import analytic_contact_plane
    c = Config()
    lib = PinLibrary(c.pins)
    s = math.tan(math.radians(24))
    pl = Plane(50, 50, 21, s * 0.6, s * 0.8)
    pins = [np.array([30.0, 30.0]), np.array([70.0, 32.0]), np.array([48.0, 70.0])]
    R = lib.seat_radius(lib.seats[len(lib.seats) // 2])
    h = [seat_height_needed(pl, c.acrylic_t, xy, R, lib.r_f) for xy in pins]
    sol = analytic_contact_plane(pins, h, [R] * 3, c.acrylic_t, 50, 50, lib.r_f, prefer_q=pl.slope)
    assert math.degrees(sol.tilt) == pytest.approx(24.0, abs=1e-6)
    assert sol.gx == pytest.approx(pl.gx, abs=1e-8) and sol.gy == pytest.approx(pl.gy, abs=1e-8)


@derived
def test_r5_08_union_projection():
    from acrylic_relief.placement import project_tilt_deg, tilt_feasible_intervals
    c = Config()
    iv = tilt_feasible_intervals(c, PinLibrary(c.pins))
    assert iv[0][0] == 0.0 and iv[0][1] == pytest.approx(13.4159, abs=1e-3)
    assert any(a <= 18.0 <= b for a, b in iv)          # 18 deg: 3.2 head window
    assert project_tilt_deg(18.0, iv) == 18.0
    assert project_tilt_deg(25.0, iv) == pytest.approx(iv[-1][1], abs=2e-3)
    assert not any(a <= 15.0 <= b for a, b in iv)      # inside the gap


# ------------------------------------------------------------- R5-13
@derived
def test_r5_13_two_spring_centring_error():
    I, k1 = 0.16, 1.0
    k2 = 2 * k1
    x = I * (k2 - k1) / (k1 + k2)
    assert x == pytest.approx(0.0533, abs=1e-4)
    assert Config().tolerances.rib_centering_error == 0.0   # idealised baseline, UNVALIDATED otherwise


# ------------------------------------------------------------- R5-14
@derived
def test_r5_14_stiffness_rank_not_pin_count():
    from acrylic_relief.mechanics import wall_reactions_stiffness
    P3 = np.array([[0, 0, 0], [30, 0, 0], [0, 30, 0]], float)
    r = wall_reactions_stiffness(P3, P3.mean(0), 1.0, [1, 1, 1], [1, 1, 1])
    assert r["rank"] == 6
    P2 = P3[:2]
    with pytest.raises(np.linalg.LinAlgError) as ex:
        wall_reactions_stiffness(P2, [10, 10, 0], 1.0, [1, 1], [1, 1])
    assert ex.value.rank == 5            # free rotation about the line through 2 points
    # 3 COLLINEAR pins are a mechanism too (rank from the matrix, not the count)
    P3c = np.array([[0, 0, 0], [15, 0, 0], [30, 0, 0]], float)
    with pytest.raises(np.linalg.LinAlgError) as ex:
        wall_reactions_stiffness(P3c, [10, 0, 0], 1.0, [1, 1, 1], [1, 1, 1])
    assert ex.value.rank == 5


# ------------------------------------------------------------- R5-15
@derived
def test_r5_15_closed_form_cross_fit_margin():
    c = Config()
    r, T = c.pins.key_r, 0.03
    d = math.hypot(r * math.cos(math.radians(80)) - T, r * (1 - math.sin(math.radians(80))))
    cc = key_clearance_budget(c)["c_cross"]
    assert cc == pytest.approx(0.505, abs=1e-6)
    assert d - cc == pytest.approx(0.09264, abs=2e-5)
    ex = key_fit_exact(c.pins, 160.0, 180.0, cc, T, step_deg=0.01)
    assert ex["c_star"] == pytest.approx(d, abs=ex["grid_err"] + 1e-6)


# ------------------------------------------------- integration (fast dataset)
@pytest.fixture(scope="module")
def cal():
    from conftest import build
    return build("calibration")


@validator
def test_r5_09_every_final_head_checked_with_piece_tilt_error(cal):
    from acrylic_relief.worstcase import piece_envelope, worst_head
    errs = {i.get("a") for i in cal.report["issues"] if i["severity"] == "error"}
    for p in cal.pieces.values():
        env = piece_envelope(cal, p)
        for q in cal.own_pins(p):
            w = worst_head(cal.cfg, cal.lib, q.seat(cal.lib), cal.pin_head(q), p.plane.tilt,
                           env["tilt_error_deg"], cal.t)
            ok = w["engaged_ok"] and w["hidden_ok"]
            assert ok or f"pin:{q.id}" in errs
        assert env["tilt_error_deg"] > 0.7          # the catalogue 0.7 deg is NOT what is used


@derived
def test_r5_05_envelope_reports_global_bound(cal):
    from acrylic_relief.worstcase import piece_envelope
    for p in cal.pieces.values():
        env = piece_envelope(cal, p)
        assert env["omega_global_bound_rad"] <= math.pi / 2
        assert env["omega_directional_branch_used"]
        assert env["omega_independent_bound_rad"] <= env["omega_global_bound_rad"] + 1e-12


@validator
def test_r5_08_art_decomposition_measured_from_original(cal):
    sf = cal.meta["seat_fit"]
    for v in sf.values():
        o, t, a = (v[k] for k in ("art_original_tilt_deg", "art_feasible_target_tilt_deg",
                                  "manufacturing_actual_tilt_deg"))
        assert v["total_deviation_from_original"]["max_abs_mm"] + 1e-9 >= abs(
            v["clamp_deviation"]["max_abs_mm"] - v["solver_deviation"]["max_abs_mm"])
    assert max(v["art_original_tilt_deg"] for v in sf.values()) == pytest.approx(24.0, abs=1e-6)


@validator
def test_r5_17_unresolved_overlap_never_software_pass(cal):
    from acrylic_relief.analysis import release_gates
    issues = [i for i in cal.report["issues"] if i["severity"] != "error"]
    issues.append({"type": "overlap-unresolved", "severity": "warning", "a": "piece:1", "b": "piece:2"})
    g = release_gates(cal, issues, cal.report["tolerance"], cal.report["loads"])
    assert g["nominal_collision"]["status"].startswith("UNKNOWN")
    assert g["overall"].startswith(("FAIL", "UNKNOWN"))


@validator
def test_r5_12_seam_classes_never_claim_design_infeasible(cal):
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reports", "r5"))
    from seam_classify import classify

    from acrylic_relief.tolerance import _load_deflection
    from acrylic_relief.worstcase import piece_envelope
    env = {pid: piece_envelope(cal, p, load_deflection=_load_deflection(cal, p))
           for pid, p in cal.pieces.items() if cal.own_pins(p)}
    rows = classify(cal, env)
    assert rows
    for r in rows:
        assert r["class"] in ("CERTIFIED_SAFE", "CERTIFIABLE", "BOUND_INFEASIBLE")
        assert (r["class"] == "BOUND_INFEASIBLE") == (r["g_req_mm"] > 2.5)
