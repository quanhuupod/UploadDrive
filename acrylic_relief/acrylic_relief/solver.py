"""End-to-end pipeline: low-poly polygons -> manufacturable, verified Design.

 1. snap shared vertices, assign artistic vertex heights (A1)
 2. coplanarity check; split polygons whose vertex targets are not coplanar (A2)
 3. art plane per polygon (least squares), clamp tilt / height range
 4. merge pieces too small to carry their pins (A4 "piece too small")
 5. place pins (B2), snap the plane onto standard pin shoulders (B3 <-> A co-design)
 6. per-edge seams: inset each edge by seam/2 + the XY spread of the tilted
    slab, then relax edges where the exact solid check allows (A4)
 7. full-volume collision checks + automatic fixes (A4/B2)
 8. assembly sequence, occlusion, visible gaps, wall-hanging loads
"""
from __future__ import annotations

import math
from typing import Callable

import numpy as np
from shapely.geometry import LineString, Polygon

from . import layers as _layers
from .config import Config
from .elevation import clamp_tilt, polygon_targets, vertex_heights, vkey
from .geometry import Plane, ensure_ccw, fit_plane, remove_collinear, shared_edge_length
from .inputs import InPoly, color_dist, snap_shared_vertices
from .model import Design, Keyhole, Piece, PinInst
from .pins import PinLibrary
from .placement import DegenerateSupport, candidate_points, choose_pins, effective_tilt_max, solve_seats, verify_seating
from .tolerance import assign_roles


# ----------------------------------------------------------------- helpers
def _poly_centroid(pts):
    c = Polygon(pts).centroid
    return float(c.x), float(c.y)


def split_noncoplanar(pts: np.ndarray, vh: dict, split_tol: float, depth: int = 0) -> list[np.ndarray]:
    z = polygon_targets(pts, vh)
    cx, cy = _poly_centroid(pts)
    _, res = fit_plane(pts, z, cx, cy)
    if res <= split_tol or len(pts) <= 3 or depth > 6:
        return [pts]
    poly = Polygon(pts)
    n = len(pts)
    best = None
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            seg = LineString([pts[i], pts[j]])
            if not poly.buffer(1e-7).contains(seg):
                continue
            A = pts[i:j + 1]
            B = np.vstack([pts[j:], pts[:i + 1]])
            r = 0.0
            for h in (A, B):
                c = _poly_centroid(h)
                r = max(r, fit_plane(h, polygon_targets(h, vh), *c)[1])
            if best is None or r < best[0]:
                best = (r, A, B)
    if best is None:
        return [pts]
    return (split_noncoplanar(ensure_ccw(best[1]), vh, split_tol, depth + 1)
            + split_noncoplanar(ensure_ccw(best[2]), vh, split_tol, depth + 1))


def art_plane(pts, vh, cfg: Config, target: dict | None = None, tilt_lim: float | None = None,
              intervals=None, original: dict | None = None) -> tuple[Plane, float]:
    """Art plane of a polygon. R5-08: the ORIGINAL fitted / target plane is
    kept in `original["plane"]` (art_original); the returned plane is the
    feasible planning target (tilt projected onto the feasible union, or
    clamped to tilt_lim when no union is given)."""
    cx, cy = _poly_centroid(pts)
    if target:
        sl = math.tan(math.radians(float(target.get("tilt_deg", 0.0))))
        az = math.radians(float(target.get("azimuth_deg", 0.0)))
        pl, res = Plane(cx, cy, float(target["z"]), sl * math.cos(az), sl * math.sin(az)), 0.0
    else:
        z = polygon_targets(pts, vh)
        pl, res = fit_plane(pts, z, cx, cy)
    if original is not None:
        original["plane"] = Plane(cx, cy, pl.zc, pl.gx, pl.gy)
    if intervals:
        from .placement import plane_with_tilt, project_tilt_deg
        deg = math.degrees(math.atan(pl.slope))
        pl = plane_with_tilt(Plane(cx, cy, pl.zc, pl.gx, pl.gy), project_tilt_deg(deg, intervals, 0.02))
    else:
        gx, gy = clamp_tilt(pl.gx, pl.gy, (cfg.tilt_max_deg if tilt_lim is None else tilt_lim) * 0.98)
        pl = Plane(cx, cy, pl.zc, gx, gy)
    top = pl.z(pts[:, 0], pts[:, 1])
    bot = top - cfg.acrylic_t * pl.normal[2]
    lo = cfg.h_min + 1.0 - bot.min()
    hi = cfg.h_max - 1.0 - top.max()
    if lo > 0:
        pl.zc += lo
    elif hi < 0:
        pl.zc += hi
    return pl, res


def default_keyholes(cfg: Config) -> list[Keyhole]:
    if not cfg.base.keyholes:
        return []
    y = cfg.canvas_h - cfg.base.keyhole_from_top - cfg.base.keyhole_slot_len
    return [Keyhole(cfg.canvas_w * 0.25, y), Keyhole(cfg.canvas_w * 0.75, y)]


def edge_neighbors(pts, others: dict[int, np.ndarray], self_id) -> list[int | None]:
    out = []
    polys = {k: Polygon(v) for k, v in others.items() if k != self_id}
    for i in range(len(pts)):
        e = LineString([pts[i], pts[(i + 1) % len(pts)]])
        best, bl = None, 0.0
        for k, P in polys.items():
            L = shared_edge_length(e, P)
            if L > bl:
                best, bl = k, L
        out.append(best if bl > 0.3 else None)
    return out


# -------------------------------------------------------------- pipeline
class Builder:
    def __init__(self, cfg: Config, log: Callable[[str], None] = print):
        self.cfg = cfg
        self.log = log
        self.lib = PinLibrary(cfg.pins)
        errs = self.lib.validate()
        if errs:
            raise ValueError("pin library invalid: " + "; ".join(errs))
        self.notes: list[dict] = []
        self.tilt_lim = effective_tilt_max(cfg, self.lib)
        from .placement import tilt_feasible_intervals
        self.tilt_union = tilt_feasible_intervals(cfg, self.lib)
        self.play_inset = self._play_inset_estimate()  # placement margin only

    def note(self, kind, **kw):
        self.notes.append({"type": kind, **kw})

    # ---------------------------------------------------------------
    def build(self, polys: list[InPoly], W: float, H: float, name: str = "design") -> Design:
        cfg = self.cfg
        cfg.canvas_w, cfg.canvas_h = float(W), float(H)
        snap_shared_vertices(polys)
        vh = vertex_heights(polys, W, H, cfg.elevation)

        # 2. coplanarity / split --------------------------------------
        items = []
        for p in polys:
            z = polygon_targets(p.pts, vh)
            _, res = fit_plane(p.pts, z, *_poly_centroid(p.pts))
            subs = [p.pts] if p.target else split_noncoplanar(p.pts, vh, cfg.elevation.split_tol)
            if p.target is None and len(p.pts) > 3 and res > cfg.elevation.coplanar_tol:
                self.note("non_coplanar", polygon=p.id, residual=round(res, 3),
                          action="split into %d" % len(subs) if len(subs) > 1 else "best-fit plane (geometry adjusted)")
            for k, s in enumerate(subs):
                items.append({"pts": ensure_ccw(s), "color": p.color, "target": p.target if len(subs) == 1 else None,
                              "source": [p.id if len(subs) == 1 else f"{p.id}/{k}"],
                              "layer_in": getattr(p, "layer", None)})

        keyholes = default_keyholes(cfg)
        self._des_stub = Design(cfg)
        self._des_stub.keyholes = keyholes
        from .meshes import keyhole_keepout
        keepouts = [keyhole_keepout(self._des_stub, k) for k in keyholes]

        # 3-4. art planes + merge too-small ---------------------------
        if self.tilt_lim < cfg.tilt_max_deg - 1e-6:
            self.note("tilt_limit_derived", tilt_max_deg=round(self.tilt_lim, 2),
                      reason="head engagement + hidden head at the thinnest sheet (P0.5)")
        for it in items:
            it["orig"] = {}
            it["plane"], it["res"] = art_plane(it["pts"], vh, cfg, it.get("target"), self.tilt_lim,
                                               self.tilt_union, it["orig"])
            it["art_z"] = _art_z(it, vh)
        if cfg.merge_small:
            items = self._merge_small(items, vh, keepouts)
        if cfg.layers > 1:
            self._layer_items(items)

        # 5. pieces ------------------------------------------------------
        # labels in reading order (top-left -> bottom-right)
        items.sort(key=lambda it: (-round(_poly_centroid(it["pts"])[1] / 25), _poly_centroid(it["pts"])[0]))
        des = Design(cfg)
        des.keyholes = keyholes
        des.meta = {"name": name, "input_polygons": len(polys)}
        allpts = {i + 1: it["pts"] for i, it in enumerate(items)}
        for i, it in enumerate(items):
            pid = i + 1
            des.pieces[pid] = Piece(id=pid, label=f"{pid:02d}", color=it["color"], design_poly=it["pts"],
                                    plane=it["plane"], edge_offsets=[0.0] * len(it["pts"]),
                                    edge_neighbors=edge_neighbors(it["pts"], allpts, pid), source=it["source"],
                                    art_z=[float(z) for z in it["art_z"]], layer=int(it.get("layer", 0)))
            o_pl = (it.get("orig") or {}).get("plane")
            # stored as plain dicts so design JSON stays serialisable
            des.meta.setdefault("art_planes", {})[str(pid)] = {
                "original": _plane_dict(o_pl) if o_pl is not None else None,
                "target": _plane_dict(it["plane"])}
        self._layer_of = {p.id: p.layer for p in des.pieces.values()}
        if cfg.layers > 1:
            des.meta["layers"] = {"count": cfg.layers, "pitch_mm": cfg.layer_pitch, "overlap_mm": cfg.layer_overlap,
                                  "max_rise_mm": round(_layers.max_rise(cfg), 3),
                                  "per_layer": {str(L): sum(1 for p in des.pieces.values() if p.layer == L)
                                                for L in range(1, cfg.layers + 1)}}
        self._place_and_seat(des, keepouts)
        if cfg.layers > 1:
            self._clip_overlaps(des)
        self._fix_loop(des)
        from .analysis import finalize
        finalize(des, self.notes, log=self.log)
        return des

    # ----------------------------------------------------------------
    def _layer_items(self, items):
        """Layered mode: assign layers and move every plate to its level."""
        cfg = self.cfg
        need = _layers.required_h_max(cfg)
        seat_need = _layers.level_z(cfg, cfg.layers) - cfg.acrylic_t + _layers.max_rise(cfg) / 2
        if cfg.h_max < need - 1e-6 or self.lib.z_range[1] < seat_need - 1e-6:
            raise ValueError(
                f"layered mode with {cfg.layers} layers x {cfg.layer_pitch} mm needs h_max >= {need:.1f} mm and "
                f"pin seats up to {seat_need:.1f} mm (now h_max {cfg.h_max}, seats up to "
                f"{self.lib.z_range[1]}); use configs/layered_10.json or raise h_max / pins.shank_lengths")
        explicit = {i: it["layer_in"] for i, it in enumerate(items)
                    if cfg.layer_method == "input" and it.get("layer_in") is not None}
        lays = _layers.assign_layers(items, cfg, explicit)
        for it, L in zip(items, lays):
            it["layer"] = L
            it["plane"] = _layers.layered_plane(it["pts"], it["plane"], L, cfg)
            it["art_z"] = it["plane"].z(it["pts"][:, 0], it["pts"][:, 1])
        self.note("layers_assigned", layers=cfg.layers, method=cfg.layer_method,
                  per_layer={str(L): lays.count(L) for L in range(1, cfg.layers + 1)})

    def _nominal_offset(self, p: Piece, i: int, spread: float) -> float:
        nb = p.edge_neighbors[i]
        if self.cfg.layers > 1:
            lay = getattr(self, "_layer_of", {})
            return _layers.edge_offset(self.cfg, p.layer, None if nb is None else lay.get(nb, p.layer), spread)
        return -spread if nb is None else -(self.cfg.seam / 2 + spread)

    def _clip_overlaps(self, des: Design):
        """Layered mode, after all pins exist: shorten each overlap band of a lower
        plate so it stays clear of the posts of every higher plate's pins
        (post radius + pin_piece_clearance + 2 tolerance + layer_gap as the
        allowance for worst-case closure). The exact checker still decides."""
        cfg = self.cfg
        r_req = cfg.pins.flange_d / 2 + cfg.pin_piece_clearance + 2 * cfg.tolerance + cfg.layer_gap
        clipped = 0
        for p in des.pieces.values():
            higher = [q for q in des.pins.values() if des.pieces[q.piece_id].layer > p.layer]
            if not higher or not any(o > 0 for o in p.edge_offsets):
                continue
            D = p.design_poly
            offs = list(p.edge_offsets)
            for i, o in enumerate(offs):
                if o <= 0:
                    continue
                A, B = D[i], D[(i + 1) % len(D)]
                e = B - A
                L = float(np.linalg.norm(e))
                u = e / L
                n = np.array([u[1], -u[0]])
                for q in higher:
                    v = np.asarray(q.xy) - A
                    s_, d = float(v @ u), float(v @ n)
                    if -r_req < s_ < L + r_req and 0.0 <= d < o + r_req:
                        offs[i] = min(offs[i], max(0.0, d - r_req))
            if offs != list(p.edge_offsets) and _outline_ok(D, offs):
                p.edge_offsets = offs
                clipped += 1
        self.note("layer_overlap_clipped_for_pins", pieces=clipped)

    def _different_layers(self, a: int, b: int) -> bool:
        lay = getattr(self, "_layer_of", {})
        return self.cfg.layers > 1 and lay.get(a, 0) != lay.get(b, 0)

    def _inset_est(self, plane: Plane) -> float:
        return self.cfg.seam / 2 + self.cfg.acrylic_t * math.sin(plane.tilt) + self.play_inset

    def _play_inset_estimate(self) -> float:
        """Extra edge inset the play-aware clearance (P0.7) will need on
        top of gap_min, split between the two neighbours."""
        from .tolerance import pos_error_pin
        cfg = self.cfg
        tp = cfg.tolerances
        e = pos_error_pin(tp, (cfg.h_min + cfg.h_max) / 2) + tp.hole_pos
        M = e * 3.0  # translation at A + rotation lever (worst case, typical piece)
        Z = 2 * tp.shoulder_z + tp.acrylic_t
        need = cfg.gap_touch + 2 * (0.95 * M + 0.3 * Z)  # sum of both closures (R2 #11)
        return max(0.0, need - cfg.gap_min) / 2

    def _pin_ok(self, pts, plane, keepouts, occupied, extra=0.0):
        cfg = self.cfg
        cands = candidate_points(pts, plane, cfg, self.lib, occupied, keepouts, self._inset_est(plane),
                                 extra_margin=extra)
        com = np.array(_poly_centroid(pts))
        dmin = cfg.pins.flange_d + cfg.pin_pin_gap
        sel = choose_pins(cands, com, cfg.pins_per_piece, dmin)
        if sel is None and cfg.allow_two_pin_flat:
            sel = choose_pins(cands, com, 2, dmin)
        return sel, len(cands)

    def _merge_small(self, items, vh, keepouts):
        cfg = self.cfg
        changed = True
        guard = 0
        while changed and guard < 200:
            changed = False
            guard += 1
            order = sorted(range(len(items)), key=lambda i: Polygon(items[i]["pts"]).area)
            for i in order:
                it = items[i]
                area = Polygon(it["pts"]).area
                sel, _ = self._pin_ok(it["pts"], it["plane"], keepouts, [])
                if sel is not None and area >= cfg.min_piece_area:
                    continue
                P = Polygon(it["pts"])
                # P1.5: before merging, try the alternative of a 2-pin flat
                # mount (keeps colour and silhouette) when allowed
                if sel is None and cfg.allow_two_pin_flat:
                    sel2 = choose_pins(candidate_points(it["pts"], it["plane"], cfg, self.lib, [], keepouts,
                                                        self._inset_est(it["plane"])),
                                       np.array(_poly_centroid(it["pts"])), 2, cfg.pins.flange_d + cfg.pin_pin_gap)
                    if sel2 is not None and area >= cfg.min_piece_area:
                        continue
                cands = []
                for j, jt in enumerate(items):
                    if j == i:
                        continue
                    L = P.boundary.intersection(Polygon(jt["pts"]).boundary).length
                    if L <= 0.5:
                        continue
                    U = P.union(Polygon(jt["pts"]))
                    if U.geom_type != "Polygon" or len(U.interiors):
                        continue
                    pts = ensure_ccw(remove_collinear(np.array(U.exterior.coords)[:-1]))
                    try:
                        zt = polygon_targets(pts, vh)
                    except KeyError:
                        continue
                    _, res_u = fit_plane(pts, zt, *_poly_centroid(pts))
                    # ranking: same colour first, then least geometric (art
                    # plane) deviation, then longest shared edge
                    cands.append((round(color_dist(it["color"], jt["color"]), 3), round(res_u, 3), -L, j, pts, res_u))
                cands.sort(key=lambda c: c[:4])
                for cd, _, negL, j, pts, res_u in cands:
                    jt = items[j]
                    big = jt if Polygon(jt["pts"]).area >= area else it
                    new = {"pts": pts, "color": big["color"], "source": jt["source"] + it["source"], "layer_in": big.get("layer_in")}
                    new["orig"] = {}
                    new["plane"], new["res"] = art_plane(pts, vh, cfg, None, self.tilt_lim, self.tilt_union,
                                                         new["orig"])
                    new["art_z"] = _art_z(new, vh)
                    self.note("merged", sources=new["source"], reason="too small for %d pins" % cfg.pins_per_piece
                              if sel is None else "area below min_piece_area",
                              color_changed=it["color"] != jt["color"], color_distance=cd,
                              colors=[it["color"], jt["color"]], kept_color=big["color"],
                              area_mm2=[round(area, 1), round(Polygon(jt["pts"]).area, 1)],
                              art_residual_before_mm=[round(float(it.get("res", 0.0)), 3),
                                                      round(float(jt.get("res", 0.0)), 3)],
                              art_residual_after_mm=round(float(res_u), 3),
                              alternatives_tried=["2-pin flat"] if cfg.allow_two_pin_flat else [],
                              candidates=len(cands))
                    items = [x for k, x in enumerate(items) if k not in (i, j)] + [new]
                    changed = True
                    break
                if changed:
                    break
        return items

    def _place_and_seat(self, des: Design, keepouts):
        cfg, lib = self.cfg, self.lib
        occupied: list[np.ndarray] = []
        # hardest pieces first
        diff = []
        for p in des.pieces.values():
            _, n = self._pin_ok(p.design_poly, p.plane, keepouts, [])
            diff.append((n, p.id))
        for _, pid in sorted(diff):
            p = des.pieces[pid]
            art = p.plane
            extra = 0.0
            for attempt in range(4):
                sel, _ = self._pin_ok(p.design_poly, art, keepouts, occupied, extra)
                if sel is None:
                    break
                try:
                    plane, seats, info = solve_seats(p.design_poly, art, sel, cfg, lib)
                except DegenerateSupport as e:
                    # near-collinear pin choice on a thin plate: try again with a
                    # larger edge margin, else report placement failure (no crash)
                    self.note("degenerate_support", piece=p.label, reason=str(e))
                    extra += 2.0
                    continue
                self._assign(des, p, plane, sel, seats, info["heads"])
                self._edge_offsets_piece(p)
                web = _min_web(des, p)
                if web >= cfg.hole_edge_margin - 1e-6:
                    break
                extra += cfg.hole_edge_margin - web + 0.2
                self._unassign(des, p)
            if not p.pin_ids:
                self.note("pin_placement_failed", piece=p.label, severity="error")
                p.plane = art
                continue
            err = verify_seating(p.plane, sel, seats, lib, cfg.acrylic_t)
            if info["violation"] > 1e-6:
                self.note("seat_snap_violation", piece=p.label, violation=round(info["violation"], 4),
                          severity="error")
            occupied.extend(np.asarray(xy) for xy in sel)
            p_info = des.meta.setdefault("seat_fit", {})
            p_info[p.label] = {"rms_to_art_mm": round(info["rms_to_art"], 3), "seat_error_mm": err,
                               "snap_k_used": info.get("k_used"), "snap_combinations": info.get("combinations"),
                               "placement_attempts": attempt + 1}
            p_info[p.label].update(art_tilt_decomposition(des, p, art, info))

    def _assign(self, des, p, plane, sel, seats, heads=None):
        p.plane = plane
        p.pin_ids = []
        heads = heads or [None] * len(sel)
        roles = assign_roles(sel) if self.cfg.pins.locating == "ABC" else ["U"] * len(sel)
        for k, (xy, s) in enumerate(zip(sel, seats)):
            h = heads[k]
            if h is None and self.lib.single:
                h = max(self.lib.head_options())  # infeasible: flagged by solve_seats violation
            q = PinInst(id=f"{p.label}.{k + 1}", piece_id=p.id, x=float(xy[0]), y=float(xy[1]),
                        shank=s.shank, tier=s.tier, role=roles[k], head=h if self.lib.single else None)
            des.pins[q.id] = q
            p.pin_ids.append(q.id)

    def _unassign(self, des, p):
        for i in p.pin_ids:
            des.pins.pop(i, None)
        p.pin_ids = []

    def _edge_offsets(self, des: Design):
        for p in des.pieces.values():
            self._edge_offsets_piece(p)

    def _edge_offsets_piece(self, p: Piece):
        """Inset = seam/2 + XY spread of the tilted slab beyond its top edge."""
        cfg = self.cfg
        t = cfg.acrylic_t
        nxy = p.plane.normal[:2]
        offs = []
        pts = p.design_poly
        for i in range(len(pts)):
            d = pts[(i + 1) % len(pts)] - pts[i]
            o = np.array([d[1], -d[0]]) / np.linalg.norm(d)
            spread = max(0.0, -t * float(np.dot(nxy, o)))
            offs.append(self._nominal_offset(p, i, spread))
        if cfg.layers > 1 and any(o > 0 for o in offs):
            # layered overlaps grow the plate; on sharp corners a full overlap can
            # fold the outline - scale the extensions down until it stays simple
            for k in (1.0, 0.75, 0.5, 0.25, 0.0):
                trial = [o * k if o > 0 else o for o in offs]
                if _outline_ok(pts, trial):
                    break
            if k < 1.0:
                self.note("layer_overlap_reduced", piece=p.label, factor=k)
            offs = trial
        p.edge_offsets = offs

    def _play_aware_seams(self, des: Design, checker) -> int:
        """Widen each shared seam so that the WORST-CASE gap rule (R2 #11)
        holds: nominal gap >= residual + closure_P(n) + closure_Q(-n)."""
        from .collision import fcl_distance
        n_changed = 0
        for p in des.pieces.values():
            changed = False
            for i, nb in enumerate(p.edge_neighbors):
                if nb is None or self._different_layers(p.id, nb):
                    continue      # layered: a different-layer joint is an overlap, not a seam
                a, b = checker.bodies[f"piece:{p.id}"], checker.bodies[f"piece:{nb}"]
                d, (pa, pb) = fcl_distance(a, b, nearest=True)
                if d <= 1e-9:
                    lim, _ = checker.limit(a, b)
                else:
                    n = (np.asarray(pb) - np.asarray(pa)) / d
                    lim, _ = checker.limit(a, b, n)
                extra = max(0.0, lim - d) / 2 + (0.01 if lim > d else 0.0)
                if extra > 1e-6 and _safe_inset(des, p, i, extra):
                    n_changed += 1
                    changed = True
            if changed:
                checker.rebuild([p.id])
        return n_changed

    def _relax(self, des: Design, checker):
        """Shrink seams back toward seam/2 where the exact solid check allows."""
        cfg = self.cfg
        relaxed = 0
        for p in des.pieces.values():
            for i, nb in enumerate(p.edge_neighbors):
                target = -cfg.seam / 2 if nb is not None else 0.0
                if self._different_layers(p.id, nb) if nb is not None else False:
                    target = cfg.layer_overlap if self._layer_of[nb] > p.layer else 0.0
                if p.edge_offsets[i] >= target - 1e-9:
                    continue
                old = p.edge_offsets[i]
                for frac in (1.0, 0.5, 0.25):
                    p.edge_offsets[i] = old + (target - old) * frac
                    if not _valid_offsets(des, p):
                        continue
                    checker.rebuild([p.id])
                    if not checker.check_pairs([f"piece:{p.id}"]) and _holes_ok(des, p):
                        relaxed += 1
                        break
                else:
                    p.edge_offsets[i] = old
                    checker.rebuild([p.id])
        return relaxed

    def _fix_loop(self, des: Design):
        from .collision import Checker

        cfg = self.cfg
        checker = Checker(des)
        widened = self._play_aware_seams(des, checker)
        relaxed = self._relax(des, checker)
        self.note("seam_relaxation", edges_relaxed=relaxed, edges_widened_for_play=widened)
        for it in range(cfg.max_fix_iterations):
            issues = checker.check_pairs()
            if not issues:
                break
            touched = set()
            for iss in issues:
                a, b = iss["a"], iss["b"]
                if iss["type"] == "piece-piece":
                    pa, pb = des.pieces[int(a.split(":")[1])], des.pieces[int(b.split(":")[1])]
                    amt = (iss["limit"] - iss["distance"]) / 2 + 0.03 if iss["distance"] >= 0 else \
                        max(0.25, (iss["limit"] - iss["distance"]) / 2 + 0.03)
                    if self._different_layers(pa.id, pb.id):
                        # layered: trim the overlap of the LOWER plate only
                        lo, hi = (pa, pb) if pa.layer < pb.layer else (pb, pa)
                        shared = [i for i, nb in enumerate(lo.edge_neighbors) if nb == hi.id]
                        floor = -cfg.seam / 2      # never trim past a plain seam: no visible gap is
                        for i in shared:           # opened to hide a collision (it stays an ERROR)
                            cut = min(2 * amt, lo.edge_offsets[i] - floor)
                            if cut > 1e-6:
                                _safe_inset(des, lo, i, cut)
                        if not shared:
                            _inset_towards(des, lo, hi, 2 * amt)
                        touched.add(lo.id)
                        continue
                    _inset_towards(des, pa, pb, amt)
                    _inset_towards(des, pb, pa, amt)
                    touched |= {pa.id, pb.id}
                elif iss["type"] in ("pin-piece", "keepout"):
                    names = [a, b]
                    piece = next((des.pieces[int(n.split(":")[1])] for n in names if n.startswith("piece:")), None)
                    if piece is None:
                        continue
                    other = next(n for n in names if not n.startswith("piece:"))
                    if other.startswith("pin:"):
                        q = des.pins[other[4:]]
                        owner = des.pieces[q.piece_id]
                        if cfg.layers > 1 and owner.layer > piece.layer and \
                                Polygon(des.top_poly(piece)).contains(Polygon(_circle(q.xy, 0.1))):
                            # an upper plate's pin passes through this lower plate
                            if q.id not in piece.clearance_pin_ids:
                                piece.clearance_pin_ids.append(q.id)
                                self.note("clearance_hole_added", piece=piece.label, pin=q.id, layered=True)
                            touched.add(piece.id)
                            continue
                        if cfg.layers > 1 and owner.layer > piece.layer:
                            # the pin stands next to the lower plate's edge (usually in its
                            # overlap band): pull that edge back by the whole shortfall at once
                            need = float(iss.get("limit", 0.0)) - float(iss.get("distance", 0.0)) + 0.2
                            _inset_near_point(des, piece, q.xy, max(0.4, need))
                            touched.add(piece.id)
                            continue
                        if cfg.layers > 1 and owner.layer < piece.layer:
                            # a LOWER plate's pin reaching an upper plate: never cut a visible
                            # hole in the upper plate; trim the upper plate locally instead
                            _inset_near_point(des, piece, q.xy, 0.4)
                            touched.add(piece.id)
                            continue
                        if Polygon(des.top_poly(piece)).contains(Polygon(_circle(q.xy, 0.1))):
                            if q.id not in piece.clearance_pin_ids:
                                piece.clearance_pin_ids.append(q.id)
                                self.note("clearance_hole_added", piece=piece.label, pin=q.id)
                        else:
                            _inset_near_point(des, piece, q.xy, 0.4)
                    touched.add(piece.id)
            checker.rebuild(list(touched))
            self.note("fix_iteration", iteration=it + 1, issues=len(issues), pieces=sorted(touched))
        des._checker = checker


def _plane_dict(pl) -> dict:
    return {k: float(getattr(pl, k)) for k in ("cx", "cy", "zc", "gx", "gy")}


def art_tilt_decomposition(des, p, art_target, info) -> dict:
    """R5-08: art_original (fitted/target plane before any clamp) ->
    art_feasible_target (tilt projected onto the feasible union, then the
    snapping target of solve_seats) -> manufacturing_actual (snapped plane).
    Deviations are top-face heights at the design vertices (rms / max abs);
    the TOTAL is always measured from art_original."""
    from .placement import plane_with_tilt
    V = np.asarray(p.design_poly, float)
    rec = des.meta.get("art_planes", {})
    od = (rec.get(str(p.id)) or rec.get(p.id) or {}).get("original")
    orig = Plane(**od) if isinstance(od, dict) else (od or art_target)
    tgt = art_target
    if info.get("target_tilt_deg") is not None:
        tgt = plane_with_tilt(art_target, info["target_tilt_deg"])
    zo, zt, za = (pl.z(V[:, 0], V[:, 1]) for pl in (orig, tgt, p.plane))

    def st(d):
        return {"rms_mm": round(float(np.sqrt(np.mean(d ** 2))), 4), "max_abs_mm": round(float(np.max(np.abs(d))), 4)}
    return {"art_original_tilt_deg": round(math.degrees(orig.tilt), 4),
            "art_feasible_target_tilt_deg": round(math.degrees(tgt.tilt), 4),
            "manufacturing_actual_tilt_deg": round(math.degrees(p.plane.tilt), 4),
            "clamp_deviation": st(zt - zo), "solver_deviation": st(za - zt), "total_deviation_from_original": st(za - zo)}


def _art_z(it, vh):
    """Artistic target height per vertex (target polygons: the target plane)."""
    if it.get("target"):
        pl = (it.get("orig") or {}).get("plane", it["plane"])   # R5-08: art_original, not the clamped target
        return pl.z(it["pts"][:, 0], it["pts"][:, 1])
    try:
        return polygon_targets(it["pts"], vh)
    except KeyError:
        return it["plane"].z(it["pts"][:, 0], it["pts"][:, 1])


def _circle(c, r, n=16):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def _valid_offsets(des: Design, p: Piece) -> bool:
    P = Polygon(des.top_poly(p))
    return P.is_valid and P.area > 0.5 * Polygon(p.design_poly).area


def _min_web(des: Design, p: Piece) -> float:
    outline = Polygon(des.outline_uv(p))
    w = 1e9
    for h in des.hole_polys_uv(p):
        H = Polygon(h)
        w = min(w, outline.exterior.distance(H) if outline.contains(H) else -1.0)
    return w


def _holes_ok(des: Design, p: Piece) -> bool:
    outline = Polygon(des.outline_uv(p))
    for h in des.hole_polys_uv(p):
        if outline.exterior.distance(Polygon(h)) < des.cfg.hole_edge_margin - 1e-6 or not outline.contains(Polygon(h)):
            return False
    return True


def _outline_ok(D: np.ndarray, offs) -> bool:
    from .geometry import offset_polygon_edges
    try:
        T = offset_polygon_edges(D, offs)
    except Exception:
        return False
    P = Polygon(T)
    if not P.is_valid or P.area < 0.3 * Polygon(D).area:
        return False
    de = np.roll(D, -1, 0) - D
    te = np.roll(T, -1, 0) - T
    return bool(np.all(np.einsum("ij,ij->i", de, te) > 0))


def _offsets_sane(des: Design, p: Piece) -> bool:
    """Offset polygon valid, CCW, and no edge flipped direction."""
    T = des.top_poly(p)
    P = Polygon(T)
    if not P.is_valid or P.area < 0.3 * Polygon(p.design_poly).area:
        return False
    D = p.design_poly
    de = np.roll(D, -1, 0) - D
    te = np.roll(T, -1, 0) - T
    return bool(np.all(np.einsum("ij,ij->i", de, te) > 0))


def _safe_inset(des: Design, p: Piece, i: int, amount: float) -> bool:
    """Inset one edge unless that makes the outline invalid or eats the
    acrylic web around a hole (then try half, then give up: the remaining
    collision stays an ERROR in the report, it is never hidden)."""
    old = p.edge_offsets[i]
    for a in (amount, amount / 2):
        p.edge_offsets[i] = old - a
        if _offsets_sane(des, p) and _holes_ok(des, p):
            return True
    p.edge_offsets[i] = old
    return False


def _inset_towards(des: Design, p: Piece, q: Piece, amount: float):
    """Inset the edges of p that face q (shared edge, or within 1.5 mm of q's
    footprint) - not every edge near q."""
    Q = Polygon(des.top_poly(q))
    pts = p.design_poly
    for i in range(len(pts)):
        e = LineString([pts[i], pts[(i + 1) % len(pts)]])
        if p.edge_neighbors[i] == q.id or e.distance(Q) < 1.5:
            _safe_inset(des, p, i, amount)


def _inset_near_point(des: Design, p: Piece, xy, amount: float):
    pts = p.design_poly
    best, bd = None, 1e9
    for i in range(len(pts)):
        d = LineString([pts[i], pts[(i + 1) % len(pts)]]).distance(Polygon(_circle(xy, 0.1)))
        if d < bd:
            best, bd = i, d
    if best is not None:
        _safe_inset(des, p, best, amount)


def build_design(polys, W, H, cfg: Config | None = None, name="design", log=print) -> Design:
    return Builder(cfg or Config(), log).build(polys, W, H, name)
