"""Small hand-built designs for the P0/P1 regression tests."""
import math

import numpy as np

from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.model import Design, Piece, PinInst
from acrylic_relief.placement import solve_seats
from acrylic_relief.tolerance import assign_roles


def tilted(cx, cy, z, tilt_deg, az_deg):
    s = math.tan(math.radians(tilt_deg))
    return Plane(cx, cy, z, s * math.cos(math.radians(az_deg)), s * math.sin(math.radians(az_deg)))


def add_piece(des, pid, poly, art, pins_xy, color="#ff0000", seats=None, plane=None):
    poly = np.asarray(poly, float)
    pins_xy = [np.asarray(p, float) for p in pins_xy]
    heads = None
    if seats is None:
        plane, seats, info = solve_seats(poly, art, pins_xy, des.cfg, des.lib)
        heads = info["heads"]
    p = Piece(pid, f"{pid:02d}", color, poly, plane, [0.0] * len(poly), [None] * len(poly))
    des.pieces[pid] = p
    roles = assign_roles(pins_xy) if des.cfg.pins.locating == "ABC" else ["U"] * len(pins_xy)
    for k, (xy, st) in enumerate(zip(pins_xy, seats)):
        h = heads[k] if heads else None
        q = PinInst(f"{p.label}.{k + 1}", pid, float(xy[0]), float(xy[1]), st.shank, st.tier, roles[k],
                    h if des.lib.single else None)
        des.pins[q.id] = q
        p.pin_ids.append(q.id)
    return p


def square_piece(tilt, az, t=3.0, cfg=None, z=21.0):
    cfg = cfg or Config()
    cfg.acrylic_t = t
    des = Design(cfg)
    poly = [[20, 20], [80, 20], [80, 80], [20, 80]]
    pins = [[30.0, 30.0], [70.0, 32.0], [48.0, 70.0]]
    p = add_piece(des, 1, poly, tilted(50, 50, z, tilt, az), pins)
    return des, p
