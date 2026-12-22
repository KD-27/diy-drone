# Propeller guards

Two thin vines woven around each propeller, on stems that grow from the motor. We drew [four shapes](comparison.png) and chose the vine because it suits the tree-like frame, then made it stronger.

![The guards on the drone](guard.png)

- `guard.stl`: ready to print. Print four; they are all the same.
- `guard.py`: draws the guard and checks it. `finish.py` makes the print file. `concepts.py` and `measure_guards.py` hold the four first ideas and how they were compared.

      python cad/guards/guard.py
      freecadcmd cad/guards/finish.py

## Results

| Check | Result |
|---|---|
| Weight | 11.4 g each. Frame and four guards together: 189 g, against 205 g allowed |
| Room for the blades | 4.1 mm where walls touch, 1.7 mm on the side facing the drone |
| Air | Covers 9% of the propeller's area |
| Scanner and sensors | Stays 19 mm or more below the laser. Nothing in the depth sensor's view. The camera sees the guards at the sides of its picture |
| Against a wall | Gives way 1 mm for every 2.1 N, and takes about 28 N before it may crack |
| Closest part | Raspberry Pi, 3.8 mm |

**What they can and cannot do.** They stop fingers, curtains and light touches from the side. A straight bump at up to about 0.3 m/s is absorbed before the rim reaches the blades. A faster hit, including normal flight at 1 m/s, can push the rim into the propeller. Avoiding walls is the job of the sensors; the guards are the last layer.

These are calculations for solid PETG, not tests. The rim prints lying flat, so 40 MPa along the layers is used as its limit.

## Fitting

The guard's 2 mm plate sits between the motor and the frame. Four M2 × 8 mm screws hold all three. To fly without guards, use M2 × 6 mm screws; the motors then sit 2 mm lower.
