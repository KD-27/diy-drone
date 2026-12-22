# Files for the simulation

- `drone.json`: weight, balance point and inertia of the whole drone, for both frames, in kg and metres. Made by `python cad/export/mass.py`.
- `frame_sim.stl`, `guard_sim.stl`: lighter copies for display. Made by `freecadcmd cad/export/meshes.py`, which also checks every file for printing and cutting.

The drone comes to **617 g** with the printed frame and **569 g** with carbon, balanced within 3 mm of the centre. The frame and guards are measured from their 3D models. Bought parts use listed weights and count as solid boxes; the three boards (50 g) and the wiring (43 g) are still estimates.
