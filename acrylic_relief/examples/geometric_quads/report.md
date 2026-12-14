# Verification report - geometric_quads

Software verdict: **PASS** (0 errors, 8 warnings)

| metric | value |
|---|---|
| pieces | 24 |
| pins | 72 |
| pin_types_used | 10 |
| errors | 0 |
| warnings | 8 |
| tilt_deg_max | 13.69 |
| tilt_deg_mean | 7.56 |
| min_hole_web_mm | 2.737 |
| uncovered_area_mm2 | 909.83 |
| uncovered_fraction | 0.0404 |
| widest_gap_mm | 1.442 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10 | 1 |
| H12 | 10 |
| H13 | 8 |
| H14 | 9 |
| H15 | 12 |
| H16 | 10 |
| H17 | 10 |
| H18 | 7 |
| H19 | 3 |
| H8 | 2 |

## Assembly order

20 -> 24 -> 04 -> 19 -> 05 -> 02 -> 03 -> 09 -> 23 -> 14 -> 21 -> 01 -> 10 -> 11 -> 22 -> 16 -> 17 -> 08 -> 15 -> 13 -> 12 -> 18 -> 06 -> 07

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

- [warning] flat-stability: piece:1  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:15  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:23  COM outside support triangle; relies on press-fit while assembling 

## Build notes

- {'type': 'non_coplanar', 'polygon': 'q00', 'residual': 1.309, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q01', 'residual': 0.851, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q02', 'residual': 1.748, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q03', 'residual': 0.654, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q04', 'residual': 1.625, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q13', 'residual': 0.891, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q22', 'residual': 1.973, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q23', 'residual': 1.153, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q30', 'residual': 0.773, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q32', 'residual': 2.033, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q34', 'residual': 1.284, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q40', 'residual': 0.75, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q41', 'residual': 0.65, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q43', 'residual': 0.836, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q44', 'residual': 0.754, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'merged', 'sources': ['q24', 'q14'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'seam_relaxation', 'edges_relaxed': 20}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 5, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#e63946': {'pieces': 4, 'sheets': 1}}, 'pins': {'H13': 8, 'H14': 9, 'H15': 12, 'H12': 10, 'H10': 1, 'H16': 10, 'H17': 10, 'H18': 7, 'H19': 3, 'H8': 2}}
```
