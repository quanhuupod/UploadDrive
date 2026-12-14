"""Pin library, hole sizing and seat (contact) geometry.

Mechanics of one seat (derivations: docs/TECHNICAL.md §B and §P0):

* The pin is vertical (world Z) and axisymmetric: seat post of radius R
  (shoulder at z_seat, outer edge rounded with a fillet r_f) and a locating
  head of radius r_h and length h above the shoulder.
* The plate is tilted by theta; its hole is cut perpendicular to the plate.
  A vertical line through the hole meets no material iff it lies in the
  intersection of the projected top and bottom outlines (the hole is a
  slanted prism, every slice in between is a translate of the top outline).
* Seat holes are ELLIPSES in the plate frame (formula kept from v0.1):
      A = (rho + s) / cos(theta)  (along the slope),  B = sqrt(rho (rho + s))
  with rho = r_h + clearance and s = t sin(theta) / 2. Their passage contains
  the circle rho around the pin axis (proof in the doc, independent oracle in
  tests/test_p0_holes.py).
* Slot (B) holes use the exact minimal outline T = hull(D, D + t n_xy) of a
  required passage D (hole_from_passage).
* Contact: the plate bottom is tangent to the fillet torus of the shoulder
  on the downhill side. Offsetting the plate bottom by r_f below it, the
  offset plane passes through the torus core circle (radius R - r_f, height
  z_seat - r_f). Contact point: radius R - r_f + r_f sin(theta), height
  z_seat - r_f (1 - cos(theta)). r_f = 0 gives the sharp-edge model of v0.1.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from shapely import affinity
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.geometry.polygon import orient

from .config import PinLibraryConfig
from .geometry import Plane


@dataclass(frozen=True)
class Seat:
    z: float      # height of shoulder top above base top
    shank: float  # shank length S (selects the SKU family / post length)
    tier: int     # seat tier j (hole passes tier j+1)

    @property
    def code(self) -> str:
        """Seat code printed on the base / BOM, e.g. 'H13' = seat at 13 mm."""
        return f"H{self.z:g}".replace(".", "p")

    @property
    def sku(self) -> str:
        return f"SP-S{self.shank:g}".replace(".", "p")


HEAD_LETTERS = "ABCDEFGH"


class PinLibrary:
    def __init__(self, cfg: PinLibraryConfig):
        self.cfg = cfg
        d = cfg.tier_diams
        if any(d[i] <= d[i + 1] for i in range(len(d) - 1)):
            raise ValueError("tier diameters must strictly decrease upward")
        if cfg.style not in ("single", "stepped"):
            raise ValueError(f"unknown pin style {cfg.style}")
        ntier = 1 if cfg.style == "single" else len(d) - 1
        seats = []
        for S in cfg.shank_lengths:
            for j in range(ntier):
                seats.append(Seat(round(cfg.flange_t + S + (j + 1) * cfg.tier_pitch, 6), float(S), j))
        zs = [s.z for s in seats]
        if len(set(zs)) != len(zs):
            raise ValueError("pin library has duplicate seat heights; adjust shank_lengths")
        self.seats = sorted(seats, key=lambda s: s.z)
        self._z = np.array([s.z for s in self.seats])

    # ---------------------------------------------------------------- query
    @property
    def single(self) -> bool:
        return self.cfg.style == "single"

    def radius(self, tier: int) -> float:
        return self.cfg.tier_diams[tier] / 2.0

    def seat_radius(self, seat: Seat) -> float:
        return self.radius(seat.tier)

    def head_radius(self, seat: Seat) -> float:
        return self.radius(seat.tier + 1)

    @property
    def shank_r(self) -> float:
        return self.cfg.tier_diams[0] / 2.0

    @property
    def r_f(self) -> float:
        return self.cfg.seat_fillet

    def rho(self, seat: Seat, extra: float = 0.0) -> float:
        """Radius of the vertical passage the (A / uniform) hole provides."""
        return self.head_radius(seat) + self.cfg.hole_clearance + extra

    def bearing(self, seat: Seat, tilt: float = 0.0) -> float:
        """Nominal radial overlap between contact point and hole rim."""
        return self.contact_radius(seat, tilt) - self.rho(seat)

    def head_options(self) -> list[float]:
        if self.single and self.cfg.head_lengths:
            return sorted(self.cfg.head_lengths)
        return [self.cfg.tip_len]

    def head_letter(self, head: float) -> str:
        opts = self.head_options()
        if len(opts) == 1:
            return ""
        i = int(np.argmin([abs(h - head) for h in opts]))
        return HEAD_LETTERS[i]

    def code(self, seat: Seat, head: float | None = None) -> str:
        """Finished-SKU code: seat height + head letter, e.g. 'H13B'."""
        return seat.code + self.head_letter(self.cfg.tip_len if head is None else head)

    def validate(self) -> list[str]:
        errs = []
        c = self.cfg
        if self.single:
            if len(c.tier_diams) != 2:
                errs.append("single style needs tier_diams = [seat_d, head_d]")
            if c.seat_fillet >= (c.tier_diams[0] - c.tier_diams[1]) / 2:
                errs.append("seat_fillet larger than the shoulder")
        else:
            if c.tip_len > c.tier_pitch:
                errs.append("tip_len must be <= tier_pitch")
        for j in range(len(c.tier_diams) - 1):
            b = (c.tier_diams[j] - c.tier_diams[j + 1]) / 2 - c.hole_clearance - c.seat_fillet
            if b < c.min_bearing - 1e-9:
                errs.append(f"tier {j}->{j+1}: nominal bearing {b:.2f} < min_bearing {c.min_bearing}")
        if c.flange_d < c.tier_diams[0]:
            errs.append("flange must not be narrower than the post")
        if c.retention not in ("ribs", "cap", "snap", "adhesive", "none"):
            errs.append(f"unknown retention {c.retention}")
        if c.locating not in ("ABC", "uniform"):
            errs.append(f"unknown locating scheme {c.locating}")
        return errs

    def nearest(self, z: float, k: int = 2) -> list[Seat]:
        idx = np.argsort(np.abs(self._z - z))[:k]
        return [self.seats[i] for i in idx]

    def bracket(self, z: float) -> list[Seat]:
        i = int(np.searchsorted(self._z, z))
        out = [self.seats[k] for k in (i - 1, i) if 0 <= k < len(self.seats)]
        return out or [self.seats[0]]

    def seat_by_code(self, shank: float, tier: int) -> Seat:
        for s in self.seats:
            if abs(s.shank - shank) < 1e-9 and s.tier == tier:
                return s
        raise KeyError((shank, tier))

    @property
    def z_range(self) -> tuple[float, float]:
        return float(self._z[0]), float(self._z[-1])

    # ----------------------------------------------------------- contact
    def contact_radius(self, seat: Seat, tilt: float) -> float:
        rf = self.r_f
        return self.seat_radius(seat) - rf + rf * math.sin(tilt)

    def contact_dz(self, tilt: float) -> float:
        """Contact height relative to z_seat (<= 0 with a fillet)."""
        return -self.r_f * (1.0 - math.cos(tilt))

    def engagement(self, seat: Seat, head: float, tilt: float) -> float:
        """Height of the head top above the plate bottom at the head's UPHILL
        edge. While resting on the shoulders the plate can only slide
        downhill in its own plane (gravity during assembly). If this is
        >= 0 the uphill hole wall meets the head at once (slide limited to the
        clearance). If it is < 0 the rim rides over the uphill edge and,
        descending as it goes, only stops on the head's downhill half after
        a long slide (tests/test_p0.py G9) - long enough to leave the seat.
        Required >= engage_min (P0.5)."""
        Rc, rh = self.contact_radius(seat, tilt), self.head_radius(seat)
        return head - self.contact_dz(tilt) - (Rc + rh) * math.tan(tilt)

    def hidden_margin(self, seat: Seat, head: float, tilt: float, t: float) -> float:
        """Distance from head top to the top face above the head's downhill
        edge (lowest point of the top face over the head). >= hide_margin."""
        Rc, rh = self.contact_radius(seat, tilt), self.head_radius(seat)
        top = self.contact_dz(tilt) + (Rc - rh) * math.tan(tilt) + t / math.cos(tilt)
        return top - head

    def choose_head(self, seat: Seat, tilt: float, t_min: float) -> float | None:
        """Shortest head that engages and stays hidden; None if impossible."""
        c = self.cfg
        for h in self.head_options():
            if (self.engagement(seat, h, tilt) >= c.engage_min - 1e-9
                    and self.hidden_margin(seat, h, tilt, t_min) >= c.hide_margin - 1e-9):
                return h
        return None

    def max_tilt_for(self, t_min: float, seat: Seat | None = None) -> float:
        """Largest tilt (rad) for which some head length works (bisection
        on a fine grid; P0.5 'tilt limit derived per thickness')."""
        seat = seat or self.seats[len(self.seats) // 2]
        best = 0.0
        for d in np.arange(0.0, 60.0001, 0.05):
            if self.choose_head(seat, math.radians(d), t_min) is not None:
                best = d
        return math.radians(best)

    # -------------------------------------------------------------- profile
    def profile(self, seat: Seat, base_t: float, head: float | None = None):
        """List of (z0, z1, radius) cylinders from bottom of plug to head tip
        (no fillets; used for clearance radii)."""
        c = self.cfg
        h = c.tip_len if head is None else head
        segs = [(-(base_t + c.plug_extra), 0.0, c.plug_d / 2), (0.0, c.flange_t, c.flange_d / 2)]
        z = c.flange_t
        if seat.shank > 0:
            segs.append((z, z + seat.shank, self.shank_r))
            z += seat.shank
        for j in range(seat.tier + 1):
            segs.append((z, z + c.tier_pitch, self.radius(j)))
            z += c.tier_pitch
        segs.append((seat.z, seat.z + h, self.head_radius(seat)))
        return segs

    def profile_rz(self, seat: Seat, base_t: float, head: float | None = None, scale_r: float = 1.0,
                   fillets: bool = True, chamfer: bool = True, arc_n: int = 8) -> np.ndarray:
        """Closed (r, z) outline of the solid of revolution (r >= 0), with
        the shoulder edge fillet, the head root fillet and the tip chamfer.
        scale_r > 1 gives a circumscribed (conservative) revolve; arc vertices
        are pushed out by 1/cos(half step) so the polygonal arcs are never
        inside the true arcs."""
        c = self.cfg
        h = c.tip_len if head is None else head
        segs = self.profile(seat, base_t, h)
        R, rh = self.seat_radius(seat), self.head_radius(seat)
        rf = c.seat_fillet if fillets else 0.0
        rif = c.root_fillet if fillets else 0.0
        ch = min(c.head_chamfer, 0.45 * h, 0.9 * rh) if chamfer else 0.0
        k_arc = 1.0 / math.cos(math.pi / 4 / arc_n)
        pts = [(0.0, segs[0][0])]
        # walk up the outside: plug, flange, shank, tiers (stepped: sharp
        # inner tiers), until the seat tier
        for z0, z1, r in segs[:-1]:
            pts.append((r, z0))
            pts.append((r, z1))
        zs = seat.z
        # replace the last point (R, zs) by the shoulder fillet
        pts.pop()
        if rf > 0:
            cx, cz = R - rf, zs - rf
            for a in np.linspace(0, math.pi / 2, arc_n + 1):
                kk = k_arc if 0 < a < math.pi / 2 else 1.0
                pts.append((cx + rf * kk * math.cos(a), cz + rf * kk * math.sin(a)))
        else:
            pts.append((R, zs))
        # shoulder top -> root fillet -> head
        if rif > 0:
            cx, cz = rh + rif, zs + rif
            for a in np.linspace(-math.pi / 2, -math.pi, arc_n + 1):
                pts.append((cx + rif * math.cos(a), cz + rif * math.sin(a)))
        else:
            pts.append((rh, zs))
        pts.append((rh, zs + h - ch))
        pts.append((rh - ch, zs + h))
        pts.append((0.0, zs + h))
        P = np.array(pts)
        P[:, 0] *= scale_r
        # drop consecutive duplicates
        keep = [0] + [i for i in range(1, len(P)) if np.linalg.norm(P[i] - P[i - 1]) > 1e-9]
        return P[keep]

    def top_z(self, seat: Seat, head: float | None = None) -> float:
        return seat.z + (self.cfg.tip_len if head is None else head)

    def radius_at(self, seat: Seat, z: float, head: float | None = None) -> float:
        r = 0.0
        for z0, z1, rr in self.profile(seat, 0.0, head):
            if z0 - 1e-9 <= z <= z1 + 1e-9:
                r = max(r, rr)
        return r

    def max_radius_above(self, seat: Seat, z: float, head: float | None = None) -> float:
        """Max pin radius over [z, tip] - what a plate at height z must clear."""
        r = 0.0
        for z0, z1, rr in self.profile(seat, 0.0, head):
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
    nxy = plane.normal[:2]                 # horizontal part of normal (magnitude sin, downhill)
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


def stadium(axis_xy, rho: float, half_len: float, direction, quad_segs: int = 32) -> Polygon:
    """Circle rho swept +-half_len along `direction` (required slot passage)."""
    a = np.asarray(axis_xy, float)
    if half_len <= 1e-9:
        return Point(a).buffer(rho, quad_segs)
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    from shapely.geometry import LineString
    return LineString([a - half_len * d, a + half_len * d]).buffer(rho, quad_segs)


def hole_from_passage(plane: Plane, t: float, passage_xy: Polygon, circumscribe: float = 1.0) -> np.ndarray:
    """Exact minimal perpendicular hole (top-face outline, plate UV) whose
    vertical passage contains the convex region `passage_xy`:
    T_xy = hull(D, D + t n_xy). circumscribe > 1 scales about the centroid
    (to make a polygonal arc approximation conservative)."""
    nxy = plane.normal[:2]
    D = passage_xy
    if circumscribe != 1.0:
        D = affinity.scale(D, circumscribe, circumscribe, origin="centroid")
    D2 = affinity.translate(D, t * nxy[0], t * nxy[1])
    T = orient(MultiPoint(list(D.exterior.coords) + list(D2.exterior.coords)).convex_hull, 1.0)
    xy = np.array(T.exterior.coords)[:-1]  # CCW
    return plane.to_local(plane.lift(xy))


def contact_point(plane: Plane, axis_xy, r_contact: float) -> np.ndarray:
    """XY of the point where the plate bottom touches the shoulder."""
    return np.asarray(axis_xy, float) + r_contact * plane.downhill()


def seat_height_needed(plane: Plane, t: float, axis_xy, r_seat: float, r_f: float = 0.0) -> float:
    """Shoulder height (z_seat) at which a plate on `plane` rests on a seat
    of radius r_seat whose edge is rounded with r_f (offset-plane model)."""
    dh = plane.downhill()
    c = np.asarray(axis_xy, float) + (r_seat - r_f) * dh
    zb = float(plane.bottom_z(c[0], c[1], t))
    return zb + r_f - r_f / plane.cos
