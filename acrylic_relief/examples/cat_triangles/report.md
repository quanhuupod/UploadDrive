# Verification report - cat_triangles

Software verdict: **PASS** (0 errors, 6 warnings)

| metric | value |
|---|---|
| pieces | 21 |
| pins | 63 |
| pin_types_used | 11 |
| errors | 0 |
| warnings | 6 |
| tilt_deg_max | 15.79 |
| tilt_deg_mean | 5.97 |
| min_hole_web_mm | 3.006 |
| uncovered_area_mm2 | 1355.2 |
| uncovered_fraction | 0.0602 |
| widest_gap_mm | 2.241 |
| own_pin_contact_max_distance | 0.0103 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H12A | 2 |
| H13A | 3 |
| H14A | 5 |
| H15A | 4 |
| H16A | 3 |
| H17A | 13 |
| H18A | 15 |
| H19A | 13 |
| H20A | 3 |
| H8A | 1 |
| H9A | 1 |

## Assembly order

01 -> 05 -> 13 -> 07 -> 15 -> 12 -> 16 -> 20 -> 21 -> 17 -> 18 -> 09 -> 06 -> 02 -> 08 -> 04 -> 03 -> 11 -> 19 -> 10 -> 14

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing / head engagement under the tolerance profile | software-verified against ASSUMED tolerances - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] seat-contact-stress: piece:1  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 19.54
- [warning] seat-contact-stress: piece:5  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 17.66
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on retention while assembling 

## Build notes

- {'type': 'merged', 'sources': ['t17', 't28'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [117.2, 458.0], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.183, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t17', 't28', 't30'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [162.5, 575.2], 'art_residual_before_mm': [0.0, 0.183], 'art_residual_after_mm': 0.189, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [299.5, 299.7], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.044, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22', 't27'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [321.3, 599.2], 'art_residual_before_mm': [0.0, 0.044], 'art_residual_after_mm': 0.226, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t17', 't28', 't30', 't29'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [377.5, 737.7], 'art_residual_before_mm': [0.0, 0.189], 'art_residual_after_mm': 1.358, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t14', 't24'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#eb8c32', '#eb8c32'], 'kept_color': '#eb8c32', 'area_mm2': [385.6, 557.0], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.097, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22', 't27', 't11'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 203.531, 'colors': ['#1e7887', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [388.1, 920.6], 'art_residual_before_mm': [0.0, 0.226], 'art_residual_after_mm': 0.193, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t10', 't22', 't27', 't11', 't23'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [433.4, 1308.7], 'art_residual_before_mm': [0.0, 0.193], 'art_residual_after_mm': 0.293, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t21', 't18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#eb8c32', '#eb8c32'], 'kept_color': '#eb8c32', 'area_mm2': [493.8, 617.8], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.068, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t1', 't2'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#1e7887', '#1e7887'], 'kept_color': '#1e7887', 'area_mm2': [606.7, 932.8], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.746, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t4', 't19'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#288c96', '#288c96'], 'kept_color': '#288c96', 'area_mm2': [680.5, 935.6], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.066, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'seam_relaxation', 'edges_relaxed': 26, 'edges_widened_for_play': 60}

## Export summary

```
{'sheets': {'#288c96': {'pieces': 5, 'sheets': 1}, '#eb8c32': {'pieces': 2, 'sheets': 1}, '#1e7887': {'pieces': 5, 'sheets': 1}, '#d27828': {'pieces': 2, 'sheets': 1}, '#f0f0eb': {'pieces': 7, 'sheets': 1}}, 'pins': {'H8A': 1, 'H12A': 2, 'H14A': 5, 'H19A': 13, 'H18A': 15, 'H17A': 13, 'H9A': 1, 'H13A': 3, 'H16A': 3, 'H20A': 3, 'H15A': 4}}
```
