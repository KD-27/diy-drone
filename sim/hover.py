"""A simple hover controller, to prove the model can fly before ArduPilot takes over.

    python sim/hover.py           60 s test in light wind, several wind patterns
    python sim/hover.py video     also records sim/first_flight.gif
"""
import os
import sys

import numpy as np

import drone as D

HERE = os.path.dirname(os.path.abspath(__file__))


class Hover:
    """Position -> speed -> tilt -> turn rate -> motors, 250 times a second. Uses perfect knowledge of where it is."""

    def __init__(self):
        self.i = np.zeros(3)
        self.ri = np.zeros(3)
        at = D.ARM - D.DATA["centre_m"]
        self.mix = np.linalg.inv(np.array([np.ones(4), at[:, 1], -at[:, 0], -D.SPIN * D.TORQUE_PER_THRUST]))
        self.J = np.array(D.DATA["inertia_kg_m2"])

    def command(self, s, goal, heading=0., dt=.004):
        want_v = np.clip(1.4 * (goal - s.pos), -1.5, 1.5)
        ev = want_v - s.vel
        self.i = np.clip(self.i + ev * dt * 1.2, -3, 3)
        acc = np.clip(3.2 * ev + self.i, -5, 5) + [0, 0, D.G]
        z = acc / np.linalg.norm(acc)
        y = np.cross(z, [np.cos(heading), np.sin(heading), 0]); y /= np.linalg.norm(y)
        want = np.column_stack([np.cross(y, z), y, z])
        E = want.T @ s.R - s.R.T @ want
        err = -.5 * np.array([E[2, 1], E[0, 2], E[1, 0]])
        er = np.clip(9 * err, -4, 4) * (1, 1, .5) - s.rate
        self.ri = np.clip(self.ri + er * dt * 8, -8, 8)
        torque = self.J @ (22 * er * (1, 1, .4) + self.ri)
        f = np.clip(self.mix @ np.array([D.MASS * acc @ s.R[:, 2], *torque]), 0, D.THRUST_MAX) / D.THRUST_MAX
        a, b = D.CURVE, 1 - D.CURVE
        return (-b + np.sqrt(b * b + 4 * a * f)) / (2 * a)


def fly(seed=0, seconds=60, wind=1.5, gust=.6, frame=None):
    ang = seed * 2.1
    s = D.Drone(wind=D.Wind((wind * np.cos(ang), wind * np.sin(ang), 0), gust, seed=seed))
    c, goal, log = Hover(), np.array([0, 0, 1.]), []
    u = np.zeros(4)
    for i in range(int((seconds + 5) / s.dt)):
        if i % 4 == 0:
            u = c.command(s, goal)
        s.step(u)
        if i % 20 == 0:
            log.append([i * s.dt, *s.pos, *u])
        if frame:
            frame(s, i)
    return np.array(log), goal


if __name__ == "__main__":
    ok = True
    for seed in range(4):
        log, goal = fly(seed)
        e = np.linalg.norm(log[log[:, 0] > 5][:, 1:4] - goal, axis=1)
        ok &= e.max() < .10
        print("%s wind pattern %d: furthest %.1f cm from the point in 60 s, average %.1f cm, throttle %.0f%%" % ("PASS" if e.max() < .1 else "FAIL", seed + 1, e.max() * 100, e.mean() * 100, 100 * log[log[:, 0] > 5][:, 4:].mean()))
    print("ALL PASS" if ok else "SOMETHING FAILED")
    if "video" in sys.argv:
        import mujoco
        from PIL import Image
        shots, r = [], None

        def frame(s, i):
            global r
            if i % 80 == 0:
                r = r or mujoco.Renderer(s.m, 360, 640)
                cam = mujoco.MjvCamera()
                cam.lookat[:], cam.distance, cam.azimuth, cam.elevation = (0, 0, .55), 1.7, 130 + i * .004, -14
                r.update_scene(s.d, cam)
                shots.append(Image.fromarray(r.render()).quantize(96))
        fly(1, 5, frame=frame)
        shots[0].save(os.path.join(HERE, "first_flight.gif"), save_all=True, append_images=shots[1:], duration=80, loop=0, optimize=True)
        shots[55].convert("RGB").save(os.path.join(HERE, "first_flight.png"))
        print("video: %d pictures, %.1f MB" % (len(shots), os.path.getsize(os.path.join(HERE, "first_flight.gif")) / 1e6))
