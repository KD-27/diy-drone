# Autonomy

The drone's own decisions: build a map, explore, find the marker, fly home and land. It is plain Python, written for the Raspberry Pi Zero 2 W on the drone. It has only run in simulation so far.

It never gets the drone's true position. It sees what the real computer would see: the scanner, the depth sensor, the camera, and ArduPilot's own position estimate, which slowly drifts.

| File | What it does |
|---|---|
| [`mapping.py`](mapping.py) | Turns scanner readings into a map of 5 cm squares, five times a second. It also slides each new scan until it fits the map, which cancels the drift |
| [`planner.py`](planner.py) | Finds the cheapest safe route, the nearest unexplored edge, and walls the camera hasn't seen yet |
| [`marker.py`](marker.py) | Finds the printed AprilTag in the picture, twice a second, and works out where it hangs |
| [`brain.py`](brain.py) | Decides what to do next and how fast to fly |

## How a mission goes

1. **Look around.** Turn once on the spot.
2. **Explore.** Fly to the nearest place where the known map ends. When there is none left, look at every wall the camera hasn't seen.
3. **Marker found.** Three sightings must agree before it counts.
4. **Go home.** Plan a route back through the map, turn to the starting direction and land.

## Rules that keep it safe

- It stays at least 28 cm from anything, measured from its centre. The guards reach 20 cm. It prefers 60 cm.
- It only flies in the direction it faces, because only the forward sensor sees tables, low boxes and lamps.
- It slows down from 0.55 to 0.28 m/s in tight places.
- If something comes too close anyway, it is pushed away from it.

## Limits

- Nothing moves in the test rooms. People and pets are not handled.
- Glass, mirrors and black surfaces can fool a real laser scanner. The simulation has none.
- Its speed on a real Pi has not been measured. [The estimate](../parts/README.md#can-the-small-computer-cope) says it should fit.
- The program that would read the real sensors on the Pi has not been written.
