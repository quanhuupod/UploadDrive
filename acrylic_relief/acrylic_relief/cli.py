"""Command line interface.

  python -m acrylic_relief samples  --out data
  python -m acrylic_relief config   --out configs/default.json
  python -m acrylic_relief build    data/portrait_voronoi.json --config configs/prototype_150.json --out out/portrait
  python -m acrylic_relief export   out/portrait/design.json --out out/portrait_regen
  python -m acrylic_relief validate out/portrait/design.json
  python -m acrylic_relief pins     --out out/pin_library
  python -m acrylic_relief build    data/x.json --out out/x --set acrylic_t=2 --set elevation.top_max=30
  python -m acrylic_relief lowpoly  photo.png --pieces 30 --out data/photo.json
  python -m acrylic_relief gui                # point-and-click interface in the browser
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .config import Config


def _apply_sets(cfg: Config, sets: list[str]):
    for s in sets or []:
        key, val = s.split("=", 1)
        try:
            v = json.loads(val)
        except json.JSONDecodeError:
            v = val
        obj = cfg
        parts = key.split(".")
        for p in parts[:-1]:
            obj = getattr(obj, p)
        if not hasattr(obj, parts[-1]):
            raise SystemExit(f"unknown parameter {key}")
        setattr(obj, parts[-1], v)


def _size_for_layers(cfg: Config, n: int):
    """--layers N: layered mode, and make the height range / pin seats reach the
    top level (printed, never silent). Design parameters, not measured."""
    import math

    from . import layers as L
    from .pins import PinLibrary

    cfg.layers = int(n)
    if cfg.layers <= 1:
        return
    need = math.ceil(L.required_h_max(cfg))
    seat = L.level_z(cfg, cfg.layers) - cfg.acrylic_t + L.max_rise(cfg) / 2
    if cfg.h_max < need:
        print(f"layers={n}: h_max {cfg.h_max} -> {need} mm")
        cfg.h_max = float(need)
    sl = sorted(cfg.pins.shank_lengths)
    while PinLibrary(cfg.pins).z_range[1] < seat:
        sl.append(sl[-1] + 1.0)
        cfg.pins.shank_lengths = sl
    print(f"layers={n}: pitch {cfg.layer_pitch} mm, overlap {cfg.layer_overlap} mm, gap {cfg.layer_gap} mm, "
          f"pin seats up to {PinLibrary(cfg.pins).z_range[1]} mm")


def cmd_build(a):
    from .export import export_all
    from .inputs import load_polygons
    from .solver import build_design

    cfg = Config.load(a.config)
    _apply_sets(cfg, a.set)
    if getattr(a, "layers", None):
        _size_for_layers(cfg, a.layers)
    W, H, polys = load_polygons(a.input, a.size)
    name = a.name or os.path.splitext(os.path.basename(a.input))[0]
    des = build_design(polys, W, H, cfg, name)
    export_all(des, a.out, with_3d=not a.no_3d, with_render=not a.no_render)
    print(f"outputs -> {a.out}")
    return 0 if des.report["summary"]["errors"] == 0 else 2


def cmd_export(a):
    from .analysis import finalize
    from .export import export_all
    from .model import Design

    des = Design.load(a.design)
    notes = des.report.get("build_notes", [])
    finalize(des, notes)
    export_all(des, a.out, with_3d=not a.no_3d, with_render=not a.no_render)
    print(f"regenerated from {a.design} -> {a.out}")
    return 0 if des.report["summary"]["errors"] == 0 else 2


def cmd_validate(a):
    from .analysis import finalize
    from .model import Design

    des = Design.load(a.design)
    r = finalize(des, des.report.get("build_notes", []))
    for i in r["issues"]:
        print(f"  [{i.get('severity')}] {i.get('type')} {i.get('a', '')} {i.get('b', '')} {i.get('value', '')}")
    return 0 if r["summary"]["errors"] == 0 else 2


def cmd_samples(a):
    from .samples import write_all

    for p in write_all(a.out):
        print(p)
    return 0


def cmd_config(a):
    Config().save(a.out)
    print(a.out)
    return 0


def cmd_pins(a):
    """Export the standard pin library (every seat type + snap-off masters)."""
    from .meshes import pin_manifold, to_trimesh
    from .pins import PinLibrary

    cfg = Config.load(a.config)
    lib = PinLibrary(cfg.pins)
    os.makedirs(a.out, exist_ok=True)
    rows = ["code,sku_base,shank,seat_tier,seat_z,seat_d,head_d,head_len,hole_passage_d"]
    for s in lib.seats:
        for h in lib.head_options():
            code = lib.code(s, h)
            to_trimesh(pin_manifold(lib, s, cfg.base.thickness, print_features=True, head=h)).export(
                os.path.join(a.out, f"{code}.stl"))
            rows.append(f"{code},{s.sku},{s.shank},{s.tier},{s.z},{cfg.pins.tier_diams[s.tier]},"
                        f"{cfg.pins.tier_diams[s.tier + 1]},{h},{2 * lib.rho(s):.3f}")
    with open(os.path.join(a.out, "pin_library.csv"), "w") as fh:
        fh.write("\n".join(rows) + "\n")
    print(f"{len(lib.seats)} pin types -> {a.out}; seat range {lib.z_range}")
    return 0


def cmd_kit(a):
    """Physical validation kit A/B/C + blank measurement sheets."""
    from .kit import build_kit
    cfg = Config.load(a.config)
    build_kit(cfg, a.out, with_b=not a.no_b)
    print(f"kit -> {a.out} (measurement sheets are BLANK: fill them with real measurements)")
    return 0


def cmd_calibrate(a):
    """Tolerance profile from filled measurement sheets (never from blanks)."""
    from .kit import calibrate
    cfg = Config.load(a.config)
    try:
        prof, notes = calibrate(a.sheets, cfg.tolerances)
    except ValueError as e:
        print(f"calibrate: {e}")
        return 2
    d = cfg.to_dict()
    d["tolerances"] = prof
    with open(a.out, "w") as fh:
        json.dump(d, fh, indent=2)
    print("\n".join(notes))
    print(f"calibrated config -> {a.out}")
    return 0


def cmd_lowpoly(a):
    """Raster image -> low-poly polygon JSON (then build it like any input)."""
    from .lowpoly import to_svg, write_json
    d = write_json(a.image, a.out, pieces=a.pieces, size_mm=a.size, seed=a.seed, merge_color=a.merge,
                   mode=a.mode, background=a.background)
    if a.svg:
        with open(a.svg, "w", encoding="utf-8") as fh:
            fh.write(to_svg(d))
    print(f"mode {d['source']['params']['mode']}: {len(d['polygons'])} polygons, canvas {d['canvas']['width']:g} x {d['canvas']['height']:g} mm -> {a.out}")
    return 0


def cmd_gui(a):
    """Local point-and-click front end (browser, 127.0.0.1 only)."""
    from .gui import serve
    serve(a.port, open_browser=not a.no_browser)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="acrylic_relief", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="polygons -> verified design + all production files")
    b.add_argument("input")
    b.add_argument("--config")
    b.add_argument("--out", required=True)
    b.add_argument("--name")
    b.add_argument("--set", action="append", help="override a parameter, e.g. acrylic_t=2")
    b.add_argument("--no-3d", action="store_true")
    b.add_argument("--no-render", action="store_true")
    b.add_argument("--size", type=float, help="SVG input: scale the longest side to this many mm")
    b.add_argument("--layers", type=int, help="layered mode with N height levels (sizes h_max / pin seats to fit)")
    b.set_defaults(fn=cmd_build)
    lp = sub.add_parser("lowpoly", help="PNG/JPG image -> low-poly polygon JSON")
    lp.add_argument("image")
    lp.add_argument("--out", required=True)
    lp.add_argument("--pieces", type=int, default=30,
                    help="approximate number of plates (facets mode: 0 keeps every facet)")
    lp.add_argument("--mode", choices=["auto", "facets", "triangulate"], default="auto",
                    help="facets = keep the facets of an image that is already low-poly")
    lp.add_argument("--background", choices=["auto", "keep"], default="auto",
                    help="auto drops transparent / white-border background (no plate there)")
    lp.add_argument("--size", type=float, default=150.0, help="longest side in mm")
    lp.add_argument("--seed", type=int, default=0)
    lp.add_argument("--merge", type=float, default=0.0, help="merge neighbours with RGB distance below this")
    lp.add_argument("--svg", help="also write a preview SVG")
    lp.set_defaults(fn=cmd_lowpoly)
    e = sub.add_parser("export", help="regenerate every output from design.json")
    e.add_argument("design")
    e.add_argument("--out", required=True)
    e.add_argument("--no-3d", action="store_true")
    e.add_argument("--no-render", action="store_true")
    e.set_defaults(fn=cmd_export)
    v = sub.add_parser("validate", help="re-run every check on design.json")
    v.add_argument("design")
    v.set_defaults(fn=cmd_validate)
    s = sub.add_parser("samples", help="write synthetic test inputs")
    s.add_argument("--out", default="data")
    s.set_defaults(fn=cmd_samples)
    c = sub.add_parser("config", help="write the default config")
    c.add_argument("--out", required=True)
    c.set_defaults(fn=cmd_config)
    p = sub.add_parser("pins", help="export the standard pin library STLs")
    p.add_argument("--config")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_pins)
    k = sub.add_parser("kit", help="physical validation kit A/B/C + blank measurement sheets")
    k.add_argument("--config")
    k.add_argument("--out", required=True)
    k.add_argument("--no-b", action="store_true", help="skip kit B plates")
    k.set_defaults(fn=cmd_kit)
    cb = sub.add_parser("calibrate", help="tolerance profile from FILLED measurement sheets")
    cb.add_argument("sheets")
    cb.add_argument("--config")
    cb.add_argument("--out", required=True)
    cb.set_defaults(fn=cmd_calibrate)
    g = sub.add_parser("gui", help="point-and-click interface in the browser")
    g.add_argument("--port", type=int, default=8765)
    g.add_argument("--no-browser", action="store_true")
    g.set_defaults(fn=cmd_gui)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
