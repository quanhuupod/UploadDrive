"""R4-13..16 feasibility analysis (NOT an optimiser): for every pair of
neighbouring plates, the worst-case 3D separation that must exist at the
seam is   g_req = gap_touch + closure_P(n) + closure_Q(-n)   along the
nominal separating direction n (worstcase.closure). Any seam allocation /
separating-direction / junction optimisation keeps this requirement, so
  * a pair with g_req > 2.5 mm cannot meet the 2.5 mm visible-gap limit
    where the two plates meet at similar height (the seam IS the gap), and
  * a symmetric 120 deg triple junction with seams g has an opening
    2 g / sqrt(3): g_req > 2.165 mm there already exceeds 2.5 mm.
Reported per dataset: distribution of g_req, count above 2.165 / 2.5.
Usage: PYTHONPATH=. python reports/r4/seam_bound.py out.json [datasets]"""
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


def main():
    dst = sys.argv[1]
    names = sys.argv[2:] or ["portrait_voronoi", "cat_triangles", "geometric_quads", "slivers", "calibration"]
    out = {}
    for nm in names:
        des = build(nm)
        env = {pid: wc.piece_envelope(des, p, load_deflection=_load_deflection(des, p))
               for pid, p in des.pieces.items() if des.own_pins(p)}
        poly = {pid: Polygon(des.top_poly(p)) for pid, p in des.pieces.items()}
        g = []
        ids = list(env)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if poly[a].distance(poly[b]) > 6.0:
                    continue
                pa, pb = nearest_points(poly[a], poly[b])
                A = des.pieces[a].plane.lift(np.array([[pa.x, pa.y]]))[0]
                B = des.pieces[b].plane.lift(np.array([[pb.x, pb.y]]))[0]
                d = B - A
                if np.linalg.norm(d) < 1e-9:
                    continue
                n = d / np.linalg.norm(d)
                req = (des.cfg.gap_touch + wc.closure(env[a], des.pieces[a].plane.normal, n)
                       + wc.closure(env[b], des.pieces[b].plane.normal, -n))
                g.append(req)
        g = np.array(g)
        out[nm] = {"pairs": int(len(g)), "g_req_max_mm": round(float(g.max()), 3),
                   "g_req_median_mm": round(float(np.median(g)), 3),
                   "pairs_above_2p165": int((g > 2.165).sum()), "pairs_above_2p5": int((g > 2.5).sum()),
                   "gap_touch": des.cfg.gap_touch}
        print(nm, out[nm], flush=True)
    json.dump(out, open(dst, "w"), indent=1)


if __name__ == "__main__":
    main()
