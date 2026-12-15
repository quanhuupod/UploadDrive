"""Round-2 regression tests (INDEPENDENT REVIEW ROUND 2).

Every test compares the engine with an INDEPENDENT oracle (brute force,
numerical integration, closed-form hand calculation) - never with the same
formula re-typed. Numbers quoted by the reviewer are reproduced where they
are well defined.
"""
import itertools
import math

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.mechanics import e_star, hertz_elliptic, section_props, shoulder_contact, wall_reactions
from acrylic_relief.pins import (PinLibrary, contact_geom, engagement_raw,
                                 hidden_raw, key_class, minkowski_segment, peg_fits)
from acrylic_relief.placement import DegenerateSupport, analytic_contact_plane, slope_roots
from acrylic_relief.worstcase import (_normals, _support_rows, closure, closure_any, disc_support,
                                      pin_pos_error, pose_polytope, required_support_height,
                                      rib_worst_interference, tilt_height_error, wilson, worst_head, PoseModel)

CFG = Config()
LIB = PinLibrary(CFG.pins)


# ------------------------------------------------------------- A1 Minkowski
def test_r2_a1_minkowski_nonconvex_exact():
    """T = D (+) [0, v]; oracle: x in T iff x - f v in D for some f in [0,1]."""
    D = Polygon([(0, 0), (6, 0), (6, 1), (1, 1), (1, 6), (0, 6)])  # L shape
    v = np.array([2.0, 1.5])
    T = minkowski_segment(D, v)
    rng = np.random.default_rng(3)
    fs = np.linspace(0, 1, 2001)
    bad = 0
    for x in rng.uniform([-1, -1], [9, 9], size=(3000, 2)):
        inside_oracle = any(D.covers(Point(x - f * v)) for f in fs[::20]) or \
            any(D.covers(Point(x - f * v)) for f in fs)
        d_edge = T.exterior.distance(Point(x))
        if d_edge < 1e-3:
            continue  # boundary: sampling resolution
        if inside_oracle != T.covers(Point(x)):
            bad += 1
    assert bad == 0
    # the convex hull would be strictly larger (not minimal) for this D
    hull = Polygon(list(D.exterior.coords) + []).convex_hull
    assert hull.area > D.area
    D2 = Polygon(np.asarray(D.exterior.coords) + v)
    assert D.union(D2).convex_hull.area > T.area + 1.0


# ---------------------------------------------- A2 effective parameters only
def _oracle_heights(P, a, g, R, rf, t):
    """Shoulder heights that make the plate (top z = a + g.x, thickness t)
    tangent to each fillet torus - brute force over the ring angle."""
    cos = 1 / math.sqrt(1 + g @ g)
    ang = np.linspace(0, 2 * np.pi, 72001)
    d = np.column_stack([np.cos(ang), np.sin(ang)])
    h = []
    for x in P:
        zb = a - t / cos + (x + (R - rf) * d) @ g
        h.append(zb.min() - rf / cos + rf)
    return np.array(h)


def test_r2_a2_solver_effective_parameters_and_mixing_error():
    q = math.tan(math.radians(25))
    rf, t, R, a = 0.2, 3.0, 4.0, 10.0
    P = np.array([[0, 0], [20, 0], [5, 18.0]])
    g = np.array([q, 0.0])
    h = _oracle_heights(P, a, g, R, rf, t)
    good = analytic_contact_plane(P, h, [R] * 3, t, 0, 0, r_f=rf)
    assert abs(good.zc - a) < 1e-6 and abs(good.gx - q) < 1e-6 and abs(good.gy) < 1e-6
    # mixing raw h / R with t_eff = t + rf (reviewer's case) shifts by rf (1 + q)
    mixed = analytic_contact_plane(P, h, [R] * 3, t + rf, 0, 0, r_f=0.0)
    assert abs((mixed.zc - good.zc) - 0.2933) < 1e-3
    assert abs(rf * (1 + q) - 0.29326) < 1e-4


# ------------------------------------------------- A3 contact on material
def test_r2_a3_contact_point_in_void_detected():
    Rc, _ = contact_geom(4.0, 0.2, math.radians(25))
    assert abs(Rc - 3.8845) < 1e-4
    rim = 3.95
    # oracle: a contact point at radius Rc lies on material only if Rc > rim
    assert Rc < rim
    # engine, reviewer's geometry (old 8 mm post): the bearing must be negative
    import dataclasses
    lib8 = PinLibrary(dataclasses.replace(CFG.pins, tier_diams=[8.0, 3.6]))
    seat = lib8.seats[3]
    assert lib8.contact_radius(seat, math.radians(25)) == pytest.approx(Rc, abs=1e-9)
    assert lib8.bearing(seat, math.radians(25)) - (rim - lib8.rho(seat)) < 0


# ------------------------------------------------------- A4 all roots
@pytest.mark.parametrize("A,B,C,status,roots", [
    (1, -3, 2, "two", [1, 2]),
    (1, -2, 1, "double", [1]),
    (0, 2, -4, "linear", [2]),
    (0, 0, 0, "infinite", []),
    (0, 0, 1, "none", []),
    (1, 0, 1, "none", []),
    (1, 1, -2, "one", [1]),       # roots 1 and -2
])
def test_r2_a4_slope_roots_cases(A, B, C, status, roots):
    s, r = slope_roots(A, B, C)
    assert s == status
    assert np.allclose(sorted(r), roots)
    for q in r:  # oracle: substitution
        assert abs(A * q * q + B * q + C) < 1e-9


def test_r2_a4_unsquared_check_and_all_solutions():
    q = math.tan(math.radians(12))
    P = np.array([[0, 0], [25, 3], [8, 20.0]])
    g = np.array([0.6, 0.8]) * q
    h = _oracle_heights(P, 7.0, g, 4.5, 0.2, 3.0)
    sols, status = analytic_contact_plane(P, h, [4.5] * 3, 3.0, 0, 0, r_f=0.2, return_all=True)
    assert status in ("two", "one", "double", "linear")
    for pl in sols:  # every returned plane satisfies the UNSQUARED condition
        hh = _oracle_heights(P, pl.zc, np.array([pl.gx, pl.gy]), 4.5, 0.2, 3.0)
        assert np.allclose(hh, h, atol=1e-6)
    assert any(abs(pl.zc - 7.0) < 1e-6 for pl in sols)


# ------------------------------------------- A5 / A6 usable engagement
def test_r2_a5_usable_engagement_subtracts_chamfer():
    """Reviewer case: e = 0.568, chamfer 0.3 -> usable 0.268 < 0.3 = FAIL."""
    e, ch = 0.568, 0.3
    assert e - ch < CFG.pins.engage_min
    seat = LIB.seats[3]
    for h in LIB.head_options():
        for tilt in (0.0, math.radians(10), math.radians(20)):
            assert abs(LIB.engagement_usable(seat, h, tilt)
                       - (LIB.engagement(seat, h, tilt) - LIB.chamfer_len(h))) < 1e-12


def test_r2_a6_worst_head_is_min_over_dense_grid():
    seat, head, tilt, t = LIB.seats[3], 3.2, math.radians(12), 3.0
    w = worst_head(CFG, LIB, seat, head, tilt, 0.7, t)
    tp = CFG.tolerances
    R, rh, rf = LIB.seat_radius(seat), LIB.head_radius(seat), LIB.r_f
    ch = LIB.chamfer_len(head)
    e_min, h_min = math.inf, math.inf
    rng = np.random.default_rng(0)
    for _ in range(20000):  # oracle: random interior + corners (must not go below)
        hh = head + rng.uniform(-1, 1) * tp.head_len
        RR = R + rng.uniform(-1, 1) * tp.tol("seat_d") / 2
        rr = rh + rng.uniform(-1, 1) * tp.tol("head_d") / 2
        ff = max(rf + rng.uniform(-1, 1) * tp.fillet_r, 0)
        cc = max(ch + rng.uniform(-1, 1) * tp.chamfer, 0)
        th = max(tilt + rng.uniform(-1, 1) * math.radians(0.7), 0)
        tt = t + rng.uniform(-1, 1) * tp.acrylic_t
        e_min = min(e_min, engagement_raw(hh, RR, rr, ff, th) - cc)
        h_min = min(h_min, hidden_raw(hh, RR, rr, ff, th, tt))
    assert w["engagement_usable_worst"] <= e_min + 1e-4
    assert w["hidden_worst"] <= h_min + 1e-4
    assert e_min - w["engagement_usable_worst"] < 0.05


# --------------------------------------------------------------- A7 ribs
def test_r2_a7_rib_protrusion_vs_interference():
    r = rib_worst_interference(CFG, LIB, LIB.seats[3])
    pc, tp = CFG.pins, CFG.tolerances
    assert abs(r["rib_protrusion_mm"] - (pc.hole_clearance + pc.rib_interference)) < 1e-9
    assert abs(r["interference_nominal"] - pc.rib_interference) < 1e-9
    # hand calc: worst = nominal +- (rib tip tol + hole radius tol incl. taper)
    span = tp.rib_h + tp.hole_d / 2 + tp.hole_taper / 2
    assert abs(r["interference_max"] - (pc.rib_interference + span)) < 1e-9
    assert abs(r["interference_min"] - (pc.rib_interference - span)) < 1e-9
    assert "UNVALIDATED" in r["crush_limit_status"]


# ---------------------------------------------------- A9 pose polytope
def test_r2_a9_pose_polytope_vs_bruteforce():
    """Two disc constraints (pins A, B). Oracle: brute-force grid of (a,b,w)
    satisfying the exact disc constraints; max displacement of a far vertex."""
    pl = Plane(0, 0, 5, 0.2, 0.1)
    P0, U, V, N = pl.frame()
    pins = [np.array([0.0, 0.0]), np.array([30.0, 5.0])]
    o = pl.lift(np.array(pins)).mean(axis=0)
    pm = PoseModel(pl, o)
    r = [0.15, 0.25]
    rows = []
    for x, rr in zip(pins, r):
        Jxy = pm.J(pl.lift(np.array([x]))[0])[:2]
        rows.append(_support_rows(Jxy, disc_support(rr), _normals()))
    X, hit = pose_polytope(rows)
    assert not hit
    tip = pl.lift(np.array([[60.0, 40.0]]))[0]
    Jt = pm.J(tip)
    m_poly = max(np.linalg.norm(Jt @ x) for x in X)
    best = 0.0
    for a in np.linspace(-0.3, 0.3, 61):
        for b in np.linspace(-0.3, 0.3, 61):
            for w in np.linspace(-0.02, 0.02, 81):
                x = np.array([a, b, w])
                ok = all(np.linalg.norm(pm.J(pl.lift(np.array([p]))[0])[:2] @ x) <= rr
                         for p, rr in zip(pins, r))
                if ok:
                    best = max(best, np.linalg.norm(Jt @ x))
    assert m_poly >= best - 1e-9                     # conservative
    assert m_poly <= best / math.cos(math.pi / 48) + 0.02  # and tight


# ------------------------------------------------ A11 / A12 gap closure
def test_r2_a11_closure_sum_not_hypot():
    env = {"M_inplane_mm": 0.5, "H_vertical_mm": 0.0, "D_normal_mm": 0.0, "sin_slope": 0.0}
    assert closure_any(env) + closure_any(env) == pytest.approx(1.0)   # 0.5 + 0.5, not hypot = 0.707


def test_r2_a12_closure_bounds_random_displacements():
    """Oracle: random admissible point displacements d = d_ip + dh e_z + dN N."""
    rng = np.random.default_rng(5)
    for _ in range(50):
        g = rng.uniform(-0.6, 0.6, 2)
        pl = Plane(0, 0, 0, g[0], g[1])
        _, U, V, N = pl.frame()
        env = {"M_inplane_mm": rng.uniform(0, 1), "H_vertical_mm": rng.uniform(0, 1),
               "D_normal_mm": rng.uniform(0, 0.3), "sin_slope": pl.slope * pl.cos}
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        c_n, c_any = closure(env, N, n), closure_any(env)
        for _ in range(400):
            ph = rng.uniform(0, 2 * np.pi)
            dip = rng.uniform(0, 1) ** 0.2 * env["M_inplane_mm"] * (math.cos(ph) * U + math.sin(ph) * V)
            d = dip + rng.uniform(-1, 1) * env["H_vertical_mm"] * np.array([0, 0, 1.0]) + \
                rng.uniform(-1, 1) * env["D_normal_mm"] * N
            assert d @ n <= c_n + 1e-12
            assert np.linalg.norm(d) <= c_any + 1e-12


def test_r2_a12_tilt_height_error_sign_corners_vs_sampling():
    pl = Plane(10, 10, 5, 0.3, -0.1)
    P = np.array([[0, 0], [30, 2], [12, 25.0]])
    Vt = np.array([[-5, -5], [40, 0], [10, 35], [0, 30.0]])
    dz = [0.1, 0.15, 0.12]
    wt, wh = tilt_height_error(pl, P, dz, Vt)
    rng = np.random.default_rng(2)
    A = np.column_stack([np.ones(3), P[:, 0] - pl.cx, P[:, 1] - pl.cy])
    best = 0.0
    for _ in range(5000):
        d = np.linalg.solve(A, rng.choice([-1, 1], 3) * rng.uniform(0.98, 1, 3) * dz)
        best = max(best, np.max(np.abs(d[0] + d[1] * (Vt[:, 0] - pl.cx) + d[2] * (Vt[:, 1] - pl.cy))))
    assert wh >= best - 1e-12 and wh - best < 0.05 * wh


# ------------------------------------------------------- A13 axis tilt
def test_r2_a13_axis_tilt_lever():
    class T:
        base_hole_pos = 0.0
        plug_play = 0.0
        perpendicularity_deg = 0.3
    assert pin_pos_error(T, 32.0) == pytest.approx(0.1676, abs=1e-4)


# ------------------------------------------------------ B16 equilibrium
def test_r2_b16_wall_equilibrium_example():
    """W = 0.0559 N, z_com = 30 mm, lever 5 mm -> 0.3354 N (reviewer)."""
    pins = [(-5, 0, 0), (5, 0, 0), (0, 5, 0)]
    N = wall_reactions(pins, (0, 0, 30.0), 0.0559, [0, 0, 0])
    assert max(abs(N)) == pytest.approx(0.3354, abs=1e-4)
    # oracle: residual of the three equilibrium equations
    P = np.array(pins, float)
    assert abs(N.sum()) < 1e-12
    assert abs(N @ P[:, 1] + 0.0559 * 30) < 1e-12
    assert abs(N @ P[:, 0]) < 1e-12


def test_r2_b15_slotted_section_inertia_vs_quadrature():
    from scipy.integrate import quad
    d, s = 3.6, 0.6
    R = d / 2
    I0 = math.pi * d ** 4 / 64
    band_y2 = quad(lambda y: y * y * 2 * math.sqrt(R * R - y * y), -s / 2, s / 2)[0]
    band_x2 = quad(lambda y: 2 * (R * R - y * y) ** 1.5 / 3, -s / 2, s / 2)[0]
    I_exact = min(I0 - band_y2, I0 - band_x2)
    assert section_props(d, s)["I"] == pytest.approx(I_exact, rel=0.01)


# ------------------------------------------------------------ B19 Hertz
def _boussinesq_u(a, b, p0, Es, x0, y0, n_phi=720, n_r=48):
    """Normal surface displacement under p = p0 sqrt(1 - x^2/a^2 - y^2/b^2),
    by direct integration of Boussinesq's kernel in polar coordinates about
    (x0, y0) (removes the 1/r singularity): u = 1/(pi Es) int int p dr dphi."""
    gl_x, gl_w = np.polynomial.legendre.leggauss(n_r)
    tot = 0.0
    for ph in np.linspace(0, 2 * np.pi, n_phi, endpoint=False):
        c, s = math.cos(ph), math.sin(ph)
        A = c * c / a ** 2 + s * s / b ** 2
        B = 2 * (x0 * c / a ** 2 + y0 * s / b ** 2)
        C = x0 ** 2 / a ** 2 + y0 ** 2 / b ** 2 - 1
        rmax = (-B + math.sqrt(B * B - 4 * A * C)) / (2 * A)
        r = (gl_x + 1) * rmax / 2
        f = 1 - (x0 + r * c) ** 2 / a ** 2 - (y0 + r * s) ** 2 / b ** 2
        tot += np.sum(gl_w * p0 * np.sqrt(np.maximum(f, 0))) * rmax / 2
    return tot * (2 * np.pi / n_phi) / (math.pi * Es)


def test_r2_b19_hertz_elliptic_vs_boussinesq_oracle():
    mc = CFG.mechanics
    Es = e_star(mc.pin_E_mpa, mc.pin_nu, mc.acrylic_E_mpa, mc.acrylic_nu)
    assert Es == pytest.approx(1413.0, rel=0.01)
    c = shoulder_contact(1.0, 4.0, 0.2, math.radians(25), mc)
    assert c["R2_mm"] == pytest.approx(9.19, abs=0.01)
    a, b, p0, d = c["a_mm"], c["b_mm"], c["p0_mpa"], c["delta_mm"]
    # load balance (closed form of the ellipsoidal pressure)
    assert 2 / 3 * math.pi * a * b * p0 == pytest.approx(1.0, rel=1e-9)
    # gap function inside the contact: u = delta - x^2/(2 R2) - y^2/(2 R1)
    for (x0, y0) in [(0, 0), (0.5 * a, 0), (0, 0.5 * b), (0.4 * a, 0.4 * b)]:
        u = _boussinesq_u(a, b, p0, Es, x0, y0)
        target = d - x0 ** 2 / (2 * c["R2_mm"]) - y0 ** 2 / (2 * c["R1_mm"])
        assert u == pytest.approx(target, rel=0.01)


def test_r2_b19_hertz_sphere_limit():
    F, R, Es = 2.0, 1.5, 1413.0
    r = hertz_elliptic(F, R, R * (1 + 1e-12), Es)
    a = (3 * F * R / (4 * Es)) ** (1 / 3)
    assert r["a_mm"] == pytest.approx(a, rel=1e-6)
    r2 = hertz_elliptic(F, R, R * 1.0001, Es)  # elliptical branch converges
    assert r2["a_mm"] == pytest.approx(a, rel=1e-3) and r2["p0_mpa"] == pytest.approx(r["p0_mpa"], rel=1e-3)


# ------------------------------------------------------ D27 / D28 / D32
def test_r2_d27_support_height_limit():
    assert required_support_height(0.1, 1.0) == pytest.approx(0.2 / math.tan(math.radians(1)), rel=1e-9)
    assert required_support_height(0.1, 1.0) == pytest.approx(11.46, abs=0.01)


def test_r2_d28_condition_number_is_scale_and_translation_free():
    q = 0.2
    P = np.array([[0, 0], [25, 3], [8, 20.0]])
    g = np.array([q, 0.0])
    h = _oracle_heights(P, 5.0, g, 4.5, 0.2, 3.0)
    off = np.array([1e5, -2e5])
    # same geometry far from the origin: plane centre moved with it
    pl = analytic_contact_plane(P + off, h, [4.5] * 3, 3.0, off[0], off[1], r_f=0.2)
    assert pl.zc == pytest.approx(5.0, abs=1e-6)
    with pytest.raises(DegenerateSupport):
        analytic_contact_plane(np.array([[0, 0], [10, 0], [20, 1e-3]]), h, [4.5] * 3, 3.0, 0, 0, r_f=0.2)


def test_r2_d32_poka_yoke_wrong_pin_cannot_fit():
    lc = CFG.pins
    n = len(lc.key_angles)
    M = np.array([[peg_fits(lc, i, j) for j in range(n)] for i in range(n)])
    assert (M == np.eye(n, dtype=bool)).all()
    # neighbouring seat heights get different classes
    zs = [lc.tier_pitch * k for k in range(10)]
    assert all(key_class(lc, a) != key_class(lc, b) for a, b in zip(zs, zs[1:]))
    # reviewer arithmetic: a 1 mm wrong pin over a 15 mm span tilts 3.81 deg
    assert math.degrees(math.atan(1 / 15)) == pytest.approx(3.81, abs=0.01)


# ------------------------------------------------------------- E reporting
def test_r2_e_wilson_ci():
    lo, hi = wilson(0, 2000)
    assert lo == 0.0 and hi == pytest.approx(1.96 ** 2 / (2000 + 1.96 ** 2), rel=1e-9)
    lo, hi = wilson(1000, 2000)
    assert lo < 0.5 < hi and hi - lo == pytest.approx(2 * 1.96 * math.sqrt(0.25 / 2000), rel=0.01)


def test_r2_e_penetration_depth_sliver():
    from manifold3d import Manifold
    from acrylic_relief.collision import penetration_depth
    m = Manifold.cube((10, 10, 0.05)).rotate((20, 10, 0))
    assert penetration_depth(m) == pytest.approx(0.05, abs=1e-6)


@pytest.fixture(scope="module")
def built():
    from conftest import build
    return build("cat_triangles")


def test_r2_e_gates_never_overall_pass(built):
    rep = built.report
    st = rep["summary"]["overall_status"]
    assert st.startswith("FAIL") or st.startswith("NOT RELEASED")
    assert rep["gates"]["physical_validation"]["status"] == "NOT DONE"
    assert rep["gates"]["production_release"]["status"] == "NOT RELEASED"
    for g in ("nominal_geometry", "nominal_collision", "worst_case_tolerance", "assembly_feasibility",
              "dimensional_accuracy", "mechanical_screening", "contact_mechanics", "retention"):
        assert g in rep["gates"]
    if rep["gates"]["dimensional_accuracy"]["status"].startswith("FAIL"):
        assert st.startswith("FAIL")


def test_r2_e_monte_carlo_reports_scope(built):
    for pv in built.report["tolerance"]["pieces"].values():
        mc = pv.get("assembly_mc")
        if not mc:
            continue
        for k in ("samples", "seed", "distribution", "correlation", "failures", "ci95", "scope"):
            assert k in mc
        lo, hi = mc["ci95"]
        assert lo <= mc["p_success"] <= hi


def test_r2_c25_press_tool_axis_along_normal(built):
    from acrylic_relief.assembly import tool_manifold
    p = next(iter(built.pieces.values()))
    q = built.own_pins(p)[0]
    m, c, N = tool_manifold(built, p, q, axis="normal")  # R3: default is now vertical
    V = np.asarray(m.to_mesh().vert_properties)[:, :3] - c
    ax = V @ N
    assert ax.min() > 0 and ax.max() == pytest.approx(built.cfg.tool_len + 0.01, abs=1e-3)
    rad = np.linalg.norm(V - np.outer(ax, N), axis=1)
    assert rad.max() <= built.cfg.tool_d / 2 + 1e-4  # float32 mesh


def test_r2_a12_checker_limit_is_sum_of_closures(built):
    from acrylic_relief.collision import Checker
    ch = Checker(built)
    ids = list(built.pieces)[:2]
    a, b = ch.bodies[f"piece:{ids[0]}"], ch.bodies[f"piece:{ids[1]}"]
    lim, typ = ch.limit(a, b)
    cfg = built.cfg
    want = max(cfg.gap_min, cfg.gap_touch + closure_any(ch._env(ids[0])) + closure_any(ch._env(ids[1])))
    assert typ == "piece-piece" and lim == pytest.approx(want)


def test_r2_f_kit_sheets_blank_and_acceptance_fixed(tmp_path):
    import csv as _csv
    from acrylic_relief.kit import ACCEPTANCE, SHEETS, write_sheets
    write_sheets(str(tmp_path))
    for name in ("A4b_pin_variation.csv", "A7_force_displacement.csv", "A8_pullout_split.csv", "B4_play.csv",
                 "B5_contact_damage.csv", "B6_controls.csv", "B7_expected_fail.csv", "B8_gravity_direction.csv",
                 "B9_wrong_pin.csv", "B10_hang_long.csv", "C2_cycles.csv", "C3_artwork_hang.csv"):
        rows = list(_csv.reader(open(tmp_path / name)))
        assert rows == [SHEETS[name]]  # header only: no invented data
    assert ACCEPTANCE["tilt_error_deg"] == 1.0 and ACCEPTANCE["height_error_mm"] == 0.3
    assert ACCEPTANCE["drift_mm"] == 0.2


def _zintervals(V, F, px, py):
    """Inside intervals of a closed mesh along the vertical line (px, py)
    (exact crossings, parity rule)."""
    T = V[F]
    a, b, c = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
    p = np.array([px, py])

    def cr(u, v, w):
        return (v[:, 0] - u[:, 0]) * (w[1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[0] - u[:, 0])
    d0, d1, d2 = cr(a, b, p), cr(b, c, p), cr(c, a, p)
    hit = ((d0 > 0) & (d1 > 0) & (d2 > 0)) | ((d0 < 0) & (d1 < 0) & (d2 < 0))
    zs = []
    for k in np.nonzero(hit)[0]:
        A2 = d0[k] + d1[k] + d2[k]
        zs.append((d1[k] * T[k, 0, 2] + d2[k] * T[k, 1, 2] + d0[k] * T[k, 2, 2]) / A2)
    zs = sorted(zs)
    return list(zip(zs[0::2], zs[1::2]))


def test_r2_c22_sweep_concave_holed_solid_vs_point_oracle():
    """Concave (C-shaped), holed, tilted solid. Oracle: x is in the sweep iff
    the segment [x - H z, x] meets the ORIGINAL solid (its z-intervals)."""
    from manifold3d import CrossSection, Manifold
    from acrylic_relief.assembly import sweep_manifold
    C = CrossSection([[(0, 0), (12, 0), (12, 3), (3, 3), (3, 9), (12, 9), (12, 12), (0, 12)]])
    S = C.extrude(2.0) - Manifold.cylinder(4, 0.8, 0.8, 32).translate((1.5, 6, -1))
    S = S.rotate((14, -9, 0))
    H = 5.0
    W = sweep_manifold(S, H)
    mS, mW = S.to_mesh(), W.to_mesh()
    VS, FS = np.asarray(mS.vert_properties)[:, :3].astype(float), np.asarray(mS.tri_verts)
    VW, FW = np.asarray(mW.vert_properties)[:, :3].astype(float), np.asarray(mW.tri_verts)
    lo, hi = VW.min(axis=0), VW.max(axis=0)
    rng = np.random.default_rng(11)
    d = 0.03
    n_in = n_out = 0
    for x in rng.uniform(lo - 0.5, hi + 0.5, size=(1500, 3)):
        votes = []
        for dx, dy in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d)):
            iv = _zintervals(VS, FS, x[0] + dx, x[1] + dy)
            for dz in (-d, d):
                z = x[2] + dz
                votes.append(any(z0 <= z and z1 >= z - H for z0, z1 in iv))
        if len(set(votes)) != 1:
            continue  # within resolution of the boundary
        want = votes[0]
        got = any(z0 <= x[2] <= z1 for z0, z1 in _zintervals(VW, FW, x[0], x[1]))
        assert got == want, x
        n_in += want
        n_out += not want
    assert n_in > 100 and n_out > 100
