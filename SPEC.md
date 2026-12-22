# DIY Drone: Specification v1.3

**Status:** approved 22 December 2026. Simulation project: not flight-tested.

## Goal

An open-source 250 mm drone that explores an unknown indoor space without GPS, avoids obstacles, finds a printed marker, then flies home and lands. Everything needed to reproduce it is shared: simulation, firmware setup, CAD and circuit boards. It must run on an ordinary laptop (4-core CPU, 16 GB RAM).

## Drone

Figures marked * are estimates.

| Item | Specification |
|---|---|
| Layout | 4 motors in an X, 250 mm motor to motor (diagonal) |
| Propellers | 5 inch, with guards |
| Overall width | About 395 mm across the diagonal, guards included* |
| Take-off weight | About 636 g*, limit 800 g |
| Motors | EMAX ECO II 2004 2400KV |
| Thrust | About 6 N (619 g) per motor*, roughly 4 times the drone's weight in total |
| Battery | 4S LiPo, 14.8 V, 1500 mAh |
| Hover time | About 10 minutes* |
| Indoor speed | 1 m/s normal, 2 m/s limit |
| Frame | Our own organic design. Main: fully 3D printed. Alternative: carbon fibre plates with 3D-printed parts |
| Control | Autonomous, or flown by radio remote control |

### Frame design

The frame is designed from scratch with an organic, one-of-a-kind shape. The shape has to earn its place, so each version is checked for:

- strength and stiffness, including hard landings
- weight and balance
- airflow under the propellers
- vibration reaching the motion sensor
- cooling for the motor drivers and computer
- a clear view for the scanner, camera and position sensor
- protection for people, propellers and electronics
- how easily it can be cut, printed, assembled and repaired

### Parts, weight and cost

The chosen parts, full weight budget and cost are in [parts/README.md](parts/README.md). Cost target: under $600 for one drone, before shipping and import tax.

The budget is for the main, 3D-printed version. The carbon fibre version gets its own budget during the CAD stage.

## Sensors

| Sensor | Purpose |
|---|---|
| IMU | Tilt and rotation |
| Barometer | Rough height |
| Downward optical flow and distance sensor (MicoAir MTF-01) | Position hold and height without GPS |
| 360° laser scanner (LDROBOT LD19), mounted flat | Obstacles and mapping |
| Forward time-of-flight depth sensor (VL53L5CX) | Obstacles above and below the scanner's flat view |
| Forward camera (Raspberry Pi Camera Module 3) | Finding the AprilTag marker |

## Remote control

A 2.4 GHz ExpressLRS radio link lets a person fly the drone or take over from the autonomy.

- One switch chooses between manual, assisted (holds its position) and autonomous flight.
- The pilot can take over at any moment.
- If the radio signal is lost, the drone lands.
- The simulation can be flown the same way, with a USB game controller or a radio transmitter plugged in by USB.

There is no live video link for the pilot.

## Electronics: three boards

| Board | Job | Starting point |
|---|---|---|
| A. Flight controller | Runs ArduPilot, holds the IMU and barometer | STM32H743 processor |
| B. Motor drivers | Main battery input, drives four motors, measures battery current | 20 A per motor continuous, 30 A short peak, AM32 open-source firmware |
| C. Power and sensors | 5 V supplies, connectors for the sensors and computer | - |

Sizes, mounting holes and layout are in [pcb/README.md](pcb/README.md).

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
