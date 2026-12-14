# Verification report - portrait_voronoi

Overall status: **FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics**

Software verdict: **FAIL** (1 errors, 28 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 6 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 0 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 0 |
| contact_mechanics | FAIL (analytical screening) | 0 | 22 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 15 |
| errors | 1 |
| warnings | 28 |
| tilt_deg_max | 16.7 |
| tilt_deg_mean | 7.24 |
| min_hole_web_mm | 3.394 |
| uncovered_area_mm2 | 2407.38 |
| uncovered_fraction | 0.107 |
| widest_gap_mm | 3.529 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H11A | 3 |
| H12A | 11 |
| H12B | 1 |
| H13A | 4 |
| H14A | 14 |
| H14B | 1 |
| H15A | 8 |
| H16A | 8 |
| H16B | 1 |
| H17A | 3 |
| H18A | 6 |
| H19A | 5 |
| H8A | 1 |
| H9A | 1 |

## Assembly order

02 -> 23 -> 19 -> 06 -> 03 -> 01 -> 07 -> 09 -> 20 -> 22 -> 14 -> 16 -> 18 -> 21 -> 05 -> 15 -> 10 -> 17 -> 08 -> 13 -> 11 -> 04 -> 12

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-FAILED (gap-too-large) against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 127.26
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 127.09
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 137.48
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.81
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.4
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.86
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 117.98
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.78
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.22
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.91
- [warning] seat-contact-stress: piece:11  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 118.79
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.99
- [warning] seat-contact-stress: piece:14  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.47
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 97.76
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.75
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 129.51
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 107.24
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 117.24
- [warning] seat-contact-stress: piece:20  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.67
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.56
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 102.27
- [warning] seat-contact-stress: piece:23  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 122.56
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:8  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:10  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [error] gap-too-large:    3.529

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
- {'type': 'merged', 'sources': ['v18', 'v10'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#783cbe', '#783cbe'], 'kept_color': '#783cbe', 'area_mm2': [796.8, 863.5], 'art_residual_before_mm': [0.505, 1.71], 'art_residual_after_mm': 2.366, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 110}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H13A': 4, 'H14A': 14, 'H12A': 11, 'H8A': 1, 'H11A': 3, 'H16B': 1, 'H14B': 1, 'H12B': 1, 'H18A': 6, 'H19A': 5, 'H15A': 8, 'H16A': 8, 'H10A': 2, 'H17A': 3, 'H9A': 1}}
```
