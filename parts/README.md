# Parts, weight and cost

Chosen on 22 December 2026. The numbers come from [parts.csv](parts.csv). After changing a part, run `python parts/budget.py` to refresh this page.

<!-- budget start -->
| Result | Value |
|---|---|
| Take-off weight | 636 g (limit 800 g) |
| Thrust per motor | about 619 g at 14 A |
| Thrust to weight | 3.9 : 1 |
| Hover power | 104 W, 7.1 A |
| Hover time | about 10 minutes |
| Bought parts | $346 |
| Three custom boards | $250 (estimate) |
| **Total** | **$596, about LKR 198,000** (target $600) |

| Item | Part | Qty | Weight | Cost | Price is |
|---|---|---|---|---|---|
| Motors | [EMAX ECO II 2004 2400KV](https://shop.emax-usa.com/products/eco-ii-2004-brushless-motor-choose-kv) | 4 | 73.6 g | $53.60 | listed |
| Propellers | [Gemfan Hurricane SL 5125 3-blade 1.5 mm shaft (set of 4)](https://www.getfpv.com/propellers/mini-quad-propellers/gemfan-hurricane-sl-5125-3-blade-propeller-1-5mm-shaft-set-of-4.html) | 1 | 11.2 g | $5.49 | listed |
| Spare propellers | [Second set of 4 (not fitted)](https://www.getfpv.com/propellers/mini-quad-propellers/gemfan-hurricane-sl-5125-3-blade-propeller-1-5mm-shaft-set-of-4.html) | 1 | 0 g | $5.49 | listed |
| Battery | [CNHL Black Series 4S 1500 mAh 100C XT60](https://www.racedayquads.com/products/cnhl-black-series-14-8v-4s-1500mah-100c-lipo-battery-xt60) | 1 | 183 g | $17.49 | listed |
| Laser scanner | [LDROBOT LD19 (12 m)](https://waveshare.com/dtof-lidar-ld19.htm) | 1 | 47 g | $95.99 | listed |
| Optical flow and height sensor | [MicoAir MTF-01 (8 m)](https://rcdrone.top/products/mtf-01-micoair-optical-flow-lidar-sensor) | 1 | 4.5 g | $42.80 | listed |
| Onboard computer | [Raspberry Pi Zero 2 W](https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/) | 1 | 11 g | $15.00 | launch price |
| Camera | [Raspberry Pi Camera Module 3](https://www.raspberrypi.com/products/camera-module-3/) | 1 | 4 g | $25.00 | listed |
| Camera cable | Raspberry Pi Zero camera cable (short) | 1 | 1 g | $2.00 | estimate |
| Forward depth sensor | [Pololu VL53L5CX 8x8 time-of-flight board](https://www.pololu.com/product/3417) | 1 | 0.5 g | $19.95 | listed |
| Memory card | microSD 32 GB | 1 | 0.5 g | $8.00 | estimate |
| Radio receiver | [RadioMaster RP1 V2 ExpressLRS 2.4 GHz](https://amainhobbies.com/radiomaster-rp1-v2-expresslrs-elrs-2.4ghz-nano-receiver-rm-hp0157.rx-rp1-v2/p1587084) | 1 | 2.2 g | $19.99 | listed |
| Wiring and hardware | XT60 lead, wire, screws, standoffs, straps, buzzer, 4 mm rubber feet | 1 | 43 g | $15.00 | estimate |
| Frame | Our own 3D-printed organic frame | 1 | 160 g | $12.00 | estimate |
| Printed parts | Guards, sensor and battery mounts | 1 | 45 g | $8.00 | estimate |
| Board A | Flight controller | 1 | 12 g | $100.00 | estimate |
| Board B | Motor drivers | 1 | 18 g | $100.00 | estimate |
| Board C | Power and sensors | 1 | 20 g | $50.00 | estimate |
<!-- budget end -->

Prices are for one drone, before shipping and import tax. They leave out a battery charger, a handheld radio transmitter (about $65) and tools. "Listed" means a shop price seen on the date above. "Estimate" means our own guess, to be replaced with a real quote.

## Why these parts

- **Motors:** they need far less current than the usual 5-inch racing motors (about 14 A instead of about 40 A), which makes our motor driver board smaller, cooler and cheaper. They weigh about half as much.
- **Propellers:** the same model EMAX used in the test our thrust figure is based on. Their 1.5 mm centre hole matches the motor shaft.
- **Laser scanner:** 47 g, against 110 g for the similarly priced RPLIDAR C1.
- **Onboard computer:** much cheaper and lighter than a Raspberry Pi 4, whose price rose sharply in 2026.

- **Forward depth sensor:** the laser scanner only sees one flat slice, so it misses tabletops, lamps and low chairs. This time-of-flight sensor measures an 8 × 8 grid of distances ahead, up to 4 m. The scanner stays flat, because tilting it would aim its only slice at the floor.
- **Camera:** it has official drawings and a 3D model, so we can design around it precisely.
- **3D-printed frame:** cheaper than cut carbon fibre, and it allows a curved, organic shape. It keeps the drone under the cost target.
- **No separate FPV camera:** it would have taken the drone over the cost target.

## Sensor connections

| Part | Size | Power | Connection | ArduPilot |
|---|---|---|---|---|
| LD19 scanner | 54 × 46.3 × 34.8 mm | 5 V, 180 mA | Serial, 230400 baud | `PRX1_TYPE` 16 (LD06 driver) |
| MTF-01 position sensor | 29.3 × 17 × 14.5 mm | 5 V, 100 mA | Serial, 115200 baud | [Supported](https://ardupilot.org/copter/docs/common-mtf-01.html) |
| Depth sensor | 13 × 18 × 3 mm | 5 V, 100 mA (150 mA peak) | I²C to the computer | Not needed, the computer reads it |
| Camera | 25 × 24 × 11.5 mm | From the computer. We allow 300 mA, as no figure is published | Raspberry Pi Zero camera cable | Not needed, the computer reads it |
| Radio receiver | 13 × 11 × 3 mm | 5 V. Current to be confirmed | Serial (CRSF) to board A | Supported by ArduPilot |

## Can the small computer cope?

Yes, on paper. [computer_check.py](computer_check.py) runs simple versions of the three heavy jobs on a laptop, then scales the times to the Zero 2 W. It assumes the Zero 2 W is 10 times slower. Three comparisons gave 7 to 9 times: [published scores](https://github.com/ThomasKaiser/sbc-bench/blob/master/Results.md) for encryption, memory copying and file compression.

| Job | How often | Share of one core |
|---|---|---|
| Mapping and position | 5 times a second | about 65% |
| Route planning | Once a second | about 50% |
| Marker search, 640 × 480 picture | Twice a second | about 90% |
| **Total** | | **about 205% of 400%** (four cores) |

| Memory | Amount |
|---|---|
| Usable on the Zero 2 W | [about 417 MB](https://docs.printercow.com/guide/32bit-vs-64bit.html) |
| Operating system, no desktop | about 125 MB |
| Our programs, split in two | about 130 MB |
| Camera software | 80 MB (our allowance, not measured) |
| **Left over** | **about 80 MB** |

This leaves room for the camera, depth sensor and exploring, but not for waste. So the autonomy must:

- run on Raspberry Pi OS Lite, without a desktop
- keep to the rates above, and run as no more than two Python programs
- use small camera pictures, 640 × 480 for the marker search
- have a small heatsink and airflow, planned into the frame

If a real Zero 2 W turns out slower, the first step is searching for the marker once a second. The fallback is a Raspberry Pi 4, which would change board C, the frame and the budget.

## How sure are we?

| Figure | Confidence |
|---|---|
| Thrust and motor current | Calculated from EMAX's test of the 2000KV version at 24 V, not measured on ours |
| Hover time | Rough. Guards and a worn battery will reduce it |
| Motor weight | EMAX's 16.4 g, plus 2 g allowed for wires |
| Frame, guards, board and wiring weights | Targets. A printed frame is heavier than carbon fibre and may flex more. These stand until the FreeCAD and KiCad designs exist |
| Custom boards | Rough cost of one set from a small order. The first order will cost more in total, as factories make at least five of each |

## Open questions

- [x] The Raspberry Pi Zero 2 W should be able to map, plan and find the marker at the same time. See [the check](#can-the-small-computer-cope) above. Not tested on a real one.
- [x] ArduPilot documents the LD06 scanner. The LD19 should work with the same setting: [LDROBOT's driver](https://github.com/ldrobotSensorTeam/ldlidar_stl_ros2) treats both alike, and [ArduPilot's driver](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Proximity/AP_Proximity_LD06.cpp) expects the same data format. Not tested on hardware.
- [ ] The STM32H743 processor was low in stock for factory assembly (64 left). Check again before designing board A.

## Limits this sets for the boards

| Board | Requirement |
|---|---|
| B. Motor drivers | 4S battery input, 20 A continuous and 30 A short peak per motor, battery current measurement |
| C. Power and sensors | 4S input. 5 V supply for the computer, scanner and sensors, 3 A or more |
