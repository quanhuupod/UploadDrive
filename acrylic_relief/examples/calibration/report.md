# Verification report - calibration

Overall status: **FAIL: worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability**

Software verdict: **FAIL** (2 errors, 11 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | PASS | 0 | 1 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | FAIL | 2 | 0 |
| assembly_feasibility | PASS | 0 | 0 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 6 |
| contact_mechanics | FAIL (analytical screening) | 0 | 4 |
| retention | UNVALIDATED | 0 | 0 |
| tilt_capability | FAIL |  |  |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 3 |
| pins | 9 |
| pin_types_used | 6 |
| errors | 2 |
| warnings | 11 |
| tilt_deg_max | 11.32 |
| tilt_deg_mean | 7.27 |
| min_hole_web_mm | 4.734 |
| uncovered_area_mm2 | 3192.0 |
| uncovered_fraction | 0.3547 |
| widest_gap_mm | 8.776 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | FAIL |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: worst_case_tolerance, dimensional_accuracy, contact_mechanics, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H10A | 1 |
| H11A | 1 |
| H13A | 4 |
| H14A | 1 |
| H15A | 1 |
| H9A | 1 |

## Assembly order

03 -> 02 -> 01

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (boolean volume + FCL, conservative tessellation, play-aware limits) | software-verified |
| Each plate rests on its 3 shoulders (analytic solver, fillet contact; contact location mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly path exists (exact swept volumes of the vertical drop, no cycle, no fixed-pin block) | software-verified |
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-FAILED (tolerance-bearing_contour_ok) against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] assembly-press-lateral: piece:3  press force 20 N at 11.3 deg puts 4.00 N laterally on one pin: peak bending above the short-term screening value 31.547
- [warning] assembly-press-lateral: piece:2  press force 20 N at 10.5 deg puts 3.71 N laterally on one pin: peak bending above the short-term screening value 31.603
- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] support-loss-mechanism: piece:2  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.71
- [warning] support-loss-mechanism: piece:3  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 127.56
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [error] tolerance-bearing_contour_ok: pin:02.2  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [error] tolerance-bearing_contour_ok: pin:03.1  bearing_contour_ok fails in the worst case of the tolerance profile (assumed (not measured)) 
- [warning] base-hanging:   no keyholes: the hanging method is not modelled 

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 13.42, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'seam_relaxation', 'edges_relaxed': 4, 'edges_widened_for_play': 0}

## Export summary

```
{'sheets': {'#2a9d8f': {'pieces': 1, 'sheets': 1}, '#e9c46a': {'pieces': 1, 'sheets': 1}, '#e76f51': {'pieces': 1, 'sheets': 1}}, 'pins': {'H13A': 4, 'H10A': 1, 'H15A': 1, 'H9A': 1, 'H14A': 1, 'H11A': 1}}
```
