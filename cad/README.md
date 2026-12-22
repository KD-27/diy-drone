# 3D design

![The frame with and without its parts](frame/frame.png)

- [`frame/`](frame/README.md): our 3D-printed frame
- `drone.FCStd`: the whole drone together, for FreeCAD
- `parts/`: the bought parts
- `concepts/`: the four shapes we compared, and the tools that draw and measure them

![The bought parts and our three boards in place, without a frame](layout.png)

## Bought parts

`parts/` holds a simple 3D model of each bought part. We drew them ourselves, because none of the models we found clearly allows sharing under an open licence. They have the exact outside sizes and screw holes, but not every small detail.

To draw them again and run all the checks (FreeCAD 26.3, no window needed):

    freecadcmd cad/bought_parts.py

It compares each part with the maker's sizes, checks that no two parts overlap, and checks the space around the propeller guards. All sizes come from [`pcb/dimensions.json`](../pcb/dimensions.json).

## Where the sizes come from

Where we found a 3D model, we measured it in FreeCAD and compared it with the maker's drawing or listing.

| Part | Model we measured | Result | Its licence |
|---|---|---|---|
| Motor, EMAX ECO II 2004 | [GrabCAD, by Mike W](https://grabcad.com/library/emax-eco-ii-2004-motor-1) | Diameter and screw holes match. 0.2 mm short, so we use the [drawing's](https://www.rotorama.com/product/emax-eco-ii-2004-3000kv) 19.2 mm | Non-commercial use only |
| Laser scanner, LDROBOT LD19 | [LDROBOT's, from Waveshare](https://www.waveshare.com/wiki/DTOF_LIDAR_LD19) | Outline and holes match. 3.5 mm short, so we use the drawing's 34.8 mm | Not stated |
| Position sensor, MicoAir MTF-01 | [GrabCAD, by ROBOFUSION](https://grabcad.com/library/mtf_01_optical-flow-lidra-sensor-1), linked by the maker | Outline and holes match. 0.3 mm short, so we use the drawing's 14.5 mm | Not stated |
| Raspberry Pi Zero 2 W | [GrabCAD, by Tuấn Quang](https://grabcad.com/library/raspberry-pi-zero-2-w-celebrating-20-000-downloads-1) | Board and holes match | Not stated |
| Raspberry Pi Camera Module 3 | [The maker's](https://www.raspberrypi.com/documentation/accessories/camera.html) | Outline and holes match. 1.25 mm too thin, so we use the listed 11.5 mm | Raspberry Pi's documentation is CC BY-SA 4.0, but it doesn't say whether that covers the 3D model |
| Depth sensor, Pololu VL53L5CX | [The maker's](https://www.pololu.com/product/3417/resources) | Matches | Not stated |
| Propeller, Gemfan SL 5125 | None found | Diameter, pitch and hub thickness from the shop listing. **Hub width and blade shape are estimates** | |
| Battery, CNHL 4S 1500 mAh | Not needed, drawn as a block | Listed size. Wires and plug not drawn | |
| Radio receiver, RadioMaster RP1 V2 | Not needed, drawn as a block | Listed size. The 65 mm antenna isn't drawn | |

## Worth knowing for the frame

- **Motor screw holes:** the "12 × 12 mm" in shop listings is measured across the centre. Neighbouring holes are only 8.49 mm apart. The pattern is turned 35.6° from the wires.
- **Motor screws:** in the model we measured, the threaded feet are about 2.2 mm deep. Screws that go in further could touch the windings.
- **Raspberry Pi:** its USB sockets stick out 1 mm past the board and sit 3.5 mm from a propeller guard, the tightest spot in the layout.
- **Propellers:** neighbours turn in opposite directions.

## Licence

[CERN-OHL-P-2.0](LICENSE).

## Our own parts

- [The printed frame](frame/README.md)
- [Propeller guards](guards/README.md)
- [The carbon fibre alternative](carbon/README.md)
- [Weight and shapes for the simulation](export/README.md)
