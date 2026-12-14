"""Before/after metrics on the 5 datasets (same keys as reports/baseline).

Usage:  PYTHONPATH=. python reports/run_metrics.py reports/after/summary.json [--set key=val ...]
"""
import json
import sys
import time

import numpy as np

from acrylic_relief.cli import _apply_sets  # noqa
from acrylic_relief.config import Config
from acrylic_relief.inputs import load_polygons
from acrylic_relief.solver import build_design

DATASETS = {"portrait_voronoi": None, "cat_triangles": None, "geometric_quads": None, "slivers": None,
            "calibration": "configs/calibration.json"}


def metrics(des, runtime):
    r = des.report
    s = dict(r["summary"])
    notes = r["build_notes"]
    merges = [n for n in notes if n["type"] == "merged"]
    s["runtime_s"] = round(runtime, 2)
    s["merges"] = len(merges)
    s["merges_color_changed"] = sum(1 for n in merges if n.get("color_changed"))
    s["art_rms_mean"] = round(float(np.mean([v["rms_to_art_mm"] for v in des.meta["seat_fit"].values()])), 3)
    ad = r.get("artistic_deviation") or {}
    s["art_vertex_dev_max_mm"] = ad.get("max_abs_mm")
    s["art_vertex_dev_rms_mean_mm"] = ad.get("rms_mean_mm")
    s["pin_skus_finished"] = len(r["pin_type_counts"])
    s["pin_skus_base"] = len({q.seat(des.lib).sku for q in des.pins.values()})
    tol = (r.get("tolerance") or {}).get("summary", {})
    for k in ("max_tilt_error_deg", "max_height_error_mm", "max_drift_rss_mm", "max_drift_worst_mm", "max_play_mm",
              "max_normal_motion_mm", "min_support_height_mm", "support_height_required_mm", "stack",
              "meets_targets_worst_case", "monte_carlo"):
        s["tol_" + k] = tol.get(k)
    s["gates"] = {k: (v.get("status") if isinstance(v, dict) else v) for k, v in (r.get("gates") or {}).items()}
    s["tol_assembly_mc_min"] = min((v.get("assembly_success_mc", 1.0) for v in
                                    (r.get("tolerance") or {}).get("pieces", {}).values()), default=None)
    ld = (r.get("loads") or {}).get("summary", {})
    s["sigma_peak_single_pin_mpa"] = ld.get("max_sigma_peak_single_pin_mpa")
    s["pullout_needed_max_n"] = ld.get("max_pullout_needed_n")
    s["hertz_p0_press_max_mpa"] = ld.get("max_hertz_press_mpa")
    s["tensile_edge_press_est_max_mpa"] = ld.get("max_tensile_edge_press_est_mpa")
    ap = r.get("assembly_path") or {}
    s["assembly_feasible"] = not any(i["type"].startswith("assembly-") and i["severity"] == "error"
                                     for i in r["issues"])
    s["assembly_constraint_edges"] = ap.get("constraint_edges")
    s["min_piece_clearance_mm"] = _min_clear(des)
    s["error_types"] = sorted({i["type"] for i in r["issues"] if i["severity"] == "error"})
    s["warning_types"] = sorted({i["type"] for i in r["issues"] if i["severity"] == "warning"})
    return s


def _min_clear(des):
    from acrylic_relief.collision import Checker, min_piece_distances
    ch = getattr(des, "_checker", None) or Checker(des)
    d = min_piece_distances(des, ch)
    return round(min(d.values()), 4) if d else None


def main():
    out = sys.argv[1]
    sets = [a.split("=", 1) for a in sys.argv[2:] if "=" in a]
    res = {}
    for name, cfgp in DATASETS.items():
        cfg = Config.load(cfgp)
        if sets:
            _apply_sets(cfg, [f"{k}={v}" for k, v in sets])
        W, H, polys = load_polygons(f"data/{name}.json")
        t = time.time()
        des = build_design(polys, W, H, cfg, name, log=print)
        res[name] = metrics(des, time.time() - t)
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
