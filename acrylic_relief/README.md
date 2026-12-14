# acrylic_relief — Core Engine for 3D low‑poly acrylic relief art

Prototype of the two core modules:

* **Module A – 3D Geometry Engine**: low‑poly polygons → flat rigid acrylic plates placed in 3D,
  exact laser cut paths (isometric unfold + kerf), full‑volume collision checks, auto‑fixes.
* **Module B – Mounting System Generator**: a *standard* stepped, axisymmetric pin family
  (30 types, 1 mm height resolution, no anti‑rotation needed), 3‑point support per plate,
  tilt‑compensated elliptical holes, base plate with holes / keyholes / engraved codes.

The two modules are co‑designed: **the pins define each plate's plane** (exact contact on
standard shoulders), so geometry that cannot be mounted is never produced.

Full technical write‑up (Vietnamese): [`docs/TECHNICAL.md`](docs/TECHNICAL.md) — video analysis,
wrong assumptions found, architecture & pin comparisons, derivations, licences, results,
verification status and the physical test plan.

> Status: **software‑verified only** (107 automated tests, exact‑solid collision checks).
> Not physically validated. Not production‑ready. Start with `examples/calibration`.

## Install & run

```bash
pip install -r requirements.txt
python -m acrylic_relief samples --out data                    # 5 synthetic inputs
python -m acrylic_relief build data/portrait_voronoi.json \
       --config configs/prototype_150.json --out out/portrait   # all production files
python -m acrylic_relief build data/portrait_voronoi.json --out out/p2 \
       --set acrylic_t=2 --set elevation.top_max=30            # tweak any parameter
python -m acrylic_relief validate out/portrait/design.json      # re-run every check
python -m acrylic_relief export out/portrait/design.json --out out/regen   # regenerate from JSON
python -m acrylic_relief pins --out out/pin_library             # whole standard pin library
python -m pytest -q                                             # geometry test suite
```
Debug viewer: `cd out/portrait && python -m http.server` → open `viewer.html` (GLB, orbit).
`preview.png` gives input art / front view / oblique 3D at a glance.

## Input format
```json
{"canvas": {"width": 150, "height": 150},
 "polygons": [{"id": "a", "points": [[x, y], ...], "color": "#rrggbb",
               "target": {"z": 16, "tilt_deg": 12, "azimuth_deg": 90}}]}
```
`target` is optional (forces a plane; used by the calibration coupon). `y_down` and `scale`
are accepted for pixel input; `<polygon>` SVGs also load.

## Outputs (all from one `Design` object)
`pieces/*.svg|dxf`, `sheets/*.svg|dxf`, `base_plate.svg|dxf`, `pins/*.stl`, `pins/print_plate.3mf`,
`assembly.glb|obj`, `design.json`, `pieces.csv`, `pins.csv`, `bom.csv`, `assembly_map.svg`,
`report.md`, `preview.png`. Layers: `CUT` (kerf‑compensated), `CUT_NOMINAL` (reference),
`MARK_FILM` (label on protective film), `ENGRAVE` (base codes).

`examples/` holds generated sample files: complete sets for `portrait_voronoi` and
`calibration`, reports/JSON/maps for the other datasets (rebuild them for full sets; OBJ
omitted to save space), and `pin_library/`.

## Code map
| file | role |
|---|---|
| `config.py` | every tunable parameter (mm) |
| `geometry.py` | plane, plate frame, isometric unfold, edge offsets |
| `elevation.py` | A1 artistic heights (procedural / luminance / depth map) |
| `pins.py` | pin library, elliptical hole, shoulder contact |
| `placement.py` | pin placement, seat snapping (A↔B) |
| `solver.py` | pipeline: split/merge, seat, seams, fix loop |
| `meshes.py` | exact solids (manifold3d) for checks, preview and print |
| `collision.py` | FCL collision / clearance / seating checks |
| `analysis.py` | assembly DAG, occlusion, gaps, loads, report |
| `baseplate.py`, `export.py`, `render.py`, `cli.py` | base, files, previews, CLI |
