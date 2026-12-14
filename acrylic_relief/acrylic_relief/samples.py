"""Synthetic low-poly test inputs (stand-ins for the future image->low-poly
module). Each is a 150 x 150 mm canvas with 20-30 polygons that share
vertices exactly, like a real low-poly mesh."""
from __future__ import annotations

import json

import numpy as np
from scipy.spatial import Delaunay, Voronoi
from shapely.geometry import Polygon, box


def _hex(c):
    c = np.clip(np.asarray(c), 0, 255).astype(int)
    return "#%02x%02x%02x" % tuple(c)


def _lloyd_voronoi(n, W, H, seed, iters=6):
    rng = np.random.default_rng(seed)
    pts = rng.uniform([8, 8], [W - 8, H - 8], (n, 2))
    B = box(0, 0, W, H)
    for _ in range(iters + 1):
        mir = [pts, pts * [-1, 1], pts * [1, -1], np.c_[2 * W - pts[:, 0], pts[:, 1]], np.c_[pts[:, 0], 2 * H - pts[:, 1]]]
        vor = Voronoi(np.vstack(mir))
        cells = []
        for i in range(n):
            reg = vor.regions[vor.point_region[i]]
            poly = Polygon(vor.vertices[reg]).intersection(B)
            cells.append(np.array(poly.exterior.coords)[:-1])
        pts = np.array([Polygon(c).centroid.coords[0] for c in cells])
    return cells


def portrait(seed=3):
    W = H = 150.0
    cells = _lloyd_voronoi(24, W, H, seed)
    out = []
    for i, c in enumerate(cells):
        x, y = Polygon(c).centroid.coords[0]
        face = ((x - 75) / 34) ** 2 + ((y - 78) / 44) ** 2
        hair = ((x - 75) / 48) ** 2 + ((y - 95) / 50) ** 2
        if y < 30:
            col = [40, 60, 120] if x < 75 else [55, 75, 140]           # shirt
        elif face < 1:
            col = [235, 190, 160] if x > 70 else [200, 155, 130]          # skin light / shadow
        elif hair < 1:
            col = [70, 45, 30]                                            # hair
        else:
            col = [200, 60, 150] if x > 75 else [120, 60, 190]            # background
        out.append({"id": f"v{i}", "points": np.round(c, 4).tolist(), "color": _hex(col)})
    return {"name": "portrait_voronoi", "canvas": {"width": W, "height": H}, "polygons": out}


def cat(seed=11):
    W = H = 150.0
    rng = np.random.default_rng(seed)
    border = [[0, 0], [W, 0], [W, H], [0, H], [50, 0], [100, 0], [0, 50], [0, 100], [W, 50], [W, 100],
              [50, H], [100, H]]
    inner = [[75, 70], [50, 95], [100, 95], [40, 125], [110, 125], [75, 40], [35, 55], [115, 55],
             [75, 108], [60, 70], [90, 70]]
    P = np.vstack([border, inner]).astype(float)
    P[len(border):] += rng.uniform(-3, 3, (len(inner), 2))
    tri = Delaunay(P)
    out = []
    for i, s in enumerate(tri.simplices):
        c = P[s]
        x, y = c.mean(0)
        head = ((x - 75) / 38) ** 2 + ((y - 85) / 34) ** 2 < 1
        ear = (y > 108 and abs(x - 75) > 18 and abs(x - 75) < 45)
        if head or ear:
            col = [235, 140, 50] if (x + y) % 20 < 10 else [210, 120, 40]
        elif y < 45:
            col = [240, 240, 235]
        else:
            col = [40, 140, 150] if x < 75 else [30, 120, 135]
        out.append({"id": f"t{i}", "points": np.round(c, 4).tolist(), "color": _hex(col)})
    return {"name": "cat_triangles", "canvas": {"width": W, "height": H}, "polygons": out}


def geometric(seed=5):
    """5 x 5 jittered quads: non-coplanar vertex heights exercise A2."""
    W = H = 150.0
    rng = np.random.default_rng(seed)
    n = 5
    g = np.zeros((n + 1, n + 1, 2))
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = W * i / n, H * j / n
            if 0 < i < n:
                x += rng.uniform(-5, 5)
            if 0 < j < n:
                y += rng.uniform(-5, 5)
            g[i, j] = [x, y]
    out = []
    pal = ["#1d3557", "#457b9d", "#a8dadc", "#f1faee", "#e63946"]
    for i in range(n):
        for j in range(n):
            q = [g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]]
            out.append({"id": f"q{i}{j}", "points": np.round(q, 4).tolist(), "color": pal[(i + 2 * j) % 5]})
    return {"name": "geometric_quads", "canvas": {"width": W, "height": H}, "polygons": out}


def slivers():
    """Stress case: thin/small polygons that must be merged."""
    d = geometric(9)
    polys = d["polygons"]
    # split two quads into thin slivers along one side
    for k in (6, 18):
        q = np.array(polys[k]["points"])
        a, b, c, e = q
        m1 = a + (e - a) * 0.15
        m2 = b + (c - b) * 0.15
        polys[k]["points"] = np.round([m1, m2, c, e], 4).tolist()
        polys.append({"id": polys[k]["id"] + "s", "points": np.round([a, b, m2, m1], 4).tolist(),
                      "color": "#ffbe0b"})
    d["name"] = "slivers"
    return d


def calibration():
    """Physical test coupon: three 44 x 44 plates at 0, 12 and 24 deg tilt on a
    150 x 60 base, separated by background strips. Print the pins, cut the
    plates and check fit/seat height BEFORE cutting a full picture."""
    W, H = 150.0, 60.0
    polys = []
    xs = [4, 53, 102]
    for k, (x0, tilt) in enumerate(zip(xs, (0, 12, 24))):
        sq = [[x0, 8], [x0 + 44, 8], [x0 + 44, 52], [x0, 52]]
        polys.append({"id": f"tilt{tilt}", "points": sq, "color": ["#2a9d8f", "#e9c46a", "#e76f51"][k],
                      "target": {"z": 16.0, "tilt_deg": tilt, "azimuth_deg": 90}})
    return {"name": "calibration", "canvas": {"width": W, "height": H}, "polygons": polys}


ALL = {"portrait_voronoi": portrait, "cat_triangles": cat, "geometric_quads": geometric, "slivers": slivers,
       "calibration": calibration}


def write_all(folder: str):
    import os

    os.makedirs(folder, exist_ok=True)
    paths = []
    for name, fn in ALL.items():
        d = fn()
        p = os.path.join(folder, f"{name}.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        paths.append(p)
    return paths
