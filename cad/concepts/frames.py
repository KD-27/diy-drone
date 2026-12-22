"""Four organic frame ideas, drawn around the real parts.

    python cad/concepts/frames.py            draw all four and check them
    python cad/concepts/frames.py bone       just one

All of them hold the parts at exactly the same points, from
pcb/dimensions.json, so only the shape in between differs.
"""
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shapes import Shape, mesh, write_stl  # noqa: E402

with open(os.path.join(HERE, "..", "..", "pcb", "dimensions.json"), encoding="utf-8") as f:
    DIM = json.load(f)
M = DIM["bought_parts"]["motor"]["centres"][0][0]        # 88.4: motor distance in x and y
PAD = 4.0          # thickness under a motor: a 6 mm screw then goes 2 mm into the motor
FOOT = -42.0       # feet end 5 mm below the battery
GAP = 0.8          # free space around every part


def mounts(s):
    """Everything the parts are screwed to. The same in every concept."""
    for sx in (1, -1):
        s.disc(sx * M, M, -PAD, 0, 10, k=5)
        s.disc(sx * 15.25, 15.25, -2, 3.5, 4, k=3)       # board stack
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -2, 4, 3, k=3)                   # board C, Raspberry Pi above it
    for x in (-62.15, -37.85):
        s.disc(x, 6, -5.2, 0, 2.6, k=3)                  # position sensor
    s.disc(23.3, 0, 21, 26, 4, k=4)                      # laser scanner, three ears
    s.disc(-8.62, 23.4, 21, 26, 4, k=4)
    for z in (9.4, 21.9):
        s.block((38.8, 7.5, z - 3), (42.8, 13.5, z + 3), k=3)      # camera
    s.block((51.5, 3.6, -9), (54.6, 9.1, -2.5), k=3)               # depth sensor


def clear(s):
    """Remove space for every part, then the screw holes."""
    g = GAP
    s.block((-28.5 - g, -30, -39), (46.5 + g, 18.5 + g, -2), r=2, cut=True)          # battery
    s.block((-21 - g, -30, 3), (21 + g, 21 + g, 12.6 + g), cut=True)                 # board B
    s.block((-19 - g, -30, 13.6), (19 + g, 19 + g, 22.2 + g), cut=True)              # board A
    s.block((-91 - g, -30, 1), (-26 + g, 8, 5), cut=True)                            # under board C
    s.block((-91 - g, -30, 4), (-26 + g, 16 + g, 23), cut=True)                      # board C and Pi
    s.block((-64.65 - g, -30, -20), (-35.35 + g, 8.5 + g, -5.22), r=.5, cut=True)    # position sensor
    s.block((-55, -30, -6), (-45, 7.8, -1.9), cut=True)
    s.block((42.85, -30, -.4), (70, 12.5 + g, 40), r=.3, cut=True)                  # camera
    s.block((40 - g, -30, 0), (43, 11.5 + g, 7.2), r=.3, cut=True)
    s.block((54.7, -30, -30), (70, 8.9 + g, -2.2), r=.3, cut=True)                   # depth sensor
    s.block((-22, -30, 26), (28, 40, 40), r=.3, cut=True)                            # scanner
    for sx in (1, -1):
        s.disc(sx * M, M, 0, 12, 15.4, cut=True, k=.5)                               # motor
        s.disc(sx * M, M, 12, 23, 66.3, cut=True, k=.5)                              # propeller
        s.disc(sx * M, M, -20, 1, 2.8, cut=True, k=.6)
        base = np.degrees(np.arctan2(-1, -sx)) + DIM["bought_parts"]["motor"]["holes"]["degrees_from_wires"]
        for i in range(4):
            a = np.radians(base + 90 * i)
            s.disc(sx * M + 6 * np.cos(a), M + 6 * np.sin(a), -20, 1, 1.15, cut=True, k=.3)
            s.disc(sx * M + 6 * np.cos(a), M + 6 * np.sin(a), -30, -PAD, 2.2, cut=True, k=.3)
        s.disc(sx * 15.25, 15.25, -3, 5, 1.6, cut=True, k=.3)
    for x in (-87.5, -29.5):
        s.disc(x, 11.5, -3, 5, 1.25, cut=True, k=.3)
    for x in (-62.15, -37.85):
        s.disc(x, 6, -6, 1, 1.1, cut=True, k=.3)
    s.disc(23.3, 0, 19, 27, 1.1, cut=True, k=.3)
    s.disc(-8.62, 23.4, 19, 27, 1.1, cut=True, k=.3)
    for z in (9.4, 21.9):
        s.tunnel_x(10.5, z, 36, 44, 1.0)
    s.tunnel_x(6.35, -5.84, 49, 56, 1.0)
    s.block((-9, 19.6, -20), (9, 22.2, 4), r=1, cut=True, k=.4)                      # battery strap
    s.f = np.maximum(s.f, FOOT - s.axes[2].reshape(1, 1, -1))                        # flat feet


def body(s, r=3.0, rail=2.6):
    """The backbone. Only 2 mm fits between battery and boards, so the load goes
    over the front of the battery (shoulders) and behind it (hips) instead."""
    s.limb([(30.5, 0, 6.5), (30.5, 15, 7), (28, 25, -5)], [r + .9, r + .9, r + 1], k=6, flat=2.1)
    s.limb([(-32.6, 0, -9), (-32.6, 15, -9), (-28, 24, -8)], [r - .3, r - .3, r + .6], k=6, flat=3)
    s.limb([(28, 24, -6), (0, 27, -7), (-28, 23, -7)], [rail, rail, rail], k=6, flat=2.4)


def nose(s, r=2.6):
    """Brow holding the camera, chin holding the depth sensor."""
    s.limb([(30, 13, -1), (40, 12, -2), (39, 10.5, 12), (40.5, 10.5, 23)], [r + 1, r, r - .4, r - .4], k=4)
    s.limb([(34, 23.5, -5), (56, 28, -6), (50.8, 6, -5.5)], [r + .4, r, r], k=4)     # round the battery's corner
    s.limb([(50.8, 0, -4.5), (50.8, 7, -4.5)], [r - .3, r - .3], k=3)


def manta(s):
    """One smooth skin flowing from the body into four wings."""
    X, Y, Z = [a.reshape([-1 if i == j else 1 for j in range(3)]) for i, a in enumerate(s.axes)]
    plan = np.full((len(s.axes[0]), len(s.axes[1]), 1), 90.0, np.float32)

    def flow(points, radii, k):
        nonlocal plan
        p, t = np.array(points, float), np.linspace(0, 1, 17)[:, None]
        c = p[0] * (1 - t)**2 + 2 * p[1] * t * (1 - t) + p[2] * t**2
        r = np.interp(t[:, 0], np.linspace(0, 1, len(radii)), radii)
        d = None
        for a, b, ra, rb in zip(c[:-1], c[1:], r[:-1], r[1:]):
            e = b - a
            u = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / (e @ e), 0, 1)
            q = np.sqrt((X - a[0] - u * e[0])**2 + (Y - a[1] - u * e[1])**2) - ra - (rb - ra) * u
            d = q if d is None else np.minimum(d, q)
        h = np.maximum(k - np.abs(plan - d), 0) / k
        plan = np.minimum(plan, d) - h * h * k / 4
    flow([(-88, 0), (-40, 0), (0, 0)], [15.5, 17, 24], 10)
    flow([(0, 0), (30, 0), (50, 0)], [24, 21, 11], 10)
    flow([(14, 10), (40, 48), (M, M)], [17, 9.5, 8, 10], 26)
    flow([(-12, 10), (-46, 42), (-M, M)], [17, 9.5, 8, 10], 26)
    deep = np.maximum(-plan, 0)
    under = 2 + 2.6 * (1 - np.exp(-deep / 5)) * np.clip((Y - 14) / 12, 0, 1)
    s.f = np.minimum(s.f, np.maximum(plan * .9, np.maximum(Z, -under - Z)))
    # Gills: slots that let the propellers' air reach the motor drivers.
    for x in (-14, -5, 4, 13):
        s.limb([(x, 3, -3), (x + 3, 11, 1)], [2.6, 1.6], cut=True, n=2)
    for x in (-78, -69, -24):
        s.limb([(x, 0, -1), (x + 4, 8, -1)], [2.6, 1.6], cut=True, n=2)
    for sx in (1, -1):
        s.limb([(sx * 40, 44, -5), (sx * 62, 62, -10), (sx * 72, 72, FOOT)], [4.4, 4.6, 3.4], k=8)
        s.limb([(sx * 28, 25, -7), (sx * 52, 54, -8), (sx * 79, 79, -6)], [4.8, 4.2, 3.2], k=9, flat=1.8)     # keel
    s.limb([(-20, 24, -2), (-12, 29, 8), (-8.6, 24.8, 22)], [5, 2.4, 2.6], k=8)
    s.limb([(30, 0, -1), (30, 0, 12), (24.5, 0, 22)], [4, 2.8, 2.8], k=8)
    body(s)
    nose(s)


def bone(s):
    """Like a skeleton: hips in the middle, thigh bones as arms, shins as legs."""
    s.limb([(46, 11, -1), (24, 27, -2), (-10, 26, -2), (-32, 15, -1)], [3, 4, 4.4, 3.4], k=6, flat=.8)
    s.limb([(-28, 15, -1), (-60, 17, -1), (-90, 10, -1)], [3.4, 2.8, 3], k=6, flat=.8)
    for x, r in ((-88, 2.6), (-68, 2.2), (-48, 2.2), (-30, 2.6), (20, 2.8), (37, 2.6)):
        y = np.interp(x, [-90, -60, -30, 20, 46], [11, 14, 15, 22, 12])
        s.limb([(x, 0, -1), (x, y, -1)], [r, r + .8], k=5, flat=.6)              # ribs
    s.limb([(15, 15, -1), (0, 7, -1), (-15, 15, -1)], [3, 2.6, 3], k=5, flat=.6)
    for sx in (1, -1):
        s.limb([(sx * 15, 15, -1), (sx * 20, 24, -2)], [4, 4], k=6, flat=.8)
        hip, knee = (sx * 29, 25, -7), (sx * (M - 9), M - 9, -6)
        s.limb([hip, (sx * 53, 49, -10), knee], [7.6, 5.2, 4.6, 4.6, 5], k=9, flat=1.6)
        s.limb([(sx * 73, 73, -9), (sx * 70, 70, -26), (sx * 78, 78, FOOT + 2)], [5, 2.9, 2.7, 3.8], k=8)
    s.limb([(-12, 26, -2), (-13, 30, 10), (-8.6, 25.2, 23)], [4.4, 2.4, 3.4], k=6)
    s.limb([(28, 0, -1), (31, 0, 12), (24.5, 0, 23)], [4, 2.6, 3.4], k=6)
    s.limb([(20, 0, -1), (40, 0, -1)], [2.8, 2.6], k=5, flat=.6)
    body(s)
    nose(s)


def branch(s):
    """Like a tree: thin branches that split and join, each pulling its weight."""
    s.limb([(47, 11, -1), (24, 24, -1), (-10, 25, -1), (-30, 14, -1)], [2.6, 3, 3, 2.8], k=5)
    s.limb([(-28, 14, -1), (-60, 15, -1), (-90, 10, -1)], [2.8, 2.4, 2.6], k=5)
    for a, b in (((-88, 0), (-82, 12)), ((-76, 0), (-62, 13)), ((-76, 0), (-88, 11)), ((-50, 0), (-62, 13)),
                 ((-50, 0), (-32, 13)), ((-24, 0), (-32, 13)), ((-24, 0), (-15, 15)), ((6, 0), (-15, 15)),
                 ((6, 0), (15, 15)), ((30, 0), (15, 15)), ((30, 0), (40, 12)), ((15, 15), (18, 22)), ((-15, 15), (-18, 22))):
        s.limb([(*a, -1), (*b, -1)], [1.9, 2.1], k=4, flat=.75, n=2)
    for sx in (1, -1):
        end = (sx * (M - 7), M - 7, -3)
        far = (44, 13, -1) if sx > 0 else (-40, 15, -1)
        s.limb([far, (sx * 56, 40, -2), end], [3.4, 3, 3.6], k=5, flat=1.3)              # outer branch
        s.limb([(sx * 5, 25, -1), (sx * 34, 58, -2), end], [3.6, 3, 3.6], k=5, flat=1.3)   # inner branch
        root = (sx * 28, 25, -20)
        s.limb([(sx * 28, 24, 0), (sx * 28, 25, -12), root], [4.6, 4.2, 4], k=6, flat=1.2)
        s.limb([root, (sx * 50, 52, -24), (sx * (M - 10), M - 10, -6)], [4, 3, 3.4], k=6, flat=1.2)     # root below
        s.limb([(sx * 47, 32, -2), (sx * 44, 44, -10), (sx * 42, 43, -19)], [2.4, 2, 2.4], k=5)
        s.limb([(sx * 30, 47, -2), (sx * 38, 46, -10), (sx * 42, 43, -19)], [2.4, 2, 2.4], k=5)
        s.limb([(sx * 58, 57, -17), (sx * 72, 70, -24), (sx * 74, 74, FOOT + 1)], [3, 2.6, 3], k=6)
        s.limb([(sx * 79, 79, -7), (sx * 80, 80, -24), (sx * 74, 74, FOOT + 3)], [3, 2.3, 2.6], k=6)
    s.limb([(-22, 21, -1), (-20, 29, 10), (-8.6, 25, 23)], [2.6, 2, 2.6], k=5)
    s.limb([(6, 25, -1), (4, 30, 10), (-8.6, 25, 23)], [2.6, 2, 2.6], k=5)
    s.limb([(32, 9, -1), (31, 3, 10), (24.5, 0, 23)], [2.6, 2, 2.6], k=5)
    body(s, 2.8, 2.3)
    nose(s, 2.4)


def dragonfly(s):
    """Wings like a dragonfly: the propeller guards are part of the frame."""
    s.limb([(46, 11, -1), (24, 25, -1), (-10, 25, -1), (-32, 14, -1)], [2.8, 3.4, 3.6, 3], k=6, flat=.9)
    s.limb([(-28, 14, -1), (-60, 15, -1), (-90, 10, -1)], [3, 2.5, 2.8], k=6, flat=.9)
    for x in (-88, -75, -61, -45, -30, 20, 37):
        y = np.interp(x, [-90, -60, -30, 20, 46], [11, 14, 14, 20, 12])
        s.limb([(x, 0, -1), (x, y, -1)], [2.1, 2.6], k=5, flat=.7)
    s.limb([(15, 15, -1), (0, 7, -1), (-15, 15, -1)], [2.6, 2.2, 2.6], k=5, flat=.7)
    s.limb([(20, 0, -1), (40, 0, -1)], [2.4, 2.4], k=5, flat=.7)
    for sx in (1, -1):
        s.limb([(sx * 15, 15, -1), (sx * 19, 22, -1)], [3.4, 3.4], k=6)
        s.ring(sx * M, M, 16, 67.6, 1.25, 5.5)

        def rim(deg, z=11.5):
            a = np.radians(deg)
            return (sx * (M + 67.6 * np.cos(a)), M + 67.6 * np.sin(a), z)

        def mid(deg, r, z):
            a = np.radians(deg)
            return (sx * (M + r * np.cos(a)), M + r * np.sin(a), z)
        s.limb([(sx * 29, 25, -7), (sx * 53, 52, -8), (sx * (M - 9), M - 9, -5)], [5.2, 4, 3.6, 3.6], k=8, flat=1.7)   # main vein
        for a, bend in ((-28, -14), (45, 0), (118, 14)):
            s.limb([(sx * M, M, -3), mid(a + bend, 38, -7), rim(a)], [4.2, 2.1, 1.9], k=6)
        for a, start in ((-100, .45), (190, .45)):
            p = (sx * (19 + start * (M - 25)), 21 + start * (M - 27), -4)
            q = rim(a)
            s.limb([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, -5), q], [3.2, 2, 1.9], k=6)
        s.limb([(sx * 80, 80, -4), (sx * 76, 76, -24), (sx * 80, 80, FOOT + 2)], [4.2, 2.3, 3], k=6)
    s.limb([(-12, 25, -1), (-13, 30, 10), (-8.6, 25, 23)], [3.8, 2.2, 3], k=6)
    s.limb([(29, 0, -1), (31, 0, 12), (24.5, 0, 23)], [3.6, 2.4, 3], k=6)
    body(s, 2.9, 2.4)
    nose(s)


CONCEPTS = {"manta": manta, "bone": bone, "branch": branch, "dragonfly": dragonfly}


def build(name, step=1.0):
    s = Shape(step)
    CONCEPTS[name](s)
    mounts(s)
    clear(s)
    # Drop loose crumbs left by the cuts.
    lab, n = ndimage.label(s.f < 0)
    size = np.bincount(lab.ravel())
    for i in range(1, n + 1):
        if size[i] < 60:
            s.f[lab == i] = 1
    return s


if __name__ == "__main__":
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[1:] or CONCEPTS:
        t = time.time()
        f, axes = build(name).full()
        lab, n = ndimage.label(f < 0)
        sizes = np.bincount(lab.ravel())[1:]
        v, tri = mesh(f, axes)
        p = v[tri]
        vol = np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6000
        write_stl(os.path.join(out, name + ".stl"), v, tri)
        print("%-10s pieces %d %s  volume %.1f cm3  %.0f g solid PETG  %d triangles  %.1f s" % (
            name, n, sorted(sizes)[::-1][:5], vol, vol * 1.27, len(tri), time.time() - t), flush=True)
