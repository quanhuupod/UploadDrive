"""Design-level verification: assembly sequence, occlusion, visible gaps,
hole webs, wall-hanging loads. Produces design.report with an explicit
verification status for every claim (software-verified vs needs physical test).
"""
from __future__ import annotations

import math

import networkx as nx
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from .baseplate import check_base
from .model import Design, Piece

G_ACC = 9.81e-3  # N per gram


def slab_projection(des: Design, p: Piece) -> Polygon:
    """XY footprint of the whole plate (top and bottom faces)."""
    return unary_union([Polygon(des.top_vertices3d(p)[:, :2]), Polygon(des.bottom_vertices3d(p)[:, :2]),
                        *_side_quads(des, p)])


def _side_quads(des, p):
    T = des.top_vertices3d(p)[:, :2]
    B = des.bottom_vertices3d(p)[:, :2]
    out = []
    for i in range(len(T)):
        j = (i + 1) % len(T)
        q = Polygon([T[i], T[j], B[j], B[i]])
        if q.is_valid and q.area > 1e-9:
            out.append(q)
    return out


def assembly_sequence(des: Design) -> tuple[list[int], list[dict]]:
    """Pieces drop vertically onto pre-installed pins. Q must be placed before
    P when P is above Q somewhere in their common footprint."""
    G = nx.DiGraph()
    G.add_nodes_from(des.pieces)
    issues = []
    fp = {pid: slab_projection(des, p) for pid, p in des.pieces.items()}
    ids = sorted(des.pieces)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            inter = fp[a].intersection(fp[b])
            if inter.is_empty or inter.area < 1e-3:
                continue
            c = inter.representative_point()
            pa, pb = des.pieces[a].plane, des.pieces[b].plane
            if pa.z(c.x, c.y) > pb.z(c.x, c.y):
                G.add_edge(b, a)
            else:
                G.add_edge(a, b)
    try:
        order = list(nx.lexicographical_topological_sort(
            G, key=lambda pid: (round(float(des.bottom_vertices3d(des.pieces[pid])[:, 2].min()), 1), pid)))
    except nx.NetworkXUnfeasible:
        cyc = nx.find_cycle(G)
        issues.append({"type": "assembly", "severity": "error", "what": "interlocking pieces (cycle)",
                       "cycle": [des.pieces[u].label for u, _ in cyc]})
        order = sorted(des.pieces)
    return order, issues


def visible_gaps(des: Design) -> dict:
    canvas = box(0, 0, des.cfg.canvas_w, des.cfg.canvas_h)
    cover = unary_union([Polygon(des.top_poly(p)) for p in des.pieces.values()])
    gaps = canvas.difference(cover)
    widest = 0.0
    for g in getattr(gaps, "geoms", [gaps]):
        if g.is_empty or g.area < 1e-6:
            continue
        mic = shapely.maximum_inscribed_circle(g, 0.01)
        widest = max(widest, 2 * mic.length)
    return {"uncovered_area_mm2": round(gaps.area, 2),
            "uncovered_fraction": round(gaps.area / canvas.area, 4),
            "widest_gap_mm": round(widest, 3)}


def occlusion(des: Design, elev_deg: float = 55.0) -> dict:
    """Visible fraction of each top face from the front and from 4 oblique
    directions (elevation above the base plane). Planar pieces, painter's
    ordering per overlapping pair (exact for non-intersecting plates)."""
    views = {"front": np.array([0.0, 0.0, 1.0])}
    e = math.radians(elev_deg)
    for name, az in (("left", 180), ("right", 0), ("top", 90), ("bottom", 270)):
        a = math.radians(az)
        views[name] = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    res = {}
    for vname, v in views.items():
        k = v[:2] / v[2]
        proj = {}
        for p in des.pieces.values():
            T = des.top_vertices3d(p)
            proj[p.id] = Polygon(T[:, :2] - T[:, 2:3] * k)
        for p in des.pieces.values():
            P = proj[p.id]
            occ = []
            for q in des.pieces.values():
                if q.id == p.id or not P.intersects(proj[q.id]):
                    continue
                inter = P.intersection(proj[q.id])
                if inter.area < 1e-4:
                    continue
                c = inter.representative_point()
                if _depth(q, c, k) > _depth(p, c, k):
                    occ.append(inter)
            vis = P.difference(unary_union(occ)).area / P.area if occ else 1.0
            res.setdefault(p.label, {})[vname] = round(vis, 4)
    return res


def _depth(p: Piece, c, k):
    pl = p.plane
    den = 1 - pl.gx * k[0] - pl.gy * k[1]
    return (pl.zc + pl.gx * (c.x - pl.cx) + pl.gy * (c.y - pl.cy)) / den


def hole_webs(des: Design) -> tuple[list[dict], float]:
    issues, worst = [], 1e9
    for p in des.pieces.values():
        outline = Polygon(des.outline_uv(p))
        hp = [Polygon(h) for h in des.hole_polys_uv(p)]
        for i, h in enumerate(hp):
            d = outline.exterior.distance(h) if outline.contains(h) else -1
            worst = min(worst, d)
            if d < des.cfg.hole_edge_margin - 1e-6:
                issues.append({"type": "hole-edge", "a": f"piece:{p.id}", "value": round(d, 3),
                               "limit": des.cfg.hole_edge_margin, "severity": "error"})
            for j in range(i + 1, len(hp)):
                dd = h.distance(hp[j])
                if dd < des.cfg.hole_edge_margin:
                    issues.append({"type": "hole-hole", "a": f"piece:{p.id}", "value": round(dd, 3),
                                   "severity": "error"})
        if Polygon(des.outline_uv(p)).area < des.cfg.min_piece_area:
            issues.append({"type": "piece-small", "a": f"piece:{p.id}", "severity": "warning"})
        if len(p.pin_ids) < des.cfg.pins_per_piece and not (des.cfg.allow_two_pin_flat and len(p.pin_ids) == 2):
            issues.append({"type": "pins-missing", "a": f"piece:{p.id}", "value": len(p.pin_ids),
                           "severity": "error"})
    return issues, worst


def flat_stability(des: Design) -> tuple[dict, list[dict]]:
    """During assembly the art lies flat: COM must be inside the support
    triangle of the shoulder contacts (else the plate tips over)."""
    out, issues = {}, []
    for p in des.pieces.values():
        pins = des.own_pins(p)
        if len(pins) < 3:
            continue
        com = des.piece_com(p)
        cps = [q.xy + des.lib.contact_radius(q.seat(des.lib), p.plane.tilt) * p.plane.downhill() for q in pins]
        tri = Polygon(cps).convex_hull
        stable = bool(tri.buffer(-0.5).contains(shapely.Point(com[0], com[1])))
        out[p.label] = stable
        if not stable:
            issues.append({"type": "flat-stability", "a": f"piece:{p.id}", "severity": "warning",
                           "what": "COM outside support triangle; relies on retention while assembling"})
    return out, issues


def finalize(des: Design, notes: list[dict], log=print):
    from .collision import Checker

    des.canonicalize()
    checker = getattr(des, "_checker", None) or Checker(des)
    issues, extra = checker.run_all()
    from .assembly import assembly_path
    from .mechanics import design_mechanics
    from .tolerance import design_tolerance

    heuristic_order, aiss_h = assembly_sequence(des)
    order, aiss, path_info = assembly_path(des)
    for k, pid in enumerate(order):
        des.pieces[pid].order = k + 1
    hw, worst_web = hole_webs(des)
    ld, liss = design_mechanics(des)
    stab, siss = flat_stability(des)
    tol, tiss = design_tolerance(des)
    biss = check_base(des)
    gaps = visible_gaps(des)
    gap_issues = []
    if gaps["widest_gap_mm"] > des.cfg.gap_max_visible:
        gap_issues.append({"type": "gap-too-large", "value": gaps["widest_gap_mm"],
                           "limit": des.cfg.gap_max_visible, "severity": "error"})
    occ = occlusion(des)
    occ_issues = []
    for lbl, v in occ.items():
        if v["front"] < 0.5:
            occ_issues.append({"type": "occluded", "a": lbl, "value": v["front"], "severity": "error"})
        elif min(v.values()) < 0.15:
            occ_issues.append({"type": "occluded-oblique", "a": lbl, "value": min(v.values()),
                               "severity": "warning"})
    all_issues = issues + aiss + hw + liss + siss + tiss + biss + gap_issues + occ_issues
    errors = [i for i in all_issues if i.get("severity") == "error"]
    warns = [i for i in all_issues if i.get("severity") == "warning"]
    tilts = [math.degrees(p.plane.tilt) for p in des.pieces.values()]
    codes = {}
    for q in des.pins.values():
        c = q.code(des.lib)
        codes[c] = codes.get(c, 0) + 1
    des.report = {
        "summary": {"pieces": len(des.pieces), "pins": len(des.pins), "pin_types_used": len(codes),
                    "errors": len(errors), "warnings": len(warns),
                    "tilt_deg_max": round(max(tilts), 2), "tilt_deg_mean": round(float(np.mean(tilts)), 2),
                    "min_hole_web_mm": round(worst_web, 3), **gaps, **extra,
                    "software_verdict": "PASS" if not errors else "FAIL"},
        "pin_type_counts": dict(sorted(codes.items())),
        "assembly_order": [des.pieces[i].label for i in order],
        "assembly_order_heuristic_v01": [des.pieces[i].label for i in heuristic_order],
        "assembly_path": path_info,
        "occlusion_visible_fraction": occ,
        "loads": ld,
        "flat_stability": stab,
        "tolerance": tol,
        "artistic_deviation": art_deviation_summary(des),
        "tessellation": _tess(des),
        "issues": all_issues,
        "build_notes": notes,
        "verification_status": verification_status(not errors),
    }
    s = des.report["summary"]
    log(f"[{des.meta.get('name')}] pieces={s['pieces']} pins={s['pins']} types={s['pin_types_used']} "
        f"errors={s['errors']} warnings={s['warnings']} tilt_max={s['tilt_deg_max']} "
        f"gap_max={s['widest_gap_mm']} -> {s['software_verdict']}")
    return des.report


def _tess(des):
    from .collision import tessellation_bounds
    return tessellation_bounds(des)


def art_deviation_summary(des: Design) -> dict:
    per = {p.label: des.artistic_deviation(p) for p in des.pieces.values()}
    per = {k: v for k, v in per.items() if v}
    if not per:
        return {}
    return {"max_abs_mm": max(v["max_abs_mm"] for v in per.values()),
            "rms_mean_mm": round(float(np.mean([v["rms_mm"] for v in per.values()])), 4),
            "max_art_nonplanarity_mm": max(v["art_nonplanarity_max_mm"] for v in per.values()),
            "pieces": {k: {kk: vv for kk, vv in v.items() if kk != "per_vertex_mm"} for k, v in per.items()}}


def verification_status(sw_ok: bool) -> list[dict]:
    S = "software-verified" if sw_ok else "software-FAILED"
    P = "NOT verified - needs physical prototype"
    return [
        {"criterion": "All plates are flat and laser-cuttable (2D outline, perpendicular cut)", "status": S},
        {"criterion": "Cut-file dimensions equal 3D model (isometric unfold, kerf compensated)", "status": S},
        {"criterion": "No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, "
                      "conservative tessellation, play-aware limits)", "status": S},
        {"criterion": "Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location "
                      "mesh-checked)", "status": S},
        {"criterion": "Base holes coincide with pin axes (same source data)", "status": S},
        {"criterion": "Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block)",
         "status": S},
        {"criterion": "Fits / bearing / head engagement under the tolerance profile", "status":
            S + " against ASSUMED tolerances - " + P},
        {"criterion": "Pin stresses (analytical, knocked-down allowable)", "status": "analytical only - " + P},
        {"criterion": "Regenerable from design.json", "status": S},
        {"criterion": "Pin press-fit retention force / creep when wall-hung", "status": P},
        {"criterion": "Real laser kerf and FDM pin diameter accuracy within tolerance", "status": P},
        {"criterion": "Seat height accuracy after printing (shoulder flatness, elephant foot)", "status": P},
        {"criterion": "Visual quality / perceived depth", "status": P},
        {"criterion": "Mass-production readiness", "status": "NOT claimed"},
    ]
