"""Random test rooms. The same number always gives the same room.

    python sim/rooms.py 1 2 3      draws rooms 1, 2 and 3 from above
"""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TAG, TAG_ID = .16, 7                       # printed marker: AprilTag 36h11 number 7, 16 cm black square, fits A4
CELL = .05


def marker_png():
    p = os.path.join(HERE, "marker.png")
    if not os.path.exists(p):
        d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        cv2.imwrite(p, cv2.copyMakeBorder(cv2.aruco.generateImageMarker(d, TAG_ID, 640), 80, 80, 80, 80, cv2.BORDER_CONSTANT, value=255))
    return p


class Room:
    """boxes: (name, centre, half sizes, colour). The drone always starts at 0, 0 facing along x."""

    def __init__(self, number):
        for attempt in range(200):
            self.rng = np.random.default_rng([number, attempt])
            if self._try():
                self.number = number
                return
        raise RuntimeError("no solvable room")

    def _try(self):
        g = self.rng
        W, H, D = g.uniform(5, 8), 2.4, g.uniform(4, 6.5)
        x0, y0 = -g.uniform(.9, W - .9), -g.uniform(.9, D - .9)
        self.box, self.lim = [], (x0, y0, x0 + W, y0 + D)
        wall, t = (.86, .84, .8, 1), .05

        def add(name, x, y, z, a, b, c, col=wall):
            self.box.append((name, (x, y, z), (a, b, c), col))
        add("wall w", x0 - t, y0 + D / 2, H / 2, t, D / 2 + 2 * t, H / 2), add("wall e", x0 + W + t, y0 + D / 2, H / 2, t, D / 2 + 2 * t, H / 2)
        add("wall s", x0 + W / 2, y0 - t, H / 2, W / 2, t, H / 2), add("wall n", x0 + W / 2, y0 + D + t, H / 2, W / 2, t, H / 2)
        # one dividing wall with a doorway
        door, at = g.uniform(.95, 1.15), g.uniform(.38, .62) * W
        k = g.uniform(.6, D - .6 - door)
        for n, a, b in (("divider 1", 0, k), ("divider 2", k + door, D)):
            add(n, x0 + at, y0 + (a + b) / 2, H / 2, t, (b - a) / 2, H / 2)
        # furniture: tall things the scanner sees, and low or hanging things only the forward sensor sees
        for i in range(int(g.integers(4, 7))):
            kind = ["cabinet", "pillar", "table", "low box", "hanging lamp"][i if i < 3 else int(g.integers(0, 5))]
            x, y = x0 + g.uniform(.3, W - .3), y0 + g.uniform(.3, D - .3)
            if np.hypot(x, y) < 1.3:
                continue
            a, b = g.uniform(.2, .45, 2)
            n = "%s %d" % (kind, i)
            if kind == "cabinet":
                add(n, x, y, .9, a, b, .9, (.45, .55, .55, 1))
            elif kind == "pillar":
                add(n, x, y, H / 2, .12, .12, H / 2, (.7, .6, .5, 1))
            elif kind == "table":
                a, b = a + .15, b + .1
                add(n, x, y, .74, a, b, .02, (.62, .45, .3, 1))
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        add(n + " leg%d%d" % (sx, sy), x + sx * (a - .03), y + sy * (b - .03), .36, .02, .02, .36, (.4, .3, .2, 1))
            elif kind == "low box":
                h = g.uniform(.15, .3)
                add(n, x, y, h, a, b, h, (.75, .55, .3, 1))
            else:
                add(n, x, y, 1.75, .15, .15, .65, (.9, .75, .35, 1))
        return self._place_marker()

    def truth(self, low=.12, high=1.35):
        """Grid of everything between two heights: what the drone must keep clear of."""
        x0, y0, x1, y1 = self.lim
        o = np.array([x0 - .5, y0 - .5])
        grid = np.zeros((int((y1 - y0 + 1) / CELL), int((x1 - x0 + 1) / CELL)), np.uint8)
        for _, (x, y, z), (a, b, c), _ in self.box:
            if z - c < high and z + c > low:
                i, j = np.floor((np.array([x - a, y - b]) - o) / CELL + .5).astype(int), np.ceil((np.array([x + a, y + b]) - o) / CELL - .5).astype(int)
                grid[max(i[1], 0):max(j[1], i[1] + 1), max(i[0], 0):max(j[0], i[0] + 1)] = 1
        return grid, o

    def _place_marker(self):
        g = self.rng
        grid, o = self.truth()
        away = cv2.distanceTransform(1 - grid, cv2.DIST_L2, 5) * CELL
        n, lab = cv2.connectedComponents((away > .40).astype(np.uint8), connectivity=4)      # 40 cm from the centre: a 80 cm gap
        c = ((0 - o) / CELL).astype(int)
        me = lab[c[1], c[0]]
        if me == 0:
            return False
        x0, y0, x1, y1 = self.lim
        # both sides of the dividing wall must be reachable
        mid = self.box[4][1][0]
        ys, xs = np.nonzero(lab == me)
        X = xs * CELL + o[0]
        if (X < mid - .4).sum() * CELL ** 2 < 2 or (X > mid + .4).sum() * CELL ** 2 < 2:
            return False
        far = -1 if mid > 0 else 1         # the marker hangs in the other room
        for _ in range(60):
            side = int(g.integers(0, 3))
            z = g.uniform(.85, 1.2)
            if side == 0:
                x, y, n = (x1 if mid > 0 else x0), g.uniform(y0 + .4, y1 - .4), (-1 if mid > 0 else 1, 0)
            else:
                x, y, n = (g.uniform(mid + .5, x1 - .4) if mid > 0 else g.uniform(x0 + .4, mid - .5)), (y0 if side == 1 else y1), (0, 1 if side == 1 else -1)
            ok = True
            for r in (.6, .9, 1.2):        # clear view, and a place to look from
                c = ((np.array([x + n[0] * r, y + n[1] * r]) - o) / CELL).astype(int)
                ok &= bool(0 <= c[1] < lab.shape[0] and 0 <= c[0] < lab.shape[1] and lab[c[1], c[0]] == me)
            hidden = any(abs((x + n[0] * .15) - b[1][0]) < b[2][0] + .14 and abs((y + n[1] * .15) - b[1][1]) < b[2][1] + .14 for b in self.box[4:])
            if ok and not hidden and np.hypot(x, y) > 2:
                self.tag, self.tag_n = np.array([x + n[0] * .006, y + n[1] * .006, z]), n
                return True
        return False

    def xml(self):
        s = '<geom name="floor" type="plane" size="12 12 .1" material="floor"/>'
        for n, p, h, c in self.box:
            s += '<geom name="%s" type="box" pos="%.4f %.4f %.4f" size="%.4f %.4f %.4f" rgba="%g %g %g %g"/>' % (n, *p, *h, *c)
        n = self.tag_n
        s += '<geom name="marker" type="plane" pos="%.4f %.4f %.4f" size="%.4f %.4f .01" xyaxes="%g %g 0 0 0 1" material="marker" contype="0" conaffinity="0" group="1"/>' % (*self.tag, TAG * .625, TAG * .625, -n[1], n[0])
        return s


def picture(room, scale=90):
    """The room from above, for reports."""
    x0, y0, x1, y1 = room.lim
    im = np.full((int((y1 - y0 + .4) * scale), int((x1 - x0 + .4) * scale), 3), 248, np.uint8)
    q = lambda x, y: (int((x - x0 + .2) * scale), int((y1 + .2 - y) * scale))
    for n, p, h, c in room.box:
        if "leg" not in n:
            cv2.rectangle(im, q(p[0] - h[0], p[1] + h[1]), q(p[0] + h[0], p[1] - h[1]), tuple(int(v * 255 * (.55 if "w" in n[:1] or "div" in n else 1)) for v in c[2::-1]), -1)
    cv2.circle(im, q(0, 0), 9, (60, 140, 40), -1)
    t, n = room.tag, room.tag_n
    cv2.line(im, q(t[0] - n[1] * .12, t[1] - n[0] * .12), q(t[0] + n[1] * .12, t[1] + n[0] * .12), (40, 40, 220), 7)
    return im, q


if __name__ == "__main__":
    import sys
    for n in map(int, sys.argv[1:] or ["1"]):
        cv2.imwrite("room_%d.png" % n, picture(Room(n))[0])
