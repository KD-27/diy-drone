# Carbon fibre frame (alternative)

Flat carbon plates and arms for people who can get them cut, with a few small printed parts. It holds every part and the [guards](../guards/README.md) at the same points as the [printed frame](../frame/README.md), so the boards and software do not change.

![The carbon version](carbon.png)

| File | Cut or print | Pieces |
|---|---|---|
| `main_plate_2mm.dxf` | 2 mm carbon | 1 |
| `side_rail_3mm_cut_2.dxf` | 3 mm carbon | 2 |
| `arm_4mm_cut_4.dxf` | 4 mm carbon | 4 |
| `camera_post.stl`, `depth_clip.stl` | print in PETG | 1 each |
| `foot.stl` | print in PETG or TPU | 4 |

`carbon_frame.step` is everything together. `carbon.py` draws it all; its sizes are at the top.

## Compared with the printed frame

| | Printed | Carbon |
|---|---|---|
| Frame weight | 142 g | 94 g with screws |
| Whole drone | 617 g | 569 g |
| Arms bend at full power | 0.39 mm | about 0.5 mm |
| Arms shake at | 130 per second | about 90 per second |
| Rough cost (our estimate, no quotes yet) | $12 | $55: $45 cutting, $4 printing, $6 screws and spacers |
| Repair | print the frame again | replace one arm |

The two stiffness figures come from different calculations: 3D for the printed frame, simple beams for the carbon one. The carbon figures are the rougher ones. They assume 50 GPa for the sheet, that the bolted layers can slide, and no give in the bolts. Nothing has been built.

## Hardware

M3 × 16 mm bolts and lock nuts (8) for the arms, M3 × 12 mm for the feet (4), M2.5 × 26 mm aluminium posts for the scanner (3), M3 × 3 mm spacers for the board stack (4), nylon spacers for board C (4 mm) and the position sensor (3.2 mm). Carbon conducts electricity: keep boards on their spacers and round the edges where wires pass.
