# Verification report - geometric_quads

Software verdict: **PASS** (0 errors, 14 warnings)

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 10 |
| errors | 0 |
| warnings | 14 |
| tilt_deg_max | 14.56 |
| tilt_deg_mean | 7.3 |
| min_hole_web_mm | 3.28 |
| uncovered_area_mm2 | 1204.25 |
| uncovered_fraction | 0.0535 |
| widest_gap_mm | 2.005 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H12A | 6 |
| H13A | 11 |
| H14A | 8 |
| H15A | 14 |
| H16A | 8 |
| H17A | 12 |
| H18A | 6 |
| H8A | 1 |
| H9A | 1 |

## Assembly order

23 -> 19 -> 03 -> 18 -> 22 -> 04 -> 08 -> 20 -> 02 -> 13 -> 01 -> 09 -> 10 -> 21 -> 15 -> 07 -> 16 -> 14 -> 06 -> 12 -> 17 -> 05 -> 11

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

- [warning] seat-contact-stress: piece:2  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 16.97
- [warning] seat-contact-stress: piece:23  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 16.39
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:7  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:10  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:14  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:16  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:18  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:20  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:22  COM outside support triangle; relies on retention while assembling 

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
- {'type': 'merged', 'sources': ['q24', 'q14'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 201.757, 'colors': ['#e63946', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [722.8, 859.0], 'art_residual_before_mm': [0.276, 0.085], 'art_residual_after_mm': 0.364, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['q24', 'q14', 'q34'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 106.771, 'colors': ['#457b9d', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [1045.4, 1581.8], 'art_residual_before_mm': [1.284, 0.364], 'art_residual_after_mm': 1.206, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'seam_relaxation', 'edges_relaxed': 42, 'edges_widened_for_play': 76}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 5, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}, '#e63946': {'pieces': 4, 'sheets': 1}}, 'pins': {'H13A': 11, 'H14A': 8, 'H15A': 14, 'H12A': 6, 'H10A': 2, 'H17A': 12, 'H16A': 8, 'H18A': 6, 'H9A': 1, 'H8A': 1}}
```
