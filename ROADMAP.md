# Roadmap and progress

We work through the milestones in order, without fixed deadlines. This page records when each one really started and finished.

- **What each milestone needs:** [SPEC.md](SPEC.md#milestones)
- **Tasks:** [open issues](https://github.com/KD-27/diy-drone/issues), grouped by [milestone](https://github.com/KD-27/diy-drone/milestones)

| # | Milestone | Status | Started | Finished |
|---|---|---|---|---|
| 0 | Specs agreed | Done | 2026-12-22 | 2026-12-22 |
| 1 | Parts and layout | Done | 2026-12-22 | 2026-12-22 |
| 2 | Frame in FreeCAD | Done | 2026-12-22 | 2026-12-23 |
| 3 | Board C: power and sensors | Done | 2026-12-23 | 2026-12-23 |
| 4 | Board A: flight controller | Done | 2026-12-23 | 2026-12-23 |
| 5 | Board B: motor drivers | Done | 2026-12-23 | 2026-12-23 |
| 6 | First flight | Done | 2026-12-23 | 2026-12-23 |
| 7 | ArduPilot connected | Done | 2026-12-23 | 2026-12-23 |
| 8 | Autonomy | Done | 2026-12-23 | 2026-12-23 |
| 9 | Version 1 release | Done | 2026-12-23 | 2026-12-23 |

## How we work

1. Pick the next open issue in the current milestone.
2. Do the work on its own branch and open a pull request that closes the issue.
3. Check it against the issue's "Done when" line before merging.
4. When a milestone's issues are all closed, fill in its dates here and add a line to the log.

## Log

- **2026-12-22:** Project started. Goal, size, sensors, boards and milestones agreed. Main parts chosen: about 636 g and $596 per drone. Added remote control and a forward depth sensor. Board sizes and layout fixed. The frame will be our own organic design, 3D printed. Checked that the onboard computer should cope. Milestone 1 finished.
- **2026-12-23:** Milestone 2 started. Drew exact 3D models of every bought part and checked that they fit together. Compared four organic frame shapes, chose the tree-like one and designed it in detail. Added propeller guards woven like vines and a carbon fibre alternative, checked the strength of both frames, and exported weight, balance and files for printing and cutting. Milestone 2 finished. Designed board C (power and sensors); it passes KiCad's checks. Milestone 3 finished. Designed board A (flight controller); it passes KiCad's checks and ArduPilot compiles for it. Milestone 4 finished. Built the physics model and made the first simulated flight. Milestone 6 finished. Connected the real ArduPilot software, which holds its place without GPS or compass. Milestone 7 finished. Added mapping, route planning, exploring, the marker search and remote control. The drone passed 30 of 30 random rooms. Milestone 8 finished, ahead of board B. Designed board B (motor drivers); it passes KiCad's checks and a check of its high-current copper. Milestone 5 finished. Wrote the build guide, and tested the simulation guide from a fresh copy. Published [release v1.0](https://github.com/KD-27/diy-drone/releases/tag/v1.0). Made the demo video and a new front page. Milestone 9 finished.
