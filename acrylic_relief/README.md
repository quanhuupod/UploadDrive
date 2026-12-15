# acrylic_relief — Core Engine for 3D low‑poly acrylic relief art

Prototype of the two core modules:

* **Module A – 3D Geometry Engine**: low‑poly polygons → flat rigid acrylic plates placed in 3D,
  exact laser cut paths (isometric unfold + kerf), full‑volume collision checks, auto‑fixes.
* **Module B – Mounting System Generator**: a *standard* single‑tier, axisymmetric pin family
  (seat heights 2–32 mm at 1 mm, head lengths chosen per plate, code `H{seat}{head}`),
  3 pins per plate with A (locating) / B (slot) / C (loose) holes, retention options
  ribs / cap / snap / adhesive, base plate with holes / keyholes / engraved codes.
* **Tolerance, mechanics, assembly path**: MMC/LMC fits + Monte Carlo, analytical stresses,
  swept‑volume obstruction graph. All tolerances/materials are *assumed* until calibrated.

The two modules are co‑designed: **the pins define each plate's plane** (exact contact on
standard shoulders), so geometry that cannot be mounted is never produced.

Full technical write‑up (Vietnamese): [`docs/TECHNICAL.md`](docs/TECHNICAL.md) — video analysis,
wrong assumptions found, architecture & pin comparisons, derivations, licences, results,
verification status and the physical test plan.

> Status: **software‑verified only** (181 automated tests, exact‑solid collision checks).
> Not physically validated. Not production‑ready. Start with `examples/calibration`
> and the physical validation kit in `kit/` (`kit/GUIDE.md`).
> P0/P1 fix report with before/after metrics: [`docs/P0_FIX_REPORT.md`](docs/P0_FIX_REPORT.md).
> Round-2 review (worst-case tolerance, release gates, contact mechanics): [`docs/R2_FIX_REPORT.md`](docs/R2_FIX_REPORT.md) - supersedes the earlier report where they differ. Overall status: **not released** (gates FAIL with the assumed tolerances; no physical data yet).

> Round-3 review (flatness / XY-to-Z model, contiguous tilt limit, Ø9 engagement table, pose-polytope remainder, 6-equation equilibrium, vertical press tool, full-SKU poka-yoke): [`docs/R3_FIX_REPORT.md`](docs/R3_FIX_REPORT.md) - supersedes R2 where they differ. Overall status: **not released**.
>
> Round-4 review (both engagement/hiding thresholds independent, exact tilt windows and contiguous capability from 0, independent rotation bound, plane-change stretch, stiffness screening cases, unresolved thin overlaps, press-force models, keys with explicit radial budget, ablation E0-E6): [`docs/R4_FIX_REPORT.md`](docs/R4_FIX_REPORT.md) - supersedes R3 where they differ. Overall status: **not released**.
>
> Round-5 review (Rodrigues plane-change stretch, certified fixed point, global rotation bound, art original/target/actual decomposition with tilt-window union, rank-based mechanisms, seam classes, frozen vs regenerated ablation with hashes): [`docs/R5_FIX_REPORT.md`](docs/R5_FIX_REPORT.md) - supersedes R4 where they differ. Overall status: **not released**.

## Install & run

```bash
pip install -r requirements.txt
python -m acrylic_relief gui                                    # point-and-click interface (browser, this computer only)
python -m acrylic_relief lowpoly photo.png --pieces 30 --out data/photo.json   # raster image -> low-poly input
python -m acrylic_relief build data/photo.json --layers 10 --out out/photo10   # layered (stacked) mode
python -m acrylic_relief samples --out data                    # 5 synthetic inputs
python -m acrylic_relief build data/portrait_voronoi.json \
       --config configs/prototype_150.json --out out/portrait   # all production files
python -m acrylic_relief build data/portrait_voronoi.json --out out/p2 \
       --set acrylic_t=2 --set elevation.top_max=30            # tweak any parameter
python -m acrylic_relief validate out/portrait/design.json      # re-run every check
python -m acrylic_relief export out/portrait/design.json --out out/regen   # regenerate from JSON
python -m acrylic_relief pins --out out/pin_library             # whole standard pin library
python -m acrylic_relief kit --out kit                         # physical validation kit + blank sheets
python -m acrylic_relief calibrate kit/measurements --out configs/calibrated.json  # from REAL measurements only
python -m pytest -q                                             # test suite
```
Debug viewer: `cd out/portrait && python -m http.server` → open `viewer.html` (GLB, orbit).
`preview.png` gives input art / front view / oblique 3D at a glance.

## Layered mode (`--layers N`, `configs/layered_10.json`)
Plates sit on N height levels instead of one butt-jointed surface (like the stacked
reference product): a plate runs `layer_overlap` mm on UNDER every higher neighbour
(no visible seam there; only same-layer neighbours keep a seam), upper plates' pins
pass through clearance holes of lower plates, assembly is bottom-up. Layer per polygon
from the art height (quantiles), or from the polygon's own `"layer"` field with
`layer_method="input"`; edge-sharing neighbours are pushed to different layers.
`layer_pitch` (6.5) = `acrylic_t` + `layer_gap` (3.0, nominal vertical gap that must
cover the worst-case closure) + `max_rise` (tilt allowance inside one level), so
plates are nearly flat. `--layers` raises `h_max` and the pin seat range to fit
(printed); the builder refuses a config that cannot reach the top level. After the
pins exist, overlap bands are clipped clear of higher plates' posts; collisions the
fix loop cannot remove (it never trims past a plain seam) stay ERRORS.
All layer values are DESIGN parameters, not measurements. Long pins through stacked
plates, their stiffness and the stacked tolerance chain are **UNVALIDATED** physically.

## Input format
```json
{"canvas": {"width": 150, "height": 150},
 "polygons": [{"id": "a", "points": [[x, y], ...], "color": "#rrggbb",
               "target": {"z": 16, "tilt_deg": 12, "azimuth_deg": 90}}]}
```
`target` is optional (forces a plane; used by the calibration coupon); `layer` (1 = bottom) is optional, used in layered mode. `y_down` and `scale`
are accepted for pixel input. SVGs load from `<polygon>`, `<rect>`, closed `<polyline>` and straight-edged `<path>`
(curves are refused), with group transforms and fills; px drawings are scaled to 150 mm unless `--size` is given.
PNG/JPG images are turned into low-poly polygons by `lowpoly` (edge-weighted Delaunay, median colour per face).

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
| `collision.py` | boolean‑volume containment + FCL distance, play‑aware clearance, seat checks |
| `tolerance.py` | tolerance profile, MMC/LMC fits, A/B/C hole allowances, Monte Carlo |
| `mechanics.py` | analytical section stresses, Hertz shoulder contact, pull‑out |
| `assembly.py` | swept volumes, obstruction graph, assembly order, tool access |
| `kit.py` | physical validation kit, measurement sheets, calibration |
| `analysis.py` | assembly DAG, occlusion, gaps, loads, report |
| `baseplate.py`, `export.py`, `render.py`, `cli.py` | base, files, previews, CLI |
