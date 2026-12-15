"""Section 4 outputs - all generated from the one Design object.

  pieces/<label>.svg|dxf          true-size cut file per plate (plate frame)
  sheets/<colour>.svg|dxf         plates of one colour packed on a sheet
  base_plate.svg|dxf              outline, pin holes, keyholes, engraved codes
  pins/<code>.stl, pins/SKU-*.stl pin types used / snap-off master SKUs
  pins/print_plate.3mf            every pin instance laid out for printing
  assembly.glb / assembly.obj     full assembled model (preview)
  design.json                     single source of truth (+ derived data, report)
  pieces.csv / pins.csv / bom.csv lists and quantities
  assembly_map.svg                numbered placement diagram
  report.md                       verification report

Cut layers: CUT (kerf-compensated laser path), CUT_NOMINAL (true part edge,
reference only, do not cut), MARK_FILM (label for the protective film).
"""
from __future__ import annotations

import csv
import math
import os
from collections import Counter, defaultdict

import ezdxf
import numpy as np
import trimesh
from matplotlib.textpath import TextPath
from shapely import affinity
from shapely.geometry import LinearRing, Polygon

from .baseplate import base_outline, keyhole_shape, label_positions, pin_hole_d
from .meshes import base_manifold, pin_manifold, piece_manifold, to_trimesh
from .model import Design, Piece

LAYERS = {"CUT": ("#ff0000", 1), "CUT_NOMINAL": ("#00aaff", 3), "ENGRAVE": ("#0000ff", 5),
          "MARK_FILM": ("#00a000", 3), "OUTLINE_REF": ("#999999", 8)}


# ------------------------------------------------------------------ text
def text_polys(s: str, x: float, y: float, size: float, center=True) -> list[np.ndarray]:
    tp = TextPath((0, 0), s, size=size)
    polys = [np.asarray(p) for p in tp.to_polygons() if len(p) > 2]
    if not polys:
        return []
    allp = np.vstack(polys)
    off = np.array([x, y]) - ((allp.min(0) + allp.max(0)) / 2 if center else 0)
    return [p + off for p in polys]


# --------------------------------------------------------- generic writers
class Drawing:
    """Layered 2D drawing (y-up mm) written to both SVG and DXF."""

    def __init__(self):
        self.items: list[tuple[str, np.ndarray, bool]] = []  # layer, pts, closed
        self.circles: list[tuple[str, float, float, float]] = []

    def poly(self, layer, pts, closed=True):
        self.items.append((layer, np.asarray(pts, float), closed))

    def circle(self, layer, x, y, r):
        self.circles.append((layer, x, y, r))

    def shapely(self, layer, geom):
        for g in getattr(geom, "geoms", [geom]):
            if g.is_empty:
                continue
            self.poly(layer, np.array(g.exterior.coords)[:-1])
            for h in g.interiors:
                self.poly(layer, np.array(h.coords)[:-1])

    def bounds(self):
        pts = [p for _, p, _ in self.items]
        pts += [np.array([[x - r, y - r], [x + r, y + r]]) for _, x, y, r in self.circles]
        P = np.vstack(pts)
        return P.min(0), P.max(0)

    def save_svg(self, path, pad=2.0, fills: dict | None = None):
        lo, hi = self.bounds()
        lo, hi = lo - pad, hi + pad
        W, H = hi - lo
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.3f}mm" height="{H:.3f}mm" '
               f'viewBox="0 0 {W:.4f} {H:.4f}">',
               f'<g transform="matrix(1 0 0 -1 {-lo[0]:.4f} {hi[1]:.4f})">']
        by = defaultdict(list)
        for layer, p, closed in self.items:
            by[layer].append((p, closed))
        for layer in list(by) + [c[0] for c in self.circles if c[0] not in by]:
            col, _ = LAYERS.get(layer, ("#000000", 7))
            out.append(f'<g id="{layer}" fill="none" stroke="{col}" stroke-width="0.1">')
            for p, closed in by.get(layer, []):
                d = "M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in p) + (" Z" if closed else "")
                out.append(f'<path d="{d}"/>')
            for lay, x, y, r in self.circles:
                if lay == layer:
                    out.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{r:.4f}"/>')
            out.append("</g>")
            by.pop(layer, None)
        out.append("</g></svg>")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out))

    def save_dxf(self, path):
        doc = ezdxf.new("R2010", setup=False)
        doc.units = ezdxf.units.MM
        doc.header["$INSUNITS"] = 4
        for name, (_, aci) in LAYERS.items():
            doc.layers.add(name, color=aci)
        msp = doc.modelspace()
        for layer, p, closed in self.items:
            msp.add_lwpolyline([tuple(map(float, q)) for q in p], close=closed, dxfattribs={"layer": layer})
        for layer, x, y, r in self.circles:
            msp.add_circle((x, y), r, dxfattribs={"layer": layer})
        doc.saveas(path)


# ------------------------------------------------------------- pieces
def effective_kerf(cfg) -> float:
    """P1.7: compensate ONCE. kerf_mode="machine" means the laser software
    offsets the path itself, so the CUT layer must be the nominal geometry."""
    return cfg.kerf if cfg.kerf_mode == "software" else 0.0


def piece_cut_geometry(des: Design, p: Piece, kerf: float | None = None):
    """(nominal polygon with holes, kerf-compensated cut polygon) in plate frame."""
    nom = des.cut_polygon_uv(p)
    k = effective_kerf(des.cfg) if kerf is None else kerf
    cut = nom.buffer(k / 2, join_style="mitre", mitre_limit=4.0, quad_segs=16) if k > 0 else nom
    return nom, cut


def piece_drawing(des: Design, p: Piece, origin=(0.0, 0.0), angle_deg=0.0, label=True) -> Drawing:
    nom, cut = piece_cut_geometry(des, p)
    tf = _placer(nom, origin, angle_deg)
    d = Drawing()
    d.shapely("CUT", tf(cut))
    d.shapely("CUT_NOMINAL", tf(nom))
    if label:
        pos = _label_spot(nom)
        size = min(4.0, max(2.0, math.sqrt(nom.area) / 6))
        for tp in text_polys(p.label, pos[0], pos[1], size):
            d.poly("MARK_FILM", np.array(tf(LinearRing(tp)).coords)[:-1])
    return d


def _placer(geom, origin, angle):
    lo = np.array(affinity.rotate(geom, angle, origin=(0, 0)).bounds[:2])

    def tf(g):
        g = affinity.rotate(g, angle, origin=(0, 0))
        return affinity.translate(g, origin[0] - lo[0], origin[1] - lo[1])
    return tf


def _label_spot(poly: Polygon):
    import shapely
    mic = shapely.maximum_inscribed_circle(poly, 0.05)
    return np.array(mic.coords[0])


def export_pieces(des: Design, folder: str):
    os.makedirs(os.path.join(folder, "pieces"), exist_ok=True)
    for p in des.pieces.values():
        d = piece_drawing(des, p)
        base = os.path.join(folder, "pieces", f"{p.label}")
        d.save_svg(base + ".svg")
        d.save_dxf(base + ".dxf")


def export_sheets(des: Design, folder: str):
    """Simple shelf packing per colour (true nesting is a later module)."""
    os.makedirs(os.path.join(folder, "sheets"), exist_ok=True)
    cfg = des.cfg
    sp = cfg.sheet_spacing + cfg.kerf
    groups = defaultdict(list)
    for p in des.pieces.values():
        groups[p.color].append(p)
    summary = {}
    for color, plist in groups.items():
        items = []
        for p in plist:
            nom, cut = piece_cut_geometry(des, p)
            mrr = cut.minimum_rotated_rectangle
            c = np.array(mrr.exterior.coords)
            e = c[1] - c[0]
            ang = -math.degrees(math.atan2(e[1], e[0]))
            r = affinity.rotate(cut, ang, origin=(0, 0))
            w, h = r.bounds[2] - r.bounds[0], r.bounds[3] - r.bounds[1]
            if h > w:
                ang += 90
                w, h = h, w
            items.append((h, w, ang, p))
        items.sort(key=lambda a: -a[0])
        sheets, x, y, rowh = [Drawing()], sp, sp, 0.0
        for h, w, ang, p in items:
            if x + w + sp > cfg.sheet_w:
                x, y, rowh = sp, y + rowh + sp, 0.0
            if y + h + sp > cfg.sheet_h:
                sheets.append(Drawing())
                x, y, rowh = sp, sp, 0.0
            dd = piece_drawing(des, p, (x, y), ang)
            sheets[-1].items += dd.items
            x += w + sp
            rowh = max(rowh, h)
        name = color.lstrip("#")
        for i, d in enumerate(sheets):
            d.poly("OUTLINE_REF", [[0, 0], [cfg.sheet_w, 0], [cfg.sheet_w, cfg.sheet_h], [0, cfg.sheet_h]])
            base = os.path.join(folder, "sheets", f"{name}_{i + 1}")
            d.save_svg(base + ".svg")
            d.save_dxf(base + ".dxf")
        summary[color] = {"pieces": len(plist), "sheets": len(sheets)}
    return summary


# ---------------------------------------------------------------- base
def base_drawing(des: Design) -> Drawing:
    b = des.cfg.base
    d = Drawing()
    outline = base_outline(des)
    kf = effective_kerf(des.cfg)
    d.shapely("CUT", outline.buffer(kf / 2, join_style="mitre"))
    d.shapely("CUT_NOMINAL", outline)
    from .baseplate import peg_holes
    rh = pin_hole_d(des) / 2
    for q in des.pins.values():
        d.circle("CUT", q.x, q.y, rh - kf / 2)
        d.circle("CUT_NOMINAL", q.x, q.y, rh)
        for (x, y), r in peg_holes(des, q):  # poka-yoke peg holes (R2 #32)
            d.circle("CUT", x, y, r - kf / 2)
            d.circle("KEY_NOMINAL", x, y, r)
    for k in des.keyholes:
        ks = keyhole_shape(des, k)
        d.shapely("CUT", ks.buffer(-kf / 2))
        d.shapely("CUT_NOMINAL", ks)
    pos = label_positions(des, b.label_height)
    for q in des.pins.values():
        if q.id in pos:
            for tp in text_polys(q.code(des.lib), *pos[q.id], b.label_height):
                d.poly("ENGRAVE", tp)
    # flange footprints (reference) and orientation mark
    for q in des.pins.values():
        d.circle("OUTLINE_REF", q.x, q.y, des.cfg.pins.flange_d / 2)
    W, H = des.cfg.canvas_w, des.cfg.canvas_h
    for tp in text_polys(f"TOP  {des.meta.get('name', '')}", W / 2, H - 4.5, 3.0):
        d.poly("ENGRAVE", tp)
    return d


def export_base(des: Design, folder: str):
    d = base_drawing(des)
    d.save_svg(os.path.join(folder, "base_plate.svg"))
    d.save_dxf(os.path.join(folder, "base_plate.dxf"))


# ---------------------------------------------------------------- pins
def export_pins(des: Design, folder: str):
    """pins/<code>.stl (finished SKUs used), pins/print_plate.3mf (all
    instances), and pins/retention_options/ (P0.4 prototypes A-D for kit B)."""
    pdir = os.path.join(folder, "pins")
    os.makedirs(pdir, exist_ok=True)
    bt = des.cfg.base.thickness
    counts = Counter()
    spec = {}
    from .pins import pin_key_class
    for q in des.pins.values():
        c = q.code(des.lib)
        counts[c] += 1
        spec[c] = (q.seat(des.lib), des.pin_head(q), pin_key_class(des, q))
    meshes = {}
    for code, (s, h, kc) in spec.items():
        tm = to_trimesh(pin_manifold(des.lib, s, bt, print_features=True, head=h, key_cls=kc))
        tm.export(os.path.join(pdir, f"{code}.stl"))
        meshes[code] = tm
    scene = trimesh.Scene()
    pitch = des.cfg.pins.flange_d + 4
    n = sum(counts.values())
    cols = max(1, int(math.ceil(math.sqrt(n))))
    i = 0
    for code in sorted(counts):
        for _ in range(counts[code]):
            m = meshes[code].copy()
            m.apply_translation([(i % cols) * pitch, (i // cols) * pitch, bt + des.cfg.pins.plug_extra])
            scene.add_geometry(m, node_name=f"{code}_{i}")
            i += 1
    scene.export(os.path.join(pdir, "print_plate.3mf"))
    return dict(counts)


# ------------------------------------------------------------ 3D model
def _hex_rgba(h, a=255):
    return [int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a]


def assembly_scene(des: Design) -> trimesh.Scene:
    scene = trimesh.Scene()
    base = to_trimesh(base_manifold(des))
    base.visual.face_colors = [200, 220, 235, 120]
    scene.add_geometry(base, node_name="base")
    for p in des.pieces.values():
        m = to_trimesh(piece_manifold(des, p, mode="cut"))
        m.visual.face_colors = _hex_rgba(p.color)
        scene.add_geometry(m, node_name=f"piece_{p.label}")
    for q in des.pins.values():
        m = to_trimesh(pin_manifold(des.lib, q.seat(des.lib), des.cfg.base.thickness, q.xy, segments=24,
                                    head=des.pin_head(q)))
        m.visual.face_colors = [235, 235, 235, 255]
        scene.add_geometry(m, node_name=f"pin_{q.id}")
    return scene


def export_3d(des: Design, folder: str):
    sc = assembly_scene(des)
    sc.export(os.path.join(folder, "assembly.glb"))
    sc.export(os.path.join(folder, "assembly.obj"), include_texture=False)


# ---------------------------------------------------------------- tables
def export_tables(des: Design, folder: str):
    with open(os.path.join(folder, "pieces.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "assembly_step", "color", "thickness_mm", "cut_bbox_w_mm", "cut_bbox_h_mm",
                    "area_mm2", "mass_g", "tilt_deg", "z_min_mm", "z_max_mm", "pins", "pin_codes",
                    "seat_holes", "clearance_holes", "source_polygons", "layer"])
        for p in sorted(des.pieces.values(), key=lambda p: p.label):
            uv = des.outline_uv(p)
            top = des.top_vertices3d(p)[:, 2]
            bot = des.bottom_vertices3d(p)[:, 2]
            w.writerow([p.label, p.order, p.color, des.t, round(float(np.ptp(uv[:, 0])), 2),
                        round(float(np.ptp(uv[:, 1])), 2), round(des.piece_area(p), 1),
                        round(des.piece_mass_g(p), 2), round(math.degrees(p.plane.tilt), 2),
                        round(float(bot.min()), 2), round(float(top.max()), 2), " ".join(p.pin_ids),
                        " ".join(des.pins[i].code(des.lib) for i in p.pin_ids), len(p.pin_ids),
                        len(p.clearance_pin_ids), " ".join(p.source), p.layer])
    with open(os.path.join(folder, "pins.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["pin_id", "piece", "role", "code", "sku_base", "x_mm", "y_mm", "seat_z_mm", "seat_tier",
                    "seat_d_mm", "head_d_mm", "head_len_mm", "tip_z_mm"])
        for q in sorted(des.pins.values(), key=lambda q: q.id):
            s = q.seat(des.lib)
            w.writerow([q.id, des.pieces[q.piece_id].label, q.role, q.code(des.lib), s.sku, round(q.x, 3),
                        round(q.y, 3), s.z, s.tier, des.cfg.pins.tier_diams[s.tier],
                        des.cfg.pins.tier_diams[s.tier + 1], des.pin_head(q), round(des.pin_top(q), 3)])
    counts = Counter(q.code(des.lib) for q in des.pins.values())
    colors = Counter(p.color for p in des.pieces.values())
    with open(os.path.join(folder, "bom.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "spec", "qty"])
        for c, n in sorted(colors.items()):
            w.writerow(["acrylic plate", f"{des.t} mm cast acrylic {c}", n])
        for c, n in sorted(counts.items()):
            w.writerow(["pin", c, n])
        w.writerow(["base plate", f"{des.cfg.base.thickness} mm clear acrylic "
                    f"{des.cfg.canvas_w + 2 * des.cfg.base.margin:g}x{des.cfg.canvas_h + 2 * des.cfg.base.margin:g}", 1])
        if des.keyholes:
            w.writerow(["wall screw", f"head <= {des.cfg.base.keyhole_head_d - 0.5:g} mm, shank <= "
                        f"{des.cfg.base.keyhole_slot_w - 0.4:g} mm", len(des.keyholes)])


# ---------------------------------------------------------- assembly map
def export_assembly_map(des: Design, folder: str):
    W, H = des.cfg.canvas_w, des.cfg.canvas_h
    s = 4.0  # px per mm
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * s + 40}" height="{H * s + 40}" '
           f'viewBox="-5 -5 {W + 10} {H + 10}" font-family="Arial">',
           f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f4f8fb" stroke="#333" stroke-width="0.3"/>']

    def Y(y):
        return H - y
    for p in sorted(des.pieces.values(), key=lambda p: p.order):
        pts = des.top_poly(p)
        d = " ".join(f"{x:.2f},{Y(y):.2f}" for x, y in pts)
        out.append(f'<polygon points="{d}" fill="{p.color}" fill-opacity="0.55" stroke="#222" stroke-width="0.25"/>')
    for q in des.pins.values():
        out.append(f'<circle cx="{q.x:.2f}" cy="{Y(q.y):.2f}" r="{des.cfg.pins.flange_d / 2}" fill="none" '
                   f'stroke="#555" stroke-width="0.2" stroke-dasharray="0.6 0.4"/>')
        out.append(f'<circle cx="{q.x:.2f}" cy="{Y(q.y):.2f}" r="1.0" fill="#111"/>')
        out.append(f'<text x="{q.x + 1.3:.2f}" y="{Y(q.y) - 1.3:.2f}" font-size="2.6" fill="#000">'
                   f'{q.code(des.lib)}</text>')
    for p in des.pieces.values():
        c = Polygon(des.top_poly(p)).representative_point()
        out.append(f'<text x="{c.x:.2f}" y="{Y(c.y):.2f}" font-size="5" font-weight="bold" text-anchor="middle" '
                   f'fill="#000" stroke="#fff" stroke-width="0.3" paint-order="stroke">{p.label}</text>')
        out.append(f'<text x="{c.x:.2f}" y="{Y(c.y) + 4:.2f}" font-size="3" text-anchor="middle" fill="#333">'
                   f'step {p.order}' + (f' · L{p.layer}' if p.layer else '') + '</text>')
    out.append(f'<text x="0" y="{H + 4}" font-size="3">Front view. Pin code Hxx = seat height xx mm above base. '
               f'Insert all pins, then place plates in step order.</text>')
    out.append("</svg>")
    with open(os.path.join(folder, "assembly_map.svg"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


# -------------------------------------------------------------- report
def export_report(des: Design, folder: str, extras: dict | None = None):
    r = des.report
    s = r["summary"]
    L = [f"# Verification report - {des.meta.get('name')}", "",
         f"Overall status: **{s.get('overall_status', '-')}**", "",
         f"Software verdict: **{s['software_verdict']}** ({s['errors']} errors, {s['warnings']} warnings; "
         f"{s.get('software_verdict_scope', '')})", ""]
    if r.get("gates"):
        L += ["## Gates", "", "| gate | status | errors | warnings |", "|---|---|---|---|"]
        L += [f"| {k} | {v.get('status')} | {v.get('errors', '')} | {v.get('warnings', '')} |"
              for k, v in r["gates"].items() if isinstance(v, dict)]
        L += [""]
    L += ["| metric | value |", "|---|---|"]
    for k, v in s.items():
        L.append(f"| {k} | {v} |")
    L += ["", "## Pin types used", "", "| code | qty |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in r["pin_type_counts"].items()]
    L += ["", "## Assembly order", "", " -> ".join(r["assembly_order"]), "", "## Verification status", "",
          "| criterion | status |", "|---|---|"]
    L += [f"| {v['criterion']} | {v['status']} |" for v in r["verification_status"]]
    L += ["", "## Issues", ""]
    L += [f"- [{i.get('severity')}] {i.get('type')}: {i.get('a', '')} {i.get('b', '')} "
          f"{i.get('what', '')} {i.get('value', '')}" for i in r["issues"]] or ["- none"]
    L += ["", "## Build notes", ""]
    L += [f"- {n}" for n in r["build_notes"] if n.get("type") != "fix_iteration"]
    if extras:
        L += ["", "## Export summary", "", "```", str(extras), "```"]
    with open(os.path.join(folder, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


VIEWER = """<!doctype html><html><head><meta charset="utf-8"><title>assembly viewer</title>
<style>body{margin:0;background:#20242a;color:#ddd;font:13px sans-serif}#i{position:absolute;left:8px;top:6px}</style>
<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js",
"three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}</script></head><body>
<div id="i">assembly.glb - drag to orbit. Serve this folder over http (python -m http.server) to load the GLB.</div>
<script type="module">
import * as THREE from 'three';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const r=new THREE.WebGLRenderer({antialias:true});r.setSize(innerWidth,innerHeight);document.body.appendChild(r.domElement);
const s=new THREE.Scene();const c=new THREE.PerspectiveCamera(35,innerWidth/innerHeight,1,5000);
c.up.set(0,0,1);c.position.set(75,-160,220);const o=new OrbitControls(c,r.domElement);o.target.set(75,75,10);o.update();
s.add(new THREE.HemisphereLight(0xffffff,0x444444,1.2));const d=new THREE.DirectionalLight(0xffffff,1.5);d.position.set(-100,150,200);s.add(d);
new GLTFLoader().load('assembly.glb',g=>{g.scene.rotation.x=Math.PI/2;s.add(g.scene)});
(function a(){requestAnimationFrame(a);r.render(s,c)})();
</script></body></html>
"""


def export_all(des: Design, folder: str, with_3d: bool = True, with_render: bool = True) -> dict:
    os.makedirs(folder, exist_ok=True)
    des.save(os.path.join(folder, "design.json"))
    export_pieces(des, folder)
    sheets = export_sheets(des, folder)
    export_base(des, folder)
    pins = export_pins(des, folder)
    export_tables(des, folder)
    export_assembly_map(des, folder)
    if with_3d:
        export_3d(des, folder)
        with open(os.path.join(folder, "viewer.html"), "w", encoding="utf-8") as fh:
            fh.write(VIEWER)
    if with_render:
        from .render import render_views
        render_views(des, folder)
    extras = {"sheets": sheets, "pins": pins}
    export_report(des, folder, extras)
    return extras
