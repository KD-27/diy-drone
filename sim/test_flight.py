"""ArduPilot flies the simulated drone: take off, hold, fly a 1 m square, land. No GPS and no compass.

    python sim/test_flight.py [number of flights, default 6]

Runs three flights at a time. Each has its own wind (0 to 0.8 m/s) and sensor noise.
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import drone as D
import sitl


def fly(k):
    a, w = k * 2.4, .8 * (k % 3) / 2
    with sitl.Flight(wind=D.Wind((w * np.cos(a), w * np.sin(a), 0), .3 * w, seed=k), seed=k, instance=k) as f:
        f.connect()
        if not f.ready() or not f.takeoff(1.):
            return k, w, "no take-off: %s" % f.messages[-3:], False
        f.run(3)
        n = len(f.trace)
        f.run(20)
        hold = np.array(f.trace[n:])
        drift = np.hypot(*(hold[:, 1:3] - hold[0, 1:3]).T).max()
        for x, y in ((1, 0), (1, 1), (0, 1), (0, 0)):
            f.goto(x, y, 1)
            f.run(5)
        T = np.array(f.trace[n:])
        back = np.hypot(*f.s.pos[:2])
        tilt, dz = T[:, 7].max(), np.abs(T[:, 3] - 1).max()
        landed = f.land()
        v = "20 s hold: drifted %2.0f cm. Square: back within %2.0f cm. Height off by at most %2.0f cm, tilt %.0f deg. %s" % (drift * 100, back * 100, dz * 100, tilt, "Landed" if landed else "DID NOT LAND")
        return k, w, v, landed and f.s.R[2, 2] > .99 and drift < .4 and back < .5 and dz < .3


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    good = 0
    with ProcessPoolExecutor(3) as pool:
        for k, w, text, ok in pool.map(fly, range(n)):
            print("%s flight %d, wind %.1f m/s: %s" % ("PASS" if ok else "FAIL", k + 1, w, text))
            good += ok
    print("%d of %d passed" % (good, n))
