import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from acrylic_relief import samples  # noqa: E402
from acrylic_relief.config import Config  # noqa: E402
from acrylic_relief.inputs import load_polygons  # noqa: E402
from acrylic_relief.solver import build_design  # noqa: E402

DATASETS = ["portrait_voronoi", "cat_triangles", "geometric_quads", "slivers"]
_cache = {}


def build(name, cfg=None, key=None):
    k = key or name
    if k not in _cache:
        d = samples.ALL[name]()
        import json
        import tempfile

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(d, fh)
        W, H, polys = load_polygons(fh.name)
        os.unlink(fh.name)
        _cache[k] = build_design(polys, W, H, cfg or Config(), name, log=lambda *_: None)
    return _cache[k]


@pytest.fixture(params=DATASETS)
def design(request):
    return build(request.param)
