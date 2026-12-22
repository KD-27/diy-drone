# Simulation

The drone in the MuJoCo physics simulator, flown by the real ArduPilot software. Everything runs on an ordinary Windows laptop, without WSL.

![A whole mission: the room on the left, the drone's own map on the right, four times real speed](mission.gif)

*Room 5 at four times real speed. Left: the room. Right: the map the drone builds. Green walls have been checked by the camera. Orange is what only the forward depth sensor sees.*

## Results

All in simulation. Nothing has flown for real.

| Test | Result |
|---|---|
| [30 random rooms](RESULTS.md): find the marker, come home, land | **30 of 30**, nothing touched. Half of the flights took 25 s or less |
| Exploring with no marker (3 rooms) | 3 of 3. Mapped at least 99.8% of the floor, looked at every wall, and came home by itself in under 5 minutes |
| Table, lamp and chair that the flat scanner can't see | Kept at least 45 cm away. Without the forward sensor it hit the lamp |
| Take-off, hold, 1 m square and landing in up to 0.8 m/s of wind | 6 of 6. Held its place within 9 cm for 20 s |
| Our own simple controller, hovering for 60 s in gusty wind | 4 of 4 within 10 cm |
| Remote control: manual, assisted, taking over, signal lost | All pass |
| The model against the CAD and parts list | All pass |

![The path past a table, a lamp and a chair, without and with the forward sensor](depth_test.png)

![The first flight, with our own simple controller](first_flight.gif)

## Try it

```
pip install mujoco numpy scipy opencv-python pillow pymavlink
python sim/get_ardupilot.py          # ArduPilot's own Windows simulator, about once
python sim/mission.py 1              # fly room 1
python sim/pilot.py 1                # fly it yourself: keyboard, game controller or USB radio transmitter
```

| File | What it does |
|---|---|
| [`drone.py`](drone.py) | The drone: weight, balance and inertia from the CAD, plus motors, air and wind |
| [`check_model.py`](check_model.py) | Checks the drone against the CAD and the parts list |
| [`hover.py`](hover.py) | A simple hover controller of our own, for the first flight |
| [`sitl.py`](sitl.py) | Connects ArduPilot and simulates the flow sensor |
| [`drone.parm`](drone.parm) | ArduPilot's settings for this drone |
| [`test_flight.py`](test_flight.py) | Take-off, hold, a 1 m square and landing, in wind |
| [`rooms.py`](rooms.py) | Random rooms. The same number always gives the same room |
| [`sensors.py`](sensors.py) | The laser scanner, forward depth sensor and camera |
| [`mission.py`](mission.py) | Whole missions |
| [`test_explore.py`](test_explore.py) | Exploring when there is no marker |
| [`test_depth.py`](test_depth.py) | Obstacles only the forward sensor sees |
| [`pilot.py`](pilot.py), [`test_remote.py`](test_remote.py), [`remote.parm`](remote.parm) | Remote control |
| [`check_settings.py`](check_settings.py) | Checks that ArduPilot really uses every setting |
| [`film.py`](film.py) | Films a mission |

The decisions themselves are in [`autonomy/`](../autonomy/README.md).

## How it fits together

- ArduPilot runs as it would on board A. It reads simulated motion sensors 1,000 times a second and answers with four motor commands.
- There is no GPS and no compass. ArduPilot works out its position from the flow sensor and the distance sensor below it.
- The autonomy code sends ArduPilot a speed and a turn rate ten times a second, as the Pi would over its serial wire.

## What is assumed

These numbers are not measured, so real flights would differ:

- **Motors:** thrust is calculated from a test of a sister motor. The 25 ms delay is typical for the size.
- **Air:** drag is assumed. There is no turbulence from the drone's own air near walls and the floor.
- **Sensors:** noise follows the datasheets where they give it. Flow scale (2% wrong), gyro drift (0.02° a second) and lost laser points (1%) are assumed.
- **Vibration** is not simulated.
- **Rubber feet:** the model has 4 mm rubber pads under the feet. Without them the flow sensor is too close to the floor to work before take-off. They are not in the CAD yet.
- **Room missions have no wind**, as in a closed room. Wind is only in the flight tests.
- **Letting go of the stick** in assisted mode: it springs back about half a metre, then settles in 5 s.
- **Game controllers** are untested: none was plugged in. The test sends stick positions to ArduPilot the way a radio receiver would.
- **Battery:** voltage stays constant during a flight.
