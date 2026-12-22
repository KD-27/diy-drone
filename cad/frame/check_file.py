"""Check the finished frame.stl itself: screw holes, flat seats and free space.

    python cad/frame/check_file.py
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "concepts")]
from frame import DIM, FREE, INSERT_M2, INSERT_M25, INSERT_M3, M  # noqa: E402
from shapes import LOW  # noqa: E402

raw = np.fromfile(os.path.join(HERE, "frame.stl"), np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
tri = raw["p"].astype(float)
mid = tri.mean(1)
nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
ok = True


def check(text, good):
    global ok
    ok &= bool(good)
    print(("PASS  " if good else "FAIL  ") + text)


def bore(axis, centre, lo, hi, want):
    """Average width of a round hole, from the triangles that face its centre line."""
    o = [i for i in range(3) if i != axis]
    d = mid[:, o] - centre
    r = np.hypot(*d.T)
    inward = (nrm[:, o] * d).sum(1) / np.maximum(r, 1e-9) < -.8
    use = inward & (r < want / 2 + .8) & (mid[:, axis] > lo) & (mid[:, axis] < hi)
    return 2 * r[use].mean() if use.sum() > 8 else 0


def seat(axis, centre, r0, r1, near, way):
    """Height and unevenness of the flat face a part sits on."""
    o = [i for i in range(3) if i != axis]
    r = np.hypot(*(mid[:, o] - centre).T)
    use = (r > r0) & (r < r1) & (np.abs(mid[:, axis] - near) < 1) & (way * nrm[:, axis] > .95)
    return (mid[use, axis].mean(), np.ptp(mid[use, axis])) if use.any() else (99, 99)


turn = DIM["bought_parts"]["motor"]["holes"]["degrees_from_wires"]
holes, seats = [], []
for sx in (1, -1):
    for sy in (1, -1):
        base = np.degrees(np.arctan2(-1, -sx)) + turn
        for i in range(4):
            a = np.radians(base + 90 * i)
            holes.append(("motor", FREE + .1, bore(2, (sx * M + 6 * np.cos(a), sy * (M + 6 * np.sin(a))), -3.3, -.7, FREE + .1)))
        seats.append(("motor", 0, *seat(2, (sx * M, sy * M), 3.6, 8.4, 0, 1)))
        holes.append(("board stack", INSERT_M3, bore(2, (sx * 15.25, sy * 15.25), 0, 2.3, INSERT_M3)))
        seats.append(("board stack", 3, *seat(2, (sx * 15.25, sy * 15.25), 2.4, 3.4, 3, 1)))
for sy in (1, -1):
    for x in (-87.5, -29.5):
        holes.append(("board C", INSERT_M25, bore(2, (x, sy * 11.5), .2, 3.2, INSERT_M25)))
        seats.append(("board C", 4, *seat(2, (x, sy * 11.5), 2.1, 2.8, 4, 1)))
    for x in (-62.15, -37.85):
        holes.append(("position sensor", FREE, bore(2, (x, sy * 6), -4.5, -1.5, FREE)))
    for z in (9.36, 21.86):
        holes.append(("camera", FREE, bore(0, (sy * 10.5, z), 38, 42.2, FREE)))
    holes.append(("depth sensor", FREE, bore(0, (sy * 6.35, -5.84), 49, 54, FREE)))
for x, y in ((23.3, 0), (-8.62, 23.4), (-8.62, -23.4)):
    holes.append(("laser scanner", INSERT_M2, bore(2, (x, y), 22.4, 25.4, INSERT_M2)))
    seats.append(("laser scanner", 26, *seat(2, (x, y), 2, 3, 26, 1)))
for name in dict.fromkeys(h[0] for h in holes):
    q = [h for h in holes if h[0] == name]
    check("%-15s %2d holes %.2f to %.2f mm, wanted %.1f" % (name, len(q), min(h[2] for h in q), max(h[2] for h in q), q[0][1]),
          all(abs(h[2] - h[1]) < .2 for h in q))
for name in dict.fromkeys(h[0] for h in seats):
    q = [h for h in seats if h[0] == name]
    check("%-15s seats within %.2f mm of the right height, flat within %.2f mm" % (
        name, max(abs(h[2] - h[1]) for h in q), max(h[3] for h in q)), all(abs(h[2] - h[1]) < .2 and h[3] < .4 for h in q))

with open(os.path.join(HERE, "..", "concepts", "out", "part_points.json")) as f:
    parts = json.load(f)
# Depth inside the frame, from the exact form the file was made from.
fine = np.load(os.path.join(HERE, "..", "concepts", "out", "fine.npz"))
form, h = fine["f"].astype(np.float32), float(fine["h"])


def depth(p):
    p = np.asarray(p, float)
    q = ((np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], 1) - LOW) / h).T
    return -map_coordinates(form, q, order=1, mode="nearest")


off = np.abs(depth(mid))
check("file matches the exact form: 99%% of it within %.2f mm" % np.percentile(off, 99), np.percentile(off, 99) < .15)
worst = max((float(depth(p).max()), n) for n, p in parts.items())
check("deepest any part presses into the frame: %.2f mm (%s)" % worst, worst[0] < .15)
g = np.array(np.meshgrid(np.arange(-9, 9.1, .5), np.arange(19.6, 22.7, .5), np.arange(-36, 8.1, .5))).reshape(3, -1).T
check("battery strap has a free 18 x 3 mm gap on both sides", depth(g).max() < 0)
drop = np.array(np.meshgrid(np.arange(-28.5, 46.6, 1), np.arange(0, 18.6, 1), np.arange(-42, -2, 1))).reshape(3, -1).T
check("battery slides in from below without touching", depth(drop).max() < 0)
print("ALL PASS" if ok else "SOMETHING FAILED")
