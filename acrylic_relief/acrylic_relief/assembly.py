"""P0.10 - assembly path: swept volumes of the vertical drop.

All pins are pressed into the bare base first (nothing can obstruct that).
Each piece is then lowered along -Z from above everything onto its pins.
The space it passes through is the exact sweep of its solid along +Z:

    sweep(P) = P u (P + H z) u  union_f hull(f, f + H z)

over the down-facing triangles f of P's boundary mesh (proof in
sweep_manifold). It holds for ANY closed solid: concave outlines and plates
with holes included (R2 #22, tested against a point-sampling oracle).
PROVEN MOTION MODE (R2 #23): fixed orientation, pure vertical translation.
A process that tilts a plate or hooks one edge in first is NOT covered and
would need a swept volume with rotation. Obstructions are measured as
boolean intersection VOLUMES:

  * sweep(P) vs any pin that is not P's own  -> fixed obstacle: no order can
    fix it (pins are already installed) -> error.
  * sweep(P) vs P's own pins (lowered by eps)  -> the head must pass through
    the hole passage over the whole drop -> error if not.
  * sweep(P) vs final volume of Q -> P must be installed BEFORE Q (edge P->Q).
A cycle in that graph means no drop order exists -> error. The press tool
(R2 #25) is modelled with its real geometry: a cylinder (outer tool_d,
inner tool_id, length tool_len) placed ALONG THE PLATE NORMAL over each own
pin, its face on the top face. Its contact footprint must lie on the plate
(not over a hole or the edge) and the tool must not hit pieces installed
earlier (warning); the contact pressure is reported.
Disassembly is the reverse order (same sweeps).
"""
from __future__ import annotations

import math

import networkx as nx
import numpy as np
from manifold3d import Manifold

from .collision import VOL_EPS, intersection_volume
from .meshes import piece_manifold, pin_manifold, to_trimesh

EPS_DROP = 0.01


def sweep_manifold(m: Manifold, H: float) -> Manifold:
    """Exact sweep of a closed solid S along +Z by H:
        S  u  (S + H z)  u  union_f hull(f, f + H z)
    over the faces f whose outward normal points down (n_z < 0). Proof: if
    x is in the sweep but neither in S nor in S + H z, the segment
    [x - H z, x] starts outside S and meets S, so it enters S through a
    down-facing face at some y, and x = y + mu z lies in that face's prism."""
    mesh = m.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    F = np.asarray(mesh.tri_verts)
    parts = [m, m.translate((0, 0, H))]
    up = np.array([0, 0, H])
    T = V[F]
    nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2]
    for tri, z in zip(T, nz):
        if z < -1e-12:
            parts.append(Manifold.hull_points(np.vstack([tri, tri + up]).tolist()))
    from manifold3d import OpType
    return Manifold.batch_boolean(parts, OpType.Add)


def piece_sweep(des, p, H: float) -> Manifold:
    return sweep_manifold(piece_manifold(des, p, mode="solid"), H)


def _box_overlap(a: Manifold, b: Manifold) -> bool:
    A, B = a.bounding_box(), b.bounding_box()
    return all(A[i] <= B[i + 3] and B[i] <= A[i + 3] for i in range(3))


def assembly_path(des, order_hint=None) -> tuple[list[int], list[dict], dict]:
    """Returns (order, issues, info)."""
    cfg, lib = des.cfg, des.lib
    H = cfg.h_max + 10.0
    pieces = {pid: piece_manifold(des, p, mode="solid") for pid, p in des.pieces.items()}
    pins = {q.id: pin_manifold(lib, q.seat(lib), cfg.base.thickness, q.xy, conservative=True,
                               head=des.pin_head(q)) for q in des.pins.values()}
    sweeps = {pid: sweep_manifold(m, H) for pid, m in pieces.items()}
    issues = []
    G = nx.DiGraph()
    G.add_nodes_from(des.pieces)
    blocked = []
    for pid, sw in sweeps.items():
        p = des.pieces[pid]
        for qid, pm in pins.items():
            if not _box_overlap(sw, pm):
                continue
            own = des.pins[qid].piece_id == pid
            v = intersection_volume(sw, pm.translate((0, 0, -EPS_DROP)) if own else pm)
            if v > VOL_EPS:
                kind = "own pin head does not pass the hole along the drop" if own else \
                    "fixed obstacle: an installed pin blocks the drop (no order can fix it)"
                issues.append({"type": "assembly-path-pin", "a": f"piece:{pid}", "b": f"pin:{qid}",
                               "volume_mm3": round(v, 5), "severity": "error", "what": kind})
                blocked.append((p.label, qid))
        for qid2, m2 in pieces.items():
            if qid2 == pid or not _box_overlap(sw, m2):
                continue
            v = intersection_volume(sw, m2)
            if v > VOL_EPS:
                G.add_edge(pid, qid2, volume=v)  # pid must go in before qid2
    try:
        order = list(nx.lexicographical_topological_sort(
            G, key=lambda pid: (round(float(des.bottom_vertices3d(des.pieces[pid])[:, 2].min()), 1), pid)))
        cycle = None
    except nx.NetworkXUnfeasible:
        cyc = nx.find_cycle(G)
        cycle = [des.pieces[u].label for u, _ in cyc]
        issues.append({"type": "assembly-cycle", "severity": "error",
                       "what": "pieces block each other's drop path (cycle) - no vertical order exists",
                       "cycle": cycle})
        order = sorted(des.pieces)
    # press tool (R2 #25): real tool geometry along the plate normal
    tool = press_tool_checks(des, order, pieces)
    issues += tool["issues"]
    tool_warn = len(tool["issues"])
    info = {"method": "exact swept volumes (manifold3d boolean), vertical drop",
            "motion_mode_proven": "fixed orientation, vertical translation only (R2 #23)",
            "press_tool": tool["summary"],
            "constraint_edges": G.number_of_edges(), "fixed_pin_blocks": len(blocked),
            "cycle": cycle, "tool_access_warnings": tool_warn,
            "disassembly_order": [des.pieces[i].label for i in reversed(order)],
            "sweep_volumes_mm3": {des.pieces[k].label: round(float(v.volume()), 1) for k, v in sweeps.items()}}
    return order, issues, info


def _rot_z_to(N):
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(z, N)
    s, cth = np.linalg.norm(v), float(z @ N)
    if s < 1e-12:
        return np.eye(3)
    k = v / s
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * Kx + (1 - cth) * Kx @ Kx


def tool_manifold(des, p, q, axis: str | None = None) -> tuple[Manifold, np.ndarray, np.ndarray]:
    """Press tool solid on the top face of plate p over pin q.
    axis 'normal'  : rigid punch along the plate normal (R2 model). Its line
                     of force is NOT the assembly path: at 25 deg a 40 mm
                     tool leans 40 sin 25 = 16.9 mm sideways.
    axis 'vertical': R3 #8 default - force line along -Z (= the proven
                     assembly path) through a self-aligning pad of
                     thickness tool_pad_t lying on the tilted face; the
                     rigid shank is a vertical cylinder starting above the
                     pad's highest point. Returns (solid, contact centre,
                     force direction (unit, pointing up the tool axis))."""
    cfg = des.cfg
    axis = axis or getattr(cfg, "tool_axis", "normal")
    N = p.plane.normal
    c = p.plane.lift(np.array([q.xy]))[0]
    ro, ri = cfg.tool_d / 2, cfg.tool_id / 2

    def tube(L):
        m = Manifold.cylinder(L, ro, ro, 48)
        if ri > 0:
            m = m - Manifold.cylinder(L + 2, ri, ri, 48).translate((0, 0, -1))
        return m
    if axis == "normal":
        T = np.column_stack([_rot_z_to(N), c + 0.01 * N])
        return tube(cfg.tool_len).transform(T), c, N
    pad_t = max(cfg.tool_pad_t, 0.2)
    pad = tube(pad_t).transform(np.column_stack([_rot_z_to(N), c + 0.01 * N]))
    z0 = c[2] + 0.01 + pad_t / N[2] + ro * p.plane.slope
    shank = tube(cfg.tool_len).translate((c[0], c[1], z0))
    return pad + shank, c, np.array([0.0, 0.0, 1.0])


def press_tool_checks(des, order, pieces) -> dict:
    from shapely.geometry import Point, Polygon
    cfg = des.cfg
    issues, worst_p, worst_frac = [], 0.0, 1.0
    placed, lateral, worst_lat = [], [], 0.0
    ro, ri = cfg.tool_d / 2, cfg.tool_id / 2
    area = np.pi * (ro * ro - ri * ri)
    for pid in order:
        p = des.pieces[pid]
        P0, U, V, N = p.plane.frame()
        mat = Polygon(des.outline_uv(p), [h[::-1] for h in des.hole_polys_uv(p)]).buffer(0)
        pins = des.own_pins(p)
        for q in pins:
            m, c, _ = tool_manifold(des, p, q)
            uv = p.plane.to_local(c[None])[0]
            foot = Point(uv).buffer(ro, 48).difference(Point(uv).buffer(ri, 48)) if ri > 0 else \
                Point(uv).buffer(ro, 48)
            frac = mat.intersection(foot).area / foot.area
            worst_frac = min(worst_frac, frac)
            if frac < 0.4:
                issues.append({"type": "assembly-tool-footprint", "a": f"piece:{pid}", "pin": q.id,
                               "value": round(frac, 3), "severity": "warning", "gate": "assembly_feasibility",
                               "what": "press tool face lies mostly over a hole or off the plate edge"})
            for o in placed:
                if _box_overlap(m, pieces[o]) and intersection_volume(m, pieces[o]) > VOL_EPS:
                    issues.append({"type": "assembly-tool-access", "a": f"piece:{pid}", "b": f"piece:{o}",
                                   "pin": q.id, "severity": "warning", "gate": "assembly_feasibility",
                                   "what": "press tool (real geometry, see tool_axis) hits an "
                                           "earlier piece; press by hand/finger or reorder"})
            pr = cfg.mechanics.press_force_n / max(len(pins), 1) / max(area * frac, 1e-6)
            worst_p = max(worst_p, pr)
        # R4-10: force TRANSMISSION model (explicit). By plate equilibrium
        # the pins together carry the force the tool transmits to the plate,
        # so the TOTAL horizontal pin load = horizontal component of that
        # force (the shoulders are part of the pins: a shoulder reaction
        # along the plate normal still bends the pin).
        #  A  vertical stroke, self-aligning pad, frictionless pad contact:
        #     the pad can only push along N; vertical part F -> |F_N| =
        #     F / cos(th), horizontal F tan(th)        (default -Z tool)
        #  B  force F applied along the plate normal (normal tool):
        #     horizontal F sin(th), vertical F cos(th)
        #  C  vertical stroke with enough pad friction to transmit a purely
        #     vertical force: horizontal 0 (NOT assumed - friction unmeasured)
        # Screening value = max over A, B = F tan(th) (one pin may carry it).
        # This is NOT a general upper bound: a sideways hand force or pad
        # friction acting the other way (force inside the friction cone,
        # up to tan(th + phi)) can exceed it -> kit A13 measures it.
        F = cfg.mechanics.press_force_n
        th = p.plane.tilt
        lat_A, lat_B = F * math.tan(th), F * math.sin(th)
        lat = max(lat_A, lat_B)
        lateral.append({"piece": p.label, "tilt_deg": round(math.degrees(th), 2),
                        "F_vertical_n": round(F, 3),
                        "model_A_frictionless_pad_horizontal_n": round(lat_A, 3),
                        "model_B_normal_force_horizontal_n": round(lat_B, 3),
                        "model_B_normal_force_axial_n": round(F * math.cos(th), 3),
                        "model_C_full_friction_horizontal_n": 0.0,
                        "F_lateral_n": round(lat, 3),
                        "F_axial_n": round(F * math.cos(th), 3),
                        "normal_tool_lean_mm": round(cfg.tool_len * math.sin(th), 3),
                        "status": "screening under stated contact models; friction UNVALIDATED"})
        if pins:
            from .mechanics import allowable_short, pin_sections
            z_load = float(p.plane.bottom_z(pins[0].x, pins[0].y, des.t)) + des.t / 2
            sec = pin_sections(des, pins[0], lat, z_load)
            peak = max(v["sigma_peak_mpa"] for v in sec.values() if isinstance(v, dict))
            worst_lat = max(worst_lat, peak)
            if peak > allowable_short(cfg):
                issues.append({"type": "assembly-press-lateral", "a": f"piece:{pid}", "value": round(peak, 3),
                               "limit": round(allowable_short(cfg), 3), "severity": "warning",
                               "gate": "mechanical_screening",
                               "what": f"press force {F:g} N at {math.degrees(th):.1f} deg puts {lat:.2f} N "
                                       "laterally on one pin: peak bending above the short-term screening value"})
        placed.append(pid)
    return {"issues": issues,
            "summary": {"tool_od_mm": cfg.tool_d, "tool_id_mm": cfg.tool_id, "tool_len_mm": cfg.tool_len,
                        "orientation": ("vertical force line (-Z, = assembly path) with a self-aligning pad"
                                        if getattr(cfg, "tool_axis", "normal") == "vertical"
                                        else "along the plate normal, centred over each own pin"),
                        "max_lateral_pin_stress_press_mpa": round(worst_lat, 4),
                        "lateral_load": lateral,
                        "pad_t_mm": cfg.tool_pad_t, "min_footprint_on_material": round(worst_frac, 3),
                        "max_face_pressure_mpa": round(worst_p, 4)}}
