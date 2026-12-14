# Verification report - portrait_voronoi_t2

Software verdict: **PASS** (0 errors, 0 warnings)

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 12 |
| errors | 0 |
| warnings | 0 |
| tilt_deg_max | 13.38 |
| tilt_deg_mean | 6.94 |
| min_hole_web_mm | 2.782 |
| uncovered_area_mm2 | 660.89 |
| uncovered_fraction | 0.0294 |
| widest_gap_mm | 1.076 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10 | 1 |
| H11 | 3 |
| H12 | 4 |
| H13 | 10 |
| H14 | 6 |
| H15 | 12 |
| H16 | 8 |
| H17 | 7 |
| H18 | 6 |
| H19 | 5 |
| H20 | 5 |
| H21 | 2 |

## Assembly order

02 -> 23 -> 19 -> 06 -> 01 -> 03 -> 07 -> 09 -> 22 -> 20 -> 14 -> 05 -> 15 -> 18 -> 16 -> 21 -> 17 -> 10 -> 08 -> 13 -> 04 -> 11 -> 12

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (exact solids, FCL) | software-verified |
| Each plate rests on its 3 shoulders (contact solved and mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly sequence exists (vertical drop, DAG without cycles) | software-verified |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- none

## Build notes

- {'type': 'non_coplanar', 'polygon': 'v0', 'residual': 2.214, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v1', 'residual': 2.193, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v2', 'residual': 1.272, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v3', 'residual': 1.652, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v4', 'residual': 1.548, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v5', 'residual': 2.243, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v6', 'residual': 1.765, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v7', 'residual': 0.751, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v8', 'residual': 2.44, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v9', 'residual': 0.902, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v11', 'residual': 1.23, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v12', 'residual': 1.449, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v14', 'residual': 2.342, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v15', 'residual': 1.532, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v16', 'residual': 2.22, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v17', 'residual': 2.516, 'action': 'split into 2'}
- {'type': 'non_coplanar', 'polygon': 'v18', 'residual': 1.71, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v19', 'residual': 1.919, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v20', 'residual': 1.435, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v21', 'residual': 1.598, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v22', 'residual': 1.695, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'v23', 'residual': 1.999, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'merged', 'sources': ['v17/1', 'v17/0'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['v10', 'v18'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'seam_relaxation', 'edges_relaxed': 51}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H13': 10, 'H15': 12, 'H12': 4, 'H11': 3, 'H17': 7, 'H18': 6, 'H21': 2, 'H19': 5, 'H14': 6, 'H16': 8, 'H20': 5, 'H10': 1}}
```
