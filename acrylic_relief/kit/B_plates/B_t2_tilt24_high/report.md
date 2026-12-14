# Verification report - B_t2_tilt24_high

Software verdict: **PASS** (0 errors, 1 warnings)

| metric | value |
|---|---|
| pieces | 1 |
| pins | 3 |
| pin_types_used | 3 |
| errors | 0 |
| warnings | 1 |
| tilt_deg_max | 13.57 |
| tilt_deg_mean | 13.57 |
| min_hole_web_mm | 4.711 |
| uncovered_area_mm2 | 564.0 |
| uncovered_fraction | 0.2256 |
| widest_gap_mm | 3.513 |
| own_pin_contact_max_distance | 0.008 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H22C | 1 |
| H25C | 1 |
| H29C | 1 |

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
| Fits / bearing / head engagement under the tolerance profile | software-verified against ASSUMED tolerances - NOT verified - needs physical prototype |
| Pin stresses (analytical, knocked-down allowable) | analytical only - NOT verified - needs physical prototype |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- [warning] seat-contact-stress: piece:1  sustained Hertz pressure on the fillet above the assumed acrylic crazing stress (analytical; contact will yield/flatten) 17.54

## Build notes

- {'type': 'tilt_limit_derived', 'tilt_max_deg': 14.9, 'reason': 'head engagement + hidden head at the thinnest sheet (P0.5)'}
- {'type': 'seam_relaxation', 'edges_relaxed': 2, 'edges_widened_for_play': 0}

## Export summary

```
{'sheets': {'#c8c8c8': {'pieces': 1, 'sheets': 1}}, 'pins': {'H22C': 1, 'H29C': 1, 'H25C': 1}}
```
