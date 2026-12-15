"""Input: a 2D low-poly image as polygons + colours.

JSON format (units mm unless "scale" given):
{
  "canvas": {"width": 150, "height": 150},
  "y_down": false,                # true if coordinates come from an image (y grows downward)
  "scale": 1.0,                   # multiply coordinates by this to get mm
  "polygons": [{"id": "a", "points": [[x, y], ...], "color": "#rrggbb"}, ...]
}
An SVG importer (load_svg: polygon / rect / polyline / straight path, transforms, fills) is also provided.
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
    layer: int | None = None     # optional explicit layer (layered mode, 1 = bottom)


def _norm_color(c: str) -> str:
    c = c.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", c):
        c = "#" + "".join(ch * 2 for ch in c[1:])
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        raise ValueError(f"bad colour {c!r}")
    return c.lower()


def load_polygons(path: str, size_mm: float | None = None):
    if path.lower().endswith(".svg"):
        return load_svg(path, size_mm)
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
        lay = p.get("layer")
        polys.append(InPoly(str(p.get("id", i)), pts, _norm_color(p.get("color", "#808080")), p.get("target"),
                            None if lay is None else int(lay)))
    return W * k, H * k, clean(polys)


_UNIT_MM = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6, "q": 0.25}
_NAMED = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
          "yellow": "#ffff00", "gray": "#808080", "grey": "#808080", "orange": "#ffa500", "purple": "#800080",
          "pink": "#ffc0cb", "brown": "#a52a2a", "cyan": "#00ffff", "magenta": "#ff00ff", "navy": "#000080",
          "teal": "#008080", "olive": "#808000", "maroon": "#800000", "silver": "#c0c0c0", "lime": "#00ff00"}
_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _svg_color(c: str | None) -> str | None:
    """SVG paint -> #rrggbb; None for 'none'/unsupported (gradients)."""
    if c is None:
        return None
    c = c.strip().lower()
    if c in ("none", "transparent") or c.startswith("url("):
        return None
    if c in _NAMED:
        return _NAMED[c]
    m = re.fullmatch(r"rgba?\(([^)]*)\)", c)
    if m:
        v = [x.strip() for x in m.group(1).split(",")][:3]
        rgb = [round(float(x[:-1]) * 2.55) if x.endswith("%") else round(float(x)) for x in v]
        return "#" + "".join(f"{max(0, min(255, x)):02x}" for x in rgb)
    return _norm_color(c)


def _style(el) -> dict:
    d = {}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            d[k.strip()] = v.strip()
    return d


def _transform(t: str | None) -> np.ndarray:
    M = np.eye(3)
    for name, args in re.findall(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)", t or ""):
        a = [float(x) for x in re.findall(_NUM, args)]
        if name == "matrix":
            T = np.array([[a[0], a[2], a[4]], [a[1], a[3], a[5]], [0, 0, 1]])
        elif name == "translate":
            T = np.array([[1, 0, a[0]], [0, 1, a[1] if len(a) > 1 else 0], [0, 0, 1]])
        elif name == "scale":
            sy = a[1] if len(a) > 1 else a[0]
            T = np.diag([a[0], sy, 1.0])
        elif name == "rotate":
            r = np.radians(a[0])
            T = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
            if len(a) == 3:
                T = _transform(f"translate({a[1]},{a[2]})") @ T @ _transform(f"translate({-a[1]},{-a[2]})")
        elif name == "skewX":
            T = np.array([[1, np.tan(np.radians(a[0])), 0], [0, 1, 0], [0, 0, 1]])
        else:
            T = np.array([[1, 0, 0], [np.tan(np.radians(a[0])), 1, 0], [0, 0, 1]])
        M = M @ T
    return M


def _path_polys(d: str) -> list[np.ndarray]:
    """Straight-segment paths only (M L H V Z, absolute or relative)."""
    toks = re.findall(r"[A-Za-z]|" + _NUM, d)
    out, cur, pos, start, cmd, i = [], [], np.zeros(2), np.zeros(2), None, 0
    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in "Zz":
                if len(cur) >= 3:
                    out.append(np.array(cur))
                cur, pos = [], start.copy()
                continue
            if cmd not in "MmLlHhVv":
                raise ValueError(f"SVG path has curves/arcs (command {cmd!r}); "
                                 "only straight-edged low-poly shapes can be cut as flat plates")
            continue
        if cmd is None:
            raise ValueError("malformed SVG path data")
        if cmd in "HhVv":
            v = float(t)
            i += 1
            if cmd == "H":
                pos = np.array([v, pos[1]])
            elif cmd == "h":
                pos = pos + [v, 0]
            elif cmd == "V":
                pos = np.array([pos[0], v])
            else:
                pos = pos + [0, v]
            cur.append(pos.copy())
            continue
        xy = np.array([float(t), float(toks[i + 1])])
        i += 2
        if cmd in "Mm":
            if len(cur) >= 3:
                out.append(np.array(cur))
            pos = xy if cmd == "M" or not cur and not out and np.all(pos == 0) else pos + xy
            start, cur = pos.copy(), [pos.copy()]
            cmd = "L" if cmd == "M" else "l"   # implicit lineto after moveto
        else:
            pos = xy if cmd == "L" else pos + xy
            cur.append(pos.copy())
    if len(cur) >= 3:
        out.append(np.array(cur))
    return out


def _length_mm(v: str | None):
    """'150mm' -> (150, True); '800' / '800px' -> (800, False); None -> (None, False)."""
    if not v:
        return None, False
    m = re.fullmatch(r"\s*(" + _NUM + r")\s*([a-zA-Z%]*)\s*", v)
    if not m:
        return None, False
    x, u = float(m.group(1)), m.group(2).lower()
    if u in _UNIT_MM:
        return x * _UNIT_MM[u], True
    return (x, False) if u in ("", "px") else (None, False)


def load_svg(path: str, size_mm: float | None = None):
    """Low-poly SVG -> polygons in mm.

    Reads <polygon>, closed <polyline>, <rect> and straight-segment <path>
    (curves are refused: a flat acrylic plate needs straight edges), with
    group / element transforms and fill from attribute, style or parent <g>.
    Canvas = viewBox, else width/height, else the bounding box of the shapes.
    Size: physical width/height units (mm, cm, in, pt) are honoured; for
    unitless / px drawings the longest side is scaled to ``size_mm``
    (default 150 mm, the prototype). ``size_mm`` always wins when given."""
    import xml.etree.ElementTree as ET

    root = ET.parse(path).getroot()
    tag = lambda e: e.tag.rsplit("}", 1)[-1]  # noqa: E731
    raw = []

    def walk(el, M, fill):
        st = _style(el)
        if (el.get("display") or st.get("display")) == "none" or tag(el) in ("defs", "clipPath", "mask", "symbol"):
            return
        M = M @ _transform(el.get("transform"))
        f = st.get("fill", el.get("fill", fill))
        t = tag(el)
        shapes = []
        if t in ("polygon", "polyline"):
            nums = [float(v) for v in re.findall(_NUM, el.get("points", ""))]
            if len(nums) >= 6:
                shapes = [np.array(nums[: len(nums) // 2 * 2]).reshape(-1, 2)]
        elif t == "rect":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            w, h = float(el.get("width", 0)), float(el.get("height", 0))
            if w > 0 and h > 0:
                shapes = [np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])]
        elif t == "path":
            shapes = _path_polys(el.get("d", ""))
        for sh in shapes:
            col = _svg_color(f if f is not None else "#000000")
            if col is None:
                continue
            P = (np.c_[sh, np.ones(len(sh))] @ M.T)[:, :2]
            raw.append((P, col))
        for ch in el:
            walk(ch, M, f)

    walk(root, np.eye(3), None)
    if not raw:
        raise ValueError("SVG has no filled straight-edged shapes (<polygon>, <rect>, <polyline> or "
                         "straight <path>); traced images with curves cannot be used")
    vb = [float(v) for v in re.findall(_NUM, root.get("viewBox", ""))]
    wmm, wphys = _length_mm(root.get("width"))
    hmm, hphys = _length_mm(root.get("height"))
    if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
        x0, y0, W, H = vb
    elif wmm and hmm:
        x0, y0, W, H = 0.0, 0.0, wmm if not wphys else float(re.findall(_NUM, root.get("width"))[0]), \
            hmm if not hphys else float(re.findall(_NUM, root.get("height"))[0])
    else:
        allp = np.vstack([p for p, _ in raw])
        (x0, y0), (x1, y1) = allp.min(0), allp.max(0)
        W, H = x1 - x0, y1 - y0
    if size_mm:
        k = size_mm / max(W, H)
    elif wphys and hphys:
        k = wmm / W
    else:
        k = 150.0 / max(W, H)
    polys = []
    for i, (P, col) in enumerate(raw):
        q = (P - [x0, y0]) * k
        q[:, 1] = H * k - q[:, 1]          # SVG y grows downward
        polys.append(InPoly(f"svg{i}", q, col))
    return W * k, H * k, clean(polys)


def clean(polys: list[InPoly]) -> list[InPoly]:
    out = []
    for p in polys:
        pts = remove_collinear(dedupe_closed(p.pts, 1e-6))
        if len(pts) < 3:
            continue
        pts = ensure_ccw(pts)
        if not Polygon(pts).is_valid:
            raise ValueError(f"polygon {p.id} is self-intersecting")
        out.append(InPoly(p.id, pts, p.color, p.target, p.layer))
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
