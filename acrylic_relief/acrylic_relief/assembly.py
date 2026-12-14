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


def tool_manifold(des, p, q) -> tuple[Manifold, np.ndarray, np.ndarray]:
    """Press tool solid on the top face of plate p over pin q, axis along
    the plate normal. Returns (solid, contact centre 3D, normal)."""
    cfg = des.cfg
    N = p.plane.normal
    c = p.plane.lift(np.array([q.xy]))[0]
    ro, ri = cfg.tool_d / 2, cfg.tool_id / 2
    m = Manifold.cylinder(cfg.tool_len, ro, ro, 48)
    if ri > 0:
        m = m - Manifold.cylinder(cfg.tool_len + 2, ri, ri, 48).translate((0, 0, -1))
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(z, N)
    s, cth = np.linalg.norm(v), float(z @ N)
    if s < 1e-12:
        Rm = np.eye(3)
    else:
        k = v / s
        Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rm = np.eye(3) + s * Kx + (1 - cth) * Kx @ Kx
    T = np.column_stack([Rm, c + 0.01 * N])
    return m.transform(T), c, N


def press_tool_checks(des, order, pieces) -> dict:
    from shapely.geometry import Point, Polygon
    cfg = des.cfg
    issues, worst_p, worst_frac = [], 0.0, 1.0
    placed = []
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
                                   "what": "press tool (real geometry, along the plate normal) hits an "
                                           "earlier piece; press by hand/finger or reorder"})
            pr = cfg.mechanics.press_force_n / max(len(pins), 1) / max(area * frac, 1e-6)
            worst_p = max(worst_p, pr)
        placed.append(pid)
    return {"issues": issues,
            "summary": {"tool_od_mm": cfg.tool_d, "tool_id_mm": cfg.tool_id, "tool_len_mm": cfg.tool_len,
                        "orientation": "along the plate normal, centred over each own pin",
                        "pad_t_mm": cfg.tool_pad_t, "min_footprint_on_material": round(worst_frac, 3),
                        "max_face_pressure_mpa": round(worst_p, 4)}}
