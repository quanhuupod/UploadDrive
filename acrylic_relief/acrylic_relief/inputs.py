"""Input: a 2D low-poly image as polygons + colours.

JSON format (units mm unless "scale" given):
{
  "canvas": {"width": 150, "height": 150},
  "y_down": false,                # true if coordinates come from an image (y grows downward)
  "scale": 1.0,                   # multiply coordinates by this to get mm
  "polygons": [{"id": "a", "points": [[x, y], ...], "color": "#rrggbb"}, ...]
}
A minimal SVG importer (<polygon points=.. fill=..>) is also provided.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

import numpy as np
from shapely.geometry import Polygon

from .geometry import dedupe_closed, ensure_ccw, remove_collinear


@dataclass
class InPoly:
    id: str
    pts: np.ndarray
    color: str
    target: dict | None = None   # optional {"z": top height at centroid, "tilt_deg":, "azimuth_deg": uphill dir}


def _norm_color(c: str) -> str:
    c = c.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", c):
        c = "#" + "".join(ch * 2 for ch in c[1:])
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        raise ValueError(f"bad colour {c!r}")
    return c.lower()


def load_polygons(path: str):
    if path.lower().endswith(".svg"):
        return load_svg(path)
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    W = float(d["canvas"]["width"])
    H = float(d["canvas"]["height"])
    k = float(d.get("scale", 1.0))
    ydown = bool(d.get("y_down", False))
    polys = []
    for i, p in enumerate(d["polygons"]):
        pts = np.asarray(p["points"], float) * k
        if ydown:
            pts[:, 1] = H * k - pts[:, 1]
        polys.append(InPoly(str(p.get("id", i)), pts, _norm_color(p.get("color", "#808080")), p.get("target")))
    return W * k, H * k, clean(polys)


def load_svg(path: str):
    txt = open(path, encoding="utf-8").read()
    m = re.search(r'viewBox="([\d.\-\s,]+)"', txt)
    if not m:
        raise ValueError("SVG needs a viewBox")
    _, _, W, H = [float(v) for v in re.split(r"[\s,]+", m.group(1).strip())]
    polys = []
    for i, el in enumerate(re.finditer(r"<polygon\b([^>]*)>", txt)):
        a = el.group(1)
        pm = re.search(r'points="([^"]+)"', a)
        fm = re.search(r'fill="([^"]+)"', a)
        nums = [float(v) for v in re.split(r"[\s,]+", pm.group(1).strip())]
        pts = np.array(nums).reshape(-1, 2)
        pts[:, 1] = H - pts[:, 1]
        polys.append(InPoly(f"svg{i}", pts, _norm_color(fm.group(1) if fm else "#808080")))
    return W, H, clean(polys)


def clean(polys: list[InPoly]) -> list[InPoly]:
    out = []
    for p in polys:
        pts = remove_collinear(dedupe_closed(p.pts, 1e-6))
        if len(pts) < 3:
            continue
        pts = ensure_ccw(pts)
        if not Polygon(pts).is_valid:
            raise ValueError(f"polygon {p.id} is self-intersecting")
        out.append(InPoly(p.id, pts, p.color, p.target))
    return out


def snap_shared_vertices(polys: list[InPoly], tol: float = 0.05) -> None:
    """Make coincident vertices bit-identical so adjacency is exact."""
    allp = np.vstack([p.pts for p in polys])
    keys = {}
    for v in allp:
        k = (round(v[0] / tol), round(v[1] / tol))
        keys.setdefault(k, v)
    for p in polys:
        for i, v in enumerate(p.pts):
            p.pts[i] = keys[(round(v[0] / tol), round(v[1] / tol))]


def luminance(hexcol: str) -> float:
    r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def color_dist(a: str, b: str) -> float:
    ca = np.array([int(a[i:i + 2], 16) for i in (1, 3, 5)], float)
    cb = np.array([int(b[i:i + 2], 16) for i in (1, 3, 5)], float)
    return float(np.linalg.norm(ca - cb))
