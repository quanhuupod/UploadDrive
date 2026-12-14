"""Debug renders (PNG) of the assembled model from the same Design."""
from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

from .model import Design  # noqa: E402


def _faces(des: Design, p):
    T = des.top_vertices3d(p)
    B = des.bottom_vertices3d(p)
    f = [T, B[::-1]]
    for i in range(len(T)):
        j = (i + 1) % len(T)
        f.append(np.array([T[i], T[j], B[j], B[i]]))
    return f


def _shade(hexcol, normal, light=np.array([-0.4, 0.5, 0.77])):
    c = np.array([int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    k = 0.55 + 0.45 * max(0.0, float(np.dot(normal, light / np.linalg.norm(light))))
    return tuple(np.clip(c * k, 0, 1))


def render_views(des: Design, folder: str):
    W, H = des.cfg.canvas_w, des.cfg.canvas_h
    fig = plt.figure(figsize=(16, 5.6))
    # 1. original art polygons
    ax = fig.add_subplot(1, 3, 1)
    for p in des.pieces.values():
        P = Polygon(p.design_poly)
        ax.fill(*P.exterior.xy, color=p.color, ec="#000", lw=0.3)
    ax.set_title("input low-poly (after merge/split)")
    ax.set_aspect("equal")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    # 2. front view of manufactured top faces (seams visible)
    ax = fig.add_subplot(1, 3, 2)
    ax.add_patch(plt.Rectangle((0, 0), W, H, color="#222"))
    for p in des.pieces.values():
        P = Polygon(des.top_poly(p))
        ax.fill(*P.exterior.xy, color=_shade(p.color, p.plane.normal), lw=0)
    for q in des.pins.values():
        ax.plot(q.x, q.y, ".", ms=2, color="#ddd")
    ax.set_title("front view of plates (shaded by tilt)")
    ax.set_aspect("equal")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    # 3. oblique 3D
    ax = fig.add_subplot(1, 3, 3, projection="3d")
    polys, cols = [], []
    for p in des.pieces.values():
        for f in _faces(des, p):
            polys.append(f)
            cols.append(_shade(p.color, p.plane.normal))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=(0, 0, 0, 0.25), linewidths=0.2))
    bz = 0.0
    ax.add_collection3d(Poly3DCollection([[(0, 0, bz), (W, 0, bz), (W, H, bz), (0, H, bz)]],
                                         facecolors=(0.75, 0.85, 0.9, 0.4)))
    for q in des.pins.values():
        ax.plot([q.x, q.x], [q.y, q.y], [0, des.pin_top(q)], color="#888", lw=0.8)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_zlim(0, max(40, des.cfg.h_max))
    ax.set_box_aspect((W, H, max(40, des.cfg.h_max) * 1.0))
    ax.view_init(elev=28, azim=-62)
    ax.set_title("oblique 3D")
    fig.tight_layout()
    fig.savefig(os.path.join(folder, "preview.png"), dpi=110)
    plt.close(fig)
