"""P0 regression groups. Every expected value comes from an INDEPENDENT
oracle (hand arithmetic, dense sampling of the defining geometry, Monte
Carlo, or a different algorithm) - never from the function under test."""
import math

import fcl
import numpy as np
import pytest
from manifold3d import Manifold

from acrylic_relief.collision import Body, Checker, classify, _fcl, to_trimesh
from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane, ellipse_points, fit_plane
from acrylic_relief.mechanics import bending_stress_round, section_props
from acrylic_relief.model import Design
from acrylic_relief.pins import PinLibrary, ellipse_hole, seat_height_needed
from acrylic_relief.placement import _contact_plane, analytic_contact_plane
from acrylic_relief.tolerance import (cylinder_margin, fit_stack, hole_allowances, in_slab, monte_carlo_assembly,
                                      point_in_hole)

from helpers import add_piece, square_piece, tilted

CFG = Config()
LIB = PinLibrary(CFG.pins)


# ---------------------------------------------------------------- G1 P0.1
def test_g01_nonplanar_quad_artistic_vs_manufacturing():
    xy = np.array([[0, 0], [20, 0], [20, 20], [0, 20]], float)
    z = np.array([10, 10, 12, 10.0])
    pl, res = fit_plane(xy, z, 10, 10)
    # independent: least squares by hand -> z = 9.5 + 0.05 x + 0.05 y
    assert abs(pl.zc - (9.5 + 0.05 * 10 + 0.05 * 10)) < 1e-12
    assert abs(pl.gx - 0.05) < 1e-12 and abs(pl.gy - 0.05) < 1e-12
    resid = z - pl.z(xy[:, 0], xy[:, 1])
    assert np.allclose(resid, [0.5, -0.5, 0.5, -0.5])
    # manufacturing geometry: a Design piece on that plane is exactly planar
    from acrylic_relief.model import Piece
    des = Design(Config())
    p = Piece(1, "01", "#f00", xy, pl, [0.0] * 4, [None] * 4, art_z=list(z))
    des.pieces[1] = p
    T = des.top_vertices3d(p)
    sv = np.linalg.svd(T - T.mean(0), compute_uv=False)
    assert sv[-1] < 1e-9  # smallest singular value: no out-of-plane spread
    B = des.bottom_vertices3d(p)
    assert np.allclose((T - B) @ pl.normal, des.t)
    dev = des.artistic_deviation(p)
    assert dev["max_abs_mm"] == pytest.approx(0.5, abs=1e-9)
    assert dev["art_nonplanarity_max_mm"] == pytest.approx(0.5, abs=1e-9)
    assert np.allclose(dev["per_vertex_mm"], [-0.5, 0.5, -0.5, 0.5])


# ---------------------------------------------------- G2-G6 P0.2 ellipse
@pytest.mark.parametrize("tilt", [0, 12, 24, 25, 45])
@pytest.mark.parametrize("t", [2.0, 3.0])
@pytest.mark.parametrize("r", [1.3, 1.8, 2.9])
def test_g02_ellipse_hole_oracle(tilt, t, r):
    """Pin cylinder of radius r inside the ellipse hole with clearance c:
    the minimum horizontal distance from the pin surface to plate material,
    found by sampling the PLATE FRAME definition of the cut (u, v inside the
    ellipse, -t <= w <= 0), equals c (touching along the slope)."""
    c = 0.2
    az = 137.0 if tilt else 0.0
    pl = tilted(50, 50, 20, tilt, az)
    axis = np.array([48.0, 53.0])
    rho = r + c
    cu, A, B, ang = ellipse_hole(pl, t, axis, rho)
    hole = {"shape": "ellipse", "center": cu, "a": A, "b": B, "angle": ang}
    zb = float(pl.bottom_z(*axis, t))
    m, per = cylinder_margin(pl, t, hole, axis, r, n_phi=720)
    assert m >= c - 1e-4
    assert m <= c + 2e-3  # tight: touches along the slope, not a uselessly big hole
    # anisotropic play: across the slope the margin is larger when tilted
    if tilt >= 12:
        assert per.max() - per.min() > 0.02


@pytest.mark.parametrize("az", [0, 33, 90, 181, 270, 333])
def test_g06_any_slope_direction(az):
    t, rho, r = 3.0, 2.02, 1.8
    pl = tilted(10, 10, 15, 20, az)
    axis = np.array([11.0, 9.0])
    cu, A, B, ang = ellipse_hole(pl, t, axis, rho)
    hole = {"shape": "ellipse", "center": cu, "a": A, "b": B, "angle": ang}
    zb = float(pl.bottom_z(*axis, t))
    m, per = cylinder_margin(pl, t, hole, axis, r, n_phi=720)
    assert abs(m - (rho - r)) < 2e-3


def test_g02b_real_pin_profile_ribs_in_A_hole():
    """Real printed pin (ribs + chamfer) in its exact A hole: only the ribs
    intersect the plate (crush interference), the bare pin never does."""
    des, p = square_piece(18, 40)
    q = next(q for q in des.own_pins(p) if q.role == "A")
    from acrylic_relief.meshes import piece_manifold, pin_manifold
    plate = piece_manifold(des, p, mode="solid")
    bare = pin_manifold(des.lib, q.seat(des.lib), 5, q.xy, head=des.pin_head(q))
    ribs = pin_manifold(des.lib, q.seat(des.lib), 5, q.xy, print_features=True, head=des.pin_head(q))
    assert (plate ^ bare.translate((0, 0, -0.01))).volume() < 1e-4
    inter = plate ^ ribs.translate((0, 0, -0.01))
    assert inter.volume() > 1e-3
    V = np.asarray(inter.to_mesh().vert_properties)[:, :3]
    r_rib = des.lib.head_radius(q.seat(des.lib)) + des.cfg.pins.hole_clearance + des.cfg.pins.rib_interference
    assert np.max(np.linalg.norm(V[:, :2] - q.xy, axis=1)) <= r_rib + 1e-3


# ------------------------------------------------- G7 three shoulders
def test_g07_three_different_shoulders_analytic_vs_fixed_point():
    rng = np.random.default_rng(3)
    for _ in range(25):
        pins = rng.uniform(0, 60, (3, 2))
        u, v = pins[1] - pins[0], pins[2] - pins[0]
        if abs(u[0] * v[1] - u[1] * v[0]) < 300:
            continue
        h = rng.uniform(8, 25, 3)
        R = np.array([3.0, 3.6, 4.4])  # three different seat radii
        pl = analytic_contact_plane(pins, h, R, 3.0, 30, 30, r_f=0.0)
        if pl.tilt > math.radians(35):
            continue
        # independent check: bottom plane at each downhill contact == h_i
        for xy, hi, Ri in zip(pins, h, R):
            assert abs(seat_height_needed(pl, 3.0, xy, Ri, 0.0) - hi) < 1e-9


# ---------------------------------------------------- G8 rounded shoulder
@pytest.mark.parametrize("tilt", [0.0, 8.0, 17.0, 24.0])
def test_g08_rounded_shoulder_contact_by_torus_sampling(tilt):
    """Plate solved with the offset-plane fillet model must be TANGENT to the
    fillet torus: min signed distance from the plate bottom to densely sampled
    torus points is 0 (none below, one touching)."""
    rf, R, t = 0.2, 4.0, 3.0
    pins = np.array([[0.0, 0.0], [30.0, 2.0], [12.0, 25.0]])
    h = np.array([12.0, 12.0 + 30 * math.tan(math.radians(tilt)) * 0.6, 13.0])
    pl = analytic_contact_plane(pins, h, [R] * 3, t, 14, 9, r_f=rf)
    n = pl.normal
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    b = np.linspace(0, np.pi / 2, 90)
    A, Bm = np.meshgrid(a, b)
    for xy, hi in zip(pins, h):
        x = xy[0] + (R - rf + rf * np.cos(Bm)) * np.cos(A)
        y = xy[1] + (R - rf + rf * np.cos(Bm)) * np.sin(A)
        z = hi - rf + rf * np.sin(Bm)
        P = np.stack([x, y, z], -1).reshape(-1, 3)
        # signed distance above the bottom face (positive = below the plate)
        P0 = np.array([pl.cx, pl.cy, pl.zc]) - t * n
        d = (P0 - P) @ n
        assert d.min() > -1e-6
        assert d.min() < 2e-4


# ------------------------------------------------- G9 head engagement
def _slide_until_blocked(des, p, q, delta_max=4.0):
    """Oracle: slide the plate downhill IN ITS OWN PLANE (it stays on the
    shoulders) and return the horizontal slide at which the head first
    enters plate material (inf if never)."""
    pl, t = p.plane, des.t
    hole = next(h for h in des.holes_uv(p) if h["pin"] == q.id)
    dh = pl.downhill()
    w = np.array([dh[0], dh[1], -pl.slope])
    w /= np.linalg.norm(w)
    s = q.seat(des.lib)
    rh = des.lib.head_radius(s)
    ang = np.linspace(0, 2 * np.pi, 144, endpoint=False)
    zs = np.linspace(s.z + 0.01, s.z + des.pin_head(q) - 0.001, 25)
    A, Z = np.meshgrid(ang, zs)
    P = np.stack([q.x + rh * np.cos(A), q.y + rh * np.sin(A), Z], -1).reshape(-1, 3)
    for d in np.linspace(0, delta_max, 801):
        Q = P - d * w  # plate moved by +d*w  <=> points moved by -d*w
        if (~point_in_hole(pl, t, hole, Q) & in_slab(pl, t, Q)).any():
            return d * pl.cos
    return math.inf


@pytest.mark.parametrize("tilt,head,engaged", [(24, 3.2, True), (24, 1.0, False), (12, 2.4, True),
                                               (20, 1.2, False), (20, 2.4, True)])
def test_g09_insufficient_engagement_detected(tilt, head, engaged):
    """engagement() >= 0  <=>  the uphill wall meets the head at once, so the
    plate can only slide by its clearance (x0 - r_h, x0 = uphill bottom rim
    of the exact A hole = rho + t sin). Below that the hole rim rides over
    the head's uphill edge and only stops on its downhill half after a long
    slide - in v0.1 (2.3 mm at 25 deg) far more than the 0.3 mm bearing,
    i.e. the plate falls off the shoulder (reviewer P0.5, confirmed)."""
    des, p = square_piece(tilt, 30)
    for q in des.own_pins(p):
        q.head = head
    q = next(q for q in des.own_pins(p) if q.role == "A")
    th = p.plane.tilt
    e = des.lib.engagement(q.seat(des.lib), head, th)
    assert (e > 0) == engaged
    rho = next(h for h in des.holes_uv(p) if h["pin"] == q.id)["rho"]
    x0 = rho + des.t * math.sin(th)
    allowed = x0 - des.lib.head_radius(q.seat(des.lib))
    slide = _slide_until_blocked(des, p, q)
    if engaged:
        assert slide <= allowed + 0.02
    else:
        assert slide > allowed + 0.1
        assert any(i["type"] == "head-engagement" for i in Checker(des).check_analytic())


# --------------------------------------------- G10/G11 MMC / LMC stack
def test_g10_worst_interference_mmc_hand_arithmetic():
    cfg = Config()
    tp = cfg.tolerances
    s = LIB.seats[10]
    rho = LIB.rho(s)
    fs = fit_stack(cfg, LIB, s, 2.4, 0.0, rho)
    hand = (rho - tp.hole_d / 2 - tp.hole_taper / 2) - (LIB.head_radius(s) + tp.pin_d / 2)
    assert fs["MMC"]["clearance"] == pytest.approx(hand, abs=1e-12)
    assert fs["checks"]["no_jam_MMC"]
    # the v0.1 stepped library jams at MMC (reviewer P0.3)
    old = Config.load("configs/stepped_v01.json")
    lib = PinLibrary(old.pins)
    so = lib.seats[5]
    fo = fit_stack(old, lib, so, 1.8, 0.0, lib.rho(so))
    assert fo["MMC"]["clearance"] < 0 and not fo["checks"]["no_jam_MMC"]


def test_g11_worst_loose_lmc_bearing_hand_arithmetic():
    cfg = Config()
    tp = cfg.tolerances
    s = LIB.seats[10]
    rho = LIB.rho(s)
    th = math.radians(20)
    fs = fit_stack(cfg, LIB, s, 2.4, th, rho)
    R, rh, rf = LIB.seat_radius(s), LIB.head_radius(s), cfg.pins.seat_fillet
    rho_l = rho + tp.hole_d / 2 + tp.hole_taper / 2
    play = rho_l - (rh - tp.pin_d / 2)
    hand = (R - rf + rf * math.sin(th) - tp.pin_d / 2) - rho_l - play
    assert fs["LMC"]["bearing"] == pytest.approx(hand, abs=1e-12)
    assert fs["LMC"]["bearing"] >= cfg.pins.min_bearing
    # raising clearance alone eats the bearing: a 1.6 mm clearance must fail
    bad = fit_stack(cfg, LIB, s, 2.4, th, rh + 1.6)
    assert not bad["checks"]["bearing_LMC_ok"]


# ----------------------------------------------------- G12 overconstraint
def test_g12_overconstraint_monte_carlo():
    cfg = Config()
    pins = [np.array([0.0, 0.0]), np.array([30.0, 0.0]), np.array([12.0, 22.0])]
    seats = [LIB.seats[12]] * 3
    heads = [2.4] * 3
    roles = ["A", "B", "C"]
    good = hole_allowances(cfg, LIB, pins, seats, heads, roles)
    zero = [{"extra": 0.0, "slot_half": 0.0, "slot_dir": None} for _ in pins]
    p_good = monte_carlo_assembly(cfg, LIB, pins, seats, heads, roles, good, n=3000)
    p_zero = monte_carlo_assembly(cfg, LIB, pins, seats, heads, roles, zero, n=3000)
    assert p_good >= 0.99
    assert p_zero < 0.9  # three equal tight holes on imperfect pins jam


# ------------------------------------------------- G13 rotation in play
def test_g13_rotation_within_clearance():
    # reviewer: 0.4 mm total clearance over 20 mm -> 0.02 rad -> 0.5 mm at 25 mm
    rot = (0.2 + 0.2) / 20.0
    assert rot == pytest.approx(0.02)
    assert rot * 25 == pytest.approx(0.5)
    # engine on a uniform-clearance design reproduces the same law
    cfg = Config()
    cfg.pins.locating = "uniform"
    cfg.pins.retention = "none"
    des, p = square_piece(0, 0, cfg=cfg)
    from acrylic_relief.tolerance import piece_tolerance
    r = piece_tolerance(des, p, mc=False)
    cs = [v["LMC"]["clearance"] for v in r["pins"].values()]
    xy = [q.xy for q in des.own_pins(p)]
    L = min(np.linalg.norm(xy[i] - xy[j]) for i in range(3) for j in range(i + 1, 3))
    assert r["rot_play_rad"] == pytest.approx(2 * min(cs) / L, abs=1e-5)


# --------------------------------------------------- G14 containment
def test_g14_containment_cube_in_cube():
    big = Manifold.cube((10, 10, 10), center=True)
    small = Manifold.cube((2, 2, 2), center=True)
    A = Body("a", "piece", None, _fcl(to_trimesh(big)), np.full(3, -5.0), np.full(3, 5.0), big, 1000.0)
    B = Body("b", "piece", None, _fcl(to_trimesh(small)), np.full(3, -1.0), np.full(3, 1.0), small, 8.0)
    # FCL alone (surface BVH) misses it - the reason for the boolean phase
    req, res = fcl.CollisionRequest(), fcl.CollisionResult()
    fcl.collide(A.obj, B.obj, req, res)
    assert not res.is_collision
    kind, d, vol = classify(A, B)
    assert kind == "penetration" and d < 0
    assert vol == pytest.approx(8.0, rel=1e-9)
    # touching faces: zero volume, distance 0
    C = small.translate((6, 0, 0))
    Cb = Body("c", "piece", None, _fcl(to_trimesh(C)), np.array([5.0, -1, -1]), np.array([7.0, 1, 1]), C, 8.0)
    kind, d, vol = classify(A, Cb)
    assert kind == "touching" and vol < 1e-6


# ----------------------------------------- G15-G17 assembly path / graph
def _flat_plate(des, pid, poly, z):
    from acrylic_relief.model import Piece
    poly = np.asarray(poly, float)
    p = Piece(pid, f"{pid:02d}", "#888888", poly, Plane(*np.mean(poly, 0), z, 0.0, 0.0), [0.0] * len(poly),
              [None] * len(poly))
    des.pieces[pid] = p
    return p


def test_g15_mid_path_collision_orders_pieces():
    """Q (high) overhangs P (low): final poses are clear, but P's drop
    passes through Q -> P must go first. Independent oracle: drop P after Q
    in small steps and test the actual intersection volume."""
    from acrylic_relief.assembly import assembly_path
    from acrylic_relief.meshes import piece_manifold
    des = Design(Config())
    P = _flat_plate(des, 1, [[0, 0], [40, 0], [40, 20], [0, 20]], 8.0)
    Q = _flat_plate(des, 2, [[20, 5], [60, 5], [60, 30], [20, 30]], 20.0)
    order, issues, info = assembly_path(des)
    assert order == [1, 2]
    assert not [i for i in issues if i["severity"] == "error"]
    mp, mq = piece_manifold(des, P), piece_manifold(des, Q)
    assert (mp ^ mq).volume() < 1e-9
    hit = any((mp.translate((0, 0, dz)) ^ mq).volume() > 1e-6 for dz in np.linspace(0, 40, 81))
    assert hit


def test_g16_cyclic_interlock_detected():
    """Two plates whose planes cross between two overlap regions: each is
    above the other somewhere -> no vertical drop order exists."""
    from acrylic_relief.assembly import assembly_path
    from acrylic_relief.model import Piece
    des = Design(Config())
    bar = np.array([[-30, 0], [30, 0], [30, 10], [-30, 10]], float)
    U = np.array([[-30, -10], [-20, -10], [-20, 20], [20, 20], [20, -10], [30, -10], [30, 30], [-30, 30]], float)
    U = U[::-1] if Polygon_area(U) < 0 else U
    des.pieces[1] = Piece(1, "01", "#f00", bar, Plane(0, 5, 15, 0.2, 0.0), [0.0] * 4, [None] * 4)
    des.pieces[2] = Piece(2, "02", "#0f0", U, Plane(0, 5, 15, -0.2, 0.0), [0.0] * len(U), [None] * len(U))
    from acrylic_relief.meshes import piece_manifold
    assert (piece_manifold(des, des.pieces[1]) ^ piece_manifold(des, des.pieces[2])).volume() < 1e-9
    order, issues, info = assembly_path(des)
    assert any(i["type"] == "assembly-cycle" for i in issues)


def Polygon_area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def test_g17_fixed_pin_obstacle_not_fixable_by_order():
    from acrylic_relief.assembly import assembly_path
    from acrylic_relief.model import PinInst
    des = Design(Config())
    P = _flat_plate(des, 1, [[0, 0], [40, 0], [40, 30], [0, 30]], 10.0)
    s = des.lib.seats[-1]
    des.pins["X"] = PinInst("X", 99, 20.0, 15.0, s.shank, s.tier, "U", 2.4)  # tall pin under P, no hole
    for hint in ([1], None):
        order, issues, _ = assembly_path(des, order_hint=hint)
        assert any(i["type"] == "assembly-path-pin" and "fixed obstacle" in i["what"] for i in issues)


# --------------------------------------------------- G18 tessellation
def test_g18_conservative_tessellation():
    from acrylic_relief.meshes import pin_manifold
    s = LIB.seats[8]
    m = pin_manifold(LIB, s, 5.0, conservative=True, segments=24, head=2.4)
    from shapely.geometry import MultiPolygon, Polygon
    # true circles (post and head) lie inside the polygonal pin's slices
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    for z, r in ((s.z - 0.5, LIB.seat_radius(s)), (s.z + 1.0, LIB.head_radius(s))):
        polys = m.slice(z).to_polygons()
        sec = MultiPolygon([Polygon(np.asarray(p)) for p in polys]).buffer(0)
        circ = np.column_stack([r * np.cos(a), r * np.sin(a)])
        from shapely import contains_xy
        assert contains_xy(sec.buffer(1e-9), circ[:, 0], circ[:, 1]).all()
    # solid-mode holes are inside the true ellipse (more material)
    P = ellipse_points((0, 0), 3.0, 2.0, 0.3, 64, circumscribed=False)
    x, y = P[:, 0] * math.cos(0.3) + P[:, 1] * math.sin(0.3), -P[:, 0] * math.sin(0.3) + P[:, 1] * math.cos(0.3)
    assert np.all((x / 3) ** 2 + (y / 2) ** 2 <= 1 + 1e-12)


# ----------------------------------------------------- G21/G22 stress
def test_g21_stress_benchmark():
    F = 5.7 * 9.81e-3
    assert F == pytest.approx(0.055917)
    assert bending_stress_round(F / 3, 3.6, 30) == pytest.approx(0.1221, abs=1e-4)
    assert bending_stress_round(F, 3.6, 30) == pytest.approx(0.3662, abs=1e-4)
    # section modulus integration agrees with pi d^3 / 32
    assert section_props(3.6, 0.0)["Z"] == pytest.approx(math.pi * 3.6 ** 3 / 32)
    sl = section_props(3.6, 0.8)
    assert sl["Z"] < math.pi * 3.6 ** 3 / 32 * 0.8  # slit weakens the plug


def test_g22_single_pin_carries_full_load():
    from acrylic_relief.mechanics import piece_mechanics
    des, p = square_piece(10, 0)
    r, _ = piece_mechanics(des, p)
    for v in r["pins"].values():
        one, shared = v["single_pin"]["plug_at_base"], v["shared"]["plug_at_base"]
        assert one["sigma_peak_mpa"] == pytest.approx(3 * shared["sigma_peak_mpa"], rel=1e-3)
        # arm = load height above the base top (lever arm, not the COM height)
        assert one["arm_mm"] == pytest.approx(v["z_load_mm"], abs=1e-3)
    assert r["method"] == "analytical" and r["measured"] is None


# ---------------------------------------------------------- P0.11 seat
def test_g_seat_contact_split_negative():
    des, p = square_piece(15, 60)
    q = des.own_pins(p)[0]
    ok, _ = Checker(des).check_own_pins()
    assert ok == []
    s = q.seat(des.lib)
    q.shank = s.shank - 1  # seat 1 mm low -> plate does not rest on it
    iss, _ = Checker(des).check_own_pins()
    assert any("does not rest" in i["what"] for i in iss)
    q.shank = s.shank + 1  # seat 1 mm high -> pin penetrates the plate
    iss, _ = Checker(des).check_own_pins()
    assert any("interferes" in i["what"] for i in iss)
