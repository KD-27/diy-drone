"""The drone's frame: thin branches that split and join again, like a tree.

    python cad/frame/frame.py          draw the frame and run every check
    python cad/frame/frame.py --draw   only draw it
    python cad/frame/frame.py --check  only run the checks

Change the sizes below, or the part positions in pcb/dimensions.json, and the
whole frame grows to fit.
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "concepts"), os.path.join(HERE, "..", "guards")]
import frames  # noqa: E402
from frames import DIM, M  # noqa: E402
from shapes import Shape, mesh, write_stl  # noqa: E402

# --- Sizes you can change (mm) -------------------------------------------
TWIG = 2.8            # half thickness of the thinnest branches
BRANCH = 3.4          # half thickness of the main branches
ROOT = 3.6            # half thickness of the lower branches
BODY = 3.1            # half thickness of the shoulders and hips
BLEND = 2.5           # extra material where branches meet
SOFT = 2.2            # how strongly the whole form is smoothed
LEG = 2.9             # half thickness of the legs
FINE = 0.7            # detail of the finished surface
FOOT = -42.0          # feet end here; the battery ends at -37
SEAT = -2.0           # top of the motor pad; the guard's 2 mm plate sits on it
MOTOR_PAD = 4.0       # with the guard and M2 x 8 mm screws, 2 mm goes into the motor
INSERT_M3 = 4.0       # hole for a melted-in brass thread, M3
INSERT_M25 = 3.5      # the same for M2.5
INSERT_M2 = 3.2       # the same for M2
FREE = 2.2            # hole an M2 screw slides through


def branches(s):
    """The living shape: only flowing curves, no fixings yet."""
    def limb(points, radii, k=BLEND, flat=1.0):
        # Smoothing slims thin branches, so they start out thicker by that much.
        s.limb(points, [r + SOFT**2 / 2 / r for r in radii], k=k, flat=flat, n=26, ease=True)

    # Shoulders arch over the front of the battery, hips behind it.
    limb([(31, 0, 7), (31, 17, 8), (30, 27, -6)], [BODY + .9, BODY + .8, BODY + 1], flat=2)
    limb([(-32.6, 0, -9), (-32.6, 16, -9), (-30, 26, -8)], [BODY - .2, BODY - .2, BODY + .6], flat=2.8)
    # One rail along each side joins them, and runs on into the tail.
    limb([(30, 27, -6), (10, 28, -6), (-10, 28, -6), (-30, 25, -7)], [3.2, BRANCH, BRANCH, 3.2], flat=1.9)
    limb([(-26, 24, -3), (-40, 13, -.5), (-60, 16.5, -.5), (-89, 11, -.5)], [BRANCH, TWIG + .3, TWIG + .1, TWIG + .5])
    # Ties across the body. They carry the board stack.
    for sx in (1, -1):
        limb([(sx * 24, 27, -3), (sx * 19, 18, -.5), (sx * 9, 9, 0), (0, 0, 0)], [TWIG + .3, TWIG + .2, TWIG, TWIG], flat=.8)
    limb([(15, 15, -.4), (23, 14, 0), (31, 12, 1)], [TWIG, TWIG - .1, TWIG], flat=.8)
    limb([(-15, 15, -.4), (-22, 19, -1), (-30, 21, -3)], [TWIG + .6, TWIG + 1, TWIG + .6], flat=.8)
    # Tail: an open lattice under board C and the Raspberry Pi.
    limb([(-62, 0, -.6), (-55, 9, -.6), (-44, 15, -.6)], [TWIG, TWIG - .1, TWIG], flat=.8)
    limb([(-62, 0, -.6), (-68, 9, -.6), (-78, 14, -.6)], [TWIG, TWIG - .1, TWIG], flat=.8)
    limb([(-88, 0, -.6), (-88, 6, -.6), (-87.5, 11.5, -.6)], [TWIG, TWIG, TWIG + .3], flat=.8)

    for sx in (1, -1):
        def p(x, y, z):
            return (sx * x, y, z)
        end, low_end = p(M - 6, M - 6, SEAT - 4.4), p(M - 9, M - 9, SEAT - 6.6)
        root = p(30, 27, -19)
        far = p(36, 21, -2) if sx > 0 else p(37, 18, -2)
        # An arm: two branches above, one root below.
        limb([far, p(56, 38, -3.6), end], [BRANCH + .2, BRANCH - .2, BRANCH], flat=1.2)
        limb([p(12, 29, -2), p(37, 58, -3.6), end], [BRANCH + .2, BRANCH - .2, BRANCH], flat=1.2)
        limb([p(30, 27, -6), p(30, 27, -14), root], [3.8, 3.6, ROOT + .3])
        limb([root, p(50, 51, -23), low_end], [ROOT + .3, ROOT - .2, ROOT], flat=1.15)
        # Twigs that tie the three together.
        limb([p(48, 34, -3), p(48, 44, -9), p(45, 45, -18)], [TWIG, TWIG, TWIG + .2])
        limb([p(33, 47, -3), p(42, 48, -9), p(45, 45, -18)], [TWIG, TWIG, TWIG + .2])
        limb([p(63, 55, -4), p(63, 61, -9), p(61, 61, -15.5)], [TWIG, TWIG, TWIG + .1])
        limb([p(54, 64, -4), p(60, 63, -9), p(61, 61, -15.5)], [TWIG, TWIG, TWIG + .1])
        # Legs: open loops.
        limb([p(60, 60, -16), p(72, 70, -24), p(75, 75, FOOT)], [ROOT, LEG, LEG + .5])
        limb([p(79, 79, -8), p(83, 83, -24), p(75, 75, FOOT)], [ROOT, LEG, LEG + .5])
    # Three stems rise to hold the laser scanner.
    limb([(-24, 26, -3), (-22, 32, 11), (-8.6, 24.6, 26)], [BRANCH, TWIG + .1, 3.9])
    limb([(8, 28, -3), (5, 33, 11), (-8.6, 24.6, 26)], [BRANCH, TWIG + .1, 3.9])
    limb([(32, 0, 8), (33, 0, 16), (24, 0, 26)], [BRANCH + .6, TWIG + .5, 3.9])
    # Brow for the camera, chin for the depth sensor.
    limb([(32, 13, 5), (35.5, 11, 8), (39.4, 10.5, 8), (39.4, 10.5, 25)], [BRANCH, 3, 3.2, 3.2])
    limb([(33, 25, -5), (51.4, 34, -6.5), (51.4, 14, -5.8), (51.4, 0, -5.8)], [BRANCH, TWIG + .3, 3.2, 3.2])


def room_for_guard(s, gap=.3):
    """Leave a close-fitting space for the propeller guard's hub and stems."""
    from guard import grow as guard
    f, axes = guard()
    h = axes[0][1] - axes[0][0]
    for sx in (1, -1):
        lo, hi = (sx * M - 48, M - 48, -14), (sx * M + 48, M + 48, 12)
        w, (x, y, z) = s._window(lo, hi, 0)
        x, y = x - sx * M, y - M
        u, v = (sx * x + y) / np.sqrt(2), (sx * y - x) / np.sqrt(2)
        q = np.broadcast_arrays((u - axes[0][0]) / h, (v - axes[1][0]) / h, (z - axes[2][0]) / h)
        g = ndimage.map_coordinates(f, np.array(q), order=1, mode="nearest") - gap
        g[np.broadcast_to(np.hypot(x, y), g.shape) < 11] = 9                         # the seat itself stays flat
        s.f[w] = np.maximum(s.f[w], -g)


def grow(step=1.0):
    s = Shape(step)
    branches(s)
    # Seats for the parts. Each is a little too tall, and is trimmed flat below.
    for sx in (1, -1):
        s.disc(sx * M, M, SEAT - MOTOR_PAD - .5, 1, 10.4, k=BLEND)
        s.disc(sx * 15.25, 15.25, -3, 6, 5, k=BLEND)
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -3, 7, 4.4, k=BLEND)
    for x in (-62.15, -37.85):
        s.disc(x, 6, -8, 1, 3.8, k=BLEND)
    for x, y in ((23.7, 0), (-8.62, 23.9)):
        s.disc(x, y, 19.5, 30, 4.9, k=BLEND)
    s.soften(SOFT)

    # Room for every part, with softly rounded edges.
    g, k = frames.GAP, 2.5
    for lo, hi in (((-28.5 - g, -30, -60), (46.5 + g, 18.5 + g, -2)),                 # battery, slides in from below
                   ((-21 - g, -30, 3), (21 + g, 21 + g, 12.6 + g)),                   # board B
                   ((-19 - g, -30, 13.6), (19 + g, 19 + g, 22.2 + g)),                # board A
                   ((-91 - g, -30, 1), (-26 + g, 7, 5)),                              # under board C
                   ((-94, -30, 4), (-26 + g, 16 + g, 40)),                            # board C and Pi
                   ((-64.65 - g, -30, -40), (-35.35 + g, 8.5 + g, -5.22)),            # position sensor
                   ((-55, -30, -6), (-45, 7.8, -1.9)),
                   ((42.85, -30, -.4), (90, 12.5 + g, 60)),                           # camera
                   ((40 - g, -30, 0), (44, 11.5 + g, 7)),
                   ((54.7, -30, -40), (90, 8.9 + g, -2.2)),                           # depth sensor
                   ((-40, -30, 26), (40, 60, 60)),                                    # laser scanner
                   ((-9.5, 14, -30), (9.5, 23.4, 9))):                                # battery strap
        s.block(lo, hi, r=.8, cut=True, k=k)
    for sx in (1, -1):
        s.disc(sx * M, M, SEAT, 13, 15.4, cut=True, k=k)                                # motor
        s.disc(sx * M, M, 12, 60, 66.3, cut=True, k=k)                                # propeller

    # Exact flat seats: the rounding above lowers small ones a little.
    for sx in (1, -1):
        s.disc(sx * M, M, SEAT - MOTOR_PAD, SEAT, 9.4, k=.2)
        s.disc(sx * 15.25, 15.25, -1.5, 3, 4.1, k=.2)
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -1.5, 4, 3.5, k=.2)
    for x, y in ((23.5, 0), (-8.62, 23.6)):
        s.disc(x, y, 23.4, 26, 3.9, k=.2)

    # Screw holes come last and stay crisp.
    def hole(x, y, z0, z1, d):
        s.disc(x, y, z0, z1, d / 2, cut=True, k=.3)
    room_for_guard(s)
    for sx in (1, -1):
        base = 45 + np.degrees(np.arctan2(-1, -sx))                                    # same on every arm
        hole(sx * M, M, -30, 2, 5.6)
        for i in range(4):
            a = np.radians(base + 90 * i)
            x, y = sx * M + 6 * np.cos(a), M + 6 * np.sin(a)
            hole(x, y, -30, 2, FREE + .1)
            hole(x, y, -30, SEAT - MOTOR_PAD, 4.4)                                          # screw head
        hole(sx * 15.25, 15.25, -1, 6, INSERT_M3)
    for x in (-87.5, -29.5):
        hole(x, 11.5, -.6, 6, INSERT_M25)
    for x in (-62.15, -37.85):
        hole(x, 6, -8, 3, FREE)
    for x, y in ((23.3, 0), (-8.62, 23.4)):
        hole(x, y, 21.8, 28, INSERT_M2)
    for z in (9.36, 21.86):
        s.tunnel_x(10.5, z, 32, 46, FREE / 2, k=.3)
    s.tunnel_x(6.35, -5.84, 46, 58, FREE / 2, k=.3)
    s.f = np.maximum(s.f, FOOT - s.axes[2].reshape(1, 1, -1))
    lab, n = ndimage.label(s.f < 0)
    size = np.bincount(lab.ravel())
    size[0] = 0
    for i in range(1, n + 1):
        if size[i] < 60 / step**3:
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
    if "--check" not in sys.argv:
        fine = grow(FINE)
        np.savez(os.path.join(HERE, "..", "concepts", "out", "fine.npz"), f=fine.f.astype(np.float16), h=FINE)
        v, t = mesh(*fine.full())
        write_stl(os.path.join(HERE, "frame_full.stl"), v, t)
        print("made frame_full.stl, %d triangles" % len(t))
    if "--draw" in sys.argv:
        return
    s = grow()
    f, axes = s.full()
    v, t, hang = printing(f, axes)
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
