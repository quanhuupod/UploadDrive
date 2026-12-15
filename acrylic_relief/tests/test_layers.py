"""Layered (stacked / shingle) mode."""
import numpy as np
import pytest
from shapely.geometry import Polygon
from shapely.ops import unary_union

from acrylic_relief import layers as L
from acrylic_relief.cli import _size_for_layers
from acrylic_relief.config import Config
from acrylic_relief.geometry import Plane
from acrylic_relief.inputs import InPoly
from acrylic_relief.solver import build_design


def _sq(x, y, w, h):
    return np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], float)


def _cfg(n=3):
    cfg = Config()
    _size_for_layers(cfg, n)
    return cfg


def test_levels_and_required_height():
    cfg = _cfg(10)
    assert L.max_rise(cfg) == pytest.approx(cfg.layer_pitch - cfg.acrylic_t - cfg.layer_gap)
    assert L.level_z(cfg, 2) - L.level_z(cfg, 1) == pytest.approx(cfg.layer_pitch)
    assert cfg.h_max >= L.required_h_max(cfg)


def test_edge_offset_rules():
    cfg = _cfg()
    assert L.edge_offset(cfg, 2, 3, 0.4) == cfg.layer_overlap      # run on under the higher one
    assert L.edge_offset(cfg, 3, 2, 0.4) == 0.0                    # the lower one runs under us
    assert L.edge_offset(cfg, 2, 2, 0.4) == pytest.approx(-(cfg.seam / 2 + 0.4))
    assert L.edge_offset(cfg, 2, None, 0.4) == -0.4


def test_assign_layers_separates_neighbours():
    cfg = _cfg(4)
    items = []
    for i in range(4):          # a strip of 4 squares, all at the same art height
        items.append({"pts": _sq(30 * i, 0, 30, 30), "plane": Plane(30 * i + 15, 15, 10.0, 0, 0)})
    lay = L.assign_layers(items, cfg)
    assert all(1 <= x <= 4 for x in lay)
    assert all(lay[i] != lay[i + 1] for i in range(3))
    lay2 = L.assign_layers(items, cfg, explicit={0: 4})
    assert lay2[0] == 4


def test_layered_plane_limits_rise():
    cfg = _cfg(3)
    pts = _sq(0, 0, 60, 60)
    pl = L.layered_plane(pts, Plane(30, 30, 20, 0.3, 0.0), 2, cfg)
    assert pl.zc == pytest.approx(L.level_z(cfg, 2))
    R = np.hypot(30, 30) + cfg.layer_overlap
    assert np.hypot(pl.gx, pl.gy) * R <= L.max_rise(cfg) / 2 + 1e-9


def test_builder_refuses_too_low_h_max():
    cfg = Config()
    cfg.layers = 10               # h_max / seats NOT sized -> clear error, never silent clipping
    polys = [InPoly("a", _sq(0, 0, 60, 60), "#ff0000"), InPoly("b", _sq(60, 0, 60, 60), "#00ff00")]
    with pytest.raises(ValueError, match="layered mode"):
        build_design(polys, 120, 60, cfg, log=lambda *a: None)


def test_layered_build_overlaps_and_no_visible_seam():
    cfg = _cfg(2)
    cfg.layer_method = "input"
    polys = [InPoly("a", _sq(0, 0, 60, 60), "#ff0000", layer=1),
             InPoly("b", _sq(60, 0, 60, 60), "#00ff00", layer=2)]
    des = build_design(polys, 120, 60, cfg, log=lambda *a: None)
    by_src = {p.source[0]: p for p in des.pieces.values()}
    lo, hi = by_src["a"], by_src["b"]
    assert (lo.layer, hi.layer) == (1, 2)
    assert hi.plane.zc - lo.plane.zc == pytest.approx(cfg.layer_pitch, abs=1.0)   # seat snapping
    i = lo.edge_neighbors.index(hi.id)
    assert lo.edge_offsets[i] > 0                    # the lower plate runs on under the upper one
    j = hi.edge_neighbors.index(lo.id)
    assert hi.edge_offsets[j] == pytest.approx(0.0)  # the upper plate keeps its art edge
    # seen from the front, the joint is covered (no through-gap between the plates)
    cover = unary_union([Polygon(des.top_poly(p)) for p in des.pieces.values()])
    joint = Polygon(_sq(59.5, 5, 1.0, 50))
    assert joint.difference(cover).area < 1e-6
    assert des.meta["layers"]["count"] == 2


def test_single_layer_unchanged_defaults():
    cfg = Config()
    assert cfg.layers == 1
    polys = [InPoly("a", _sq(0, 0, 60, 60), "#ff0000"), InPoly("b", _sq(60, 0, 60, 60), "#00ff00")]
    des = build_design(polys, 120, 60, cfg, log=lambda *a: None)
    assert all(p.layer == 0 for p in des.pieces.values())
    assert "layers" not in des.meta
