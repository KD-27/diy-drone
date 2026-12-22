"""The drone's frame: thin branches that split and join again, like a tree.

    python cad/frame/frame.py          make frame.stl and run every check
    python cad/frame/frame.py --quick  only make frame.stl

Change the sizes below, or the part positions in pcb/dimensions.json, and the
whole frame grows to fit.
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts"))
import frames  # noqa: E402
from frames import DIM, M  # noqa: E402
from shapes import Shape, mesh, write_stl  # noqa: E402

# --- Sizes you can change (mm) -------------------------------------------
TWIG = 2.6            # half thickness of the thinnest branches
BRANCH = 3.1          # half thickness of the main branches
ROOT = 3.4            # half thickness of the lower branches
BODY = 2.9            # half thickness of the shoulders and hips
BLEND = 6.0           # how softly branches melt together
LEG = 2.8             # half thickness of the legs
FOOT = -42.0          # feet end here; the battery ends at -37
MOTOR_PAD = 4.0       # with M2 x 6 mm screws, 2 mm goes into the motor
INSERT_M3 = 4.0       # hole for a melted-in brass thread, M3
INSERT_M25 = 3.5      # the same for M2.5
INSERT_M2 = 3.2       # the same for M2
FREE = 2.2            # hole an M2 screw slides through


def grow(step=1.0):
    s = Shape(step)
    # Trunk: two rails with crossing twigs, from nose to tail.
    s.limb([(44, 14, -1), (26, 26, -2), (-10, 26, -2), (-30, 15, -1)], [TWIG, BRANCH, BRANCH, TWIG], k=BLEND)
    s.limb([(-28, 15, -.5), (-60, 17, -.5), (-90, 10, -.5)], [TWIG + .2, TWIG, TWIG + .4], k=BLEND)
    for a, b in (((-88, 0), (-80, 12.5)), ((-75, 0), (-62, 14)), ((-75, 0), (-89, 11)), ((-50, 0), (-62, 14)),
                 ((-50, 0), (-32, 14)), ((-24, 0), (-32, 14)), ((-24, 0), (-15, 15)), ((6, 0), (-15, 15)),
                 ((6, 0), (15, 15)), ((28, 0), (15, 15)), ((15, 15), (19, 23)), ((-15, 15), (-19, 23))):
        s.limb([(*a, -1), (*b, -1)], [TWIG - .2, TWIG], k=4, flat=.75, n=2)
    frames.body(s, BODY, 2.4)

    for sx in (1, -1):
        def p(x, y, z):
            return (sx * x, y, z)
        end = p(M - 7, M - 7, -3.2)
        low_end = p(M - 10, M - 10, -6)
        root = p(28, 25, -20)
        far = p(43, 15, -1) if sx > 0 else p(41, 15, -1)
        # Two upper branches, one on each side of the arm, and a root below.
        s.limb([far, p(57, 39, -2), end], [BRANCH + .4, BRANCH - .1, BRANCH + .5], k=BLEND, flat=1.25)
        s.limb([p(6, 26, -1), p(35, 59, -2), end], [BRANCH + .5, BRANCH - .1, BRANCH + .5], k=BLEND, flat=1.25)
        s.limb([p(28, 24, 0), p(28, 25, -12), root], [4.4, 4, ROOT + .6], k=BLEND, flat=1.2)
        s.limb([root, p(50, 52, -24), low_end], [ROOT + .6, ROOT - .4, ROOT], k=BLEND, flat=1.2)
        # Twigs that tie them into triangles.
        knot = p(43, 44, -18.5)
        s.limb([p(48, 32, -2), p(46, 40, -10), knot], [TWIG, TWIG - .1, TWIG], k=5)
        s.limb([p(30, 48, -2), p(37, 48, -10), knot], [TWIG, TWIG - .1, TWIG], k=5)
        s.limb([p(47, 32, -2), p(40, 38, -1), p(31, 47, -2)], [TWIG, TWIG - .1, TWIG], k=5)
        s.limb([p(60, 49, -2.5), p(58, 55, -9), p(60, 60, -15)], [TWIG, TWIG - .1, TWIG], k=5)
        s.limb([p(47, 62, -2.5), p(53, 60, -9), p(60, 60, -15)], [TWIG, TWIG - .1, TWIG], k=5)
        # Legs: an open loop, so a hard landing bends it instead of the arm.
        s.limb([p(59, 58, -17), p(71, 69, -23), p(74, 74, FOOT + 2)], [ROOT, LEG, LEG + .5], k=BLEND)
        s.limb([p(78, 78, -7), p(81, 81, -24), p(74, 74, FOOT + 3)], [ROOT, LEG - .2, LEG], k=BLEND)
    # Three branches rise to hold the laser scanner.
    s.limb([(-24, 23, -1), (-21, 30, 10), (-8.6, 25.4, 22)], [BRANCH, TWIG, TWIG + .4], k=5)
    s.limb([(7, 26.5, -1), (4, 31, 10), (-8.6, 25.4, 22)], [BRANCH, TWIG, TWIG + .4], k=5)
    s.limb([(31, 9, 3), (32, 4, 13), (24.5, 0, 22)], [BRANCH, TWIG, TWIG + .4], k=5)
    frames.nose(s, TWIG)

    # Fixing points.
    for sx in (1, -1):
        s.disc(sx * M, M, -MOTOR_PAD, 0, 10, k=5)
        s.disc(sx * 15.25, 15.25, -2, 3.5, 4.4, k=3)
        s.limb([(sx * 56, 40, 0), (sx * 57, 41, 0)], [2.2, 2.2], n=1, k=3)
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -2, 4, 3.6, k=3)
    for x in (-62.15, -37.85):
        s.disc(x, 6, -5.2, 0, 3, k=3)
    s.disc(23.3, 0, 20.5, 26, 4, k=4)
    s.disc(-8.62, 23.4, 20.5, 26, 4, k=4)
    for z in (9.4, 21.9):
        s.block((38.6, 7.5, z - 3), (42.8, 13.5, z + 3), k=3)
    s.block((50.5, 3.2, -9.4), (54.6, 9.4, -2.5), k=3)

    frames.clear(s)
    # Deeper seats for the brass threads. They stop short of the battery.
    for sx in (1, -1):
        s.disc(sx * 15.25, 15.25, -1, 5, INSERT_M3 / 2, cut=True, k=.3)
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -.6, 5, INSERT_M25 / 2, cut=True, k=.3)
    for x, y in ((23.3, 0), (-8.62, 23.4)):
        s.disc(x, y, 21.8, 27, INSERT_M2 / 2, cut=True, k=.3)
    for z in (9.4, 21.9):
        s.tunnel_x(10.5, z, 34, 44, FREE / 2)
    s.tunnel_x(6.35, -5.84, 48, 56, FREE / 2)
    s.f = np.maximum(s.f, FOOT - s.axes[2].reshape(1, 1, -1))
    lab, n = ndimage.label(s.f < 0)
    size = np.bincount(lab.ravel())
    size[0] = 0
    for i in range(1, n + 1):
        if size[i] < 60:
            s.f[lab == i] = 1
    return s


def printing(f, axes):
    """How much of the surface hangs in the air when printed standing on its feet."""
    v, t = mesh(f, axes)
    p = v[t]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a = np.linalg.norm(n, axis=1)
    out = {}
    for name, d in (("on its feet", -1), ("upside down", 1)):
        down = d * n[:, 2] / np.maximum(a, 1e-9)
        base = (p[:, :, 2] * -d).min() + .5
        steep = (down > np.cos(np.radians(45))) & ((p[:, :, 2] * -d).min(1) > base)
        out[name] = 100 * a[steep].sum() / a.sum()
    return v, t, out


def thinnest(f):
    """Thickness that 98% of the frame reaches or beats, measured at its centre lines."""
    ins = f < 0
    depth = ndimage.distance_transform_edt(ins)
    core = ins & (depth == ndimage.maximum_filter(depth, 5)) & (depth > 1)
    return 2 * float(np.percentile(depth[core], 2))


def main():
    s = grow()
    f, axes = s.full()
    v, t, hang = printing(f, axes)
    write_stl(os.path.join(HERE, "frame_full.stl"), v, t)
    print("made frame_full.stl, %d triangles" % len(t))
    if "--quick" in sys.argv:
        return
    from measure import measure
    r = measure(s)
    r["thinnest"] = thinnest(f)
    r["hanging"] = hang
    ok = True

    def check(text, good):
        nonlocal ok
        ok &= bool(good)
        print(("PASS  " if good else "FAIL  ") + text)
    check("one solid piece", r["pieces"] == 1)
    check("no part runs into the frame %s" % (r["overlap"] or ""), not r["overlap"])
    check("weight %.0f g, limit 160 g" % r["weight"], r["weight"] <= 160)
    check("size %d x %d x %d mm, fits a 220 mm printer" % tuple(r["size"]), max(r["size"]) <= 215)
    check("propellers clear the frame by %.1f mm, at least 4" % r["prop_gap"], r["prop_gap"] >= 4)
    check("sensor views blocked: %s" % ([k for k, n in r["in_view"].items() if n] or "none"), not any(r["in_view"].values()))
    check("blocks %.1f%% of the propellers' air, at most 10" % r["blocked"], r["blocked"] <= 10)
    check("arms shake at %.0f per second, at least 100" % r["shake"], r["shake"] >= 100)
    check("arms bend %.2f mm at full power, at most 0.5" % max(r["bend_front"], r["bend_rear"]), max(r["bend_front"], r["bend_rear"]) <= .5)
    # 25 MPa is a careful value for PETG pulled apart between its printed layers.
    check("flat landing on four feet: holds up to about %.0f g, at least 60" % (20 * 25 / r["stress"]), 20 * 25 / r["stress"] >= 60)
    check("both front motors into a wall: holds up to about %.0f g, at least 60" % (20 * 25 / r["crash"]), 20 * 25 / r["crash"] >= 60)
    check("thinnest branch about %.1f mm, at least 4" % r["thinnest"], r["thinnest"] >= 4)
    print("Balance point of the frame: %.1f mm from the centre" % r["balance_x"])
    print("Needs support under %.0f%% of its surface on its feet, %.0f%% upside down" % tuple(hang.values()))
    print("Most loaded spots: landing %s, crash %s" % (r["weakest"], r["crash_at"]))
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(r, fh, indent=1, default=float)
    print("ALL PASS" if ok else "SOMETHING FAILED")


if __name__ == "__main__":
    main()
