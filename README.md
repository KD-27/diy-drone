# DIY Drone

An open-source 250 mm drone that explores indoor spaces without GPS, avoids obstacles, finds a marker and flies home. It can also be flown by radio remote control. The frame, circuit boards, firmware setup and simulation are all being designed in the open.

> **Not flight-tested.** This is a design and simulation project. Don't build or fly it from these files yet.

## Status

In simulation, the drone flies whole missions by itself: it explored 30 out of 30 random rooms, found the marker, came home and landed without touching anything. It flies with the real ArduPilot software and has no GPS or compass.

![A simulated mission: the room on the left, the drone's own map on the right](sim/mission.gif)

The frame, the propeller guards and all three circuit boards are designed. Nothing has been built yet. By our estimates it hovers for 10 minutes, costs $596 and weighs 617 g.

![The drone's frame, grown like tree branches around the parts](cad/frame/frame.png)

Download [release v1.0](https://github.com/KD-27/diy-drone/releases/tag/v1.0), read the [build guide](BUILD.md) or [run the simulation](sim/README.md) yourself. See [SPEC.md](SPEC.md) for the full specification, and [ROADMAP.md](ROADMAP.md) for progress.

## Contents

| Folder | Contents | Tool |
|---|---|---|
| [`parts/`](parts/README.md) | Parts list, weight and cost | Python |
| [`cad/`](cad/README.md) | The 3D-printed frame (main version), a carbon fibre version, propeller guards and models of the bought parts | FreeCAD |
| [`pcb/`](pcb/README.md) | Flight controller, motor driver, and power and sensor boards | KiCad |
| [`sim/`](sim/README.md) | Physics model, test rooms and results | MuJoCo |
| `firmware/` | ArduPilot and motor driver configuration | ArduPilot, AM32 |
| [`autonomy/`](autonomy/README.md) | Mapping, route planning and marker search | Python |

## Licences

Code is under the [MIT licence](LICENSE). Hardware designs are under [CERN-OHL-P-2.0](cad/LICENSE). Changes to ArduPilot or AM32 stay under GPLv3.
