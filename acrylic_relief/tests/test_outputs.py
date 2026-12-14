"""Section 4: exports exist, agree with the model, and regenerate from JSON."""
import hashlib
import json
import os

import ezdxf
import numpy as np
import pytest
import trimesh
from shapely.geometry import Polygon

from acrylic_relief.export import export_all, piece_cut_geometry
from acrylic_relief.model import Design

from conftest import build


@pytest.fixture(scope="module")
def outdir(tmp_path_factory):
    des = build("portrait_voronoi")
    d = tmp_path_factory.mktemp("out")
    export_all(des, str(d), with_render=False)
    return des, str(d)


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def test_all_outputs_exist(outdir):
    des, d = outdir
    for f in ["design.json", "base_plate.svg", "base_plate.dxf", "pieces.csv", "pins.csv", "bom.csv",
              "assembly.glb", "assembly.obj", "assembly_map.svg", "report.md", "pins/print_plate.3mf"]:
        assert os.path.exists(os.path.join(d, f)), f
    for p in des.pieces.values():
        assert os.path.exists(os.path.join(d, "pieces", f"{p.label}.dxf"))
    assert any(f.endswith(".stl") for f in os.listdir(os.path.join(d, "pins")))


def test_dxf_nominal_matches_model(outdir):
    des, d = outdir
    for p in des.pieces.values():
        doc = ezdxf.readfile(os.path.join(d, "pieces", f"{p.label}.dxf"))
        polys = [np.array([v[:2] for v in e.get_points()]) for e in doc.modelspace().query("LWPOLYLINE")
                 if e.dxf.layer == "CUT_NOMINAL"]
        outer = max(polys, key=lambda a: Polygon(a).area)
        uv = des.outline_uv(p)
        assert abs(Polygon(outer).area - Polygon(uv).area) < 1e-3
        e1 = sorted(np.linalg.norm(np.roll(outer, -1, 0) - outer, axis=1))
        e2 = sorted(np.linalg.norm(np.roll(uv, -1, 0) - uv, axis=1))
        assert np.allclose(e1, e2, atol=1e-3)
        assert len(polys) == 1 + len(des.holes_uv(p))


def test_kerf_compensation(outdir):
    des, _ = outdir
    k = des.cfg.kerf
    for p in list(des.pieces.values())[:5]:
        nom, cut = piece_cut_geometry(des, p)
        from shapely.geometry import Point
        ring, cring = nom.exterior, cut.exterior
        d = [ring.distance(cring.interpolate(f, normalized=True)) for f in np.linspace(0, 1, 400, endpoint=False)]
        assert min(d) > k / 2 - 1e-6  # the beam path is never closer than kerf/2 to the part edge
        assert np.median(d) < k / 2 + 1e-3  # and exactly kerf/2 along the straight edges
        for hn, hc in zip(sorted(nom.interiors, key=lambda r: Polygon(r).area),
                          sorted(cut.interiors, key=lambda r: Polygon(r).area)):
            assert Polygon(hc).area < Polygon(hn).area


def test_stl_pins_watertight(outdir):
    _, d = outdir
    for f in os.listdir(os.path.join(d, "pins")):
        if f.endswith(".stl"):
            m = trimesh.load(os.path.join(d, "pins", f))
            assert m.is_watertight and m.volume > 0


def test_regenerate_from_json_identical(outdir, tmp_path):
    des, d = outdir
    des2 = Design.load(os.path.join(d, "design.json"))
    export_all(des2, str(tmp_path), with_3d=False, with_render=False)
    for p in des.pieces.values():
        for ext in ("dxf", "svg"):
            a = open(os.path.join(d, "pieces", f"{p.label}.{ext}"), "rb").read()
            b = open(os.path.join(tmp_path, "pieces", f"{p.label}.{ext}"), "rb").read()
            if ext == "dxf":  # DXF headers carry timestamps / handles seeds
                a = [l for l in a.split(b"\n") if b"$TD" not in l]
                b = [l for l in b.split(b"\n") if b"$TD" not in l]
                da = ezdxf.readfile(os.path.join(d, "pieces", f"{p.label}.dxf"))
                db = ezdxf.readfile(os.path.join(tmp_path, "pieces", f"{p.label}.dxf"))
                pa = [list(e.get_points()) for e in da.modelspace().query("LWPOLYLINE")]
                pb = [list(e.get_points()) for e in db.modelspace().query("LWPOLYLINE")]
                assert pa == pb
            else:
                assert a == b
    assert _sha(os.path.join(d, "base_plate.svg")) == _sha(os.path.join(tmp_path, "base_plate.svg"))
    j1 = json.load(open(os.path.join(d, "design.json")))
    j2 = json.load(open(os.path.join(tmp_path, "design.json")))
    assert j1["derived"] == j2["derived"]
