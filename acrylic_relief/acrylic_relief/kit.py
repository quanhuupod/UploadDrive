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
    # ---- round 2 (R2 F) ------------------------------------------------
    "A4b_pin_variation.csv": ["print_job", "printer", "bed_position", "pin_id", "feature(head_d|seat_d|rib_tip_r|"
                              "fillet_r|chamfer_len|head_len|seat_z|plug_d)", "nominal_mm", "measured_mm",
                              "instrument", "notes"],
    "A7_force_displacement.csv": ["sample", "variant", "thickness_mm", "displacement_mm", "force_N",
                                  "event(contact|rib_start|seated|crack|craze)", "rate_mm_min", "notes"],
    "A8_pullout_split.csv": ["sample", "target(piece_off_pin|plug_out_of_base)", "peak_force_N", "failure_mode",
                             "aged(none|72h|7d|30d)", "notes"],
    "B4_play.csv": ["sample", "dx_mm", "dy_mm", "rot_deg", "dz_mm", "tilt_change_deg", "push_force_N", "notes"],
    "B5_contact_damage.csv": ["sample", "load_N", "hold_h", "contact_mark(none|visible|deep)",
                              "permanent_set_um", "craze(y/n)", "crack(y/n)", "photo_file", "notes"],
    "B6_controls.csv": ["sample", "control(polymer_fillet|rigid_shoulder|compliant_pad|cap)", "thickness_mm",
                        "tilt_deg", "load_N", "hold_h", "permanent_set_um", "craze(y/n)", "tilt_change_deg",
                        "notes"],
    "B7_expected_fail.csv": ["sample", "engine_expectation", "observed(fail|pass)", "failure_mode",
                             "engine_prediction_correct(y/n)", "notes"],
    "B8_gravity_direction.csv": ["sample", "slope_dir_vs_gravity_deg(0|90|180|270)", "hours", "drift_mm",
                                 "tilt_change_deg", "notes"],
    "B9_wrong_pin.csv": ["pin_class", "hole_class", "inserted(y/n)", "force_needed_N", "tilt_if_inserted_deg",
                         "notes"],
    "B10_hang_long.csv": ["sample", "checkpoint(0h|72h|7d|30d|>30d)", "drift_mm", "tilt_change_deg",
                          "pin_loose(y/n)", "craze(y/n)", "retention_force_after_N", "temp_C", "rh_pct",
                          "notes"],
    "C2_cycles.csv": ["sample", "cycle(1..20)", "insert_force_N", "pullout_force_N", "play_mm", "damage",
                      "notes"],
    "C3_artwork_hang.csv": ["artwork", "checkpoint(0h|72h|7d|30d|>30d)", "max_drift_mm", "max_tilt_change_deg",
                            "pieces_loose", "pins_broken", "base_deflection_mm", "notes"],
    # ---- round 3 (R3 #12) ----------------------------------------------
    "A10_base_zmap.csv": ["base_id", "state(bare|pins_inserted|hanging)", "x_mm", "y_mm", "z_mm", "instrument",
                          "notes"],
    "A11_local_flatness.csv": ["base_id", "pin_a", "pin_b", "span_mm", "dz_mm", "state", "notes"],
    "A12_pin_axis_tilt.csv": ["base_id", "pin_id", "sku", "tilt_deg", "azimuth_deg", "height_mm", "notes"],
    "A13_force_disp_direction.csv": ["sample", "direction(minus_Z|plate_normal)", "tilt_deg", "displacement_mm",
                                     "force_N", "lateral_pin_deflection_mm", "event", "notes"],
    "A14_contact_footprint.csv": ["sample", "load_N", "footprint_major_mm", "footprint_minor_mm",
                                  "method(pressure_film|ink|microscope)", "photo_file", "notes"],
    "A15_tpu_pad_compression.csv": ["sample", "load_N", "pad_t_before_mm", "pad_t_under_load_mm",
                                    "pad_t_after_mm", "differential_mm(uphill-downhill)", "hold_h", "notes"],
    "A16_cross_batch_fit.csv": ["pin_batch", "plate_batch", "base_batch", "sku", "fits(y/n)", "play_mm",
                                "insert_force_N", "notes"],
    "B11_full_sku_pokayoke.csv": ["pin_sku", "hole_sku", "inserted(y/n)", "force_N", "flange_seated(y/n)",
                                  "tilt_if_inserted_deg", "notes"],
    "B12_pose_xyz_rot.csv": ["sample", "x_mm", "y_mm", "z_mm", "rx_deg", "ry_deg", "rz_deg", "reference",
                             "notes"],
    # R4 additions (blank; fill with real measurements only)
    "A17_reinsertion.csv": ["pin_id", "hole_id", "cycle_no", "insert_force_N", "pullout_force_N",
                            "seat_height_after_mm", "play_after_mm", "notes"],
    "A18_pin_stiffness.csv": ["pin_id", "seat_z_mm", "free_length_mm", "load_direction(X|S|N)", "force_N",
                              "deflection_mm", "permanent_set_mm", "notes"],
    "A19_sku_window_boundaries.csv": ["sku", "t_measured_mm", "tilt_set_deg", "head_len_measured_mm",
                                      "chamfer_measured_mm", "engagement_usable_mm", "hidden_mm",
                                      "rim_ride_over(y/n)", "head_visible(y/n)", "notes"],
    "B13_support_loss.csv": ["sample", "pin_out_of_contact", "orientation(horizontal|hanging)",
                             "plate_stays(y/n)", "rotation_deg", "load_N", "notes"],
    "B14_orientation_compare.csv": ["sample", "orientation(horizontal|hanging)", "seat_height_1_mm",
                                    "seat_height_2_mm", "seat_height_3_mm", "tilt_deg", "drift_mm", "notes"],
    "B15_batch_variation.csv": ["batch", "within_or_between", "sample", "quantity", "value", "unit",
                                "instrument", "notes"],
    # R5: A/B centring is NOT exact (elastic ribs) - measure the axis shift
    "A20_rib_centre_shift.csv": ["pin_id", "role(A|B)", "hole_id", "axis_x_before_mm", "axis_y_before_mm",
                                 "axis_x_after_mm", "axis_y_after_mm", "centre_shift_mm", "insert_force_N",
                                 "instrument", "notes"],
    # R5: ONE 3-pin plate coupon before any full artwork; tilt set points
    # around the exact window boundaries 0, 12, 13.42, 18, 19.95, 25 deg
    "B16_single_plate_coupon.csv": ["coupon", "tilt_set_deg(0|12|13.42|18|19.95|25)", "sku_A", "sku_B", "sku_C",
                                    "seat_height_A_mm", "seat_height_B_mm", "seat_height_C_mm",
                                    "local_flatness_A_mm", "local_flatness_B_mm", "local_flatness_C_mm",
                                    "tilt_measured_deg", "normal_angle_error_deg", "height_error_mm",
                                    "drift_x_mm", "drift_y_mm", "head_visible(y/n)", "engagement_ok(y/n)",
                                    "force_direction(-Z|normal)", "notes"],
}

# physical acceptance thresholds, fixed BEFORE measuring (R2 F) - never
# loosened after the fact
ACCEPTANCE = {"tilt_error_deg": 1.0, "height_error_mm": 0.3, "drift_mm": 0.2, "craze": "none",
              "pin_broken_or_loose": "none", "manual_fix": "none", "retention_after_aging_ratio": 0.8,
              "permanent_set_um": "<= 20 (provisional, to be justified by B6 controls)"}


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


def kit_a_keys(cfg: Config, out: str):
    """R2 #32: poka-yoke coupon - one plug hole + peg holes per key class
    (base thickness) and one printed pin per class (wrong-pin test B9)."""
    from .export import text_polys
    from .pins import key_class, key_peg_xy
    from manifold3d import Manifold
    c = cfg.pins
    if not c.key_angles:
        return []
    os.makedirs(out, exist_ok=True)
    lib = PinLibrary(c)
    n = len(c.key_angles)
    W = 16 * n + 4
    pl = box(0, 0, W, 20)
    r = c.key_peg_d / 2 + c.key_clear
    for k in range(n):
        x = 10 + 16 * k
        pl = pl.difference(Point(x, 11).buffer(c.plug_d / 2, 128))
        for px, py in key_peg_xy(c, k, 0.0, (x, 11)):
            pl = pl.difference(Point(px, py).buffer(r, 64))
    d = _drawing()
    d.shapely("CUT", pl.buffer(cfg.kerf / 2, join_style="mitre"))
    d.shapely("CUT_NOMINAL", pl)
    for k in range(n):
        for tp in text_polys(f"K{k}", 10 + 16 * k, 2.0, 1.8):
            d.poly("ENGRAVE", tp)
    _save(d, out, f"A9_key_coupon_t{cfg.base.thickness:g}")
    # one pin per key class (explicit class, R3 #9), plus the head variants of
    # class 0: same key, different head length -> the head variant is NOT
    # keyed when two SKUs share a class (B11 measures what happens)
    rows = []
    for k in range(n):
        s = lib.seats[min(k, len(lib.seats) - 1)]
        heads = lib.head_options() if k == 0 else lib.head_options()[:1]
        for h in heads:
            fn = f"pin_key{k}_{lib.code(s, h)}.stl"
            to_trimesh(pin_manifold(lib, s, cfg.base.thickness, print_features=True, head=h, key_cls=k)).export(
                os.path.join(out, fn))
            rows.append({"file": fn, "key_class": k, "seat_z": s.z, "head_len": h})
    from .pins import peg_radii_worst
    with open(os.path.join(out, "keys_index.json"), "w") as fh:
        json.dump({"pins": rows, "key_angles_deg": c.key_angles, "key_clear_mm": c.key_clear,
                   "radii_worst_mm": peg_radii_worst(cfg),
                   "expected": "pin key k seats only on coupon holes K k (diagonal); head variants of "
                               "class 0 all fit K0 (head length not keyed)"}, fh, indent=1)
    return rows


def kit_controls(cfg: Config, out: str):
    """R2 #20 control samples: compliant pad (print in TPU) between the
    plate and the shoulder. The rigid-shoulder control uses a stainless
    washer (see GUIDE); the cap control uses cap_retB_cap.stl."""
    from manifold3d import Manifold
    os.makedirs(out, exist_ok=True)
    lib = PinLibrary(cfg.pins)
    s = lib.seats[len(lib.seats) // 2]
    ro = lib.seat_radius(s)
    ri = lib.head_radius(s) + 0.3
    m = Manifold.cylinder(0.6, ro, ro, 96) - Manifold.cylinder(2.0, ri, ri, 96).translate((0, 0, -0.5))
    to_trimesh(m).export(os.path.join(out, "control_compliant_pad_TPU_0.6.stl"))
    info = {"compliant_pad": {"od_mm": round(2 * ro, 3), "id_mm": round(2 * ri, 3), "t_mm": 0.6,
                              "material": "TPU 95A"},
            "rigid_shoulder": {"washer": f"stainless flat washer, ID >= {2 * ri:.1f} mm, OD <= {2 * ro:.1f} mm, "
                                         "seated on the shoulder (removes the polymer fillet compliance)"},
            "cap": {"file": "A_pins/cap_retB_cap.stl"}}
    with open(os.path.join(out, "controls.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return info


def kit_b(cfg: Config, out: str, t: float):
    """Single plates built by the engine (tilt x seat extremes x heads)."""
    from .export import export_all
    from .inputs import InPoly
    from .placement import effective_tilt_max
    from .solver import build_design
    os.makedirs(out, exist_ok=True)
    lst = []
    c0 = Config.from_dict(cfg.to_dict())
    c0.acrylic_t = t
    lim = effective_tilt_max(c0, PinLibrary(c0.pins))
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
                        "verdict": s["software_verdict"], "overall": s.get("overall_status"),
                        "derived_tilt_limit_deg": round(lim, 2),
                        "expected": ("candidate" if tilt <= lim + 1e-9 else
                                     f"EXPECTED-FAIL (target {tilt} deg > derived limit {lim:.1f} deg)"),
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
    kit_a_keys(cfg, os.path.join(out, "A_keys"))
    kit_controls(cfg, os.path.join(out, "A_controls"))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "acceptance.json"), "w") as fh:
        json.dump(ACCEPTANCE, fh, indent=1)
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
