# The frame

Our own frame, grown like a tree: thin branches split, join again and hold every part in place. We compared [four organic shapes](../concepts/comparison.png) (skeleton, tree, dragonfly and manta ray) and chose the tree.

![The frame with and without its parts](frame.png)

## Files

- `frame.stl`: ready for a 3D printer's software. 196 × 196 × 68 mm, one piece.
- `frame.py`: draws the frame and runs every check. The sizes you can change are at the top, including `SOFT`, how strongly the form is smoothed. Part positions come from [`pcb/dimensions.json`](../../pcb/dimensions.json).
- `check_file.py`: measures the screw holes, flat seats and free space in the finished file.

To draw it again (needs Python with numpy and scipy, and FreeCAD):

    freecadcmd cad/concepts/part_points.py
    python cad/frame/frame.py
    freecadcmd cad/frame/finish.py
    python cad/frame/check_file.py

## Progress

The first version had lumps where branches met, ripples along the arms and rough edges. The second is smoothed as one form. The screw holes and flat seats are cut afterwards, so they stay accurate. It also came out about 10 g lighter.

![The frame before and after smoothing](before-after.png)

## How it does against our rules

| Rule | Result |
|---|---|
| Strength | Holds a flat landing of up to about 124 g, and both front motors hitting a wall at up to about 124 g |
| Stiffness | Arms bend 0.39 mm at full power and shake at about 130 times a second. We asked for at least 100, to stay clear of the flight controller's own corrections |
| Weight and balance | About 143 g if printed solid, against a 160 g allowance. Balanced within 2.5 mm of the centre |
| Airflow | Covers 8% of the propellers' area. The propellers clear it by 11 mm |
| Vibration | The flight controller sits on rubber grommets |
| Cooling | The body is open above, below and at the sides of the motor drivers and computer |
| Sensor views | Nothing in front of the scanner, camera, depth sensor or position sensor |
| Protection | Feet keep the battery 5 mm off the ground. Stick a 4 mm rubber pad under each one: the simulation showed that the height sensor needs that extra distance to work before take-off. The [guards](../guards/README.md) cover the propellers' sides |
| Printing | Fits a 220 mm printer. About 16% of the surface needs support |

**These are calculations, not tests.** They treat the plastic as solid PETG that is equally strong in every direction, with 25 MPa as a careful limit between printed layers. A finer calculation changed the results by about 6%. Nothing has been printed yet.

## Why it looks like this

- Only 2 mm fits between the battery and the boards, too thin to carry the arms. So the frame arches over the front of the battery like shoulders, and behind it like hips.
- Each arm is three branches tied together with twigs, two above and one below. The depth between them keeps the arm stiff.
- In a hard landing the hips carry the most load. The main branches are at least 6 mm thick; the smallest ties in the body are about 4 mm.

## Fixings

| Where | Screw |
|---|---|
| Motors and [guards](../guards/README.md), from below | M2 × 8 mm, 4 each. Longer ones could damage the motor |
| Board stack | M3 into brass threads melted into the frame |
| Board C and Raspberry Pi | M2.5 into brass threads |
| Laser scanner | M2 into brass threads |
| Camera, depth sensor, position sensor | M2 with nuts |
| Battery | 18 mm strap through the two slots |

Motor wires can be tied along the branches. The battery's wires leave at the back, below the hips and beside the position sensor.
