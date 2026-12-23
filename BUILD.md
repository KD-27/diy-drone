# Build guide

> **Nobody has built or flown this drone yet.** This guide is worked out from the design files, so expect to correct it as you go. Spinning propellers and lithium batteries can injure people and start fires.

To run the simulation instead, follow the [simulation guide](sim/README.md). It needs no hardware.

## What is still missing

- The program that reads the real sensors on the Raspberry Pi is not written, so **a real drone can't explore by itself yet**. The simulation can.
- The motor driver firmware is not compiled for board B.
- None of the boards or printed parts has been tested.

## You also need

A soldering iron, hot air or a hot plate for repairs, a multimeter, an ST-Link programmer, a 3D printer (220 mm bed), a balance charger for 4-cell batteries, a radio transmitter with ExpressLRS 2.4 GHz, and a bench power supply with a current limit.

## 1. Order the parts

1. Buy the items in the [parts list](parts/README.md).
2. Order the boards from JLCPCB with the files in `pcb/board_a/factory`, `pcb/board_b/factory` and `pcb/board_c/factory`. Board B has 6 layers; A and C have 4.
3. **Compare every part's rotation with JLCPCB's preview.** This has not been checked for any board.
4. Read the open points in each board's design review first: [A](pcb/board_a/README.md), [B](pcb/board_b/README.md), [C](pcb/board_c/README.md).

## 2. Print the frame

1. Print [`cad/frame/frame.stl`](cad/frame/README.md) in solid PETG. About 16% of the surface needs support.
2. Print the [propeller guards](cad/guards/README.md).
3. Melt the brass threads into the frame: M3 for the board stack, M2.5 for board C, M2 for the scanner.
4. Stick a 4 mm rubber pad under each foot. The height sensor needs the extra distance.

## 3. Test each board alone

Do this before anything goes into the frame. Set the bench supply to 12 V with a 0.3 A limit.

1. Measure between battery + and − with the multimeter. If it beeps, stop and look for a short.
2. **Board C:** power it and check both 5 V supplies.
3. **Board A:** plug in USB and check 3.3 V.
4. **Board B:** solder the battery lead and the 470 µF, 35 V capacitor across the battery pads. The capacitor is not optional. Then check 10 V, 5 V and 3.3 V.

## 4. Load the firmware

1. **Board A:** build and load [ArduPilot](firmware/ardupilot/README.md) over USB.
2. **Board B:** add our settings to [AM32](firmware/am32/README.md), build it, and load each of the four drivers through its DIO and CLK test pads.
3. **Raspberry Pi:** install Raspberry Pi OS Lite. The flight program for it is the missing piece above.

## 5. Put it together

1. Fit board B on its rubber grommets with the battery pads at the rear, then board A above it.
2. Screw the motors and guards on from below with M2 × 8 mm screws. **Longer ones can damage the motors.**
3. Solder each motor's three wires to its pads on board B:

| Driver | Motor | Edge of board B | Turns, seen from above |
|---|---|---|---|
| 1 | Front right | Right | Anticlockwise |
| 2 | Rear left | Left | Anticlockwise |
| 3 | Front left | Front | Clockwise |
| 4 | Rear right | Rear | Clockwise |

4. Fit board C behind the stack and plug the Raspberry Pi in above it. The Pi's pins go on its underside.
5. Fit the scanner on top, the camera and depth sensor at the nose, and the position sensor under the plate.
6. Connect the cables. **Check each cable's wire order against the plug tables of [A](pcb/board_a/README.md) and [C](pcb/board_c/README.md):** makers order them differently.
7. Strap the battery through the two slots.

## 6. First checks, without propellers

1. Power up from the bench supply first, then from the battery.
2. In Mission Planner or QGroundControl, tilt the drone by hand and check that the picture follows.
3. Calibrate the motion sensor and the radio.
4. Check that the height and flow readings change correctly when you lift and slide the drone.
5. Run ArduPilot's motor test, one motor at a time. If one turns the wrong way, swap any two of its wires.
6. Check that switching the transmitter off triggers the failsafe.
7. Keep bench runs short: board B relies on the propellers' air for cooling.

## 7. First flight

Our settings were tuned in simulation, so treat them as a starting point.

1. Tether the drone or use a netted area, with nobody inside.
2. Fit the propellers last.
3. Hover for a few seconds at a time, by remote control. Land, then feel for hot parts and loose screws.
4. **Use full throttle only in bursts.** By our calculation board B reaches 100 °C after about 16 seconds.
