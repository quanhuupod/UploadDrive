"""Render reports/r5/ablation.json as markdown tables (reports/r5/ablation_table.md)."""
import json
import sys

src = sys.argv[1] if len(sys.argv) > 1 else "reports/r5/ablation.json"
dst = sys.argv[2] if len(sys.argv) > 2 else "reports/r5/ablation_table.md"
R = json.load(open(src))["results"]
out = []
for ds, r in R.items():
    fv = r["frozen_validation"]
    out.append(f"\n### {ds} — frozen (hashes identical all steps: {fv['hashes_identical_all_steps']})\n")
    out.append("| step | tilt err max ° | M max | H max | D max | rot max rad | Ω_ind max | closure max | g_req max / median | SAFE/CERTIFIABLE/BOUND_INF | visible max |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for k, m in fv["steps"].items():
        sc = m.get("seam_classes", {})
        out.append(f"| {k} | {m['tilt_error_deg']['max']} | {m['M_inplane_mm']['max']} | {m['H_vertical_mm']['max']} | "
                   f"{m['D_normal_mm']['max']} | {m['rot_max_rad']['max']} | {m['omega_independent_bound_rad']['max']} | "
                   f"{m['closure_any_mm']['max']} | {m['pairwise_g_req_mm']['max']} / {m['pairwise_g_req_mm']['median']} | "
                   f"{sc.get('CERTIFIED_SAFE')}/{sc.get('CERTIFIABLE')}/{sc.get('BOUND_INFEASIBLE')} | {m.get('visible_opening_max_mm')} |")
    rg = r.get("full_regeneration", {})
    if rg:
        out.append(f"\n{ds} — full regeneration (hashes are expected to differ)\n")
        keys = None
        for k, m in rg.items():
            if keys is None:
                keys = [x for x in m if not isinstance(m[x], dict) or "max" in m[x]]
                out.append("| run | " + " | ".join(keys) + " |")
                out.append("|---|" + "---|" * len(keys))
            cells = []
            for x in keys:
                v = m.get(x)
                cells.append(str(v["max"]) if isinstance(v, dict) and "max" in v else str(v))
            out.append(f"| {k} | " + " | ".join(cells) + " |")
open(dst, "w").write("\n".join(out) + "\n")
print("\n".join(out))
