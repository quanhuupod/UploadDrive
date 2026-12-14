# Verification report - cat_triangles

Software verdict: **PASS** (0 errors, 5 warnings)

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 10 |
| errors | 0 |
| warnings | 5 |
| tilt_deg_max | 15.34 |
| tilt_deg_mean | 6.04 |
| min_hole_web_mm | 2.624 |
| uncovered_area_mm2 | 933.0 |
| uncovered_fraction | 0.0415 |
| widest_gap_mm | 1.379 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H12 | 1 |
| H13 | 3 |
| H14 | 4 |
| H15 | 6 |
| H16 | 2 |
| H17 | 12 |
| H18 | 14 |
| H19 | 18 |
| H20 | 7 |
| H9 | 2 |

## Assembly order

01 -> 05 -> 08 -> 17 -> 13 -> 18 -> 14 -> 22 -> 23 -> 19 -> 20 -> 06 -> 10 -> 02 -> 09 -> 04 -> 03 -> 07 -> 11 -> 12 -> 16 -> 21 -> 15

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
- [warning] flat-stability: piece:4  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on press-fit while assembling 
- [warning] flat-stability: piece:23  COM outside support triangle; relies on press-fit while assembling 

## Build notes

- {'type': 'merged', 'sources': ['t17', 't28'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['t10', 't30'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['t23', 't22'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['t23', 't22', 't27'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['t17', 't28', 't29'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['t14', 't24'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['t10', 't30', 't11'], 'reason': 'too small for 3 pins', 'color_changed': True}
- {'type': 'merged', 'sources': ['t1', 't2'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'merged', 'sources': ['t4', 't19'], 'reason': 'too small for 3 pins', 'color_changed': False}
- {'type': 'seam_relaxation', 'edges_relaxed': 26}

## Export summary

```
{'sheets': {'#288c96': {'pieces': 5, 'sheets': 1}, '#eb8c32': {'pieces': 3, 'sheets': 1}, '#1e7887': {'pieces': 5, 'sheets': 1}, '#d27828': {'pieces': 3, 'sheets': 1}, '#f0f0eb': {'pieces': 7, 'sheets': 1}}, 'pins': {'H13': 3, 'H9': 2, 'H15': 6, 'H17': 12, 'H18': 14, 'H19': 18, 'H12': 1, 'H20': 7, 'H14': 4, 'H16': 2}}
```
