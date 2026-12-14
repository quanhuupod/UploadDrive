"""Physical Validation Kit (A/B/C) + measurement sheets + calibration.

Generates cut files, pin STLs and BLANK measurement sheets. Nothing here
invents a measured value: `calibrate` refuses to write a profile from empty
sheets and records the number of samples behind every number it writes.

Kit A  (coupons, per thickness 2 / 3 mm): kerf, round holes (clearance
       ladder), exact A holes and ellipse holes cut for 0/12/24/25 deg,
       centre-distance bars, base-hole/plug fit ladder; printed pins with head
       diameter / rib interference / shoulder fillet variants.
Kit B  single 3-pin plates built by the real engine at 0/12/24/25 deg, with
       the lowest and highest seat, short and long heads, retention options
       A (ribs) B (cap) C (snap) D (adhesive) and 1/2/3-pin variants;
       3 replicates each.
Kit C  a small real assembly (the calibration dataset, 3 plates / 9 pins).
"""
from __future__ import annotations

import csv
import json
import math
import os
from dataclasses import asdict

import numpy as np
from shapely.geometry import Point, Polygon, box

from .config import Config, ToleranceProfile
from .geometry import ellipse_points
from .geometry import Plane
from .meshes import cap_manifold, pin_manifold, to_trimesh
from .pins import PinLibrary, ellipse_hole, hole_from_passage, stadium

REPLICATES = 3

SHEETS = {
    "A1_kerf.csv": ["coupon", "thickness_mm", "nominal_outer_mm", "measured_outer_mm", "nominal_hole_d_mm",
                    "measured_hole_d_top_mm", "measured_hole_d_bottom_mm", "instrument", "operator", "date", "notes"],
    "A2_hole_fit.csv": ["coupon", "thickness_mm", "hole_id", "nominal_passage_d_mm", "pin_id", "pin_head_d_measured_mm",
                        "fit(jam|tight|slip|loose)", "insert_force_N", "notes"],
    "A3_center_distance.csv": ["coupon", "nominal_mm", "measured_mm", "instrument", "notes"],
    "A4_pin_dims.csv": ["pin_id", "variant", "nominal_head_d_mm", "measured_head_d_mm", "nominal_seat_d_mm",
                        "measured_seat_d_mm", "nominal_seat_z_mm", "measured_seat_z_mm", "perpendicularity_deg",
                        "print_orientation", "notes"],
    "A5_base_plug.csv": ["hole_id", "nominal_hole_d_mm", "plug_d_measured_mm", "fit(jam|press|slip|loose)",
                         "pin_tilt_after_press_deg", "notes"],
    "A6_rib_retention.csv": ["sample", "rib_interference_nominal_mm", "thickness_mm", "insert_force_N",
                             "pullout_force_N", "crack_or_craze(y/n)", "pullout_after_aging_N", "aging_h", "notes"],
    "B1_tilt_height.csv": ["sample", "nominal_tilt_deg", "measured_tilt_deg", "nominal_top_z_mm", "measured_top_z_mm",
                           "lateral_drift_mm", "rests_on_all_3(y/n)", "notes"],
    "B2_retention_options.csv": ["sample", "option(A_ribs|B_cap|C_snap|D_adhesive)", "assembly_time_s",
                                 "pullout_force_N", "visible(y/n)", "reusable(y/n)", "damage", "notes"],
    "B3_wall_hang.csv": ["sample", "hours", "drift_mm", "tilt_change_deg", "pin_broken(y/n)", "pin_loose(y/n)",
                         "crack(y/n)", "notes"],
    "C1_assembly.csv": ["step", "piece", "time_s", "problem", "manual_fix_needed(y/n)", "notes"],
}


def _drawing():
    from .export import Drawing
    return Drawing()


def _save(d, folder, name):
    d.save_svg(os.path.join(folder, name + ".svg"))
    d.save_dxf(os.path.join(folder, name + ".dxf"))


def kit_a(cfg: Config, out: str, t: float):
    lib = PinLibrary(cfg.pins)
    os.makedirs(out, exist_ok=True)
    rh = cfg.pins.tier_diams[-1] / 2
    k = cfg.kerf
    # A1 kerf + A2 hole ladder in one strip
    d = _drawing()
    cs = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40]
    W = 14 * len(cs) + 6
    strip = box(0, 0, W, 22)
    holes = []
    for i, c in enumerate(cs):
        holes.append(Point(8 + 14 * i, 11).buffer(rh + c, 128))
    plate = strip.difference(holes[0]) if holes else strip
    for h in holes[1:]:
        plate = plate.difference(h)
    d.shapely("CUT", plate.buffer(k / 2, join_style="mitre"))
    d.shapely("CUT_NOMINAL", plate)
    from .export import text_polys
    for i, c in enumerate(cs):
        for tp in text_polys(f"{c:.2f}", 8 + 14 * i, 3.0, 2.0):
            d.poly("ENGRAVE", tp)
    for tp in text_polys(f"A2 t{t:g} head d{2 * rh:g}", W / 2, 19.5, 2.0):
        d.poly("ENGRAVE", tp)
    _save(d, out, f"A1A2_kerf_hole_ladder_t{t:g}")
    # A2b: holes cut for tilted plates (exact A hole and ellipse) - cut flat,
    # tested on the tilt jig of kit B
    d = _drawing()
    x = 10
    for tilt in (0, 12, 24, 25):
        s = math.tan(math.radians(tilt))
        pl = Plane(0, 0, 10, s, 0)
        rho = rh + cfg.pins.hole_clearance
        uvA = hole_from_passage(pl, t, stadium((0, 0), rho, 0, (1, 0)))
        c, A, B, ang = ellipse_hole(pl, t, (0, 0), rho)
        uvE = ellipse_points(c, A, B, ang, 128, circumscribed=True)
        cp = box(x - 7, 0, x + 7, 30)
        cp = cp.difference(Polygon(uvA + [x, 9])).difference(Polygon(uvE + [x, 21]))
        d.shapely("CUT", cp.buffer(k / 2, join_style="mitre"))
        d.shapely("CUT_NOMINAL", cp)
        for tp in text_polys(f"{tilt}", x, 2.5, 2.0):
            d.poly("ENGRAVE", tp)
        x += 16
    _save(d, out, f"A2b_tilted_holes_t{t:g}")
    # A3 centre distance bars (30 / 60 / 90 mm)
    d = _drawing()
    for j, L in enumerate((30.0, 60.0, 90.0)):
        y = 12 * j
        bar = box(0, y, L + 12, y + 10).difference(Point(6, y + 5).buffer(rh + cfg.pins.hole_clearance, 128))
        bar = bar.difference(Point(6 + L, y + 5).buffer(rh + cfg.pins.hole_clearance, 128))
        d.shapely("CUT", bar.buffer(k / 2, join_style="mitre"))
        d.shapely("CUT_NOMINAL", bar)
    _save(d, out, f"A3_center_distance_t{t:g}")


def kit_a_base(cfg: Config, out: str):
    """A5: base-plate plug fit ladder (base thickness)."""
    d = _drawing()
    fits = [-0.10, -0.05, 0.0, 0.05, 0.10, 0.15]
    from .export import text_polys
    pl = box(0, 0, 12 * len(fits) + 4, 16)
    for i, f in enumerate(fits):
        pl = pl.difference(Point(8 + 12 * i, 9).buffer((cfg.pins.plug_d + f) / 2, 128))
    d.shapely("CUT", pl.buffer(cfg.kerf / 2, join_style="mitre"))
    d.shapely("CUT_NOMINAL", pl)
    for i, f in enumerate(fits):
        for tp in text_polys(f"{f:+.2f}", 8 + 12 * i, 2.5, 1.8):
            d.poly("ENGRAVE", tp)
    _save(d, out, f"A5_base_plug_ladder_t{cfg.base.thickness:g}")


def kit_a_pins(cfg: Config, out: str):
    """Printed pin variants (one seat height): head d, rib interference,
    shoulder fillet, retention options."""
    os.makedirs(out, exist_ok=True)
    rows = []
    base = cfg.pins
    import copy
    for name, mods in [("head_d-0.1", {"tier_diams": [base.tier_diams[0], base.tier_diams[1] - 0.1]}),
                       ("head_d+0.0", {}),
                       ("head_d+0.1", {"tier_diams": [base.tier_diams[0], base.tier_diams[1] + 0.1]}),
                       ("rib0.08", {"rib_interference": 0.08}), ("rib0.12", {"rib_interference": 0.12}),
                       ("rib0.16", {"rib_interference": 0.16}), ("rib0.20", {"rib_interference": 0.20}),
                       ("fillet0.0", {"seat_fillet": 0.0}), ("fillet0.2", {"seat_fillet": 0.2}),
                       ("fillet0.4", {"seat_fillet": 0.4}),
                       ("retA_ribs", {"retention": "ribs"}), ("retB_cap", {"retention": "cap"}),
                       ("retC_snap", {"retention": "snap"}), ("retD_adhesive", {"retention": "adhesive"})]:
        pc = copy.deepcopy(base)
        for kk, v in mods.items():
            setattr(pc, kk, v)
        lib = PinLibrary(pc)
        s = lib.seats[len(lib.seats) // 2]
        for h in lib.head_options():
            m = pin_manifold(lib, s, cfg.base.thickness, print_features=True, head=h)
            fn = f"pin_{name}_{lib.code(s, h)}.stl"
            to_trimesh(m).export(os.path.join(out, fn))
            rows.append([fn, name, s.z, h, pc.tier_diams[0], pc.tier_diams[1], pc.rib_interference,
                         pc.seat_fillet, pc.retention])
        if pc.retention == "cap":
            to_trimesh(cap_manifold(lib, s)).export(os.path.join(out, f"cap_{name}.stl"))
    with open(os.path.join(out, "pin_variants.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "variant", "seat_z", "head_len", "seat_d", "head_d", "rib_interference", "seat_fillet",
                    "retention"])
        w.writerows(rows)


def kit_b(cfg: Config, out: str, t: float):
    """Single plates built by the engine (tilt x seat extremes x heads)."""
    from .export import export_all
    from .inputs import InPoly
    from .solver import build_design
    os.makedirs(out, exist_ok=True)
    lst = []
    for tilt in (0, 12, 24, 25):
        for zlev, z in (("low", 9.0), ("high", 28.0)):
            c = Config.from_dict(cfg.to_dict())
            c.acrylic_t = t
            c.merge_small = False
            c.gap_max_visible = 1e3
            c.base.keyholes = False
            poly = InPoly("p", np.array([[3, 3], [47, 3], [47, 47], [3, 47]], float), "#c8c8c8",
                          {"z": z, "tilt_deg": tilt, "azimuth_deg": 90})
            name = f"B_t{t:g}_tilt{tilt}_{zlev}"
            des = build_design([poly], 50, 50, c, name, log=lambda *_: None)
            folder = os.path.join(out, name)
            export_all(des, folder, with_3d=False, with_render=False)
            s = des.report["summary"]
            lst.append({"sample": name, "replicates": REPLICATES, "tilt_target": tilt, "tilt_built": s["tilt_deg_max"],
                        "verdict": s["software_verdict"],
                        "pins": [q.code(des.lib) for q in des.pins.values()]})
    with open(os.path.join(out, f"kit_B_index_t{t:g}.json"), "w") as fh:
        json.dump(lst, fh, indent=1)
    return lst


def write_sheets(out: str):
    os.makedirs(out, exist_ok=True)
    for name, cols in SHEETS.items():
        p = os.path.join(out, name)
        if os.path.exists(p):
            continue  # never overwrite measured data
        with open(p, "w", newline="") as fh:
            csv.writer(fh).writerow(cols)


def build_kit(cfg: Config, out: str, with_b: bool = True):
    for t in (2.0, 3.0):
        kit_a(cfg, os.path.join(out, "A_coupons"), t)
    kit_a_base(cfg, os.path.join(out, "A_coupons"))
    kit_a_pins(cfg, os.path.join(out, "A_pins"))
    if with_b:
        for t in (3.0, 2.0):
            c = Config.load("configs/prototype_150_t2.json") if t == 2.0 and os.path.exists(
                "configs/prototype_150_t2.json") else cfg
            kit_b(c, os.path.join(out, "B_plates"), t)
    write_sheets(os.path.join(out, "measurements"))


# ------------------------------------------------------------ calibration
def _col(rows, name):
    vals = []
    for r in rows:
        v = (r.get(name) or "").strip()
        if v:
            vals.append(float(v))
    return np.array(vals)


def calibrate(sheets: str, base: ToleranceProfile | None = None) -> tuple[dict, list[str]]:
    """Tolerance profile from filled measurement sheets. Uses +-3 sigma of
    (measured - nominal). Fields without data keep the ASSUMED default and
    are listed as such. Raises if no sheet holds any data."""
    base = base or ToleranceProfile()
    prof = asdict(base)
    notes = []
    n_total = 0

    def read(name):
        p = os.path.join(sheets, name)
        if not os.path.exists(p):
            return []
        with open(p, newline="") as fh:
            return list(csv.DictReader(fh))

    a4 = read("A4_pin_dims.csv")
    dh = _col(a4, "measured_head_d_mm")
    nh = _col(a4, "nominal_head_d_mm")
    if len(dh) >= 5 and len(dh) == len(nh):
        prof["pin_d"] = float(3 * np.std(dh - nh) + abs(np.mean(dh - nh)))
        notes.append(f"pin_d from {len(dh)} pins")
        n_total += len(dh)
    zz, nz = _col(a4, "measured_seat_z_mm"), _col(a4, "nominal_seat_z_mm")
    if len(zz) >= 5 and len(zz) == len(nz):
        prof["shoulder_z"] = float(3 * np.std(zz - nz) + abs(np.mean(zz - nz)))
        notes.append(f"shoulder_z from {len(zz)} pins")
        n_total += len(zz)
    pp = _col(a4, "perpendicularity_deg")
    if len(pp) >= 5:
        prof["perpendicularity_deg"] = float(np.max(np.abs(pp)))
        notes.append(f"perpendicularity from {len(pp)} pins")
        n_total += len(pp)
    a1 = read("A1_kerf.csv")
    mo, no = _col(a1, "measured_outer_mm"), _col(a1, "nominal_outer_mm")
    if len(mo) >= 3 and len(mo) == len(no):
        prof["kerf"] = float(3 * np.std(mo - no))
        notes.append(f"kerf scatter from {len(mo)} coupons (set cfg.kerf from the mean separately)")
        n_total += len(mo)
    ht, hb = _col(a1, "measured_hole_d_top_mm"), _col(a1, "measured_hole_d_bottom_mm")
    nhd = _col(a1, "nominal_hole_d_mm")
    if len(ht) >= 3 and len(ht) == len(hb) == len(nhd):
        prof["hole_d"] = float(3 * np.std(ht - nhd) + abs(np.mean(ht - nhd)))
        prof["hole_taper"] = float(np.max(np.abs(ht - hb)))
        notes.append(f"hole_d / taper from {len(ht)} holes")
        n_total += len(ht)
    a3 = read("A3_center_distance.csv")
    cm, cn = _col(a3, "measured_mm"), _col(a3, "nominal_mm")
    if len(cm) >= 3 and len(cm) == len(cn):
        prof["hole_pos"] = float(3 * np.std(cm - cn) / math.sqrt(2) + abs(np.mean(cm - cn)) / 2)
        notes.append(f"hole_pos from {len(cm)} bars")
        n_total += len(cm)
    if n_total == 0:
        raise ValueError("no measured data in the sheets - refusing to write a calibrated profile")
    measured = {n.split(" from")[0] for n in notes}
    prof["source"] = f"calibrated from {n_total} measurements ({', '.join(sorted(measured))}); others assumed"
    return prof, notes
