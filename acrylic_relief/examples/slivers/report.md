# Verification report - slivers

Overall status: **FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics**

Software verdict: **FAIL** (1 errors, 66 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 12 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 17 |
| contact_mechanics | FAIL (analytical screening) | 0 | 36 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 22 |
| pins | 66 |
| pin_types_used | 12 |
| errors | 1 |
| warnings | 66 |
| tilt_deg_max | 16.06 |
| tilt_deg_mean | 5.8 |
| min_hole_web_mm | 2.635 |
| uncovered_area_mm2 | 2839.17 |
| uncovered_fraction | 0.1262 |
| widest_gap_mm | 5.033 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H11B | 1 |
| H12A | 3 |
| H13A | 2 |
| H13B | 1 |
| H14A | 11 |
| H15A | 4 |
| H16A | 13 |
| H17A | 7 |
| H18A | 8 |
| H19A | 13 |
| H9B | 1 |

## Assembly order

22 -> 19 -> 03 -> 04 -> 07 -> 20 -> 08 -> 13 -> 18 -> 01 -> 02 -> 09 -> 21 -> 14 -> 06 -> 12 -> 05 -> 17 -> 15 -> 10 -> 11 -> 16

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

- [warning] assembly-press-lateral: piece:22  press force 20 N at 16.1 deg puts 5.53 N laterally on one pin: peak bending above the short-term screening value 60.423
- [warning] assembly-press-lateral: piece:19  press force 20 N at 11.0 deg puts 3.83 N laterally on one pin: peak bending above the short-term screening value 32.805
- [warning] assembly-press-lateral: piece:3  press force 20 N at 10.0 deg puts 3.46 N laterally on one pin: peak bending above the short-term screening value 34.201
- [warning] assembly-press-lateral: piece:4  press force 20 N at 7.3 deg puts 2.55 N laterally on one pin: peak bending above the short-term screening value 28.391
- [warning] assembly-press-lateral: piece:7  press force 20 N at 9.4 deg puts 3.27 N laterally on one pin: peak bending above the short-term screening value 43.561
- [warning] assembly-press-lateral: piece:20  press force 20 N at 9.6 deg puts 3.34 N laterally on one pin: peak bending above the short-term screening value 37.634
- [warning] assembly-press-lateral: piece:8  press force 20 N at 4.7 deg puts 1.63 N laterally on one pin: peak bending above the short-term screening value 19.091
- [warning] assembly-press-lateral: piece:13  press force 20 N at 9.0 deg puts 3.12 N laterally on one pin: peak bending above the short-term screening value 34.998
- [warning] assembly-press-lateral: piece:18  press force 20 N at 8.6 deg puts 2.99 N laterally on one pin: peak bending above the short-term screening value 37.663
- [warning] assembly-press-lateral: piece:9  press force 20 N at 4.0 deg puts 1.39 N laterally on one pin: peak bending above the short-term screening value 17.17
- [warning] assembly-press-lateral: piece:21  press force 20 N at 7.0 deg puts 2.43 N laterally on one pin: peak bending above the short-term screening value 32.019
- [warning] assembly-press-lateral: piece:6  press force 20 N at 6.5 deg puts 2.25 N laterally on one pin: peak bending above the short-term screening value 31.244
- [warning] assembly-press-lateral: piece:12  press force 20 N at 4.2 deg puts 1.45 N laterally on one pin: peak bending above the short-term screening value 19.91
- [warning] assembly-press-lateral: piece:5  press force 20 N at 6.0 deg puts 2.09 N laterally on one pin: peak bending above the short-term screening value 27.517
- [warning] assembly-press-lateral: piece:17  press force 20 N at 4.7 deg puts 1.65 N laterally on one pin: peak bending above the short-term screening value 22.729
- [warning] assembly-press-lateral: piece:15  press force 20 N at 4.8 deg puts 1.66 N laterally on one pin: peak bending above the short-term screening value 24.023
- [warning] assembly-press-lateral: piece:10  press force 20 N at 3.3 deg puts 1.14 N laterally on one pin: peak bending above the short-term screening value 16.329
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 87.41
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 124.45
- [warning] seat-contact-regime: piece:4  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 117.3
- [warning] seat-contact-regime: piece:5  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.92
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.54
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 123.09
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 107.67
- [warning] seat-contact-regime: piece:9  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 104.41
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.45
- [warning] seat-contact-regime: piece:12  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:12  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 105.23
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.97
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.01
- [warning] seat-contact-regime: piece:17  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 107.88
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 120.99
- [warning] seat-contact-regime: piece:19  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 126.97
- [warning] seat-contact-regime: piece:20  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:20  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 123.63
- [warning] seat-contact-regime: piece:21  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 116.18
- [warning] seat-contact-regime: piece:22  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 136.46
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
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
- [warning] flat-stability: piece:22  COM outside support triangle; relies on retention while assembling 
- [error] gap-too-large:    5.033
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 8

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
- {'type': 'tilt_limit_derived', 'tilt_max_deg': 19.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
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
{'sheets': {'#f1faee': {'pieces': 4, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}, '#e63946': {'pieces': 4, 'sheets': 1}}, 'pins': {'H14A': 11, 'H15A': 4, 'H16A': 13, 'H12A': 3, 'H10A': 2, 'H13A': 2, 'H17A': 7, 'H19A': 13, 'H18A': 8, 'H13B': 1, 'H9B': 1, 'H11B': 1}}
```
