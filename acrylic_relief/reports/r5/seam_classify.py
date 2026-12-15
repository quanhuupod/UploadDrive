"""R5-12: seam classification (NOT an optimiser).

For a pair of neighbouring plates P, Q and the nominal separating direction
n (nearest points of the lifted outlines):
    g_req = gap_touch + closure_P(n) + closure_Q(-n)
is a SUFFICIENT safety requirement (closures are conservative upper bounds),
NOT a necessary one. Classes:
  CERTIFIED_SAFE    nominal 3D separation >= g_req AND visible opening <= limit
  CERTIFIABLE       g_req <= limit, but the current seam does not reach it
  BOUND_INFEASIBLE  g_req > limit: THIS bound cannot certify any seam within
                    the visible limit. Not a proof of design infeasibility.
  DESIGN_INFEASIBLE only with a necessary-condition certificate (an exact
                    witness realisation that closes more than limit -
                    gap_touch). None is computed here -> never issued.
  UNKNOWN           otherwise.
'visible_opening_mm' is the front-view (XY) distance of the nominal top
outlines; 'separation_3d_mm' the 3D distance used for collision.
Usage: PYTHONPATH=. python reports/r5/seam_classify.py out.json [datasets]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from shapely.ops import nearest_points  # noqa: E402

from acrylic_relief import worstcase as wc  # noqa: E402
from acrylic_relief.tolerance import _load_deflection  # noqa: E402
from conftest import build  # noqa: E402

LIMIT = 2.5


def classify(des, env):
    poly = {pid: Polygon(des.top_poly(p)) for pid, p in des.pieces.items()}
    rows = []
    ids = list(env)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            vis = poly[a].distance(poly[b])
            if vis > 6.0:
                continue
            pa, pb = nearest_points(poly[a], poly[b])
            A = des.pieces[a].plane.lift(np.array([[pa.x, pa.y]]))[0]
            B = des.pieces[b].plane.lift(np.array([[pb.x, pb.y]]))[0]
            d = B - A
            sep = float(np.linalg.norm(d))
            if sep < 1e-9:
                continue
            n = d / sep
            req = (des.cfg.gap_touch + wc.closure(env[a], des.pieces[a].plane.normal, n)
                   + wc.closure(env[b], des.pieces[b].plane.normal, -n))
            if req > LIMIT:
                cls = "BOUND_INFEASIBLE"
            elif sep >= req and vis <= LIMIT:
                cls = "CERTIFIED_SAFE"
            else:
                cls = "CERTIFIABLE"
            rows.append({"pair": [a, b], "g_req_mm": round(req, 4), "separation_3d_mm": round(sep, 4),
                         "visible_opening_mm": round(vis, 4), "class": cls})
    return rows


def main():
    dst = sys.argv[1]
    names = sys.argv[2:] or ["portrait_voronoi", "cat_triangles", "geometric_quads", "slivers", "calibration"]
    out = {}
    for nm in names:
        des = build(nm)
        env = {pid: wc.piece_envelope(des, p, load_deflection=_load_deflection(des, p))
               for pid, p in des.pieces.items() if des.own_pins(p)}
        rows = classify(des, env)
        g = np.array([r["g_req_mm"] for r in rows])
        cnt = {c: sum(1 for r in rows if r["class"] == c)
               for c in ("CERTIFIED_SAFE", "CERTIFIABLE", "BOUND_INFEASIBLE", "DESIGN_INFEASIBLE", "UNKNOWN")}
        out[nm] = {"pairs": len(rows), "classes": cnt, "g_req_max_mm": round(float(g.max()), 3),
                   "g_req_median_mm": round(float(np.median(g)), 3),
                   "pairs_g_req_above_2p165": int((g > 2.165).sum()), "rows": rows,
                   "note": "g_req is sufficient, not necessary: BOUND_INFEASIBLE does not prove design infeasibility"}
        print(nm, {k: v for k, v in out[nm].items() if k != "rows"}, flush=True)
    json.dump(out, open(dst, "w"), indent=1)


if __name__ == "__main__":
    main()
