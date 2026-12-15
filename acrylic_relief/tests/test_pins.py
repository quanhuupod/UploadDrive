"""B: hole passage + seat contact, analytically and with exact solids."""
import math

import numpy as np
import pytest
from shapely.geometry import Point, Polygon

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane, ellipse_points
from acrylic_relief.model import Design, Piece, PinInst
from acrylic_relief.pins import PinLibrary, ellipse_hole, seat_height_needed
from acrylic_relief.placement import solve_seats, verify_seating

CFG = Config()
LIB = PinLibrary(CFG.pins)


def test_library_valid_and_contiguous():
    assert LIB.validate() == []
    z = [s.z for s in LIB.seats]
    assert len(z) == len(set(z))
    assert np.allclose(np.diff(z), 1.0)  # 1 mm resolution with the interleaved families


@pytest.mark.parametrize("tilt", [0, 5, 12, 20, 25, 30])
@pytest.mark.parametrize("az", [0, 37, 140, 260])
def test_hole_passage_contains_pin_circle(tilt, az):
    t = 3.0
    s = math.tan(math.radians(tilt))
    pl = Plane(50, 50, 20, s * math.cos(math.radians(az)), s * math.sin(math.radians(az)))
    axis = np.array([47.0, 53.0])
    rho = 1.8
    c, A, B, ang = ellipse_hole(pl, t, axis, rho)
    hole_uv = ellipse_points(c, A, B, ang, 720)
    top = pl.to_world(hole_uv, 0.0)[:, :2]
    bot = pl.to_world(hole_uv, -t)[:, :2]
    passage = Polygon(top).intersection(Polygon(bot))
    circle = Point(axis).buffer(rho - 1e-3, 256)
    assert passage.contains(circle)
    # tight: passage radius is not much bigger than rho in its narrowest direction
    assert Point(axis).buffer(rho + 0.05, 256).difference(passage).area > 0
    # downhill rim of bottom face sits at horizontal distance rho from the axis
    if tilt > 0:
        dh = pl.downhill()
        d = max(np.dot(bot - axis, dh))
        assert abs(d - rho) < 2e-3


def _single_piece(tilt, az, t=3.0):
    cfg = Config()
    cfg.acrylic_t = t
    des = Design(cfg)
    s = math.tan(math.radians(tilt))
    poly = np.array([[20, 20], [80, 20], [80, 80], [20, 80]], float)
    art = Plane(50, 50, 21, s * math.cos(math.radians(az)), s * math.sin(math.radians(az)))
    pins = [np.array([30.0, 30.0]), np.array([70.0, 32.0]), np.array([48.0, 70.0])]
    pl, seats, info = solve_seats(poly, art, pins, cfg, des.lib)
    p = Piece(1, "01", "#ff0000", poly, pl, [0.0] * 4, [None] * 4)
    des.pieces[1] = p
    for k, (xy, st) in enumerate(zip(pins, seats)):
        q = PinInst(f"01.{k+1}", 1, float(xy[0]), float(xy[1]), st.shank, st.tier)
        des.pins[q.id] = q
        p.pin_ids.append(q.id)
    return des, p, pins, seats, info


@pytest.mark.parametrize("tilt,az", [(0, 0), (8, 30), (15, 200), (16, 300), (24, 0)])
def test_seat_solution_exact(tilt, az):
    des, p, pins, seats, info = _single_piece(tilt, az)
    assert info["violation"] == 0
    assert verify_seating(p.plane, pins, seats, des.lib, des.t) < 1e-9
    # snapping changes tilt only a little around the REACHABLE target: R4-02
    # clamps an art slope above the worst-case contiguous capability (oracle:
    # worstcase.tilt_capability, exact windows) to that capability
    from acrylic_relief.placement import effective_tilt_max
    target = min(tilt, effective_tilt_max(des.cfg, des.lib))
    assert abs(math.degrees(p.plane.tilt) - target) < 6
    assert math.degrees(p.plane.tilt) <= effective_tilt_max(des.cfg, des.lib) + 1e-6


@pytest.mark.parametrize("tilt,az,t", [(0, 0, 3.0), (10, 45, 3.0), (22, 250, 3.0), (18, 120, 2.0)])
def test_seat_with_exact_solids(tilt, az, t):
    """Pin lowered by eps never intersects its plate, and is within eps of it
    -> the plate really rests on the shoulders and the holes really pass."""
    from acrylic_relief.collision import Checker

    des, p, *_ = _single_piece(tilt, az, t)
    chk = Checker(des)
    issues, worst = chk.check_own_pins(eps=0.01)
    assert issues == []
    assert 0 <= worst <= 0.06


def test_wrong_hole_is_detected():
    """Negative test: shrink the hole -> the checker must flag interference."""
    from acrylic_relief.collision import Checker

    des, p, *_ = _single_piece(10, 45)
    des.cfg.pins.hole_clearance = -0.3
    chk = Checker(des)
    issues, _ = chk.check_own_pins()
    assert any("interferes" in i["what"] for i in issues)


def test_seat_height_formula_flat():
    pl = Plane(0, 0, 13.0, 0, 0)
    assert abs(seat_height_needed(pl, 3.0, (1, 1), 2.5) - 10.0) < 1e-12
