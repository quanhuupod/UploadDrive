# Verification report - portrait_voronoi

Software verdict: **PASS** (0 errors, 5 warnings)

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 11 |
| errors | 0 |
| warnings | 5 |
| tilt_deg_max | 13.08 |
| tilt_deg_mean | 6.9 |
| min_hole_web_mm | 3.279 |
| uncovered_area_mm2 | 1020.03 |
| uncovered_fraction | 0.0453 |
| widest_gap_mm | 1.742 |
| own_pin_contact_max_distance | 0.0103 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H11A | 5 |
| H12A | 9 |
| H13A | 6 |
| H14A | 12 |
| H15A | 11 |
| H16A | 5 |
| H17A | 7 |
| H18A | 4 |
| H19A | 6 |
| H9A | 2 |

## Assembly order

02 -> 23 -> 19 -> 06 -> 01 -> 07 -> 09 -> 22 -> 20 -> 03 -> 14 -> 16 -> 05 -> 15 -> 18 -> 21 -> 10 -> 17 -> 08 -> 13 -> 04 -> 11 -> 12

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

- [warning] seat-contact-stress: piece:2  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 17.22
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:8  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:10  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:13  COM outside support triangle; relies on retention while assembling 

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
- {'type': 'merged', 'sources': ['v17/1', 'v17/0'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#462d1e', '#462d1e'], 'kept_color': '#462d1e', 'area_mm2': [422.1, 436.9], 'art_residual_before_mm': [0.141, 0.0], 'art_residual_after_mm': 2.516, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'merged', 'sources': ['v10', 'v18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#783cbe', '#783cbe'], 'kept_color': '#783cbe', 'area_mm2': [863.5, 796.8], 'art_residual_before_mm': [1.71, 0.505], 'art_residual_after_mm': 2.366, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'seam_relaxation', 'edges_relaxed': 78, 'edges_widened_for_play': 110}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H14A': 12, 'H11A': 5, 'H12A': 9, 'H10A': 2, 'H15A': 11, 'H17A': 7, 'H13A': 6, 'H18A': 4, 'H19A': 6, 'H16A': 5, 'H9A': 2}}
```
