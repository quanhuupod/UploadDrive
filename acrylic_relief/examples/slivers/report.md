# Verification report - slivers

Software verdict: **PASS** (0 errors, 5 warnings)

| metric | value |
|---|---|
| pieces | 24 |
| pins | 72 |
| pin_types_used | 12 |
| errors | 0 |
| warnings | 5 |
| tilt_deg_max | 13.06 |
| tilt_deg_mean | 6.69 |
| min_hole_web_mm | 2.528 |
| uncovered_area_mm2 | 942.66 |
| uncovered_fraction | 0.0419 |
| widest_gap_mm | 1.497 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10 | 1 |
| H11 | 2 |
| H12 | 4 |
| H13 | 3 |
| H14 | 9 |
| H15 | 5 |
| H16 | 13 |
| H17 | 13 |
| H18 | 8 |
| H19 | 11 |
| H20 | 2 |
| H9 | 1 |

## Assembly order

24 -> 20 -> 04 -> 05 -> 09 -> 19 -> 01 -> 02 -> 21 -> 03 -> 08 -> 14 -> 10 -> 06 -> 23 -> 15 -> 16 -> 07 -> 11 -> 13 -> 18 -> 22 -> 12 -> 17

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

- [warning] flat-stability: piece:2  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:15  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:19  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on press-fit while assembling 

## Build notes

- {'type': 'non_coplanar', 'polygon': 'q00', 'residual': 1.892, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q02', 'residual': 2.098, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q03', 'residual': 1.647, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q10', 'residual': 0.63, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q13', 'residual': 1.915, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q14', 'residual': 1.547, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q20', 'residual': 0.922, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q21', 'residual': 0.75, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q23', 'residual': 1.516, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q30', 'residual': 1.185, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q31', 'residual': 0.976, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q32', 'residual': 0.809, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q34', 'residual': 2.12, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q41', 'residual': 1.762, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q42', 'residual': 1.684, 'action': 'best-fit plane (geometry adjusted)'}
- {'type': 'non_coplanar', 'polygon': 'q43', 'residual': 2.594, 'action': 'split into 2'}
- {'type': 'non_coplanar', 'polygon': 'q44', 'residual': 2.598, 'action': 'split into 2'}
- {'type': 'merged', 'sources': ['q11', 'q11s'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['q33', 'q33s'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['q44/0', 'q44/1'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['q43/1', 'q43/0'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['q24', 'q34'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'seam_relaxation', 'edges_relaxed': 25}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 5, 'sheets': 1}, '#e63946': {'pieces': 5, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}}, 'pins': {'H13': 3, 'H14': 9, 'H15': 5, 'H17': 13, 'H16': 13, 'H12': 4, 'H10': 1, 'H19': 11, 'H20': 2, 'H18': 8, 'H11': 2, 'H9': 1}}
```
