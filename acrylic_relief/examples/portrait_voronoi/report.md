# Verification report - portrait_voronoi

Overall status: **FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability**

Software verdict: **FAIL** (23 errors, 96 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 6 |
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
| pin_types_used | 11 |
| errors | 23 |
| warnings | 96 |
| tilt_deg_max | 10.18 |
| tilt_deg_mean | 6.24 |
| min_hole_web_mm | 2.61 |
| uncovered_area_mm2 | 3673.21 |
| uncovered_fraction | 0.1633 |
| widest_gap_mm | 6.064 |
| own_pin_contact_max_distance | 0.0102 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H10A | 3 |
| H11A | 3 |
| H12A | 8 |
| H13A | 7 |
| H14A | 14 |
| H15A | 8 |
| H16A | 11 |
| H17A | 3 |
| H18A | 6 |
| H19A | 5 |
| H9A | 1 |

## Assembly order

02 -> 19 -> 23 -> 06 -> 07 -> 09 -> 14 -> 22 -> 01 -> 20 -> 03 -> 16 -> 18 -> 21 -> 15 -> 05 -> 10 -> 08 -> 17 -> 13 -> 11 -> 04 -> 12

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

- [warning] assembly-press-lateral: piece:2  press force 20 N at 8.9 deg puts 3.14 N laterally on one pin: peak bending above the short-term screening value 24.349
- [warning] assembly-press-lateral: piece:19  press force 20 N at 7.8 deg puts 2.73 N laterally on one pin: peak bending above the short-term screening value 28.528
- [warning] assembly-press-lateral: piece:23  press force 20 N at 6.8 deg puts 2.39 N laterally on one pin: peak bending above the short-term screening value 19.892
- [warning] assembly-press-lateral: piece:6  press force 20 N at 5.7 deg puts 2.00 N laterally on one pin: peak bending above the short-term screening value 17.962
- [warning] assembly-press-lateral: piece:7  press force 20 N at 7.7 deg puts 2.71 N laterally on one pin: peak bending above the short-term screening value 26.493
- [warning] assembly-press-lateral: piece:9  press force 20 N at 6.5 deg puts 2.27 N laterally on one pin: peak bending above the short-term screening value 25.13
- [warning] assembly-press-lateral: piece:14  press force 20 N at 10.2 deg puts 3.59 N laterally on one pin: peak bending above the short-term screening value 38.056
- [warning] assembly-press-lateral: piece:22  press force 20 N at 4.1 deg puts 1.43 N laterally on one pin: peak bending above the short-term screening value 13.678
- [warning] assembly-press-lateral: piece:1  press force 20 N at 7.1 deg puts 2.50 N laterally on one pin: peak bending above the short-term screening value 26.071
- [warning] assembly-press-lateral: piece:20  press force 20 N at 4.4 deg puts 1.54 N laterally on one pin: peak bending above the short-term screening value 15.822
- [warning] assembly-press-lateral: piece:3  press force 20 N at 8.5 deg puts 3.00 N laterally on one pin: peak bending above the short-term screening value 37.745
- [warning] assembly-press-lateral: piece:16  press force 20 N at 6.5 deg puts 2.29 N laterally on one pin: peak bending above the short-term screening value 26.991
- [warning] assembly-press-lateral: piece:18  press force 20 N at 4.6 deg puts 1.61 N laterally on one pin: peak bending above the short-term screening value 17.638
- [warning] assembly-press-lateral: piece:21  press force 20 N at 4.9 deg puts 1.71 N laterally on one pin: peak bending above the short-term screening value 18.832
- [warning] assembly-press-lateral: piece:15  press force 20 N at 3.2 deg puts 1.13 N laterally on one pin: peak bending above the short-term screening value 13.168
- [warning] assembly-press-lateral: piece:5  press force 20 N at 6.4 deg puts 2.25 N laterally on one pin: peak bending above the short-term screening value 24.994
- [warning] assembly-press-lateral: piece:10  press force 20 N at 6.6 deg puts 2.31 N laterally on one pin: peak bending above the short-term screening value 28.797
- [warning] assembly-press-lateral: piece:8  press force 20 N at 8.9 deg puts 3.13 N laterally on one pin: peak bending above the short-term screening value 43.816
- [warning] assembly-press-lateral: piece:17  press force 20 N at 8.2 deg puts 2.89 N laterally on one pin: peak bending above the short-term screening value 36.367
- [warning] assembly-press-lateral: piece:13  press force 20 N at 3.3 deg puts 1.17 N laterally on one pin: peak bending above the short-term screening value 14.398
- [warning] assembly-press-lateral: piece:11  press force 20 N at 7.8 deg puts 2.75 N laterally on one pin: peak bending above the short-term screening value 36.373
- [warning] assembly-press-lateral: piece:4  press force 20 N at 5.2 deg puts 1.82 N laterally on one pin: peak bending above the short-term screening value 25.079
- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:1  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 116.67
- [warning] support-loss-mechanism: piece:2  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.85
- [warning] support-loss-mechanism: piece:3  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 120.79
- [warning] support-loss-mechanism: piece:4  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:4  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:4  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 109.81
- [warning] support-loss-mechanism: piece:5  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:5  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:5  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.4
- [warning] support-loss-mechanism: piece:6  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.86
- [warning] support-loss-mechanism: piece:7  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 118.5
- [warning] support-loss-mechanism: piece:8  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 121.78
- [warning] support-loss-mechanism: piece:9  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:9  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.52
- [warning] support-loss-mechanism: piece:10  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.91
- [warning] support-loss-mechanism: piece:11  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:11  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:11  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 118.79
- [warning] support-loss-mechanism: piece:12  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:13  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.99
- [warning] support-loss-mechanism: piece:14  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:14  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:14  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 124.99
- [warning] support-loss-mechanism: piece:15  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.4
- [warning] support-loss-mechanism: piece:16  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:16  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 114.75
- [warning] support-loss-mechanism: piece:17  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:17  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:17  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 119.96
- [warning] support-loss-mechanism: piece:18  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 107.24
- [warning] support-loss-mechanism: piece:19  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:19  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 118.62
- [warning] support-loss-mechanism: piece:20  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:20  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:20  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 106.38
- [warning] support-loss-mechanism: piece:21  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:21  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.56
- [warning] support-loss-mechanism: piece:22  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:22  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 104.89
- [warning] support-loss-mechanism: piece:23  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:23  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:23  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 115.66
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:4  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:8  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:10  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:15  COM outside support triangle; relies on retention while assembling 
- [error] tolerance-bearing_contour_ok: pin:01.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:02.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:03.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:04.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:05.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:06.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:07.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:08.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:09.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:10.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:11.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:13.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:14.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:15.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:16.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:17.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:18.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:19.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:20.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:21.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:22.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:23.3  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] gap-too-large:    6.064
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 6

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
- {'type': 'tilt_limit_derived', 'tilt_max_deg': 13.42, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'merged', 'sources': ['v17/1', 'v17/0'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#462d1e', '#462d1e'], 'kept_color': '#462d1e', 'area_mm2': [422.1, 436.9], 'art_residual_before_mm': [0.141, 0.0], 'art_residual_after_mm': 2.516, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'merged', 'sources': ['v10', 'v18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#783cbe', '#783cbe'], 'kept_color': '#783cbe', 'area_mm2': [863.5, 796.8], 'art_residual_before_mm': [1.71, 0.505], 'art_residual_after_mm': 2.366, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 110}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H13A': 7, 'H14A': 14, 'H9A': 1, 'H12A': 8, 'H11A': 3, 'H16A': 11, 'H15A': 8, 'H18A': 6, 'H19A': 5, 'H10A': 3, 'H17A': 3}}
```
