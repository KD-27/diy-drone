# DIY Drone

An open-source 250 mm drone that explores indoor spaces without GPS, avoids obstacles, finds a marker and flies home. It can also be flown by radio remote control. The frame, circuit boards, firmware setup and simulation are all being designed in the open.

> **Not flight-tested.** This is a design and simulation project. Don't build or fly it from these files yet.

## Status

Specifications are agreed and the main parts are chosen: about 636 g, 10 minutes of hover time and $596 per drone (all estimates). The board sizes and layout are fixed. The bought parts are drawn in 3D, and our own organic frame and propeller guards are designed around them.

![The drone's frame, grown like tree branches around the parts](cad/frame/frame.png)

See [SPEC.md](SPEC.md) for the full specification, and [ROADMAP.md](ROADMAP.md) for progress.

## Planned contents

| Folder | Contents | Tool |
|---|---|---|
| [`parts/`](parts/README.md) | Parts list, weight and cost | Python |
| [`cad/`](cad/README.md) | The 3D-printed frame (main version), its propeller guards and models of the bought parts. A carbon fibre version comes next | FreeCAD |
| [`pcb/`](pcb/README.md) | Flight controller, motor driver, and power and sensor boards | KiCad |
| `sim/` | Physics model and test rooms | MuJoCo |
| `firmware/` | ArduPilot and motor driver configuration | ArduPilot, AM32 |
| `autonomy/` | Mapping, route planning and marker search | Python |

## Licences

Code is under the [MIT licence](LICENSE). Hardware designs are under [CERN-OHL-P-2.0](cad/LICENSE). Changes to ArduPilot or AM32 stay under GPLv3.
