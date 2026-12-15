# Verification report - portrait_voronoi

Overall status: **FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, tilt_capability**

Software verdict: **FAIL** (13 errors, 29 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 7 | 5 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | FAIL | 6 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 23 |
| contact_mechanics | UNVALIDATED | 0 | 0 |
| retention | UNVALIDATED | 0 | 0 |
| tilt_capability | FAIL |  |  |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 10 |
| errors | 13 |
| warnings | 29 |
| tilt_deg_max | 0.0 |
| tilt_deg_mean | 0.0 |
| min_hole_web_mm | 2.769 |
| uncovered_area_mm2 | 2665.72 |
| uncovered_fraction | 0.1185 |
| widest_gap_mm | 3.585 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, worst_case_tolerance, dimensional_accuracy, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H13A | 12 |
| H14A | 3 |
| H14C | 3 |
| H15A | 12 |
| H16A | 15 |
| H17A | 3 |
| H18A | 9 |
| H19A | 3 |
| H20A | 6 |
| H20C | 3 |

## Assembly order

02 -> 06 -> 19 -> 23 -> 01 -> 22 -> 07 -> 09 -> 15 -> 20 -> 03 -> 14 -> 16 -> 18 -> 21 -> 05 -> 10 -> 13 -> 17 -> 08 -> 04 -> 11 -> 12

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-FAILED (pin-tip) |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-FAILED (gap-too-large, tolerance-hidden_worst_ok) against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [error] pin-tip: pin:01.1  pin tip reaches/near the visible face 0.2
- [error] pin-tip: pin:01.2  pin tip reaches/near the visible face 0.2
- [error] pin-tip: pin:01.3  pin tip reaches/near the visible face 0.2
- [error] pin-tip: pin:04.1  pin tip reaches/near the visible face 0.2
- [error] pin-tip: pin:04.2  pin tip reaches/near the visible face 0.2
- [error] pin-tip: pin:04.3  pin tip reaches/near the visible face 0.2
- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:2  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:3  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:4  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:5  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:6  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:7  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:8  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:9  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:10  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:11  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:12  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:13  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:14  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:15  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:16  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:17  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:18  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:19  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:20  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:21  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:22  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:23  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:13  COM outside support triangle; relies on retention while assembling 
- [error] tolerance-hidden_worst_ok: pin:01.1  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-hidden_worst_ok: pin:01.2  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-hidden_worst_ok: pin:01.3  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-hidden_worst_ok: pin:04.1  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-hidden_worst_ok: pin:04.2  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-hidden_worst_ok: pin:04.3  hidden_worst_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] gap-too-large:    3.585
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 4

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
- {'type': 'tilt_limit_derived', 'tilt_max_deg': 2.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'merged', 'sources': ['v17/1', 'v17/0'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#462d1e', '#462d1e'], 'kept_color': '#462d1e', 'area_mm2': [422.1, 436.9], 'art_residual_before_mm': [0.141, 0.0], 'art_residual_after_mm': 2.516, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'merged', 'sources': ['v10', 'v18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#783cbe', '#783cbe'], 'kept_color': '#783cbe', 'area_mm2': [863.5, 796.8], 'art_residual_before_mm': [1.71, 0.505], 'art_residual_after_mm': 2.366, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'seat_snap_violation', 'piece': '01', 'violation': 3.0, 'severity': 'error'}
- {'type': 'seat_snap_violation', 'piece': '04', 'violation': 3.0, 'severity': 'error'}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 106}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H14C': 3, 'H13A': 12, 'H16A': 15, 'H20C': 3, 'H17A': 3, 'H15A': 12, 'H19A': 3, 'H18A': 9, 'H20A': 6, 'H14A': 3}}
```
