"""R4-01/02: exact SKU tilt windows (both thresholds independent) and the
three tilt-capability quantities. Usage: PYTHONPATH=. python reports/r4/sku_tables.py"""
import csv
import json

from acrylic_relief.config import Config
from acrylic_relief.pins import PinLibrary
from acrylic_relief.worstcase import sku_tilt_table, tilt_capability

CASES = {"t3_default": (None, 3.0), "t2_default_heads": (None, 2.0), "t2_config": ("configs/prototype_150_t2.json", 2.0)}
cap_out = {}
for name, (cfgp, t) in CASES.items():
    c = Config.load(cfgp)
    lib = PinLibrary(c.pins)
    rows = sku_tilt_table(c, lib, t)
    with open(f"reports/r4/sku_tilt_table_{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cap_out[name] = {"worst": tilt_capability(c, lib, t, 0.7, worst=True),
                     "nominal": tilt_capability(c, lib, t, 0.0, worst=False)}
    print(name, {k: cap_out[name]["worst"][k] for k in ("contiguous_from_zero_deg", "max_individually_feasible_deg", "gaps_deg", "meets_requested") if k in cap_out[name]["worst"]})
json.dump(cap_out, open("reports/r4/tilt_capability.json", "w"), indent=1, default=str)
