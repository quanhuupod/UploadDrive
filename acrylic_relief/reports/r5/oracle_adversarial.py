"""R5-07: oracle runs = algorithmically independent EXACT pose reconstruction
(oracle.PlateOracle) vs the engine bound, on random + ADVERSARIAL tolerance
realisations. This is evidence on the TESTED cases only, not a certified
worst-case proof. Shared assumptions with the engine (NOT independent):
rigid rib centring of A/B (or the same rib_centering_error), LMC hole
geometry, the tolerance box and its realisation variables, rigid contact.

Adversarial search: from the worst random realisation, greedy single-variable
mutations (axis-error directions on an 8-point compass, sign flips of the
scalar errors, extreme magnitudes) accepted when the max directional ratio
oracle / engine grows. Status per realisation: 'witness' (exact feasible
pose found) or 'unknown_no_witness' (local search found none - NOT
infeasibility).
Usage: PYTHONPATH=. python reports/r5/oracle_adversarial.py DATASET N_RANDOM N_PIECES N_MUT"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np  # noqa: E402

from acrylic_relief.oracle import PlateOracle, default_dirs  # noqa: E402
from acrylic_relief.worstcase import closure, closure_any, piece_envelope  # noqa: E402
from conftest import build  # noqa: E402


def ratio(o, r, bound, ball):
    m = o.max_displacement(r, default_dirs, w_max=0.03, n_w=61)
    if not m["feasible"]:
        return None, m["status"]
    mp = m["max_proj"].max(axis=0)
    return (float(np.max(mp / bound)), float(m["max_norm"].max() / ball)), m["status"]


def mutate(o, r, rng):
    tp = o.tp
    r2 = {k: {kk: (vv.copy() if isinstance(vv, np.ndarray) else vv) for kk, vv in v.items()} for k, v in r.items()}
    q = rng.choice(list(r2))
    var = rng.choice(["e0", "tilt", "f", "dz", "dR", "drf"])
    a = rng.integers(0, 8) * math.pi / 4
    u = np.array([math.cos(a), math.sin(a)])
    if var == "e0":
        r2[q]["e0"] = (tp.base_hole_pos + tp.plug_play) * u
    elif var == "tilt":
        r2[q]["tilt"] = math.tan(math.radians(tp.perpendicularity_deg)) * u
    elif var == "f":
        r2[q]["f"] = tp.hole_pos * u
    elif var == "dz":
        r2[q]["dz"] = rng.choice([-1, 1]) * tp.shoulder_z + rng.choice([-1, 1]) * tp.base_flatness
    elif var == "dR":
        r2[q]["dR"] = -r2[q]["dR"] if r2[q]["dR"] else tp.tol("seat_d") / 2
    else:
        r2[q]["drf"] = -r2[q]["drf"] if r2[q]["drf"] else tp.fillet_r
    return r2


def main():
    name, NR, NP, NM = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    t0 = time.time()
    des = build(name)
    tp = des.cfg.tolerances
    rng = np.random.default_rng(0)
    out = {"dataset": name, "pieces": [], "status_counts": {}}
    for pid, p in list(des.pieces.items())[:NP]:
        if len(des.own_pins(p)) < 3:
            continue
        o = PlateOracle(des, p)
        N = p.plane.normal
        env = piece_envelope(des, p)
        bound = np.array([closure(env, N, n) - tp.acrylic_t * abs(n @ N) for n in default_dirs(N)])
        ball = closure_any(env) - tp.acrylic_t
        best, best_r = (-1.0, -1.0), None
        for k in range(NR):
            r = o.realise(rng, extreme=(k % 2 == 0))
            val, st = ratio(o, r, bound, ball)
            out["status_counts"][st] = out["status_counts"].get(st, 0) + 1
            if val is not None and val[0] > best[0]:
                best, best_r = val, r
        rand_best = best
        for _ in range(NM if best_r is not None else 0):
            r2 = mutate(o, best_r, rng)
            val, st = ratio(o, r2, bound, ball)
            out["status_counts"][st] = out["status_counts"].get(st, 0) + 1
            if val is not None and val[0] > best[0]:
                best, best_r = val, r2
        out["pieces"].append({"piece": pid, "tilt_error_deg": env["tilt_error_deg"],
                              "random_max_dir_ratio": round(rand_best[0], 4),
                              "adversarial_max_dir_ratio": round(best[0], 4),
                              "adversarial_norm_ratio": round(best[1], 4)})
        print(out["pieces"][-1], out["status_counts"], round(time.time() - t0), flush=True)
    out["max_dir_ratio"] = max(x["adversarial_max_dir_ratio"] for x in out["pieces"])
    out["note"] = __doc__
    json.dump(out, open(f"reports/r5/oracle_adversarial_{name}.json", "w"), indent=1)
    print("SUMMARY", name, out["max_dir_ratio"], out["status_counts"])


if __name__ == "__main__":
    main()
