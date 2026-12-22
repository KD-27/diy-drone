"""Remote control test: manual, assisted, taking over from the autonomy, and losing the signal.

    python sim/test_remote.py
"""
import os

import numpy as np

import sitl

DOWN, MIDDLE, UP = 1000, 1500, 2000


def sticks(roll=0., pitch=0., power=0., turn=0., switch=MIDDLE):
    """-1 to 1, except power 0 to 1. Forward and right are positive."""
    return [int(1500 + 500 * roll), int(1500 - 500 * pitch), int(1000 + 1000 * power), int(1500 + 500 * turn), switch]


def extra():
    with open(os.path.join(sitl.HERE, "remote.parm")) as f:
        return {q.split()[0]: float(q.split()[1]) for q in f if q.strip() and q[0] != "#"}


def arm(f, switch):
    f.sticks = sticks(turn=1, switch=switch)
    ok = f.run(until=lambda: f.armed, limit=30)
    f.sticks = sticks(switch=switch)
    f.run(.5)
    return ok


def main():
    res = []

    def check(ok, text):
        res.append(ok)
        print("PASS" if ok else "FAIL", text, flush=True)

    with sitl.Flight(extra=extra(), instance=45) as f:
        f.sticks = sticks()
        f.connect()
        assert f.ready()
        # 1. manual: the test pilot only moves the power stick to keep the height, and levels the drone by letting go
        check(arm(f, DOWN), "arms with the sticks")
        power = 0.
        for _ in range(100):
            z, vz = f.s.pos[2], f.s.vel[2]
            power = np.clip(.42 + .35 * (1 - z) - .25 * vz, 0, .75)
            f.sticks = sticks(power=power, switch=DOWN)
            f.run(.1)
        check(abs(f.s.pos[2] - 1) < .25 and f.latest["HEARTBEAT"].custom_mode == 0, "manual: flown up to %.2f m with the power stick" % f.s.pos[2])
        # 2. assisted
        f.sticks = sticks(power=.5)
        f.run(4)
        a = f.s.pos.copy()
        f.sticks = sticks(pitch=.6, power=.5)
        f.run(3)
        b = f.s.pos.copy()
        f.sticks = sticks(power=.5)
        f.run(5)                            # it springs back about half a metre first
        c = f.s.pos.copy()
        f.run(5)
        check(b[0] - a[0] > .5 and abs(b[1] - a[1]) < .4, "assisted: stick forward for 3 s moved it %.1f m forward" % (b[0] - a[0]))
        check(np.linalg.norm(f.s.pos - c) < .15 and f.latest["HEARTBEAT"].custom_mode == 5, "assisted: let go, and 5 s later it held its place within %.0f cm" % (100 * np.linalg.norm(f.s.pos - c)))
        # 3. autonomy flies to the left, then the pilot takes over while it keeps asking
        f.sticks = sticks(power=.5, switch=UP)
        f.run(1)
        a = f.s.pos.copy()
        for _ in range(30):
            f.velocity(0, .4, 1.)
            f.run(.1)
        b = f.s.pos.copy()
        check(b[1] - a[1] > .5, "switch up: the autonomy flew %.1f m to the left" % (b[1] - a[1]))
        f.sticks = sticks(power=.5)
        for _ in range(20):
            f.velocity(0, .4, 1.)
            f.run(.1)
        c = f.s.pos.copy()
        for _ in range(30):
            f.velocity(0, .4, 1.)
            f.run(.1)
        check(np.linalg.norm(f.s.pos - c) < .15, "switch to middle: the pilot has control, although the autonomy still asks to move (moved %.0f cm in 3 s)" % (100 * np.linalg.norm(f.s.pos - c)))
        # 4. signal lost
        t = f.t
        f.set("SIM_RC_FAIL", 1)
        down = f.run(until=lambda: not f.armed, limit=30)
        check(down and f.s.pos[2] < .06 and f.s.R[2, 2] > .99, "signal lost: landed and stopped its motors after %.0f s" % (f.t - t))
        print([m for m in f.messages if "ail" in m[1]])
    print("ALL PASS" if all(res) else "SOMETHING FAILED")


if __name__ == "__main__":
    main()
