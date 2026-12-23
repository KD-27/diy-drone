<p align="center">
  <a href="#the-film"><img src="media/banner.webp" width="100%" alt="DIY Drone: a small four-propeller drone with a tree-like frame and vine-shaped propeller guards. Click to watch the film."></a>
</p>

<h1 align="center">DIY Drone</h1>

<p align="center">
  <b>An open-source drone that explores indoors without GPS, finds a marker and flies itself home.</b><br>
  Our own frame, our own three circuit boards, the real ArduPilot software, and a simulation that ties it all together.
</p>

<p align="center">
  <a href="https://github.com/KD-27/diy-drone/releases/tag/v1.0"><img src="https://img.shields.io/badge/release-v1.0-b06834" alt="Release v1.0"></a>
  <img src="https://img.shields.io/badge/simulated_rooms-30_of_30_passed-267048" alt="30 of 30 simulated rooms passed">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-4a4d52" alt="Code licence: MIT"></a>
  <a href="cad/LICENSE"><img src="https://img.shields.io/badge/hardware-CERN--OHL--P--2.0-4a4d52" alt="Hardware licence: CERN-OHL-P-2.0"></a>
</p>

<p align="center">
  <a href="#the-film"><b>Watch the film</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/KD-27/diy-drone/releases/tag/v1.0"><b>Download v1.0</b></a> &nbsp;·&nbsp;
  <a href="#try-it"><b>Fly the simulation</b></a> &nbsp;·&nbsp;
  <a href="BUILD.md"><b>Build guide</b></a> &nbsp;·&nbsp;
  <a href="SPEC.md"><b>Specification</b></a>
</p>

> [!WARNING]
> **Designed and simulated, not built or flight-tested.** The program that reads the real sensors on the drone isn't written yet, so a real one can't explore by itself.

## The film

https://github.com/user-attachments/assets/bf83a2b6-a607-4b58-bc67-41e08d3cbff7

## At a glance

| 250 mm | 617 g | 10 minutes | $596 |
|:---:|:---:|:---:|:---:|
| motor to motor,<br>5-inch propellers | take-off weight,<br>calculated | hover time,<br>estimated | [parts for one drone](parts/README.md),<br>estimated |

- **Finds its way** with a 360° laser scanner, a forward depth sensor, a camera, and a flow and height sensor underneath.
- **Thinks with** a Raspberry Pi Zero 2 W, and flies with ArduPilot on our own flight controller.
- **Flies by itself**, or by radio remote control. The pilot can take over at any moment.

## The drone

![The drone comes apart into its labelled parts, then puts itself back together](media/assembly.webp)

The frame is drawn from scratch and grown like a tree: thin branches split, join again and hold every part in place. It prints in one piece. Every bought part was modelled to size first, so the whole drone was checked for fit, balance and strength before the boards were drawn.

| <img src="media/frame.webp" alt="The bare frame"> | <img src="media/guard.webp" alt="A propeller inside its guard"> | <img src="media/stack.webp" alt="The circuit boards under the laser scanner"> |
|:---:|:---:|:---:|
| **[Tree-like frame](cad/frame/README.md)**<br>3D printed in one piece | **[Vine guards](cad/guards/README.md)**<br>Two woven vines, 11.4 g each | **[Low and long layout](pcb/README.md#layout-low-and-long)**<br>Boards stacked under the scanner |

There is also a [carbon fibre version](cad/carbon/README.md) of the frame.

## Three circuit boards

![Each circuit board turns to show its main chips on both sides](media/boards.webp)

All three were designed in KiCad for this drone, and pass its electrical and layout checks. Factory files are included.

| Board | What it does | Main chips |
|---|---|---|
| **[A. Flight controller](pcb/board_a/README.md)**<br>38&nbsp;×&nbsp;38&nbsp;mm,&nbsp;4&nbsp;layers | Runs ArduPilot and keeps the drone level | STM32H743 processor, ICM-42688-P motion sensor, SPA06-003 air pressure sensor |
| **[B. Motor drivers](pcb/board_b/README.md)**<br>42&nbsp;×&nbsp;42&nbsp;mm,&nbsp;6&nbsp;layers | Drives four motors, up to 56 A in short bursts | 4 × AT32F421 processor, 4 × DRV8300 gate driver, 24&nbsp;×&nbsp;AONR36366 transistor |
| **[C. Power and sensors](pcb/board_c/README.md)**<br>65&nbsp;×&nbsp;30&nbsp;mm,&nbsp;4&nbsp;layers | Powers and connects the Raspberry Pi and sensors | 2 × AP63205 5 V supply, SC16IS752 serial ports |

<details>
<summary><b>Look inside board B</b>: its six layers of copper</summary>
<br>
<p align="center"><img src="media/layers.webp" width="75%" alt="The six copper layers of board B, spread apart"></p>
</details>

## It flies by itself

![A simulated flight: a close-up of the drone, the room from above, and the map the drone draws as it flies](media/flight.webp)

<p align="center"><i>One simulated flight, four times real speed. The drone starts with no map and draws its own.</i></p>

![Six rooms from above, each with the drone's path as it finds the marker and comes home](media/rooms.webp)

<p align="center"><i>Six of the 30 random rooms, twelve times real speed.</i></p>

| Test, all in simulation | Result |
|---|---|
| Find the marker, come home and land in [30 random rooms](sim/RESULTS.md) | **30 of 30**, nothing touched |
| Explore 3 rooms with no marker | 3 of 3, at least 99.8% of the floor mapped |
| Table, lamp and chair that the flat scanner can't see | Stayed at least 45 cm away |
| Hold position without GPS in light wind | Within 9 cm for 20 s |
| Remote control: take over, let go, lose the signal | All passed |

See [how the tests work and what they assume](sim/README.md).

## How it works

![The laser scanner, depth sensor and camera feed the Raspberry Pi, which tells board A how fast to fly and turn. Board A also reads the flow and height sensor and the radio remote control, and drives the four motors through board B.](media/how-it-works.webp)

1. **Look around.** The drone turns once on the spot and starts its map.
2. **Explore.** It flies to the nearest edge of what it knows, and keeps clear of anything it sees.
3. **Find the marker.** Three camera sightings must agree before it counts.
4. **Go home.** It plans a route back through its own map and lands.

More in [`autonomy/`](autonomy/README.md).

## Try it

The simulation runs on an ordinary Windows laptop. You need [Python](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads).

```
git clone https://github.com/KD-27/diy-drone.git
cd diy-drone
pip install mujoco numpy scipy opencv-python pillow pymavlink
python sim/get_ardupilot.py
python sim/mission.py 1
```

The last line flies room 1. Any other number gives a different room. To fly it yourself with the keyboard, run `python sim/pilot.py 1`.

## What's in here

| Folder | Contents | Made with |
|---|---|---|
| [`cad/`](cad/README.md) | Frame, propeller guards, carbon fibre version, models of the bought parts | FreeCAD |
| [`pcb/`](pcb/README.md) | The three circuit boards and their factory files | KiCad |
| [`firmware/`](firmware) | ArduPilot and motor driver set-up | ArduPilot, AM32 |
| [`autonomy/`](autonomy/README.md) | Mapping, route planning and marker search | Python |
| [`sim/`](sim/README.md) | Physics model, test rooms and results | MuJoCo |
| [`parts/`](parts/README.md) | Parts list, weight and cost | Python |

[ROADMAP.md](ROADMAP.md) records how the project got here. Found a mistake or have an idea? [Open an issue](https://github.com/KD-27/diy-drone/issues).

## Licences

Code is under the [MIT licence](LICENSE). Hardware designs are under [CERN-OHL-P-2.0](cad/LICENSE). Changes to ArduPilot or AM32 stay under GPLv3.
