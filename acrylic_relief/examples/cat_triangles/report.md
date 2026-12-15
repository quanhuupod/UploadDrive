# Verification report - cat_triangles

Overall status: **FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability**

Software verdict: **FAIL** (19 errors, 78 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 8 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | FAIL | 18 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 35 |
| contact_mechanics | FAIL (analytical screening) | 0 | 34 |
| retention | UNVALIDATED | 0 | 0 |
| tilt_capability | FAIL |  |  |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 18 |
| pins | 54 |
| pin_types_used | 11 |
| errors | 19 |
| warnings | 78 |
| tilt_deg_max | 10.62 |
| tilt_deg_mean | 5.36 |
| min_hole_web_mm | 2.518 |
| uncovered_area_mm2 | 3533.88 |
| uncovered_fraction | 0.1571 |
| widest_gap_mm | 6.398 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H10A | 1 |
| H11A | 1 |
| H12A | 1 |
| H13A | 3 |
| H14A | 3 |
| H15A | 3 |
| H16A | 4 |
| H17A | 13 |
| H18A | 13 |
| H19A | 10 |
| H20A | 2 |

## Assembly order

01 -> 05 -> 13 -> 11 -> 12 -> 07 -> 17 -> 18 -> 08 -> 14 -> 15 -> 02 -> 04 -> 06 -> 03 -> 10 -> 16 -> 09

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-FAILED (gap-too-large, piece-piece, tolerance-bearing_contour_ok) against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [error] piece-piece: piece:8 piece:12 nominal gap < residual gap + worst-case closure 
- [warning] assembly-press-lateral: piece:1  press force 20 N at 10.6 deg puts 3.75 N laterally on one pin: peak bending above the short-term screening value 32.003
- [warning] assembly-press-lateral: piece:5  press force 20 N at 7.6 deg puts 2.65 N laterally on one pin: peak bending above the short-term screening value 24.03
- [warning] assembly-press-lateral: piece:13  press force 20 N at 6.0 deg puts 2.09 N laterally on one pin: peak bending above the short-term screening value 21.703
- [warning] assembly-press-lateral: piece:11  press force 20 N at 9.8 deg puts 3.46 N laterally on one pin: peak bending above the short-term screening value 39.025
- [warning] assembly-press-lateral: piece:12  press force 20 N at 8.2 deg puts 2.87 N laterally on one pin: peak bending above the short-term screening value 38.068
- [warning] assembly-press-lateral: piece:7  press force 20 N at 8.8 deg puts 3.11 N laterally on one pin: peak bending above the short-term screening value 43.48
- [warning] assembly-press-lateral: piece:17  press force 20 N at 5.7 deg puts 2.00 N laterally on one pin: peak bending above the short-term screening value 27.685
- [warning] assembly-press-lateral: piece:18  press force 20 N at 5.2 deg puts 1.81 N laterally on one pin: peak bending above the short-term screening value 23.723
- [warning] assembly-press-lateral: piece:8  press force 20 N at 3.4 deg puts 1.18 N laterally on one pin: peak bending above the short-term screening value 15.352
- [warning] assembly-press-lateral: piece:14  press force 20 N at 3.2 deg puts 1.13 N laterally on one pin: peak bending above the short-term screening value 15.522
- [warning] assembly-press-lateral: piece:15  press force 20 N at 3.4 deg puts 1.18 N laterally on one pin: peak bending above the short-term screening value 15.335
- [warning] assembly-press-lateral: piece:2  press force 20 N at 4.9 deg puts 1.73 N laterally on one pin: peak bending above the short-term screening value 22.583
- [warning] assembly-press-lateral: piece:4  press force 20 N at 5.0 deg puts 1.74 N laterally on one pin: peak bending above the short-term screening value 23.988
- [warning] assembly-press-lateral: piece:6  press force 20 N at 5.0 deg puts 1.76 N laterally on one pin: peak bending above the short-term screening value 25.512
- [warning] assembly-press-lateral: piece:3  press force 20 N at 3.2 deg puts 1.11 N laterally on one pin: peak bending above the short-term screening value 14.438
- [warning] assembly-press-lateral: piece:10  press force 20 N at 3.4 deg puts 1.20 N laterally on one pin: peak bending above the short-term screening value 17.224
- [warning] assembly-press-lateral: piece:16  press force 20 N at 3.1 deg puts 1.07 N laterally on one pin: peak bending above the short-term screening value 15.393
- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:1  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.99
- [warning] support-loss-mechanism: piece:2  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.73
- [warning] support-loss-mechanism: piece:3  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.01
- [warning] support-loss-mechanism: piece:4  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:4  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.9
- [warning] support-loss-mechanism: piece:5  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:5  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 117.98
- [warning] support-loss-mechanism: piece:6  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.16
- [warning] support-loss-mechanism: piece:7  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.61
- [warning] support-loss-mechanism: piece:8  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.16
- [warning] support-loss-mechanism: piece:9  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:10  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.42
- [warning] support-loss-mechanism: piece:11  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:11  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:11  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 124.12
- [warning] support-loss-mechanism: piece:12  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:12  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:12  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.79
- [warning] support-loss-mechanism: piece:13  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.8
- [warning] support-loss-mechanism: piece:14  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:14  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:14  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.39
- [warning] support-loss-mechanism: piece:15  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.14
- [warning] support-loss-mechanism: piece:16  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:16  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 99.31
- [warning] support-loss-mechanism: piece:17  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:17  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.86
- [warning] support-loss-mechanism: piece:18  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.73
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:6  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:7  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:18  COM outside support triangle; relies on retention while assembling 
- [error] tolerance-bearing_contour_ok: pin:01.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:01.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:02.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:03.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:04.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:05.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:06.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:07.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:08.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:11.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:12.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:13.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:14.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:15.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:16.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:17.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:18.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] gap-too-large:    6.398
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 6

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 13.42, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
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
{'sheets': {'#288c96': {'pieces': 3, 'sheets': 1}, '#eb8c32': {'pieces': 2, 'sheets': 1}, '#1e7887': {'pieces': 4, 'sheets': 1}, '#d27828': {'pieces': 2, 'sheets': 1}, '#f0f0eb': {'pieces': 7, 'sheets': 1}}, 'pins': {'H10A': 1, 'H14A': 3, 'H12A': 1, 'H17A': 13, 'H19A': 10, 'H18A': 13, 'H11A': 1, 'H13A': 3, 'H20A': 2, 'H15A': 3, 'H16A': 4}}
```
