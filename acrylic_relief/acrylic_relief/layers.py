"""Layered (stacked / shingle) mode.

The reference product stacks flat acrylic plates on several height levels:
large background plates low, detail plates higher, and every lower plate runs
on UNDER its higher neighbours, so the joint between two different layers is
covered (no visible seam) and only plates of the SAME layer meet edge to edge.
The pins of upper plates pass through clearance holes of the plates below.

This module only decides geometry intent; the existing machinery does the
rest unchanged: solve_seats snaps every plate to standard pin seats, the exact
solid checker verifies clearances (including the worst-case tolerance
closures), the fix loop adds clearance holes / trims overlaps, assembly.py
derives the bottom-up order from the obstruction graph.

Layer assignment (cfg.layer_method):
  height - quantiles of the art height (the same dome / luminance / depth-map
           relief the single-layer mode uses), so "nearer" art goes higher;
  input  - the polygon's own "layer" field when given, else height.
Then neighbours that share an edge are pushed to different layers when
possible (a same-layer joint needs a seam, a different-layer joint does not).
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from .geometry import Plane


def max_rise(cfg) -> float:
    """Max height change of a plate's top face across the plate (both sides of
    its level), so that neighbouring layers keep >= layer_gap nominally (the
    exact checker still verifies residual gap + worst-case closure per pair)."""
    if cfg.layer_max_rise is not None:
        return float(cfg.layer_max_rise)
    return max(0.0, cfg.layer_pitch - cfg.acrylic_t - max(cfg.layer_gap, cfg.gap_min))


def level_z(cfg, layer: int) -> float:
    """Top-face height at the plate centroid for a layer (1 = bottom)."""
    return cfg.h_min + 1.0 + cfg.acrylic_t + max_rise(cfg) / 2 + (layer - 1) * cfg.layer_pitch


def required_h_max(cfg) -> float:
    return level_z(cfg, cfg.layers) + max_rise(cfg) / 2 + 1.0


def _shared(a: np.ndarray, b: np.ndarray) -> float:
    return Polygon(a).boundary.intersection(Polygon(b).boundary).length


def assign_layers(items: list[dict], cfg, explicit: dict | None = None) -> list[int]:
    """Layer per item (1..cfg.layers). `explicit` maps item index -> layer."""
    n, N = len(items), int(cfg.layers)
    explicit = explicit or {}
    z = np.array([float(it["plane"].zc) for it in items])
    order = np.argsort(np.argsort(z, kind="stable"), kind="stable")   # rank 0..n-1
    lay = [int(min(N, 1 + (order[i] * N) // max(n, 1))) for i in range(n)]
    for i, L in explicit.items():
        lay[i] = int(min(N, max(1, L)))
    # neighbours sharing an edge -> different layers where possible
    nb = {i: [] for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            if _shared(items[i]["pts"], items[j]["pts"]) > 0.5:
                nb[i].append(j)
                nb[j].append(i)
    for _ in range(4 * N):
        changed = False
        for i in range(n):
            if i in explicit:
                continue
            same = [j for j in nb[i] if lay[j] == lay[i]]
            if not same:
                continue
            used = {lay[j] for j in nb[i]}
            # nearest free layer to the current one, preferring the art direction
            cand = sorted((L for L in range(1, N + 1) if L not in used),
                          key=lambda L: (abs(L - lay[i]), -L if z[i] >= np.median(z) else L))
            if cand and (z[i] >= max(z[j] for j in same) or all(j in explicit for j in same)):
                lay[i] = cand[0]
                changed = True
        if not changed:
            break
    return lay


def layered_plane(pts: np.ndarray, art: Plane, layer: int, cfg) -> Plane:
    """Plane at the layer level with the art tilt direction, the tilt limited so
    the top face stays within +-max_rise/2 of the level over the whole plate
    (including the overlap extension)."""
    P = Polygon(pts)
    c = P.centroid
    cx, cy = float(c.x), float(c.y)
    R = float(np.max(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy))) + cfg.layer_overlap
    smax = (max_rise(cfg) / 2) / max(R, 1e-6)
    s = math.hypot(art.gx, art.gy)
    k = 1.0 if s <= smax or s == 0 else smax / s
    smax_deg = math.radians(cfg.tilt_max_deg)
    if s * k > math.tan(smax_deg):
        k = math.tan(smax_deg) / s
    return Plane(cx, cy, level_z(cfg, layer), art.gx * k, art.gy * k)


def edge_offset(cfg, my_layer: int, nb_layer: int | None, spread: float) -> float:
    """Nominal top-edge offset (+ outward) of one design edge in layered mode."""
    if nb_layer is None:                  # canvas border
        return -spread
    if nb_layer > my_layer:               # neighbour is higher: run on under it
        return +cfg.layer_overlap
    if nb_layer < my_layer:               # neighbour runs under us: no seam needed
        return 0.0
    return -(cfg.seam / 2 + spread)       # same layer: butt joint with seam
