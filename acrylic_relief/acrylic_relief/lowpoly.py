"""Raster image (PNG / JPG) -> low-poly polygon input (the JSON format of inputs.py).

    python -m acrylic_relief lowpoly photo.png --pieces 30 --out data/photo.json [--size 150]

Pre-processing only: it produces the same polygon JSON a designer would draw,
and the normal build pipeline (pins, tolerances, checks, gates) then runs on it
unchanged. Nothing here is physical data.

Method (deterministic for a given seed):
1. The image is resized to a working grid, a light blur removes noise and the
   gradient magnitude (Sobel) marks colour / contour edges.
2. Vertices: the 4 canvas corners, evenly spaced border points and interior
   points chosen greedily from edge-weighted random candidates with a minimum
   spacing d_min (Poisson-disk style), so triangles stay fat enough to carry
   three pins. d_min is derived from the requested piece count:
   a Delaunay triangulation of n points with b on the hull has 2n - b - 2
   triangles, hence the interior count for a target number of pieces.
3. Delaunay triangulation (scipy). Slivers (min angle below ``min_angle``)
   are removed by dropping the offending interior vertex and re-triangulating.
4. Colour of each triangle = median colour of the pixels it covers.
5. Optional merge of neighbouring triangles whose colours are within
   ``merge_color`` (RGB distance) when the union is still a convex polygon.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np
from PIL import Image, ImageFilter
from scipy.spatial import Delaunay
from shapely.geometry import Polygon
from shapely.ops import unary_union


def _load(path: str, work: int = 360):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    im = im.convert("RGB")
    w, h = im.size
    k = work / max(w, h)
    im = im.resize((max(8, round(w * k)), max(8, round(h * k))), Image.LANCZOS)
    return im


def _edges(im: Image.Image) -> np.ndarray:
    g = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.2)), float)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    e = np.hypot(gx, gy)
    return e / (e.max() + 1e-9)


def _min_angle(P: np.ndarray) -> float:
    a = []
    for i in range(3):
        u, v = P[(i + 1) % 3] - P[i], P[(i + 2) % 3] - P[i]
        c = float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12))
        a.append(math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return min(a)


def image_to_polygons(path: str, pieces: int = 30, size_mm: float = 150.0, seed: int = 0,
                      edge_weight: float = 0.8, min_angle: float = 22.0, merge_color: float = 0.0):
    """Return (W_mm, H_mm, polygons) with polygons = [{"id", "points", "color"}] (y up, mm)."""
    if pieces < 2:
        raise ValueError("pieces must be >= 2")
    im = _load(path)
    w, h = im.size
    rgb = np.asarray(im, float)
    E = _edges(im)
    rng = np.random.default_rng(seed)

    # target vertex count from the triangle count 2n - b - 2 (b = hull points)
    area = w * h
    tri_area = area / pieces
    d_min = 0.9 * math.sqrt(4 * tri_area / math.sqrt(3))         # side of an equilateral of that area
    per = 2 * (w + h)
    nb = max(4, int(round(per / d_min)))
    n_int = max(0, int(round((pieces + nb + 2) / 2)) - nb)

    def border(nb):
        t = np.linspace(0, per, nb, endpoint=False)
        pts = []
        for s in t:
            if s < w:
                pts.append((s, 0))
            elif s < w + h:
                pts.append((w, s - w))
            elif s < 2 * w + h:
                pts.append((w - (s - w - h), h))
            else:
                pts.append((0, h - (s - 2 * w - h)))
        return pts

    B = np.array(border(nb) + [(0, 0), (w, 0), (w, h), (0, h)], float)
    B = np.unique(np.round(B, 6), axis=0)

    # interior: edge-weighted candidates, greedy minimum spacing
    nc = 40 * max(n_int, 1)
    cx = rng.uniform(0, w, nc)
    cy = rng.uniform(0, h, nc)
    ev = E[np.clip(cy.astype(int), 0, h - 1), np.clip(cx.astype(int), 0, w - 1)]
    score = edge_weight * ev + (1 - edge_weight) * rng.uniform(0, 1, nc)
    order = np.argsort(-score)
    chosen = []
    pts_all = list(B)
    spacing = d_min * 0.85
    margin = d_min * 0.45
    for i in order:
        if len(chosen) >= n_int:
            break
        p = np.array([cx[i], cy[i]])
        if p[0] < margin or p[0] > w - margin or p[1] < margin or p[1] > h - margin:
            continue
        if min(np.hypot(*(np.array(pts_all) - p).T)) < spacing:
            continue
        chosen.append(p)
        pts_all.append(p)
    V = np.vstack([B] + ([np.array(chosen)] if chosen else []))
    nB = len(B)

    # Delaunay + sliver removal (drop the worst interior vertex, repeat)
    for _ in range(200):
        T = Delaunay(V).simplices
        bad = [t for t in T if _min_angle(V[t]) < min_angle]
        if not bad:
            break
        cand = [i for t in bad for i in t if i >= nB]
        if not cand:
            break
        vals, cnt = np.unique(cand, return_counts=True)
        drop = int(vals[np.argmax(cnt)])
        V = np.delete(V, drop, axis=0)
    T = Delaunay(V).simplices

    # colour per triangle = median of covered pixels
    yy, xx = np.mgrid[0:h, 0:w]
    px = np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]
    tri_of = Delaunay(V).find_simplex(px)
    cols = []
    for k, t in enumerate(T):
        m = tri_of == k
        c = np.median(rgb.reshape(-1, 3)[m], axis=0) if m.any() else \
            rgb[int(np.clip(V[t, 1].mean(), 0, h - 1)), int(np.clip(V[t, 0].mean(), 0, w - 1))]
        cols.append(np.clip(np.round(c), 0, 255).astype(int))

    polys = [Polygon(V[t]) for t in T]
    cols = [np.array(c, float) for c in cols]
    if merge_color > 0:
        polys, cols = _merge_similar(polys, cols, merge_color)

    k = size_mm / max(w, h)
    W, H = w * k, h * k
    out = []
    for i, (pg, c) in enumerate(zip(polys, cols)):
        xy = np.asarray(pg.exterior.coords)[:-1] * k
        xy[:, 1] = H - xy[:, 1]                        # image y down -> y up
        out.append({"id": f"p{i + 1}", "points": np.round(xy, 4).tolist(),
                    "color": "#" + "".join(f"{int(v):02x}" for v in np.clip(np.round(c), 0, 255))})
    return W, H, out


def _merge_similar(polys, cols, tol):
    """Greedy merge of adjacent faces with close colour while the union stays convex."""
    polys, cols = list(polys), list(cols)
    changed = True
    while changed:
        changed = False
        best = None
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                if polys[i].intersection(polys[j]).length < 1e-6:
                    continue
                d = float(np.linalg.norm(cols[i] - cols[j]))
                if d > tol:
                    continue
                u = unary_union([polys[i], polys[j]]).simplify(1e-6)
                if u.geom_type != "Polygon" or abs(u.convex_hull.area - u.area) > 1e-6 * u.area:
                    continue
                if best is None or d < best[0]:
                    best = (d, i, j, u)
        if best:
            _, i, j, u = best
            a_i, a_j = polys[i].area, polys[j].area
            cols[i] = (cols[i] * a_i + cols[j] * a_j) / (a_i + a_j)
            polys[i] = u
            del polys[j], cols[j]
            changed = True
    return polys, cols


def write_json(path_img: str, out_json: str, **kw) -> dict:
    W, H, polys = image_to_polygons(path_img, **kw)
    d = {"canvas": {"width": round(W, 4), "height": round(H, 4)},
         "source": {"image": os.path.basename(path_img), "method": "acrylic_relief.lowpoly",
                    "params": {k: v for k, v in kw.items()}},
         "polygons": polys}
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    return d


def to_svg(d: dict) -> str:
    W, H = d["canvas"]["width"], d["canvas"]["height"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:g} {H:g}" width="{W:g}mm" height="{H:g}mm">']
    for p in d["polygons"]:
        pts = " ".join(f"{x:.3f},{H - y:.3f}" for x, y in p["points"])
        s.append(f'<polygon points="{pts}" fill="{p["color"]}" stroke="#ffffff" stroke-width="0.4"/>')
    s.append("</svg>")
    return "\n".join(s)
