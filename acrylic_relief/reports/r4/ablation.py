"""R4-12 ablation: the SAME built design (geometry, pins, SKUs, holes, seed,
tolerance inputs) re-evaluated with the worst-case model switches flipped one
at a time, from the R2 model (E0) to the full R4 model (E6). E7 = full R4
optimiser (geometry allowed to change) = reports/r4/summary.json.

Usage: PYTHONPATH=. python reports/r4/ablation.py out.json [datasets...]"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np  # noqa: E402

from acrylic_relief import worstcase as wc  # noqa: E402
from acrylic_relief.tolerance import _load_deflection  # noqa: E402
from conftest import build  # noqa: E402

STEPS = [
    ("E0_R2_model", dict(flatness="r2", xy_coupling=False, remainder_inside=False, omega_independent=False,
                         common_mode_extra=True, load_deflection=True, plane_change_stretch=False)),
    ("E1_flatness_pm_f_per_contact", dict(flatness="r3")),
    ("E2_xy_to_z_coupling", dict(xy_coupling=True)),
    ("E3_rotation_remainder_inside_R3", dict(remainder_inside=True)),
    ("E4_common_mode_not_added_again_R3", dict(common_mode_extra=False)),
    ("E5_independent_omega_bound_R4", dict(omega_independent=True)),
    ("E6_plane_change_stretch_R4_full", dict(plane_change_stretch=True)),
]
KEYS = ["tilt_error_deg", "height_error_mm", "M_inplane_mm", "H_vertical_mm", "D_normal_mm"]


def evaluate(des, holes, ld):
    rows = {}
    for pid, p in des.pieces.items():
        if not des.own_pins(p):
            continue
        env = wc.piece_envelope(des, p, holes=holes[pid], load_deflection=ld[pid])
        rows[pid] = {k: env[k] for k in KEYS}
        rows[pid]["closure_any_mm"] = round(wc.closure_any(env), 4)
    out = {}
    for k in KEYS + ["closure_any_mm"]:
        v = np.array([r[k] for r in rows.values()])
        out[k] = {"max": round(float(v.max()), 4), "mean": round(float(v.mean()), 4)}
    return out


def main():
    dst = sys.argv[1]
    names = sys.argv[2:] or ["portrait_voronoi", "cat_triangles", "geometric_quads", "slivers", "calibration"]
    res = {}
    base = dict(wc.MODEL)
    for nm in names:
        t0 = time.time()
        des = build(nm)  # built with the full R4 model (defaults)
        holes = {pid: {h["pin"]: h for h in des.holes_uv(p) if h["kind"] == "seat"} for pid, p in des.pieces.items()}
        ld = {pid: _load_deflection(des, p) for pid, p in des.pieces.items()}
        cur = {}
        res[nm] = {}
        for step, flags in STEPS:
            cur.update(flags)
            wc.MODEL.clear()
            wc.MODEL.update(base)
            wc.MODEL.update(cur)
            res[nm][step] = evaluate(des, holes, ld)
        # deflection contribution alone (on the full model)
        wc.MODEL.update(load_deflection=False)
        res[nm]["full_without_load_deflection"] = evaluate(des, holes, ld)
        wc.MODEL.clear()
        wc.MODEL.update(base)
        print(nm, "done", round(time.time() - t0, 1), flush=True)
    json.dump({"note": "fixed geometry per dataset (built with the R4 model); only the worst-case "
                       "model switches change between steps; cumulative E0 -> E6",
               "steps": [s for s, _ in STEPS], "results": res}, open(dst, "w"), indent=1)


if __name__ == "__main__":
    main()
