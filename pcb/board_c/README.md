# Board C: power and sensors

Takes the battery, makes two 5 V supplies, and carries the Raspberry Pi and the sensor plugs. 65 × 30 mm, 4 layers, parts on one side.

![Board C](board_c.png)

**Status:** passes KiCad's electrical rules check (ERC) and design rules check (DRC) with no findings. Not built or tested.

## Power budget

| Supply | Load | Current |
|---|---|---|
| 5 V for the computer (2 A) | Raspberry Pi Zero 2 W, busy (our allowance) | 1.0 A |
| | Camera (our allowance) | 0.3 A |
| | Depth sensor, through the Pi's 3.3 V | 0.15 A |
| | **Total** | **1.45 A, 28% spare** |
| 5 V for the sensors (2 A) | Laser scanner | 0.18 A |
| | Position sensor | 0.10 A |
| | Board A, busy (our allowance) | 0.35 A |
| | Radio receiver (our allowance) | 0.10 A |
| | **Total** | **0.73 A, 63% spare** |
| From the battery at 12 V | Everything, at 88% efficiency (assumed) | 1.0 A, behind a 3 A fuse |

At the full 1.45 A the first regulator warms by about 90 °C above the air in the worst case (1 W lost at 89 °C/W, from the datasheet's thermal figure). Typical use is about half that current. The airflow from the propellers helps; measure it first if anyone builds one.

## Main parts and why

| Part | Reason |
|---|---|
| 2 × AP63205WU-7 regulator | Fixed 5 V, 2 A, works up to 32 V (the battery reaches 16.8 V). Values follow the [datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf). Two of them, so a sensor fault cannot restart the computer |
| DMP3056L-7 transistor | Blocks a battery plugged in backwards |
| SMAJ18A | Absorbs voltage spikes from the motors |
| SC16IS752 serial bridge | The Pi's header has one free serial port, and we need two: scanner and flight controller. Its 8 MHz crystal gives exactly 500,000 baud |

All parts were in JLCPCB's parts library on 23 December 2026. The 2×20 socket (8.5 mm tall) is common and is soldered by hand.

## Plugs

| Plug | Pins, from pin 1 |
|---|---|
| Battery (JST-PH) | battery +, ground |
| Scanner (JST-ZH) | data, speed control (tied to ground for its own speed), ground, 5 V |
| Flow (JST-SH) | 5 V, ground, sensor sends, sensor receives |
| Depth (JST-SH) | ground, 3.3 V, SDA, SCL |
| Board A (JST-SH, 8) | 5 V, ground, flight controller sends, receives, flow sends, flow receives, scanner data, ground |

**Check the sensor cables before use:** makers order their wires differently, and the pin order above is for our plug only.

## Files

`design.py` is the source: every part and connection. `placement.py` says where parts sit. `factory/` holds the files for JLCPCB. To rebuild:

    python pcb/board_c/design.py
    bash pcb/tools/erc.sh board_c
    "C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/layout.py board_c place route finish export

Routing uses [freerouting](https://github.com/freerouting/freerouting) 2.6.0 in `~/.drone-tools/freerouting`.

## Design review

- [x] Every part inside its voltage limit at 16.8 V. The spike absorber clamps at about 29 V, below the regulators' 32 V
- [x] Battery tracks 0.8 mm wide; each 5 V supply spreads over four vias
- [x] Whole ground layer under everything. The first version had tracks running through it; the board was re-routed and `layout.py` now checks for this
- [x] Holes match the Raspberry Pi and the frame; all parts below the 8 mm limit
- [x] Pi socket pins match the Pi seen from above
- [ ] Part rotations in the positions file must be checked in JLCPCB's preview before ordering
- [ ] Heat of the first regulator measured on a real board
