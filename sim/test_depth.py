"""Things the flat laser scanner cannot see: a tabletop, a hanging lamp and a chair, right on the way to the goal.

    python sim/test_depth.py

Flies there twice: with the forward depth sensor, and without it to show that the sensor makes the difference.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import mission
import rooms

GOAL = (5.5, 0.)
WOOD, LAMP = (.62, .45, .3, 1), (.9, .75, .35, 1)
THINGS = {"table": [((1.6, .1, .74), (.3, .45, .02))], "lamp": [((3.1, -.1, 1.75), (.2, .2, .58))],       # the lamp ends 17 cm above hover height
          "chair": [((4.3, .1, .43), (.22, .22, .02)), ((4.5, .1, .72), (.02, .22, .29))]}


class Course(rooms.Room):
    def __init__(self):
        self.lim, self.box = (-1.2, -2., 6.8, 2.), []
        W = (.86, .84, .8, 1)
        self.box = [("wall w", (-1.25, 0, 1.2), (.05, 2.1, 1.2), W), ("wall e", (6.85, 0, 1.2), (.05, 2.1, 1.2), W), ("wall s", (2.8, -2.05, 1.2), (4, .05, 1.2), W), ("wall n", (2.8, 2.05, 1.2), (4, .05, 1.2), W)]
        self.box += [("%s %d" % (n, i), p, h, LAMP if n == "lamp" else WOOD) for n, q in THINGS.items() for i, (p, h) in enumerate(q)]
        self.tag, self.tag_n = np.array([-1.19, 1.5, 1.]), (1, 0)


def closest(track):
    """How close the middle of the drone came to each thing, seen from above (m). 0: straight over or under it."""
    T = np.array(track)[:, None, :2]
    return {n: float(np.hypot(*np.moveaxis(np.maximum(np.abs(T - np.array([p[:2] for p, _ in q])) - [h[:2] for _, h in q], 0), -1, 0)).min()) for n, q in THINGS.items()}


def fly(sensor):
    r = mission.fly(900 + sensor, None, Course(), GOAL, False, bool(sensor))
    return r, closest(r["track"])


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        (off, a), (on, b) = pool.map(fly, (0, 1))
    ok = on["landed"] and not on["hits"] and on["home_cm"] < 40 and min(b.values()) > .22
    show = lambda q: ", ".join("%s %.0f cm" % (n, v * 100) for n, v in q.items())
    print("Without the sensor it passed the table, lamp and chair at:", show(a), "| touched", off["hits"] or "nothing")
    print("PASS" if ok else "FAIL", "With the sensor:", show(b), "| touched", on["hits"] or "nothing", "| landed %s cm from the goal" % on["home_cm"])
    print("PASS" if min(a.values()) < .05 else "FAIL", "The test is fair: without the sensor it flies over or under at least one")
