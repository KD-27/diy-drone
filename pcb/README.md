# Circuit boards

**All three are designed:** [A, flight controller](board_a/README.md), [B, motor drivers](board_b/README.md) and [C, power and sensors](board_c/README.md). None has been built.

Sizes and positions agreed on 22 December 2026, before the frame and boards are drawn. [dimensions.json](dimensions.json) holds the exact numbers that both FreeCAD and KiCad must use.

| Board | Size | Mounting holes | Tallest parts above / below |
|---|---|---|---|
| A. Flight controller | 38 × 38 mm | 30.5 × 30.5 mm apart, 4 mm wide, for M3 screws with rubber grommets | 5 / 2 mm |
| B. Motor drivers | 42 × 42 mm | Same as A | 5 / 3 mm |
| C. Power and sensors | 65 × 30 mm | 58 × 23 mm apart, 2.75 mm wide, for M2.5 screws | 8 / 3 mm |

All boards are 1.6 mm thick.

## Layout: low and long

- **Centre, bottom to top:** main plate, B, A, scanner plate, laser scanner.
- **Behind the centre:** C, with the Raspberry Pi Zero 2 W plugged in directly above it.
- **Under the main plate:** the battery slightly forward for balance, and the position sensor behind it, looking down.
- **Front:** the camera, with the forward depth sensor below it at the tip of the nose.

The scanner sits flat with a clear view all round. The nose position keeps the propeller guards out of the depth sensor's view. The camera sees wider, so the guards will show at both sides of its picture.

The parts are about 98 mm tall in total. Every part stays at least 3.5 mm clear of the propeller guards; the closest is the Raspberry Pi's USB sockets.

## Why

- **30.5 mm holes on A and B** are a common drone standard, so a ready-made motor driver board can replace B.
- **Rubber grommets** keep motor vibration away from the motion sensor on A.
- **C matches the Raspberry Pi's holes,** so the two plug together without loose wires. The computer's pins must be soldered on its underside.
- **Low and long** keeps the weight close to the propellers and gives the organic frame a slim tail.

## Connections

| Link | Connector |
|---|---|
| Battery to B | Main power leads, soldered to B |
| A to B | 8-pin JST-SH, [Betaflight standard](https://betaflight.com/assets/files/bf_connector_standard-3b6783361b549f1064e664ef6b6a09ed.pdf) order: battery, ground, current, telemetry, motors 1 to 4 |
| Battery to C | Small fused lead, for the 5 V supply only |
| C to computer | 40-pin Raspberry Pi header |
| Depth sensor to C | 4 wires, I²C |
| Radio receiver to A | 4 wires, serial |

B measures the battery current, because the 8-pin connector already carries that signal. C therefore never carries motor current.

## Size sources

| Part | Source | Checked |
|---|---|---|
| Raspberry Pi Zero 2 W | [Official drawing](https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf) | Outline and hole positions. Hole width and part height are assumed |
| LD19 scanner | [Waveshare drawing and 3D model](https://www.waveshare.com/wiki/DTOF_LIDAR_LD19) | The model's holes match the drawing, but the model is 3.45 mm too short. Use the drawing's height |
| MTF-01 position sensor | [MicoAir manual](https://micoair.com/en/docs/sensors/sensors/mtf-01-sensors) | Drawing only. The 3D model still needs checking |
| Camera Module 3 | [Official drawing and 3D model](https://www.raspberrypi.com/documentation/accessories/camera.html) | The model's outline and holes match the drawing. The model is about 1 mm shallower, so use the drawing's depth |
| Depth sensor | [Pololu listing](https://www.pololu.com/product/3417) | Outline only |
| Battery | Shop listing | Not from a manufacturer's drawing. Leave extra room |
