# Verification report - portrait_voronoi

Overall status: **FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics**

Software verdict: **FAIL** (1 errors, 49 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | FAIL | 1 | 7 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 1 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 13 |
| contact_mechanics | FAIL (analytical screening) | 0 | 28 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 23 |
| pins | 69 |
| pin_types_used | 21 |
| errors | 1 |
| warnings | 49 |
| tilt_deg_max | 6.15 |
| tilt_deg_mean | 2.54 |
| min_hole_web_mm | 3.148 |
| uncovered_area_mm2 | 2326.84 |
| uncovered_fraction | 0.1034 |
| widest_gap_mm | 3.171 |
| own_pin_contact_max_distance | 0.0103 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: nominal_geometry, dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H11C | 2 |
| H12B | 1 |
| H12C | 1 |
| H13A | 3 |
| H13B | 3 |
| H13C | 3 |
| H14A | 3 |
| H14B | 6 |
| H14C | 1 |
| H15B | 7 |
| H15C | 2 |
| H16B | 7 |
| H16C | 2 |
| H17A | 6 |
| H17B | 4 |
| H17C | 1 |
| H18A | 3 |
| H18B | 2 |
| H18C | 2 |
| H20A | 9 |
| H20C | 1 |

## Assembly order

19 -> 06 -> 23 -> 22 -> 02 -> 07 -> 09 -> 01 -> 20 -> 21 -> 14 -> 15 -> 16 -> 18 -> 10 -> 13 -> 03 -> 05 -> 08 -> 17 -> 04 -> 11 -> 12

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

- [warning] assembly-press-lateral: piece:19  press force 20 N at 6.0 deg puts 2.10 N laterally on one pin: peak bending above the short-term screening value 18.117
- [warning] assembly-press-lateral: piece:6  press force 20 N at 5.7 deg puts 1.99 N laterally on one pin: peak bending above the short-term screening value 18.563
- [warning] assembly-press-lateral: piece:22  press force 20 N at 3.4 deg puts 1.20 N laterally on one pin: peak bending above the short-term screening value 11.817
- [warning] assembly-press-lateral: piece:7  press force 20 N at 6.2 deg puts 2.14 N laterally on one pin: peak bending above the short-term screening value 22.976
- [warning] assembly-press-lateral: piece:9  press force 20 N at 3.3 deg puts 1.16 N laterally on one pin: peak bending above the short-term screening value 13.119
- [warning] assembly-press-lateral: piece:21  press force 20 N at 4.9 deg puts 1.70 N laterally on one pin: peak bending above the short-term screening value 19.333
- [warning] assembly-press-lateral: piece:14  press force 20 N at 3.3 deg puts 1.14 N laterally on one pin: peak bending above the short-term screening value 12.789
- [warning] assembly-press-lateral: piece:15  press force 20 N at 3.2 deg puts 1.13 N laterally on one pin: peak bending above the short-term screening value 13.539
- [warning] assembly-press-lateral: piece:16  press force 20 N at 3.5 deg puts 1.21 N laterally on one pin: peak bending above the short-term screening value 13.605
- [warning] assembly-press-lateral: piece:18  press force 20 N at 3.2 deg puts 1.11 N laterally on one pin: peak bending above the short-term screening value 13.262
- [warning] assembly-press-lateral: piece:10  press force 20 N at 3.2 deg puts 1.12 N laterally on one pin: peak bending above the short-term screening value 14.187
- [warning] assembly-press-lateral: piece:13  press force 20 N at 3.3 deg puts 1.17 N laterally on one pin: peak bending above the short-term screening value 14.778
- [warning] assembly-press-lateral: piece:8  press force 20 N at 5.8 deg puts 2.02 N laterally on one pin: peak bending above the short-term screening value 27.259
- [warning] seat-contact-regime: piece:6  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:6  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 111.86
- [warning] seat-contact-regime: piece:7  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:7  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 113.42
- [warning] seat-contact-regime: piece:8  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:8  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.17
- [warning] seat-contact-regime: piece:9  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:9  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.93
- [warning] seat-contact-regime: piece:10  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:10  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.22
- [warning] seat-contact-regime: piece:13  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:13  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.99
- [warning] seat-contact-regime: piece:14  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:14  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.45
- [warning] seat-contact-regime: piece:15  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:15  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.4
- [warning] seat-contact-regime: piece:16  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:16  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.62
- [warning] seat-contact-regime: piece:18  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:18  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.01
- [warning] seat-contact-regime: piece:19  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:19  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 112.96
- [warning] seat-contact-regime: piece:21  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:21  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 108.53
- [warning] seat-contact-regime: piece:22  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:22  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 101.44
- [warning] seat-contact-regime: piece:23  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:23  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 100.67
- [warning] flat-stability: piece:1  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:2  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:5  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:11  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:12  COM outside support triangle; relies on retention while assembling 
- [warning] flat-stability: piece:15  COM outside support triangle; relies on retention while assembling 
- [error] gap-too-large:    3.171
- [warning] poka-yoke-partial:   some SKUs can be inserted in another SKU's base holes (worst-case radii): poka-yoke is PARTIAL - see report.poka_yoke.cross_fit_pairs 36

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
- {'type': 'tilt_limit_derived', 'tilt_max_deg': 8.2, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'merged', 'sources': ['v17/1', 'v17/0'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#462d1e', '#462d1e'], 'kept_color': '#462d1e', 'area_mm2': [422.1, 436.9], 'art_residual_before_mm': [0.141, 0.0], 'art_residual_after_mm': 2.516, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'merged', 'sources': ['v10', 'v18'], 'reason': 'too small for 3 pins', 'color_changed': False, 'color_distance': 0.0, 'colors': ['#783cbe', '#783cbe'], 'kept_color': '#783cbe', 'area_mm2': [863.5, 796.8], 'art_residual_before_mm': [1.71, 0.505], 'art_residual_after_mm': 2.366, 'alternatives_tried': [], 'candidates': 4}
- {'type': 'seam_relaxation', 'edges_relaxed': 0, 'edges_widened_for_play': 108}

## Export summary

```
{'sheets': {'#462d1e': {'pieces': 5, 'sheets': 1}, '#783cbe': {'pieces': 4, 'sheets': 1}, '#ebbea0': {'pieces': 3, 'sheets': 1}, '#c83c96': {'pieces': 4, 'sheets': 1}, '#c89b82': {'pieces': 2, 'sheets': 1}, '#283c78': {'pieces': 2, 'sheets': 1}, '#374b8c': {'pieces': 3, 'sheets': 1}}, 'pins': {'H14B': 6, 'H13A': 3, 'H17A': 6, 'H20A': 9, 'H12C': 1, 'H13C': 3, 'H11C': 2, 'H14C': 1, 'H16C': 2, 'H15C': 2, 'H18C': 2, 'H20C': 1, 'H15B': 7, 'H17B': 4, 'H18B': 2, 'H16B': 7, 'H18A': 3, 'H14A': 3, 'H17C': 1, 'H13B': 3, 'H12B': 1}}
```
