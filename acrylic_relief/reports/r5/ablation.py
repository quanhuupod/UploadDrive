"""R5-11 ablation, two SEPARATE experiment types.

A. FROZEN-GEOMETRY VALIDATION: one design per dataset, built with the default
   (R5) model. Geometry, pins, SKUs, heads, hole contours and tolerance inputs
   are frozen (holes are computed ONCE and passed to piece_envelope); only the
   worst-case evaluation switches (worstcase.MODEL) change. SHA-256 hashes of
   every frozen item are recorded before and after each step and must match.
     E0..E6  cumulative R2 -> R4 correction groups (as in R4)
     F_*     the full R5 model and one switch flipped at a time (each stretch
             USE separately, R4 stretch formula, R4 remainder, no global
             Omega, uncertified fixed point)
B. FULL REGENERATION: the design is rebuilt with the switch flipped (hole
   contours / slot / pin placement may change; hashes differ by design):
     G_r5_default, G_no_stretch_in_holes, G_no_stretch_any,
     G_rib_centering_0p053 (two-spring example, UNVALIDATED sensitivity).

Metrics: tilt / height error, M / H / D, rotation bound, closure_any,
pairwise required gap (max over neighbouring pairs, R5 seam classes) and,
for regeneration, errors / bearing errors / widest visible opening.
Usage: PYTHONPATH=. python reports/r5/ablation.py out.json [datasets...]"""
import copy
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np  # noqa: E402

from acrylic_relief import worstcase as wc  # noqa: E402
from acrylic_relief.config import Config  # noqa: E402
from acrylic_relief.tolerance import _load_deflection  # noqa: E402
from conftest import build  # noqa: E402
from seam_classify import classify  # noqa: E402

E_STEPS = [
    ("E0_R2_model", dict(flatness="r2", xy_coupling=False, remainder_inside=False, omega_independent=False,
                         common_mode_extra=True, load_deflection=True, plane_change_stretch=False,
                         omega_global=False, fixed_point_certified=False, remainder="r4", stretch_formula="r4",
                         stretch_lift_sec=False)),
    ("E1_flatness_pm_f_per_contact", dict(flatness="r3")),
    ("E2_xy_to_z_coupling", dict(xy_coupling=True)),
    ("E3_rotation_remainder_inside_R3", dict(remainder_inside=True)),
    ("E4_common_mode_not_added_again_R3", dict(common_mode_extra=False)),
    ("E5_independent_omega_bound_R4", dict(omega_independent=True)),
    ("E6_plane_change_stretch_R4", dict(plane_change_stretch=True)),
]
F_STEPS = [
    ("F0_full_R5", {}),
    ("F1_no_stretch_support", dict(stretch_support=False)),
    ("F2_no_stretch_vertex", dict(stretch_vertex=False)),
    ("F3_no_stretch_lift_sec", dict(stretch_lift_sec=False)),
    ("F4_stretch_formula_R4", dict(stretch_formula="r4")),
    ("F5_remainder_R4_sqrt_factor", dict(remainder="r4")),
    ("F6_no_global_omega", dict(omega_global=False)),
    ("F7_fixed_point_uncertified", dict(fixed_point_certified=False)),
    ("F8_no_load_deflection", dict(load_deflection=False)),
]
KEYS = ["tilt_error_deg", "height_error_mm", "M_inplane_mm", "H_vertical_mm", "D_normal_mm", "rot_max_rad",
        "omega_independent_bound_rad"]


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def hashes(des, holes):
    r = lambda a: np.round(np.asarray(a, float), 9).tolist()  # noqa: E731
    return {
        "input_polygons": _h({pid: r(p.design_poly) for pid, p in des.pieces.items()}),
        "nominal_planes": _h({pid: r([p.plane.cx, p.plane.cy, p.plane.zc, p.plane.gx, p.plane.gy])
                              for pid, p in des.pieces.items()}),
        "pin_positions": _h({q.id: r([q.x, q.y]) for q in des.pins.values()}),
        "pin_skus": _h({q.id: [q.code(des.lib), des.pin_head(q)] for q in des.pins.values()}),
        "hole_contours": _h({pid: {k: {kk: (r(vv) if isinstance(vv, np.ndarray) else vv)
                                       for kk, vv in h.items()} for k, h in hh.items()}
                             for pid, hh in holes.items()}),
        "seam_geometry": _h({pid: r(des.top_poly(p)) for pid, p in des.pieces.items()}),
        "tolerance_profile": _h(vars(des.cfg.tolerances)),
    }


def evaluate(des, holes, ld):
    rows, envs = {}, {}
    for pid, p in des.pieces.items():
        if not des.own_pins(p):
            continue
        env = wc.piece_envelope(des, p, holes=holes[pid], load_deflection=ld[pid])
        envs[pid] = env
        rows[pid] = {k: env[k] for k in KEYS}
        rows[pid]["closure_any_mm"] = round(wc.closure_any(env), 4)
    out = {}
    for k in KEYS + ["closure_any_mm"]:
        v = np.array([r[k] for r in rows.values()])
        out[k] = {"max": round(float(v.max()), 4), "mean": round(float(v.mean()), 4)}
    seams = classify(des, envs)
    g = np.array([s["g_req_mm"] for s in seams]) if seams else np.zeros(1)
    out["pairwise_g_req_mm"] = {"max": round(float(g.max()), 4), "median": round(float(np.median(g)), 4)}
    out["seam_classes"] = {c: sum(1 for s in seams if s["class"] == c)
                           for c in ("CERTIFIED_SAFE", "CERTIFIABLE", "BOUND_INFEASIBLE")}
    out["visible_opening_max_mm"] = round(max((s["visible_opening_mm"] for s in seams), default=0.0), 4)
    return out


def regen_metrics(des):
    s = des.report["summary"]
    iss = des.report["issues"]
    return {"errors": s["errors"], "widest_gap_mm": s.get("widest_gap_mm"), "tilt_deg_max": s["tilt_deg_max"],
            "bearing_errors": sum(1 for i in iss if i["type"] == "tolerance-bearing_contour_ok"),
            "error_types": sorted({i["type"] for i in iss if i["severity"] == "error"}),
            "gates": {k: (v.get("status") if isinstance(v, dict) else v) for k, v in des.report["gates"].items()}}


def main():
    dst = sys.argv[1]
    names = sys.argv[2:] or ["portrait_voronoi", "cat_triangles", "geometric_quads", "slivers", "calibration"]
    base = dict(wc.MODEL)
    res = {}
    for nm in names:
        t0 = time.time()
        wc.MODEL.clear()
        wc.MODEL.update(base)
        des = build(nm, key=nm + "_r5_default")
        holes = {pid: {h["pin"]: h for h in des.holes_uv(p) if h["kind"] == "seat"} for pid, p in des.pieces.items()}
        ld = {pid: _load_deflection(des, p) for pid, p in des.pieces.items()}
        h0 = hashes(des, holes)
        frozen = {"hashes": h0, "hashes_identical_all_steps": True, "steps": {}}
        cur = {}
        for step, flags in E_STEPS:
            cur.update(flags)
            wc.MODEL.clear()
            wc.MODEL.update(base)
            wc.MODEL.update(cur)
            frozen["steps"][step] = evaluate(des, holes, ld)
            frozen["hashes_identical_all_steps"] &= hashes(des, holes) == h0
        for step, flags in F_STEPS:
            wc.MODEL.clear()
            wc.MODEL.update(base)
            wc.MODEL.update(flags)
            frozen["steps"][step] = evaluate(des, holes, ld)
            frozen["hashes_identical_all_steps"] &= hashes(des, holes) == h0
        wc.MODEL.clear()
        wc.MODEL.update(base)
        regen = {"G_r5_default": {**regen_metrics(des), "hashes": h0}}
        for gname, flags, cfg in [("G_no_stretch_in_holes", dict(stretch_holes=False), None),
                                  ("G_no_stretch_any", dict(plane_change_stretch=False), None),
                                  ("G_rib_centering_0p053", {}, "rib")]:
            wc.MODEL.clear()
            wc.MODEL.update(base)
            wc.MODEL.update(flags)
            c = None
            if cfg == "rib":
                c = Config()
                c.tolerances = copy.deepcopy(c.tolerances)
                c.tolerances.rib_centering_error = 0.0533
            d2 = build(nm, cfg=c, key=f"{nm}_{gname}")
            h2 = hashes(d2, {pid: {h["pin"]: h for h in d2.holes_uv(p) if h["kind"] == "seat"}
                             for pid, p in d2.pieces.items()})
            regen[gname] = {**regen_metrics(d2), "hashes": h2,
                            "geometry_changed": {k: h2[k] != h0[k] for k in h0}}
        wc.MODEL.clear()
        wc.MODEL.update(base)
        res[nm] = {"frozen_validation": frozen, "full_regeneration": regen}
        print(nm, "done", round(time.time() - t0, 1), "hashes identical:", frozen["hashes_identical_all_steps"],
              flush=True)
    json.dump({"note": __doc__, "results": res}, open(dst, "w"), indent=1)


if __name__ == "__main__":
    main()
