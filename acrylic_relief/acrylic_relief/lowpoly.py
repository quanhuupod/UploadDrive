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


def _load_rgba(path: str, work: int = 360):
    """Resized image as (rgb composited on white, alpha) float arrays (any PNG/JPG mode)."""
    im = Image.open(path)
    im = im.convert("RGBA")              # palette / LA / RGB / 16-bit ... all become RGBA
    w, h = im.size
    k = work / max(w, h)
    im = im.resize((max(8, round(w * k)), max(8, round(h * k))), Image.LANCZOS)
    A = np.asarray(im, float)
    a = A[..., 3:] / 255.0
    rgb = A[..., :3] * a + 255.0 * (1 - a)
    return rgb, A[..., 3]


def _load(path: str, work: int = 360):
    rgb, _ = _load_rgba(path, work)
    return Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8))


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


def _triangulate_new(path: str, pieces: int = 30, size_mm: float = 150.0, seed: int = 0,
                     edge_weight: float = 0.8, min_angle: float = 22.0, merge_color: float = 0.0,
                     background: str = "auto"):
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

    bgm = _background_mask(*_load_rgba(path, max(w, h)), background)
    keep = [k_ for k_ in range(len(T)) if not (bgm.reshape(-1)[tri_of == k_].mean() > 0.5
                                              if (tri_of == k_).any() else False)]
    polys = [Polygon(V[T[k_]]) for k_ in keep]
    cols = [np.array(cols[k_], float) for k_ in keep]
    if merge_color > 0:
        polys, cols = _merge_similar(polys, cols, merge_color)
    return _to_output(polys, cols, size_mm, (w, h), crop=bgm.any())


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
    if kw.get("mode", "auto") == "auto":
        kw["mode"] = "facets" if looks_low_poly(path_img) else "triangulate"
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


# --------------------------------------------------------------------------
# background, output, facet mode
# --------------------------------------------------------------------------
def _background_mask(rgb: np.ndarray, alpha: np.ndarray, mode: str = "auto") -> np.ndarray:
    """True where there is no artwork (no acrylic plate).
    auto: transparent pixels if the image has transparency, else the near-white
    area connected to the image border. 'keep' = no background."""
    from scipy import ndimage as ndi
    h, w = alpha.shape
    if mode == "keep":
        return np.zeros((h, w), bool)
    if (alpha < 250).mean() > 0.01:
        return alpha < 128
    white = rgb.min(-1) > 235
    L, n = ndi.label(white)
    border = np.unique(np.r_[L[0], L[-1], L[:, 0], L[:, -1]])
    border = border[border > 0]
    m = np.isin(L, border)
    return m if m.mean() < 0.9 else np.zeros((h, w), bool)


def _to_output(polys, cols, size_mm, wh, crop=False):
    w, h = wh
    if crop and polys:
        b = np.array([pg.bounds for pg in polys])
        x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()
    else:
        x0, y0, x1, y1 = 0.0, 0.0, float(w), float(h)
    k = size_mm / max(x1 - x0, y1 - y0)
    W, H = (x1 - x0) * k, (y1 - y0) * k
    out = []
    for i, (pg, c) in enumerate(zip(polys, cols)):
        xy = (np.asarray(pg.exterior.coords)[:-1] - [x0, y0]) * k
        xy[:, 1] = H - xy[:, 1]                        # image y down -> y up
        out.append({"id": f"p{i + 1}", "points": np.round(xy, 4).tolist(),
                    "color": "#" + "".join(f"{int(v):02x}" for v in np.clip(np.round(c), 0, 255))})
    return W, H, out


def _facet_labels(rgb, alpha, flat_tol=3.0, min_px=40):
    """Label the flat-colour facets of an image that is already low-poly."""
    from scipy import ndimage as ndi
    g = np.zeros(alpha.shape)
    for ch in (rgb[..., 0], rgb[..., 1], rgb[..., 2], alpha):
        c = ndi.gaussian_filter(ch, 0.7)
        g = np.maximum(g, np.hypot(ndi.sobel(c, 1), ndi.sobel(c, 0)) / 8)
    flat = g < flat_tol
    L, n = ndi.label(flat)
    sizes = np.bincount(L.ravel(), minlength=n + 1)
    ok = sizes >= min_px
    ok[0] = False
    L[~ok[L]] = 0
    idx = ndi.distance_transform_edt(L == 0, return_distances=False, return_indices=True)
    return L[idx[0], idx[1]], float(flat.mean()), int(ok.sum())


def looks_low_poly(path: str) -> bool:
    rgb, alpha = _load_rgba(path, 400)
    bg = _background_mask(rgb, alpha)
    L, flat, n = _facet_labels(rgb, alpha, flat_tol=6.0)
    art = 1 - bg.mean()
    if not (flat > 0.85 and n >= 8 and n / max(art, 0.05) < 2000):
        return False
    # a photo's smooth shading also forms large connected "flat" regions, but
    # their colour drifts across the region; true facets are (nearly) uniform
    return _facet_spread(rgb, L, ~bg) < LOWPOLY_SPREAD_MAX


LOWPOLY_SPREAD_MAX = 14.0   # mean per-facet RGB std; flat art ~0-10, photos ~20+


def _facet_spread(rgb, L, mask) -> float:
    x = rgb[mask].reshape(-1, 3).astype(float)
    lab = L[mask].ravel()
    ids, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True)
    keep = cnt[inv] >= 20
    if not keep.any():
        return 0.0
    x, inv, cnt = x[keep], inv[keep], cnt
    tot = 0.0
    for c in range(3):
        s1 = np.bincount(inv, x[:, c], len(ids))
        s2 = np.bincount(inv, x[:, c] ** 2, len(ids))
        k = np.bincount(inv, minlength=len(ids))
        ok = k > 0
        var = np.zeros(len(ids))
        var[ok] = np.maximum(0.0, s2[ok] / k[ok] - (s1[ok] / k[ok]) ** 2)
        tot += float((np.sqrt(var) * k).sum())
    return tot / 3.0 / float(len(x))


def _facets(path, pieces=0, size_mm=150.0, background="auto", work=600, merge_same=True):
    from scipy import ndimage as ndi
    from scipy.spatial import cKDTree
    rgb, alpha = _load_rgba(path, work)
    h, w = alpha.shape
    L, _, _ = _facet_labels(rgb, alpha)
    bgm = _background_mask(rgb, alpha, background)
    # facet junctions: pixels whose 5x5 window holds >= 3 facets (>= 2 on the border)
    r = 2
    P = np.pad(L, r, mode="edge")
    st = np.sort(np.stack([P[r + dy:r + dy + h, r + dx:r + dx + w]
                           for dy in range(-r, r + 1) for dx in range(-r, r + 1)], -1), -1)
    distinct = 1 + (np.diff(st, axis=-1) != 0).sum(-1)
    B = np.zeros((h, w), bool)
    B[[0, -1], :] = True
    B[:, [0, -1]] = True
    J = (distinct >= 3) | (B & (distinct >= 2))
    JL, nj = ndi.label(J)
    C = np.array(ndi.center_of_mass(J, JL, range(1, nj + 1))).reshape(-1, 2)[:, ::-1]
    C = np.vstack([C, [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]])
    T_ = cKDTree(C)
    used = np.zeros(len(C), bool)
    V = []
    for i in range(len(C)):
        if not used[i]:
            nb = T_.query_ball_point(C[i], 6)
            used[nb] = True
            V.append(C[nb].mean(0))
    V = np.array(V)
    yy, xx = np.mgrid[0:h, 0:w]
    px = np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]
    flatL, flatB, flatRGB = L.ravel(), bgm.ravel(), rgb.reshape(-1, 3)
    fixed = lambda V: (V[:, 0] <= 0.5) | (V[:, 0] >= w - 1.5) | (V[:, 1] <= 0.5) | (V[:, 1] >= h - 1.5)  # noqa: E731

    def faces(V):
        tri = Delaunay(V)
        f = tri.find_simplex(px)
        res = []
        for t, simp in enumerate(tri.simplices):
            m = f == t
            if not m.any() or flatB[m].mean() > 0.5:
                continue
            ls, cs = np.unique(flatL[m], return_counts=True)
            res.append((simp, int(ls[cs.argmax()]), np.median(flatRGB[m], 0), int(m.sum())))
        return res

    F = faces(V)
    polys = [Polygon(V[s_]) for s_, _, _, _ in F]
    cols = [c for _, _, c, _ in F]
    labs = [l_ for _, l_, _, _ in F]
    if merge_same:   # two Delaunay triangles of one original quad facet -> one plate
        changed = True
        while changed:
            changed = False
            for i in range(len(polys)):
                for j in range(i + 1, len(polys)):
                    if labs[i] != labs[j] or polys[i].intersection(polys[j]).length < 1e-6:
                        continue
                    u = unary_union([polys[i], polys[j]]).simplify(1e-6)
                    if u.geom_type == "Polygon" and abs(u.convex_hull.area - u.area) <= 1e-6 * u.area:
                        ai, aj = polys[i].area, polys[j].area
                        cols[i] = (cols[i] * ai + cols[j] * aj) / (ai + aj)
                        polys[i] = u
                        del polys[j], cols[j], labs[j]
                        changed = True
                        break
                if changed:
                    break
    if pieces and len(polys) > pieces:
        polys, cols = _merge_to_count(polys, cols, pieces)
    return _to_output(polys, cols, size_mm, (w, h), crop=bgm.any())


def _merge_to_count(polys, cols, target):
    """Merge neighbouring plates with the closest colours (weighted by size so
    slivers go first) until about `target` plates remain. Convex unions are
    preferred; when none is left, simple (hole-free) concave unions are allowed."""
    polys, cols = list(polys), [np.asarray(c, float) for c in cols]
    convex_only = True
    while len(polys) > target:
        best = None
        tot = sum(p.area for p in polys) / len(polys)
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                if polys[i].distance(polys[j]) > 1e-6 or polys[i].intersection(polys[j]).length < 1e-6:
                    continue
                score = float(np.linalg.norm(cols[i] - cols[j])) * min(polys[i].area, polys[j].area) / tot
                if best is not None and score >= best[0]:
                    continue
                u = unary_union([polys[i], polys[j]]).simplify(1e-6)
                if u.geom_type != "Polygon" or len(u.interiors):
                    continue
                if convex_only and abs(u.convex_hull.area - u.area) > 1e-6 * u.area:
                    continue
                best = (score, i, j, u)
        if best is None:
            if convex_only:
                convex_only = False
                continue
            break
        _, i, j, u = best
        ai, aj = polys[i].area, polys[j].area
        cols[i] = (cols[i] * ai + cols[j] * aj) / (ai + aj)
        polys[i] = u
        del polys[j], cols[j]
    return polys, cols


def image_to_polygons(path: str, pieces: int = 30, size_mm: float = 150.0, seed: int = 0,
                      edge_weight: float = 0.8, min_angle: float = 22.0, merge_color: float = 0.0,
                      mode: str = "auto", background: str = "auto"):
    """mode 'facets': keep the facets of an image that is already low-poly;
    'triangulate': build a new triangulation; 'auto': facets if the image looks
    low-poly. For 'facets', pieces <= 0 keeps every facet, otherwise the
    triangulation is simplified to about that many faces."""
    if mode == "auto":
        mode = "facets" if looks_low_poly(path) else "triangulate"
    if mode == "facets":
        W, H, polys = _facets(path, pieces=pieces, size_mm=size_mm, background=background)
        if merge_color > 0:
            P = [Polygon(p["points"]) for p in polys]
            C = [np.array([int(p["color"][i:i + 2], 16) for i in (1, 3, 5)], float) for p in polys]
            P, C = _merge_similar(P, C, merge_color)
            polys = [{"id": f"p{i + 1}", "points": np.round(np.asarray(g.exterior.coords)[:-1], 4).tolist(),
                      "color": "#" + "".join(f"{int(v):02x}" for v in np.clip(np.round(c), 0, 255))}
                     for i, (g, c) in enumerate(zip(P, C))]
        return W, H, polys
    if pieces < 2:
        pieces = 30      # 0 means "keep all", which only exists for facets: use the default count
    return _triangulate_new(path, pieces, size_mm, seed, edge_weight, min_angle, merge_color, background)


def piece_size_report(polys) -> dict:
    """Plain geometry facts used by the GUI to warn about plates too small for 3 pins."""
    a = np.array([Polygon(p["points"]).area for p in polys]) if polys else np.zeros(1)
    return {"count": len(polys), "area_min_mm2": round(float(a.min()), 1),
            "area_median_mm2": round(float(np.median(a)), 1)}
