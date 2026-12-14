"""Core plane / polygon geometry.

A piece is a rigid flat acrylic plate. Its visible TOP face lies on a plane
    z = zc + gx * (x - cx) + gy * (y - cy)
The bottom face is the top face translated by -t * n (n = unit normal pointing
toward the viewer). Laser cuts are perpendicular to the sheet, so top and
bottom faces have the same outline in the plate's own 2D frame.

The plate frame (U, V, N) is orthonormal and right-handed; (u, v) coordinates
in it are an exact isometry of the 3D plane, so the laser cut path computed in
that frame preserves every 3D distance (requirement A3).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from shapely.geometry import LineString, Polygon


# ----------------------------------------------------------------- polygons
def signed_area(pts) -> float:
    p = np.asarray(pts, float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def ensure_ccw(pts) -> np.ndarray:
    p = np.asarray(pts, float)
    return p if signed_area(p) > 0 else p[::-1].copy()


def dedupe_closed(pts, tol=1e-9) -> np.ndarray:
    p = np.asarray(pts, float)
    if len(p) > 1 and np.allclose(p[0], p[-1], atol=tol):
        p = p[:-1]
    keep = [0]
    for i in range(1, len(p)):
        if np.linalg.norm(p[i] - p[keep[-1]]) > tol:
            keep.append(i)
    return p[keep]


def remove_collinear(pts, tol=1e-6) -> np.ndarray:
    p = np.asarray(pts, float)
    out = []
    n = len(p)
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) > tol * max(1.0, np.linalg.norm(c - a)):
            out.append(b)
    return np.array(out)


def offset_polygon_edges(pts, offsets, miter_limit: float = 4.0) -> np.ndarray:
    """Offset each edge i (pts[i] -> pts[i+1]) of a CCW polygon by offsets[i]
    (positive = outward) and rebuild vertices by intersecting adjacent offset
    lines. Falls back to the normal offset for (nearly) parallel edges and
    clamps extreme miters."""
    p = np.asarray(pts, float)
    n = len(p)
    off = np.asarray(offsets, float)
    lines = []
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        d = b - a
        L = np.linalg.norm(d)
        d = d / L
        nrm = np.array([d[1], -d[0]])
        lines.append((a + nrm * off[i], d, nrm))
    out = []
    for i in range(n):
        p1, d1, n1 = lines[i - 1]
        p2, d2, n2 = lines[i]
        cr = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(cr) < 1e-9:
            q = p[i] + n2 * off[i]
        else:
            w = p2 - p1
            s = (w[0] * d2[1] - w[1] * d2[0]) / cr
            q = p1 + d1 * s
            lim = miter_limit * max(abs(off[i - 1]), abs(off[i]), 1e-9)
            v = q - p[i]
            if np.linalg.norm(v) > lim:
                q = p[i] + v / np.linalg.norm(v) * lim
        out.append(q)
    return np.array(out)


def shared_edge_length(a: LineString, poly: Polygon) -> float:
    inter = a.intersection(poly.boundary)
    return float(inter.length) if not inter.is_empty else 0.0


def ellipse_points(center, a, b, angle, n=64, circumscribed=False) -> np.ndarray:
    """Polygonal ellipse. circumscribed=True puts the polygon OUTSIDE the true
    ellipse (conservative for holes we cut: the real hole is never smaller)."""
    k = 1.0 / math.cos(math.pi / n) if circumscribed else 1.0
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ca, sa = math.cos(angle), math.sin(angle)
    x = a * k * np.cos(t)
    y = b * k * np.sin(t)
    return np.column_stack([center[0] + ca * x - sa * y, center[1] + sa * x + ca * y])


# -------------------------------------------------------------------- plane
@dataclass
class Plane:
    """Top-face plane of a plate: z = zc + gx (x - cx) + gy (y - cy)."""

    cx: float
    cy: float
    zc: float
    gx: float
    gy: float

    # basic quantities -------------------------------------------------
    def z(self, x, y):
        return self.zc + self.gx * (np.asarray(x) - self.cx) + self.gy * (np.asarray(y) - self.cy)

    @property
    def slope(self) -> float:
        return math.hypot(self.gx, self.gy)

    @property
    def tilt(self) -> float:
        return math.atan(self.slope)

    @property
    def cos(self) -> float:
        return 1.0 / math.sqrt(1.0 + self.slope ** 2)

    @property
    def normal(self) -> np.ndarray:
        n = np.array([-self.gx, -self.gy, 1.0])
        return n / np.linalg.norm(n)

    def downhill(self) -> np.ndarray:
        """Horizontal unit vector of steepest descent (arbitrary if flat)."""
        s = self.slope
        if s < 1e-12:
            return np.array([0.0, -1.0])
        return np.array([-self.gx, -self.gy]) / s

    def bottom_z(self, x, y, t):
        """Height of the bottom face (vertical offset t / cos)."""
        return self.z(x, y) - t / self.cos

    def rotation_matrix(self) -> np.ndarray:
        _, U, V, N = self.frame()
        return np.column_stack([U, V, N])

    def rotation_xyz_deg(self) -> tuple[float, float, float]:
        """Euler angles (deg) with R = Rz(rz) @ Ry(ry) @ Rx(rx) (extrinsic X, Y, Z)
        mapping world axes to the plate frame (U, V, N). rz is 0 by
        construction because U is the projection of world X onto the plate."""
        R = self.rotation_matrix()
        ry = -math.asin(max(-1.0, min(1.0, R[2, 0])))
        rx = math.atan2(R[2, 1], R[2, 2])
        rz = math.atan2(R[1, 0], R[0, 0])
        return math.degrees(rx), math.degrees(ry), math.degrees(rz)

    # frame --------------------------------------------------------------
    def frame(self):
        P0 = np.array([self.cx, self.cy, self.zc])
        U = np.array([1.0, 0.0, self.gx])
        U /= np.linalg.norm(U)
        N = self.normal
        V = np.cross(N, U)
        V /= np.linalg.norm(V)
        return P0, U, V, N

    def lift(self, xy) -> np.ndarray:
        xy = np.asarray(xy, float)
        return np.column_stack([xy[:, 0], xy[:, 1], self.z(xy[:, 0], xy[:, 1])])

    def to_local(self, P) -> np.ndarray:
        P0, U, V, _ = self.frame()
        P = np.asarray(P, float) - P0
        return np.stack([P @ U, P @ V], axis=-1)

    def to_world(self, uv, w: float = 0.0) -> np.ndarray:
        """Local (u, v) plus offset w along N (w = -t is the bottom face)."""
        P0, U, V, N = self.frame()
        uv = np.asarray(uv, float)
        return P0 + uv[..., :1] * U + uv[..., 1:2] * V + w * N

    def dir_to_local(self, d3) -> np.ndarray:
        _, U, V, _ = self.frame()
        return np.array([np.dot(d3, U), np.dot(d3, V)])

    def to_dict(self):
        return {"cx": self.cx, "cy": self.cy, "zc": self.zc, "gx": self.gx, "gy": self.gy}

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: float(d[k]) for k in ("cx", "cy", "zc", "gx", "gy")})


def fit_plane(xy, z, cx, cy) -> tuple[Plane, float]:
    """Least-squares plane through points; returns plane and max |residual|."""
    xy = np.asarray(xy, float)
    z = np.asarray(z, float)
    A = np.column_stack([np.ones(len(xy)), xy[:, 0] - cx, xy[:, 1] - cy])
    sol, *_ = np.linalg.lstsq(A, z, rcond=None)
    res = float(np.max(np.abs(A @ sol - z))) if len(z) else 0.0
    return Plane(cx, cy, float(sol[0]), float(sol[1]), float(sol[2])), res


def plane_through_bottom_points(pts3, cx, cy, t) -> Plane:
    """Top-face plane whose BOTTOM face passes through 3 given points."""
    P = np.asarray(pts3, float)
    A = np.column_stack([np.ones(3), P[:, 0] - cx, P[:, 1] - cy])
    a, b, c = np.linalg.solve(A, P[:, 2])
    cosv = 1.0 / math.sqrt(1 + b * b + c * c)
    return Plane(cx, cy, float(a + t / cosv), float(b), float(c))
