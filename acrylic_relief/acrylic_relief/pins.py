"""Standard stepped-pin library, hole sizing and seat (contact) geometry.

Mechanics of one seat (see docs/TECHNICAL.md §B for the derivation):

* The pin is vertical (along world Z) and axisymmetric.
* The plate is tilted by theta; its hole is cut perpendicular to the plate.
* The vertical "see-through passage" of a perpendicular hole in a tilted
  plate of thickness t is the intersection of the hole's bottom and top
  outlines projected on XY; they are offset by t*sin(theta) along the slope.
* We cut an ELLIPSE in the plate frame with semi-axes
      A = (rho + s) / cos(theta)  (along the slope),  B = sqrt(rho (rho + s)) (across)
  where rho = R_pass + clearance and s = t sin(theta) / 2. Its passage then
  contains the circle of radius rho centred on the pin axis exactly (proof in
  the doc; checked numerically in tests), giving the same radial clearance in
  every direction whatever the tilt.
* The bottom face rests on the OUTER edge of the shoulder of tier j, on the
  downhill side:  bottom_z(axis + R_seat * downhill) = z_seat.
  The hole rim on the downhill side sits at horizontal distance rho from the
  axis, so the bearing overlap is R_seat - rho >= min_bearing (library check).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .config import PinLibraryConfig
from .geometry import Plane


@dataclass(frozen=True)
class Seat:
    z: float      # height of shoulder top above base top
    shank: float  # shank length S (selects the SKU family)
    tier: int     # seat tier j (hole passes tier j+1)

    @property
    def code(self) -> str:
        """Pin type code printed on the base / BOM, e.g. 'H13' = seat at 13 mm."""
        return f"H{self.z:g}".replace(".", "p")

    @property
    def sku(self) -> str:
        return f"SP-S{self.shank:g}".replace(".", "p")


class PinLibrary:
    def __init__(self, cfg: PinLibraryConfig):
        self.cfg = cfg
        d = cfg.tier_diams
        if any(d[i] <= d[i + 1] for i in range(len(d) - 1)):
            raise ValueError("tier diameters must strictly decrease upward")
        seats = []
        for S in cfg.shank_lengths:
            for j in range(len(d) - 1):
                seats.append(Seat(round(cfg.flange_t + S + (j + 1) * cfg.tier_pitch, 6), float(S), j))
        zs = [s.z for s in seats]
        if len(set(zs)) != len(zs):
            raise ValueError("pin library has duplicate seat heights; adjust shank_lengths")
        self.seats = sorted(seats, key=lambda s: s.z)
        self._z = np.array([s.z for s in self.seats])

    # ---------------------------------------------------------------- query
    def radius(self, tier: int) -> float:
        return self.cfg.tier_diams[tier] / 2.0

    @property
    def shank_r(self) -> float:
        return self.cfg.tier_diams[0] / 2.0

    def rho(self, seat: Seat) -> float:
        """Radius of the vertical passage the hole must provide."""
        return self.radius(seat.tier + 1) + self.cfg.hole_clearance

    def bearing(self, seat: Seat) -> float:
        return self.radius(seat.tier) - self.rho(seat)

    def validate(self) -> list[str]:
        errs = []
        c = self.cfg
        for j in range(len(c.tier_diams) - 1):
            b = (c.tier_diams[j] - c.tier_diams[j + 1]) / 2 - c.hole_clearance
            if b < c.min_bearing - 1e-9:
                errs.append(f"tier {j}->{j+1}: bearing {b:.2f} < min_bearing {c.min_bearing}")
        if c.tip_len > c.tier_pitch:
            errs.append("tip_len must be <= tier_pitch")
        if c.flange_d <= c.tier_diams[0]:
            errs.append("flange must be wider than shank")
        return errs

    def nearest(self, z: float, k: int = 2) -> list[Seat]:
        idx = np.argsort(np.abs(self._z - z))[:k]
        return [self.seats[i] for i in idx]

    def bracket(self, z: float) -> list[Seat]:
        """Seats just below and just above z (clamped to the range)."""
        i = int(np.searchsorted(self._z, z))
        out = []
        for k in (i - 1, i):
            if 0 <= k < len(self.seats):
                out.append(self.seats[k])
        return out or [self.seats[0]]

    def seat_by_code(self, shank: float, tier: int) -> Seat:
        for s in self.seats:
            if abs(s.shank - shank) < 1e-9 and s.tier == tier:
                return s
        raise KeyError((shank, tier))

    @property
    def z_range(self) -> tuple[float, float]:
        return float(self._z[0]), float(self._z[-1])

    # -------------------------------------------------------------- profile
    def profile(self, seat: Seat, base_t: float, trim_top: float | None = None):
        """List of (z0, z1, radius) cylinders from bottom of plug to tip."""
        c = self.cfg
        segs = [(-(base_t + c.plug_extra), 0.0, c.plug_d / 2), (0.0, c.flange_t, c.flange_d / 2)]
        z = c.flange_t
        if seat.shank > 0:
            segs.append((z, z + seat.shank, self.shank_r))
            z += seat.shank
        for j in range(seat.tier + 1):
            segs.append((z, z + c.tier_pitch, self.radius(j)))
            z += c.tier_pitch
        top = seat.z + c.tip_len if trim_top is None else trim_top
        segs.append((seat.z, top, self.radius(seat.tier + 1)))
        return segs

    def top_z(self, seat: Seat) -> float:
        return seat.z + self.cfg.tip_len

    def radius_at(self, seat: Seat, z: float) -> float:
        """Pin radius at height z (0 above the tip)."""
        r = 0.0
        for z0, z1, rr in self.profile(seat, 0.0):
            if z0 - 1e-9 <= z <= z1 + 1e-9:
                r = max(r, rr)
        return r

    def max_radius_above(self, seat: Seat, z: float) -> float:
        """Max pin radius over [z, tip] - what a plate at height z must clear."""
        r = 0.0
        for z0, z1, rr in self.profile(seat, 0.0):
            if z1 >= z - 1e-9 and z0 >= 0.0 - 1e-9:
                r = max(r, rr)
        return r


# -------------------------------------------------------------- hole sizing
def ellipse_hole(plane: Plane, t: float, axis_xy, rho: float):
    """Hole (in the plate's local frame) whose vertical passage contains the
    circle of radius rho around the vertical axis through axis_xy.
    Returns (center_uv, A, B, angle_rad)."""
    axis_xy = np.asarray(axis_xy, float)
    cos = plane.cos
    sin = plane.slope * cos
    s = t * sin / 2.0
    A = (rho + s) / cos
    B = math.sqrt(rho * (rho + s))
    nxy = plane.normal[:2]                 # horizontal part of normal (magnitude sin)
    ct_xy = axis_xy + (t / 2.0) * nxy      # hole centre on the TOP face
    ct3 = np.array([ct_xy[0], ct_xy[1], float(plane.z(*ct_xy))])
    c_uv = plane.to_local(ct3[None])[0]
    if plane.slope < 1e-12:
        ang = 0.0
    else:
        dh = plane.downhill()
        w = np.array([dh[0], dh[1], -plane.slope])
        w /= np.linalg.norm(w)
        wl = plane.dir_to_local(w)
        ang = math.atan2(wl[1], wl[0])
    return c_uv, A, B, ang


def contact_point(plane: Plane, axis_xy, r_seat: float) -> np.ndarray:
    """XY of the point where the plate bottom touches the shoulder edge."""
    return np.asarray(axis_xy, float) + r_seat * plane.downhill()


def seat_height_needed(plane: Plane, t: float, axis_xy, r_seat: float) -> float:
    """Shoulder height at which a plate on `plane` would rest at this pin."""
    cp = contact_point(plane, axis_xy, r_seat)
    return float(plane.bottom_z(cp[0], cp[1], t))
