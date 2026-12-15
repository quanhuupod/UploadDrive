# Verification report - calibration

Overall status: **FAIL: dimensional_accuracy, contact_mechanics**

Software verdict: **PASS** (0 errors, 8 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | PASS | 0 | 1 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 0 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 3 |
| contact_mechanics | FAIL (analytical screening) | 0 | 4 |
| retention | UNVALIDATED | 0 | 0 |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 3 |
| pins | 9 |
| pin_types_used | 6 |
| errors | 0 |
| warnings | 8 |
| tilt_deg_max | 17.75 |
| tilt_deg_mean | 9.41 |
| min_hole_web_mm | 4.752 |
| uncovered_area_mm2 | 3192.0 |
| uncovered_fraction | 0.3547 |
| widest_gap_mm | 8.776 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: dimensional_accuracy, contact_mechanics |

## Pin types used

| code | qty |
|---|---|
| H10A | 1 |
| H10B | 1 |
| H13A | 4 |
| H15A | 1 |
| H15B | 1 |
| H7B | 1 |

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
| Fits / bearing (on the real hole contour) / usable head engagement / gaps in the WORST case of the tolerance profile | software-verified against ASSUMED tolerances - NOT verified - needs physical prototype |
| Contact mechanics at the shoulder (Hertz, elliptical) | UNRESOLVED blocker - analytical only - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] assembly-press-lateral: piece:3  press force 20 N at 17.7 deg puts 6.10 N laterally on one pin: peak bending above the short-term screening value 41.79
- [warning] assembly-press-lateral: piece:2  press force 20 N at 10.5 deg puts 3.64 N laterally on one pin: peak bending above the short-term screening value 31.074
- [warning] seat-contact-regime: piece:2  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:2  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 125.71
- [warning] seat-contact-regime: piece:3  press: elastic Hertz not applicable (outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:3  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 139.1
- [warning] flat-stability: piece:3  COM outside support triangle; relies on retention while assembling 
- [warning] base-hanging:   no keyholes: the hanging method is not modelled 

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 19.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'seam_relaxation', 'edges_relaxed': 4, 'edges_widened_for_play': 0}

## Export summary

```
{'sheets': {'#2a9d8f': {'pieces': 1, 'sheets': 1}, '#e9c46a': {'pieces': 1, 'sheets': 1}, '#e76f51': {'pieces': 1, 'sheets': 1}}, 'pins': {'H13A': 4, 'H10A': 1, 'H15A': 1, 'H7B': 1, 'H15B': 1, 'H10B': 1}}
```
