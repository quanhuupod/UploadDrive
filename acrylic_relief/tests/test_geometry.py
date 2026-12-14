"""A2/A3: planarity, isometric unfold, frames, offsets."""
import itertools
import math

import numpy as np
import pytest
from shapely.geometry import Polygon

from acrylic_relief.geometry import Plane, ellipse_points, offset_polygon_edges, plane_through_bottom_points

rng = np.random.default_rng(0)


def random_plane():
    s = math.tan(math.radians(rng.uniform(0, 30)))
    a = rng.uniform(0, 2 * math.pi)
    return Plane(rng.uniform(0, 150), rng.uniform(0, 150), rng.uniform(5, 30), s * math.cos(a), s * math.sin(a))


@pytest.mark.parametrize("k", range(20))
def test_frame_orthonormal_and_isometric(k):
    pl = random_plane()
    P0, U, V, N = pl.frame()
    M = np.column_stack([U, V, N])
    assert np.allclose(M.T @ M, np.eye(3), atol=1e-12)
    assert np.linalg.det(M) > 0  # right-handed: cut file is not mirrored
    xy = rng.uniform(0, 150, (8, 2))
    P = pl.lift(xy)
    uv = pl.to_local(P)
    for i, j in itertools.combinations(range(8), 2):
        assert abs(np.linalg.norm(P[i] - P[j]) - np.linalg.norm(uv[i] - uv[j])) < 1e-9
    assert np.allclose(pl.to_world(uv), P, atol=1e-9)


@pytest.mark.parametrize("k", range(10))
def test_euler_angles_reconstruct_rotation(k):
    pl = random_plane()
    rx, ry, rz = (math.radians(a) for a in pl.rotation_xyz_deg())
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    assert np.allclose(Rz @ Ry @ Rx, pl.rotation_matrix(), atol=1e-9)


def test_unfolded_is_larger_than_projection_along_slope():
    pl = Plane(0, 0, 10, math.tan(math.radians(20)), 0)
    sq = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], float)
    uv = pl.to_local(pl.lift(sq))
    w = np.ptp(uv[:, 0])
    assert abs(w - 10 / math.cos(math.radians(20))) < 1e-9   # slope direction grows by 1/cos
    assert abs(np.ptp(uv[:, 1]) - 10) < 1e-9


def test_plane_through_bottom_points():
    pl = random_plane()
    t = 3.0
    xy = np.array([[10, 10], [60, 20], [30, 70]], float)
    pts = np.column_stack([xy, pl.bottom_z(xy[:, 0], xy[:, 1], t)])
    pl2 = plane_through_bottom_points(pts, pl.cx, pl.cy, t)
    assert abs(pl2.zc - pl.zc) < 1e-9 and abs(pl2.gx - pl.gx) < 1e-12


def test_edge_offsets_distance():
    sq = np.array([[0, 0], [20, 0], [20, 20], [0, 20]], float)
    out = offset_polygon_edges(sq, [-1, -2, 0, 0.5])
    P = Polygon(out)
    assert abs(P.bounds[1] - 1) < 1e-9 and abs(P.bounds[2] - 18) < 1e-9
    assert abs(P.bounds[3] - 20) < 1e-9 and abs(P.bounds[0] + 0.5) < 1e-9


def test_circumscribed_ellipse_contains_true_ellipse():
    pts = ellipse_points((0, 0), 3, 2, 0.3, 32, circumscribed=True)
    true = ellipse_points((0, 0), 3, 2, 0.3, 720)
    assert Polygon(pts).buffer(1e-9).contains(Polygon(true))
