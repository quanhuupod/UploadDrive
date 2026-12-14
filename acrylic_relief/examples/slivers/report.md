# Verification report - slivers

Overall status: **FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics**

Software verdict: **FAIL** (1 errors, 30 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 12 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 0 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 0 |
| contact_mechanics | FAIL (analytical screening) | 0 | 18 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 22 |
| pins | 66 |
| pin_types_used | 13 |
| errors | 1 |
| warnings | 30 |
| tilt_deg_max | 14.46 |
| tilt_deg_mean | 6.3 |
| min_hole_web_mm | 2.545 |
| uncovered_area_mm2 | 2727.16 |
| uncovered_fraction | 0.1212 |
| widest_gap_mm | 4.492 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H10A | 1 |
| H11B | 1 |
| H12A | 4 |
| H13A | 3 |
| H14A | 9 |
| H14B | 1 |
| H15A | 7 |
| H16A | 11 |
| H17A | 6 |
| H18A | 8 |
| H19A | 13 |
| H9A | 1 |
| H9B | 1 |

## Assembly order

22 -> 19 -> 03 -> 04 -> 18 -> 07 -> 20 -> 08 -> 09 -> 13 -> 01 -> 02 -> 06 -> 21 -> 14 -> 12 -> 05 -> 17 -> 15 -> 10 -> 11 -> 16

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

- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 83.25
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 124.45
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.24
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.92
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 127.36
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 123.09
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 106.82
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 117.63
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.45
- [warning] seat-contact-stress: piece:12  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 105.23
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 120.27
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.01
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 107.88
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.95
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 129.9
- [warning] seat-contact-stress: piece:20  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 123.04
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.75
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 133.74
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:6  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:14  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:16  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:17  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:18  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:19  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:20  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on retention while assembling 
- [error] gap-too-large:    4.492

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
- {'type': 'merged', 'sources': ['q20', 'q30'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 81.713, 'colors': ['#f1faee', '#a8dadc'], 'kept_color': '#a8dadc', 'area_mm2': [649.3, 909.4], 'art_residual_before_mm': [1.185, 0.922], 'art_residual_after_mm': 1.085, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['q24', 'q34'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 106.771, 'colors': ['#457b9d', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [763.8, 784.0], 'art_residual_before_mm': [2.12, 0.348], 'art_residual_after_mm': 2.476, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['q24', 'q34', 'q14'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 201.757, 'colors': ['#e63946', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [1008.3, 1547.7], 'art_residual_before_mm': [1.547, 2.476], 'art_residual_after_mm': 5.557, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 66}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 4, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}, '#e63946': {'pieces': 4, 'sheets': 1}}, 'pins': {'H14A': 9, 'H15A': 7, 'H16A': 11, 'H12A': 4, 'H10A': 1, 'H13A': 3, 'H17A': 6, 'H19A': 13, 'H18A': 8, 'H9A': 1, 'H9B': 1, 'H11B': 1, 'H14B': 1}}
```
