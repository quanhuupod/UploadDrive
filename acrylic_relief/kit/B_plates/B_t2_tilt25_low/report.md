# Verification report - B_t2_tilt25_low

Overall status: **FAIL: dimensional_accuracy, contact_mechanics, tilt_capability**

Software verdict: **PASS** (0 errors, 4 warnings; software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility)

## Gates

| gate | status | errors | warnings |
|---|---|---|---|
| nominal_geometry | PASS | 0 | 0 |
| nominal_collision | PASS | 0 | 0 |
| worst_case_tolerance | PASS | 0 | 0 |
| assembly_feasibility | PASS | 0 | 0 |
| dimensional_accuracy | FAIL | 0 | 0 |
| mechanical_screening | PASS (screening, assumed data) | 0 | 2 |
| contact_mechanics | FAIL (analytical screening) | 0 | 2 |
| retention | UNVALIDATED | 0 | 0 |
| tilt_capability | FAIL |  |  |
| physical_validation | NOT DONE |  |  |
| production_release | NOT RELEASED |  |  |

| metric | value |
|---|---|
| pieces | 1 |
| pins | 3 |
| pin_types_used | 2 |
| errors | 0 |
| warnings | 4 |
| tilt_deg_max | 2.16 |
| tilt_deg_mean | 2.16 |
| min_hole_web_mm | 4.708 |
| uncovered_area_mm2 | 564.0 |
| uncovered_fraction | 0.2256 |
| widest_gap_mm | 3.513 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |
| software_verdict_scope | software gates only: nominal_geometry, nominal_collision, worst_case_tolerance, assembly_feasibility |
| overall_status | FAIL: dimensional_accuracy, contact_mechanics, tilt_capability |

## Pin types used

| code | qty |
|---|---|
| H7A | 2 |
| H8A | 1 |

## Assembly order

01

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

- [warning] support-loss-mechanism: piece:1  with one pin out of contact the remaining pins cannot hold the plate statically (rotation about the line through them): retention must be proven physically (kit B13) 
- [warning] seat-contact-regime: piece:1  press: elastic Hertz not applicable (near-flat transition, outside Hertz validity (contact not small vs radius), elastic-plastic (p0 > 1.6 Y)); contact UNVALIDATED - needs kit B5/B6 
- [warning] seat-contact-stress: piece:1  press: Hertz p0 above the assumed PETG yield or tensile edge estimate above the assumed crazing stress (analytical; UNVALIDATED) 92.99
- [warning] base-hanging:   no keyholes: the hanging method is not modelled 

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 2.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'seam_relaxation', 'edges_relaxed': 2, 'edges_widened_for_play': 0}

## Export summary

```
{'sheets': {'#c8c8c8': {'pieces': 1, 'sheets': 1}}, 'pins': {'H7A': 2, 'H8A': 1}}
```
