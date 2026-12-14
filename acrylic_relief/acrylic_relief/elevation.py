"""A1 - artistic elevation (target heights before manufacturing constraints).

Heights are assigned to the VERTICES of the low-poly mesh, then each polygon
gets the best-fit plane through its vertex heights. Because neighbouring
polygons share vertices, the targets form a continuous faceted (polyhedral)
relief: tilts vary naturally from piece to piece and neighbouring top faces
meet at the same height along shared edges (minimum visible steps).

Sources that can be mixed (see docs for comparison):
  * procedural dome (subject bulges toward the viewer),
  * colour luminance (lighter = nearer, mimics highlights),
  * external depth map PNG (e.g. produced offline by a monocular depth model;
    check that model's licence before commercial use),
  * seeded per-vertex jitter (crystal / faceted look).
"""
from __future__ import annotations

import math

import numpy as np

from .config import ElevationConfig
from .inputs import InPoly, luminance


def vkey(v, q=1e-3):
    return (round(float(v[0]) / q), round(float(v[1]) / q))


def _sample_depth(path: str, W: float, H: float, pts: np.ndarray) -> np.ndarray:
    from PIL import Image

    img = np.asarray(Image.open(path).convert("L"), float) / 255.0
    h, w = img.shape
    u = np.clip(pts[:, 0] / W * (w - 1), 0, w - 1)
    v = np.clip((1 - pts[:, 1] / H) * (h - 1), 0, h - 1)
    x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    fx, fy = u - x0, v - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy)
            + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)


def vertex_heights(polys: list[InPoly], W: float, H: float, ec: ElevationConfig) -> dict:
    keys, coords, lums = {}, [], []
    for p in polys:
        L = luminance(p.color)
        for v in p.pts:
            k = vkey(v)
            if k not in keys:
                keys[k] = len(coords)
                coords.append(v)
                lums.append([])
            lums[keys[k]].append(L)
    P = np.array(coords)
    n = len(P)
    if ec.method == "flat":
        z = np.full(n, 0.5 * (ec.top_min + ec.top_max))
        return {k: float(z[i]) for k, i in keys.items()}

    c = np.array(ec.dome_center if ec.dome_center else [W / 2, H / 2])
    R = ec.dome_radius or 0.75 * max(W, H)
    r = np.linalg.norm(P - c, axis=1) / R
    dome = np.sqrt(np.clip(1 - r * r, 0, None))
    lum = np.array([np.mean(x) for x in lums])
    raw = np.zeros(n)
    if ec.method in ("procedural", "luminance"):
        raw += ec.w_luminance * lum
    if ec.method == "procedural":
        raw += ec.w_dome * dome
    if ec.method == "depth_map":
        if not ec.depth_map:
            raise ValueError("depth_map method needs elevation.depth_map path")
        raw += ec.w_depth * _sample_depth(ec.depth_map, W, H, P) + ec.w_luminance * lum
    # deterministic jitter: order vertices by key so results do not depend on input order
    rng = np.random.default_rng(ec.seed)
    order = sorted(keys, key=lambda k: (k[0], k[1]))
    jit = np.empty(n)
    vals = rng.uniform(-1, 1, n)
    for i, k in enumerate(order):
        jit[keys[k]] = vals[i]
    span = raw.max() - raw.min()
    rawn = (raw - raw.min()) / span if span > 1e-12 else np.full(n, 0.5)
    rawn = rawn + ec.jitter * jit
    rawn = (rawn - rawn.min()) / max(rawn.max() - rawn.min(), 1e-12)
    z = ec.top_min + rawn * (ec.top_max - ec.top_min)
    return {k: float(z[i]) for k, i in keys.items()}


def polygon_targets(pts: np.ndarray, vh: dict) -> np.ndarray:
    return np.array([vh[vkey(v)] for v in pts])


def clamp_tilt(gx: float, gy: float, tilt_max_deg: float) -> tuple[float, float]:
    s = math.hypot(gx, gy)
    smax = math.tan(math.radians(tilt_max_deg))
    if s > smax:
        return gx * smax / s, gy * smax / s
    return gx, gy
