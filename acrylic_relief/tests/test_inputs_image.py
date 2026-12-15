"""SVG importer robustness and the raster -> low-poly pre-processor."""
import numpy as np
import pytest
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from acrylic_relief.inputs import load_svg
from acrylic_relief.lowpoly import _min_angle, image_to_polygons


def _w(tmp_path, name, txt):
    p = tmp_path / name
    p.write_text(txt, encoding="utf-8")
    return str(p)


def test_svg_without_viewbox_groups_transforms_and_styles(tmp_path):
    f = _w(tmp_path, "a.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600">'
           '<g transform="translate(10,0)" fill="#336699"><polygon points="0,0 400,0 200,300"/>'
           '<path d="M 400 0 L 790 0 L 600 300 Z" style="fill:rgb(200,50,50)"/>'
           '<rect x="0" y="300" width="390" height="300" fill="orange"/>'
           '<path d="m400 300 h390 v300 h-390 z"/></g></svg>')
    W, H, P = load_svg(f)
    assert (W, H) == (150.0, 112.5)                  # px drawing: longest side -> 150 mm
    assert [p.color for p in P] == ["#336699", "#c83232", "#ffa500", "#336699"]
    assert P[2].pts.min(0)[1] == pytest.approx(0.0)  # y flipped (SVG y down)


def test_svg_physical_units_and_size_override(tmp_path):
    f = _w(tmp_path, "b.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="100mm" '
           "viewBox='0 0 2000 1000'><polygon points='0,0 2000,0 1000,1000' fill='#abc'/></svg>")
    assert load_svg(f)[:2] == (200.0, 100.0)
    assert load_svg(f, 150)[:2] == (150.0, 75.0)


def test_svg_curves_are_refused(tmp_path):
    f = _w(tmp_path, "c.svg", '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 C 10 10 20 20 30 0 Z" fill="red"/></svg>')
    with pytest.raises(ValueError, match="curves"):
        load_svg(f)


@pytest.fixture(scope="module")
def png(tmp_path_factory):
    p = tmp_path_factory.mktemp("img") / "art.png"
    im = Image.new("RGB", (600, 400), (40, 90, 160))
    d = ImageDraw.Draw(im)
    d.ellipse((150, 80, 450, 330), fill=(240, 190, 80))
    im.save(p)
    return str(p)


@pytest.mark.parametrize("n", [12, 30, 60])
def test_lowpoly_tiles_canvas_exactly(png, n):
    W, H, polys = image_to_polygons(png, pieces=n, size_mm=150)
    assert (W, H) == pytest.approx((150.0, 100.0))
    P = [Polygon(p["points"]) for p in polys]
    assert all(g.is_valid and g.area > 0 for g in P)
    u = unary_union(P)
    assert u.symmetric_difference(box(0, 0, W, H)).area < 1e-6 * W * H     # no holes, no overlap
    assert sum(g.area for g in P) == pytest.approx(W * H, rel=1e-9)
    assert 0.5 * n <= len(P) <= 1.5 * n
    assert all(len(p["color"]) == 7 for p in polys)


def test_lowpoly_quality_deterministic_and_colours(png):
    a = image_to_polygons(png, pieces=30, seed=3)
    b = image_to_polygons(png, pieces=30, seed=3)
    assert a == b
    angles = [_min_angle(np.array(p["points"])) for p in a[2] if len(p["points"]) == 3]
    assert np.median(angles) > 25
    cols = {p["color"] for p in a[2]}
    assert any(c.startswith("#f") or c.startswith("#e") for c in cols)    # the yellow disc is seen


def test_lowpoly_merge_keeps_convex_tiles(png):
    W, H, polys = image_to_polygons(png, pieces=40, merge_color=40)
    P = [Polygon(p["points"]) for p in polys]
    assert all(abs(g.convex_hull.area - g.area) < 1e-6 * g.area for g in P)
    assert sum(g.area for g in P) == pytest.approx(W * H, rel=1e-9)


@pytest.fixture(scope="module")
def lowpoly_png(tmp_path_factory):
    """An image that is already low-poly: 8 flat triangles on a transparent background."""
    p = tmp_path_factory.mktemp("lp") / "lp.png"
    im = Image.new("RGBA", (600, 600), (83, 71, 83, 0))      # hidden RGB under alpha 0 (as in real files)
    d = ImageDraw.Draw(im)
    c = [(150, 150), (300, 100), (450, 150), (500, 300), (450, 450), (300, 500), (150, 450), (100, 300)]
    cols = [(200, 120, 90), (180, 180, 190), (90, 90, 100), (230, 200, 170),
            (120, 70, 60), (60, 60, 80), (210, 220, 235), (150, 160, 170)]
    for i in range(8):
        d.polygon([c[i], c[(i + 1) % 8], (300, 300)], fill=cols[i] + (255,))
    im.save(p)
    return str(p), cols


def test_facets_mode_recovers_existing_facets_and_drops_background(lowpoly_png):
    from acrylic_relief.lowpoly import looks_low_poly
    path, cols = lowpoly_png
    assert looks_low_poly(path)
    W, H, polys = image_to_polygons(path, pieces=0, size_mm=150, mode="auto")
    assert len(polys) == 8
    got = sorted(tuple(int(p["color"][i:i + 2], 16) for i in (1, 3, 5)) for p in polys)
    for g, e in zip(got, sorted(cols)):
        assert max(abs(a - b) for a, b in zip(g, e)) <= 6
    # background dropped: plates cover the octagon only, canvas cropped to it
    oct_area = Polygon([(150, 150), (300, 100), (450, 150), (500, 300), (450, 450),
                        (300, 500), (150, 450), (100, 300)]).area
    k = 150 / 400
    assert sum(Polygon(p["points"]).area for p in polys) == pytest.approx(oct_area * k * k, rel=0.03)
    assert max(W, H) == pytest.approx(150, abs=1)
    assert all(p["color"] != "#534753" for p in polys)          # never the hidden (83,71,83) colour


def test_facets_merge_to_count(lowpoly_png):
    W, H, polys = image_to_polygons(lowpoly_png[0], pieces=4, mode="facets")
    assert len(polys) == 4
    assert all(Polygon(p["points"]).is_valid for p in polys)


def test_smooth_photo_is_not_taken_for_low_poly(tmp_path):
    """Smooth shading forms big connected low-gradient regions too; auto mode
    must still triangulate it (regression: a portrait was split as 'facets')."""
    from PIL import Image

    from acrylic_relief.lowpoly import looks_low_poly
    h = w = 360
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.full((h, w, 3), 255, np.uint8)
    for k in range(9):                      # 9 separate smoothly shaded blobs
        cx, cy = 60 + 120 * (k % 3), 60 + 120 * (k // 3)
        r = np.hypot(xx - cx, yy - cy)
        blob = r < 55
        img[..., 0][blob] = (220 - 1.5 * r[blob] - 5 * k).astype(np.uint8)
        img[..., 1][blob] = (170 - 1.2 * r[blob] + 0.5 * (yy[blob] - cy)).astype(np.uint8)
        img[..., 2][blob] = (140 - 1.0 * r[blob] + 6 * k).astype(np.uint8)
    p = tmp_path / "smooth.png"
    Image.fromarray(img).save(p)
    assert not looks_low_poly(str(p))
