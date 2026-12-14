# Verification report - calibration

Software verdict: **PASS** (0 errors, 2 warnings)

| metric | value |
|---|---|
| pieces | 3 |
| pins | 9 |
| pin_types_used | 7 |
| errors | 0 |
| warnings | 2 |
| tilt_deg_max | 23.98 |
| tilt_deg_mean | 11.89 |
| min_hole_web_mm | 4.171 |
| uncovered_area_mm2 | 3192.0 |
| uncovered_fraction | 0.3547 |
| widest_gap_mm | 8.776 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H12A | 1 |
| H13A | 3 |
| H14B | 1 |
| H15A | 1 |
| H18B | 1 |
| H6B | 1 |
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
| Fits / bearing / head engagement under the tolerance profile | software-verified against ASSUMED tolerances - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] seat-contact-stress: piece:2  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 19.08
- [warning] seat-contact-stress: piece:3  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 24.58

## Build notes

- {'type': 'seam_relaxation', 'edges_relaxed': 4, 'edges_widened_for_play': 0}

## Export summary

```
{'sheets': {'#2a9d8f': {'pieces': 1, 'sheets': 1}, '#e9c46a': {'pieces': 1, 'sheets': 1}, '#e76f51': {'pieces': 1, 'sheets': 1}}, 'pins': {'H13A': 3, 'H9A': 1, 'H15A': 1, 'H12A': 1, 'H6B': 1, 'H18B': 1, 'H14B': 1}}
```
