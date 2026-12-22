# DIY Drone: Specification v1.0

**Status:** approved 22 December 2026. Simulation project: not flight-tested.

## Goal

An open-source 250 mm drone that explores an unknown indoor space without GPS, avoids obstacles, finds a printed marker, then flies home and lands. Everything needed to reproduce it is shared: simulation, firmware setup, CAD and circuit boards. It must run on an ordinary laptop (4-core CPU, 16 GB RAM).

## Drone

Figures marked * are estimates until real parts are chosen.

| Item | Specification |
|---|---|
| Layout | 4 motors in an X, 250 mm motor to motor (diagonal) |
| Propellers | 5 inch, with guards |
| Overall width | About 395 mm across the diagonal, guards included* |
| Take-off weight | About 715 g*, limit 800 g |
| Thrust | About 9 N per motor*, roughly 5 times the drone's weight in total |
| Battery | 4S LiPo, 14.8 V, 1500 mAh |
| Hover time | About 9 minutes* |
| Indoor speed | 1 m/s normal, 2 m/s limit |
| Frame | Main: carbon fibre plates with 3D-printed mounts. Alternative: fully 3D printed |

### Weight budget*

| Part | Grams |
|---|---|
| Frame and mounts | 130 |
| Propeller guards | 50 |
| Motors (4) | 132 |
| Propellers (4) | 16 |
| Battery | 185 |
| Three circuit boards | 55 |
| Onboard computer | 46 |
| Laser scanner | 47 |
| Camera and optical flow sensor | 9 |
| Wiring and screws | 45 |
| **Total** | **715** |

The fully printed frame will be heavier. It gets its own budget during the CAD stage.

## Sensors

| Sensor | Purpose |
|---|---|
| IMU | Tilt and rotation |
| Barometer | Rough height |
| Downward optical flow and distance sensor | Position hold and height without GPS |
| 360° laser scanner | Obstacles and mapping |
| Forward camera | Finding the AprilTag marker |

## Electronics: three boards

| Board | Job | Starting point |
|---|---|---|
| A. Flight controller | Runs ArduPilot, holds the IMU and barometer | STM32H743 processor |
| B. Motor drivers | Drives four motors | 35 A per motor target*, AM32 open-source firmware |
| C. Power and sensors | Battery input, 5 V supplies, current sensing, connectors for the sensors and computer | - |

Design order: C, then A, then B (easiest to hardest). Each board has its own review. If B proves unsafe or impractical, a ready-made motor driver board must be able to replace it, so A and B connect through a common 8-pin motor driver connector.

## Software

| Layer | Choice |
|---|---|
| Physics and 3D view | MuJoCo |
| Flight control | ArduPilot (simulated version, running in WSL) |
| Autonomy | Our own Python: mapping, route planning, exploring, marker search |
| Link between them | MAVLink |

## Milestones

CAD and circuit boards come first, so the simulation uses the real weights, shape and balance.

| # | Milestone | Done when |
|---|---|---|
| 0 | Specs agreed | Done |
| 1 | Parts and layout | Real parts chosen with sizes and weights, board outlines fixed, weight under 800 g |
| 2 | Frame in FreeCAD | Both versions modelled, all parts fit, weight and balance exported for the simulation |
| 3 | Board C: power and sensors | Passes KiCad's electrical and layout checks, plus a design review |
| 4 | Board A: flight controller | Same, plus an ArduPilot board definition that compiles |
| 5 | Board B: motor drivers | Same, plus current and heat calculations |
| 6 | First flight | Hovers in MuJoCo within 10 cm for 60 s, with light wind |
| 7 | ArduPilot connected | ArduPilot takes off, holds position and lands our MuJoCo drone |
| 8 | Autonomy | Finds the marker and returns home in 9 of 10 random rooms, with no collisions |
| 9 | Version 1 release | Build guide and demo video |

LinkedIn posts: after milestones 2, 5, 6, 8 and 9.

## Not in version 1

Outdoor GPS flight, AI object recognition, carrying a payload, and building or flying the real drone.

## Main risks

| Risk | Plan |
|---|---|
| Motor driver board is hard to get right | Do it last of the three, keep a ready-made replacement possible |
| Flight tests show the frame or boards need changes | Keep sizes adjustable in CAD, and order no parts before milestone 6 |
| Laptop too slow with everything running | Measure at each milestone, simplify sensors first |
| Someone builds it and gets hurt | Clear "not flight-tested" notice until a real one has flown |

## Licences

- Our code: MIT
- CAD and circuit boards: CERN-OHL-P-2.0
- Changes to ArduPilot or AM32: GPLv3, as those projects require
