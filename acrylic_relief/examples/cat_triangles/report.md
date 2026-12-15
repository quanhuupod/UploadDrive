# Verification report - cat_triangles

Overall status: **FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics**

Software verdict: **FAIL** (1 errors, 59 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 7 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 17 |
| contact_mechanics | FAIL (analytical screening) | 0 | 34 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 18 |
| pins | 54 |
| pin_types_used | 12 |
| errors | 1 |
| warnings | 59 |
| tilt_deg_max | 16.17 |
| tilt_deg_mean | 6.04 |
| min_hole_web_mm | 3.272 |
| uncovered_area_mm2 | 2446.7 |
| uncovered_fraction | 0.1087 |
| widest_gap_mm | 4.276 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H12B | 1 |
| H13A | 1 |
| H13B | 3 |
| H14A | 2 |
| H15A | 3 |
| H16A | 4 |
| H17A | 13 |
| H18A | 13 |
| H19A | 10 |
| H20A | 2 |
| H8B | 1 |
| H9B | 1 |

## Assembly order

05 -> 01 -> 13 -> 12 -> 11 -> 07 -> 17 -> 18 -> 08 -> 04 -> 14 -> 02 -> 15 -> 06 -> 03 -> 10 -> 16 -> 09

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

- [warning] assembly-press-lateral: piece:5  press force 20 N at 16.2 deg puts 5.57 N laterally on one pin: peak bending above the short-term screening value 41.551
- [warning] assembly-press-lateral: piece:1  press force 20 N at 14.2 deg puts 4.91 N laterally on one pin: peak bending above the short-term screening value 39.454
- [warning] assembly-press-lateral: piece:13  press force 20 N at 6.0 deg puts 2.08 N laterally on one pin: peak bending above the short-term screening value 21.585
- [warning] assembly-press-lateral: piece:12  press force 20 N at 8.2 deg puts 2.84 N laterally on one pin: peak bending above the short-term screening value 37.682
- [warning] assembly-press-lateral: piece:11  press force 20 N at 9.8 deg puts 3.41 N laterally on one pin: peak bending above the short-term screening value 38.453
- [warning] assembly-press-lateral: piece:7  press force 20 N at 8.8 deg puts 3.07 N laterally on one pin: peak bending above the short-term screening value 42.964
- [warning] assembly-press-lateral: piece:17  press force 20 N at 5.7 deg puts 1.99 N laterally on one pin: peak bending above the short-term screening value 27.547
- [warning] assembly-press-lateral: piece:18  press force 20 N at 5.2 deg puts 1.80 N laterally on one pin: peak bending above the short-term screening value 23.626
- [warning] assembly-press-lateral: piece:8  press force 20 N at 3.4 deg puts 1.18 N laterally on one pin: peak bending above the short-term screening value 15.326
- [warning] assembly-press-lateral: piece:4  press force 20 N at 5.0 deg puts 1.73 N laterally on one pin: peak bending above the short-term screening value 23.898
- [warning] assembly-press-lateral: piece:14  press force 20 N at 3.2 deg puts 1.13 N laterally on one pin: peak bending above the short-term screening value 15.497
- [warning] assembly-press-lateral: piece:2  press force 20 N at 4.9 deg puts 1.72 N laterally on one pin: peak bending above the short-term screening value 22.5
- [warning] assembly-press-lateral: piece:15  press force 20 N at 3.4 deg puts 1.18 N laterally on one pin: peak bending above the short-term screening value 15.309
- [warning] assembly-press-lateral: piece:6  press force 20 N at 5.0 deg puts 1.76 N laterally on one pin: peak bending above the short-term screening value 25.413
- [warning] assembly-press-lateral: piece:3  press force 20 N at 3.2 deg puts 1.11 N laterally on one pin: peak bending above the short-term screening value 14.416
- [warning] assembly-press-lateral: piece:10  press force 20 N at 3.4 deg puts 1.19 N laterally on one pin: peak bending above the short-term screening value 17.193
- [warning] assembly-press-lateral: piece:16  press force 20 N at 3.1 deg puts 1.07 N laterally on one pin: peak bending above the short-term screening value 15.371
- [warning] seat-contact-regime: piece:1  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 133.27
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.73
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.01
- [warning] seat-contact-regime: piece:4  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.9
- [warning] seat-contact-regime: piece:5  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 136.64
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.16
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.61
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.16
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.42
- [warning] seat-contact-regime: piece:11  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:11  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 124.12
- [warning] seat-contact-regime: piece:12  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:12  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.79
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.8
- [warning] seat-contact-regime: piece:14  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:14  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.39
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.14
- [warning] seat-contact-regime: piece:16  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 99.31
- [warning] seat-contact-regime: piece:17  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.86
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.73
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:6  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:7  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:18  COM outside support triangle; relies on retention while assembling 
- [error] gap-too-large:    4.276
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 8

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 19.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'merged', 'sources': ['t17', 't28'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [117.2, 458.0], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.183, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t17', 't28', 't30'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [162.5, 575.2], 'art_residual_before_mm': [0.0, 0.183], 'art_residual_after_mm': 0.189, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [299.5, 299.7], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.044, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22', 't27'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [321.3, 599.2], 'art_residual_before_mm': [0.0, 0.044], 'art_residual_after_mm': 0.226, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t17', 't28', 't30', 't29'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 33.541, 'colors': ['#eb8c32', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [377.5, 737.7], 'art_residual_before_mm': [0.0, 0.189], 'art_residual_after_mm': 1.358, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t14', 't24'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#eb8c32', '#eb8c32'], 'kept_color': '#eb8c32', 'area_mm2': [385.6, 557.0], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.097, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t10', 't22', 't27', 't11'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 203.531, 'colors': ['#1e7887', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [388.1, 920.6], 'art_residual_before_mm': [0.0, 0.226], 'art_residual_after_mm': 0.193, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t10', 't22', 't27', 't11', 't23'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#d27828', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [433.4, 1308.7], 'art_residual_before_mm': [0.0, 0.193], 'art_residual_after_mm': 0.293, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t21', 't18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#eb8c32', '#eb8c32'], 'kept_color': '#eb8c32', 'area_mm2': [493.8, 617.8], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.068, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t17', 't28', 't30', 't29', 't31'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 203.47, 'colors': ['#288c96', '#d27828'], 'kept_color': '#d27828', 'area_mm2': [494.2, 1115.2], 'art_residual_before_mm': [0.0, 1.358], 'art_residual_after_mm': 1.455, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t1', 't2'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#1e7887', '#1e7887'], 'kept_color': '#1e7887', 'area_mm2': [606.7, 932.8], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.746, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t4', 't19'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#288c96', '#288c96'], 'kept_color': '#288c96', 'area_mm2': [680.5, 935.6], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.066, 'alternatives_tried': [], 'candidates': 2}
- {'type': 'merged', 'sources': ['t26', 't25'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#1e7887', '#1e7887'], 'kept_color': '#1e7887', 'area_mm2': [715.8, 1082.3], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 1.236, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['t15', 't16'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#288c96', '#288c96'], 'kept_color': '#288c96', 'area_mm2': [722.9, 1032.0], 'art_residual_before_mm': [0.0, 0.0], 'art_residual_after_mm': 0.391, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 52}

## Export summary

```
{'sheets': {'#288c96': {'pieces': 3, 'sheets': 1}, '#eb8c32': {'pieces': 2, 'sheets': 1}, '#1e7887': {'pieces': 4, 'sheets': 1}, '#d27828': {'pieces': 2, 'sheets': 1}, '#f0f0eb': {'pieces': 7, 'sheets': 1}}, 'pins': {'H9B': 1, 'H13B': 3, 'H17A': 13, 'H19A': 10, 'H18A': 13, 'H8B': 1, 'H12B': 1, 'H14A': 2, 'H20A': 2, 'H15A': 3, 'H13A': 1, 'H16A': 4}}
```
