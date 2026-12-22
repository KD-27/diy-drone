# Board A: flight controller

Reads the sensors and keeps the drone in the air, running ArduPilot. 38 × 38 mm, 4 layers, parts on both sides.

![Board A from above and from below](board_a.png)

**Status:** passes KiCad's electrical rules check (ERC) and design rules check (DRC). Not built or tested.

## Main parts and why

| Part | Reason |
|---|---|
| STM32H743VIT6 processor | Runs full ArduPilot with room to spare. The pins follow ArduPilot's MatekH743 board, so its software support is already proven |
| ICM-42688-P motion sensor | Low noise, and supported by ArduPilot. The most expensive part after the processor |
| SPA06-003 pressure sensor | $0.74 and widely stocked. ArduPilot's SPL06 driver accepts it |
| TLV62569 supply | Makes 3.3 V for the processor. A simple linear regulator would get too hot |
| TLV757 supply | A separate quiet 3.3 V for the two sensors |
| microSD holder | Flight logs |

Parts were in JLCPCB's library on 23 December 2026. The processor is the one to watch: only 64 were in stock.

## Plugs

| Plug | Pins, from pin 1 |
|---|---|
| Board C (8) | 5 V, ground, we send, we receive, flow sends, flow receives, scanner data, ground |
| Board B (8) | ground, battery voltage, current, motor driver reports, motors 1 to 4 |
| Radio receiver (4) | ground, 5 V, receive, send |
| Buzzer and lights (4) | 5 V, buzzer, light data, ground |
| USB-C | set-up and firmware |

The cable to board C must connect pin 1 to pin 1. Five round pads underneath are for a programming tool.

## Which connection does what

| ArduPilot port | Used for |
|---|---|
| SERIAL1 | Raspberry Pi, 500,000 baud |
| SERIAL2 | Laser scanner |
| SERIAL3 | Position sensor |
| SERIAL4 | Motor driver reports |
| SERIAL5 | Radio receiver |

The full pin list is the [board definition](../../firmware/ardupilot/DIYDroneA/hwdef.dat).

## Design review

- [x] The motion sensor is 5 mm from the centre of the board, away from the switching supply (about 12 mm)
- [x] The motion sensor's axes point forward, right and down, so ArduPilot turns nothing. Worked out from the layout and the datasheet
- [x] Whole ground layer, with no tracks in it
- [x] USB and board C can both be plugged in: two diodes stop one feeding the other
- [x] Lowest parts are 1.7 mm, inside the 2 mm limit
- [ ] The motion sensor sits under the processor, which warms it. Run ArduPilot's temperature calibration on a real board
- [ ] Part rotations must be checked in JLCPCB's preview before ordering

## Rebuild

    python pcb/board_a/design.py
    bash pcb/tools/erc.sh board_a
    "C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/layout.py board_a place route finish export
