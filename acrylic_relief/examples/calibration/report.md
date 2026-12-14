# Verification report - calibration

Software verdict: **PASS** (0 errors, 0 warnings)

| metric | value |
|---|---|
| pieces | 3 |
| pins | 9 |
| pin_types_used | 6 |
| errors | 0 |
| warnings | 0 |
| tilt_deg_max | 24.29 |
| tilt_deg_mean | 11.97 |
| min_hole_web_mm | 3.496 |
| uncovered_area_mm2 | 3192.0 |
| uncovered_fraction | 0.3547 |
| widest_gap_mm | 8.776 |
| own_pin_contact_max_distance | 0.01 |
| software_verdict | PASS |

## Pin types used

| code | qty |
|---|---|
| H11 | 1 |
| H13 | 3 |
| H15 | 1 |
| H19 | 1 |
| H6 | 2 |
| H9 | 1 |

## Assembly order

03 -> 02 -> 01

## Verification status

| criterion | status |
|---|---|
| All plates are flat and laser-cuttable (2D outline, perpendicular cut) | software-verified |
| Cut-file dimensions equal 3D model (isometric unfold, kerf compensated) | software-verified |
| No collisions plate/plate, pin/plate, pin/pin, keepouts (exact solids, FCL) | software-verified |
| Each plate rests on its 3 shoulders (contact solved and mesh-checked) | software-verified |
| Base holes coincide with pin axes (same source data) | software-verified |
| Assembly sequence exists (vertical drop, DAG without cycles) | software-verified |
| Regenerable from design.json | software-verified |
| Pin press-fit retention force / creep when wall-hung | NOT verified - needs physical prototype |
| Real laser kerf and FDM pin diameter accuracy within tolerance | NOT verified - needs physical prototype |
| Seat height accuracy after printing (shoulder flatness, elephant foot) | NOT verified - needs physical prototype |
| Visual quality / perceived depth | NOT verified - needs physical prototype |
| Mass-production readiness | NOT claimed |

## Issues

- none

## Build notes

- {'type': 'seam_relaxation', 'edges_relaxed': 3}

## Export summary

```
{'sheets': {'#2a9d8f': {'pieces': 1, 'sheets': 1}, '#e9c46a': {'pieces': 1, 'sheets': 1}, '#e76f51': {'pieces': 1, 'sheets': 1}}, 'pins': {'H13': 3, 'H15': 1, 'H11': 1, 'H9': 1, 'H6': 2, 'H19': 1}}
```
