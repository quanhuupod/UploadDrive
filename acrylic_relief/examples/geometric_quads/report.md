# Verification report - geometric_quads

Overall status: **FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability**

Software verdict: **FAIL** (23 errors, 103 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 13 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | FAIL | 22 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 45 |
| contact_mechanics | FAIL (analytical screening) | 0 | 44 |
| retention | UNVALIDATED | 0 | 0 |
| tilt_capability | FAIL |  |  |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 10 |
| errors | 23 |
| warnings | 103 |
| tilt_deg_max | 10.49 |
| tilt_deg_mean | 6.46 |
| min_hole_web_mm | 2.517 |
| uncovered_area_mm2 | 4136.79 |
| uncovered_fraction | 0.1839 |
| widest_gap_mm | 6.079 |
| own_pin_contact_max_distance | 0.0103 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H10A | 2 |
| H11A | 2 |
| H12A | 5 |
| H13A | 7 |
| H14A | 11 |
| H15A | 14 |
| H16A | 10 |
| H17A | 11 |
| H18A | 6 |
| H9A | 1 |

## Assembly order

23 -> 03 -> 19 -> 04 -> 18 -> 02 -> 01 -> 13 -> 08 -> 09 -> 20 -> 22 -> 15 -> 17 -> 07 -> 10 -> 14 -> 21 -> 12 -> 16 -> 05 -> 06 -> 11

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-FAILED (gap-too-large, tolerance-bearing_contour_ok) against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] assembly-press-lateral: piece:23  press force 20 N at 10.5 deg puts 3.70 N laterally on one pin: peak bending above the short-term screening value 29.027
- [warning] assembly-press-lateral: piece:3  press force 20 N at 8.8 deg puts 3.08 N laterally on one pin: peak bending above the short-term screening value 30.238
- [warning] assembly-press-lateral: piece:19  press force 20 N at 8.9 deg puts 3.14 N laterally on one pin: peak bending above the short-term screening value 30.847
- [warning] assembly-press-lateral: piece:4  press force 20 N at 7.9 deg puts 2.79 N laterally on one pin: peak bending above the short-term screening value 29.225
- [warning] assembly-press-lateral: piece:18  press force 20 N at 8.2 deg puts 2.88 N laterally on one pin: peak bending above the short-term screening value 34.184
- [warning] assembly-press-lateral: piece:2  press force 20 N at 8.0 deg puts 2.80 N laterally on one pin: peak bending above the short-term screening value 31.282
- [warning] assembly-press-lateral: piece:1  press force 20 N at 5.2 deg puts 1.82 N laterally on one pin: peak bending above the short-term screening value 18.835
- [warning] assembly-press-lateral: piece:13  press force 20 N at 8.7 deg puts 3.08 N laterally on one pin: peak bending above the short-term screening value 32.354
- [warning] assembly-press-lateral: piece:8  press force 20 N at 6.5 deg puts 2.28 N laterally on one pin: peak bending above the short-term screening value 26.841
- [warning] assembly-press-lateral: piece:9  press force 20 N at 4.0 deg puts 1.38 N laterally on one pin: peak bending above the short-term screening value 14.2
- [warning] assembly-press-lateral: piece:20  press force 20 N at 8.0 deg puts 2.83 N laterally on one pin: peak bending above the short-term screening value 31.596
- [warning] assembly-press-lateral: piece:22  press force 20 N at 5.8 deg puts 2.04 N laterally on one pin: peak bending above the short-term screening value 22.596
- [warning] assembly-press-lateral: piece:15  press force 20 N at 8.7 deg puts 3.08 N laterally on one pin: peak bending above the short-term screening value 36.625
- [warning] assembly-press-lateral: piece:17  press force 20 N at 5.8 deg puts 2.04 N laterally on one pin: peak bending above the short-term screening value 25.431
- [warning] assembly-press-lateral: piece:7  press force 20 N at 9.2 deg puts 3.22 N laterally on one pin: peak bending above the short-term screening value 42.923
- [warning] assembly-press-lateral: piece:10  press force 20 N at 4.3 deg puts 1.52 N laterally on one pin: peak bending above the short-term screening value 17.72
- [warning] assembly-press-lateral: piece:21  press force 20 N at 5.4 deg puts 1.90 N laterally on one pin: peak bending above the short-term screening value 24.944
- [warning] assembly-press-lateral: piece:12  press force 20 N at 5.5 deg puts 1.94 N laterally on one pin: peak bending above the short-term screening value 25.482
- [warning] assembly-press-lateral: piece:16  press force 20 N at 6.1 deg puts 2.12 N laterally on one pin: peak bending above the short-term screening value 27.89
- [warning] assembly-press-lateral: piece:5  press force 20 N at 3.4 deg puts 1.20 N laterally on one pin: peak bending above the short-term screening value 14.792
- [warning] assembly-press-lateral: piece:6  press force 20 N at 5.2 deg puts 1.82 N laterally on one pin: peak bending above the short-term screening value 25.079
- [warning] assembly-press-lateral: piece:11  press force 20 N at 4.4 deg puts 1.52 N laterally on one pin: peak bending above the short-term screening value 19.862
- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:1  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.88
- [warning] support-loss-mechanism: piece:2  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.23
- [warning] support-loss-mechanism: piece:3  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.38
- [warning] support-loss-mechanism: piece:4  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:4  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.14
- [warning] support-loss-mechanism: piece:5  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:5  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.5
- [warning] support-loss-mechanism: piece:6  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.81
- [warning] support-loss-mechanism: piece:7  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 122.45
- [warning] support-loss-mechanism: piece:8  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.63
- [warning] support-loss-mechanism: piece:9  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:9  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 104.26
- [warning] support-loss-mechanism: piece:10  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 106.12
- [warning] support-loss-mechanism: piece:11  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:11  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:11  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 106.15
- [warning] support-loss-mechanism: piece:12  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:12  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:12  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.2
- [warning] support-loss-mechanism: piece:13  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.37
- [warning] support-loss-mechanism: piece:14  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:15  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.37
- [warning] support-loss-mechanism: piece:16  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:16  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 113.09
- [warning] support-loss-mechanism: piece:17  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:17  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.29
- [warning] support-loss-mechanism: piece:18  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.85
- [warning] support-loss-mechanism: piece:19  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:19  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.82
- [warning] support-loss-mechanism: piece:20  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:20  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:20  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.45
- [warning] support-loss-mechanism: piece:21  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:21  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 110.76
- [warning] support-loss-mechanism: piece:22  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:22  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.29
- [warning] support-loss-mechanism: piece:23  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:23  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:23  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.71
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:7  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:10  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:13  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:14  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:17  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:20  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:21  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:22  COM outside support triangle; relies on retention while assembling 
- [error] tolerance-bearing_contour_ok: pin:01.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:03.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:04.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:05.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:06.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:07.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:08.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:09.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:10.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:11.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:12.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:13.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:15.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:16.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:17.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:18.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:18.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:19.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:20.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:21.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:22.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:23.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] gap-too-large:    6.079
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 4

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
- {'type': 'tilt_limit_derived', 'tilt_max_deg': 13.42, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'merged', 'sources': ['q24', 'q14'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 201.757, 'colors': ['#e63946', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [722.8, 859.0], 'art_residual_before_mm': [0.276, 0.085], 'art_residual_after_mm': 0.364, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'merged', 'sources': ['q24', 'q14', 'q34'], 'reason': 'too small for 3 pins', 'color_changed': True, 'color_distance': 106.771, 'colors': ['#457b9d', '#1d3557'], 'kept_color': '#1d3557', 'area_mm2': [1045.4, 1581.8], 'art_residual_before_mm': [1.284, 0.364], 'art_residual_after_mm': 1.206, 'alternatives_tried': [], 'candidates': 3}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 76}

## Export summary

```
{'sheets': {'#f1faee': {'pieces': 5, 'sheets': 1}, '#1d3557': {'pieces': 5, 'sheets': 1}, '#a8dadc': {'pieces': 5, 'sheets': 1}, '#457b9d': {'pieces': 4, 'sheets': 1}, '#e63946': {'pieces': 4, 'sheets': 1}}, 'pins': {'H13A': 7, 'H14A': 11, 'H15A': 14, 'H12A': 5, 'H10A': 2, 'H11A': 2, 'H16A': 10, 'H17A': 11, 'H18A': 6, 'H9A': 1}}
```
