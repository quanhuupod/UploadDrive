# Verification report - slivers

Software verdict: **PASS** (0 errors, 8 warnings)

| metric | value |
|---|---|
| pieces | 24 |
| pins | 72 |
| pin_types_used | 12 |
| errors | 0 |
| warnings | 8 |
| tilt_deg_max | 14.74 |
| tilt_deg_mean | 6.39 |
| min_hole_web_mm | 2.805 |
| uncovered_area_mm2 | 1391.99 |
| uncovered_fraction | 0.0619 |
| widest_gap_mm | 2.245 |
| own_pin_contact_max_distance | 0.0104 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H11A | 1 |
| H12A | 4 |
| H13A | 4 |
| H14A | 8 |
| H15A | 6 |
| H16A | 15 |
| H17A | 9 |
| H18A | 9 |
| H19A | 12 |
| H20A | 1 |
| H9A | 1 |

## Assembly order

24 -> 20 -> 04 -> 05 -> 19 -> 09 -> 08 -> 01 -> 03 -> 21 -> 14 -> 02 -> 10 -> 06 -> 23 -> 15 -> 07 -> 13 -> 16 -> 18 -> 22 -> 11 -> 12 -> 17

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

- [warning] seat-contact-stress: piece:24  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 16.21
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:13  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:18  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on retention while assembling 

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
- {'type': 'merged', 'sources': ['q11', 'q11s'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 235.213, 'colors': ['#ffbe0b', '#f1faee'], 'kept_color': '#f1faee', 'area_mm2': [110.3, 617.4], 'art_residual_before_mm': [0.594, 0.095], 'art_residual_after_mm': 1.498, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['q33', 'q33s'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 147.631, 'colors': ['#ffbe0b', '#e63946'], 'kept_color': '#e63946', 'area_mm2': [152.6, 842.3], 'art_residual_before_mm': [0.147, 0.344], 'art_residual_after_mm': 1.118, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['q44/0', 'q44/1'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#a8dadc', '#a8dadc'], 'kept_color': '#a8dadc', 'area_mm2': [374.8, 566.3], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 2.598, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['q43/1', 'q43/0'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#1d3557', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [469.5, 501.5], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 2.594, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['q24', 'q34'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 106.771, 'colors': ['#457b9d', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [763.8, 784.0], 'art_residual_before_mm': [2.12, 0.348], 'art_residual_after_mm': 2.476, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'seam_relaxation', 'edges_relaxed': 37, 'edges_widened_for_play': 70}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 5, 'sheets': 1}, '#e63946': {'pieces': 5, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}}, 'pins': {'H13A': 4, 'H14A': 8, 'H15A': 6, 'H17A': 9, 'H16A': 15, 'H12A': 4, 'H10A': 2, 'H19A': 12, 'H20A': 1, 'H18A': 9, 'H9A': 1, 'H11A': 1}}
```
