"""P0.10 - assembly path: swept volumes of the vertical drop.

All pins are pressed into the bare base first (nothing can obstruct that).
Each piece is then lowered along -Z from above everything onto its pins.
The space it passes through is the exact sweep of its solid along +Z:

    sweep(P) = union over convex parts K of P of hull(K, K + H z)

(the Minkowski sum distributes over unions, and for a convex K the sum with
a segment is the hull of the two end copies). P is decomposed into the
triangular prisms of its own extrusion (the plate is a tilted prism with
holes). Obstructions are measured as boolean intersection VOLUMES:

  * sweep(P) vs any pin that is not P's own  -> fixed obstacle: no order can
    fix it (pins are already installed) -> error.
  * sweep(P) vs P's own pins (lowered by eps)  -> the head must pass through
    the hole passage over the whole drop -> error if not.
  * sweep(P) vs final volume of Q -> P must be installed BEFORE Q (edge P->Q).
A cycle in that graph means no drop order exists -> error. The press tool
(a tube of diameter tool_d over each head) must reach the plate top without
hitting pieces installed earlier (warning). Disassembly is the reverse
order (same sweeps).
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
    # press-tool access: tube over each own head, from the plate top up
    tool_r = cfg.tool_d / 2
    placed: list[int] = []
    tool_warn = 0
    for pid in order:
        p = des.pieces[pid]
        for q in des.own_pins(p):
            ztop = float(p.plane.z(q.x, q.y)) + tool_r * p.plane.slope + 0.05
            col = Manifold.cylinder(H - ztop, tool_r, tool_r, 32).translate((q.x, q.y, ztop))
            for o in placed:
                if _box_overlap(col, pieces[o]) and intersection_volume(col, pieces[o]) > VOL_EPS:
                    issues.append({"type": "assembly-tool-access", "a": f"piece:{pid}", "b": f"piece:{o}",
                                   "pin": q.id, "severity": "warning",
                                   "what": "press tool over this pin hits an earlier piece; press by hand/finger"})
                    tool_warn += 1
        placed.append(pid)
    info = {"method": "exact swept volumes (manifold3d boolean), vertical drop",
            "constraint_edges": G.number_of_edges(), "fixed_pin_blocks": len(blocked),
            "cycle": cycle, "tool_access_warnings": tool_warn,
            "disassembly_order": [des.pieces[i].label for i in reversed(order)],
            "sweep_volumes_mm3": {des.pieces[k].label: round(float(v.volume()), 1) for k, v in sweeps.items()}}
    return order, issues, info
