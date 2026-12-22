"""The map: a grid of 5 cm squares built from the laser scanner, with a second layer for things only the depth sensor sees."""
import cv2
import numpy as np

CELL = .05
SIZE = 400                                 # 20 x 20 m, start in the middle
ORIGIN = np.array([-10., -10.])
SCANNER = np.array([0, 0, .0505])          # where the sensors sit on the drone (m)
DEPTH = np.array([.058, 0, -.016])


def cells(xy):
    return np.floor((np.asarray(xy) - ORIGIN) / CELL).astype(int)


def middle(c):
    return (np.asarray(c) + .5) * CELL + ORIGIN


def turn(roll, pitch, yaw):
    """Rotation from drone to room. Works on arrays. x forward, y left, z up; pitch up is negative turning about y."""
    cr, sr, cp, sp, cy, sy = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw)
    return np.moveaxis(np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], [-sp, cp * sr, cp * cr]]), (0, 1), (-2, -1))


class Map:
    def __init__(self):
        self.odds = np.zeros((SIZE, SIZE), np.float32)       # > 0: probably something there
        self.low = np.zeros((SIZE, SIZE), np.float32)        # hits from the forward depth sensor
        self.fix = np.zeros(3)                               # x, y, heading correction to ArduPilot's own position
        self.n = 0
        self._fields()

    def _fields(self):
        self.wall = self.odds > .8
        self.free = self.odds < -.6
        self.block = self.wall | (self.low > 1.9)
        self.to_wall = cv2.distanceTransform((~self.wall).astype(np.uint8), cv2.DIST_L2, 5) * CELL
        self.room = cv2.distanceTransform((~self.block).astype(np.uint8), cv2.DIST_L2, 5) * CELL

    def corrected(self, x, y, yaw):
        c, s = np.cos(self.fix[2]), np.sin(self.fix[2])
        return c * x - s * y + self.fix[0], s * x + c * y + self.fix[1], yaw + self.fix[2]

    def level(self, scan, poses):
        """Undo the drone's own movement and tilt during one turn of the scanner. Returns points in ArduPilot's frame."""
        t = np.array([p[0] for p in poses])
        P = np.array([p[1:] for p in poses])
        P[:, 5] = np.unwrap(P[:, 5])
        T = np.array([s[0] for s in scan])
        q = np.column_stack([np.interp(T, t, P[:, k]) for k in range(6)])
        a, r = np.array([s[1] for s in scan]), np.array([s[2] for s in scan])
        body = np.stack([r * np.cos(a), r * np.sin(a), 0 * r], -1) + SCANNER
        R = turn(q[:, 3], q[:, 4], q[:, 5])
        w = np.einsum("nij,nkj->nki", R, body) + q[:, None, :3]
        o = np.einsum("nij,j->ni", R, SCANNER) + q[:, :3]
        good = np.isfinite(r) & (w[..., 2] > .25) & (w[..., 2] < 2.2)       # not the floor or the ceiling
        return w[..., :2][good], np.repeat(o[:, None, :2], r.shape[1], 1)[good]

    def match(self, pts):
        """Slide and turn the new scan until it fits the map. Returns how much of it fits."""
        p = pts[:: max(1, len(pts) // 220)]
        fix = self.fix.copy()
        c0 = p.mean(0)
        for limit in (.3, .3, .2, .2, .12, .12, .12):
            c, s = np.cos(fix[2]), np.sin(fix[2])
            w = p @ np.array([[c, s], [-s, c]]) + fix[:2]
            g = (w - ORIGIN) / CELL - .5
            i = np.clip(g.astype(int), 1, SIZE - 3)
            f = np.clip(g - i, 0, 1)
            D = self.to_wall
            a, b, e, h = D[i[:, 1], i[:, 0]], D[i[:, 1], i[:, 0] + 1], D[i[:, 1] + 1, i[:, 0]], D[i[:, 1] + 1, i[:, 0] + 1]
            d = (a * (1 - f[:, 0]) + b * f[:, 0]) * (1 - f[:, 1]) + (e * (1 - f[:, 0]) + h * f[:, 0]) * f[:, 1]
            gx = ((b - a) * (1 - f[:, 1]) + (h - e) * f[:, 1]) / CELL
            gy = ((e - a) * (1 - f[:, 0]) + (h - b) * f[:, 0]) / CELL
            ok = d < limit
            if ok.sum() < 40:
                return 0.
            r = p - 0
            dx, dy = -s * r[:, 0] - c * r[:, 1], c * r[:, 0] - s * r[:, 1]
            J = np.column_stack([gx, gy, gx * dx + gy * dy])[ok]
            H = J.T @ J + np.diag([4., 4., 4.])              # small pull towards staying put
            fix = fix - np.linalg.solve(H, J.T @ d[ok])
        step = fix - self.fix
        here = np.hypot(*((np.array(self.corrected(*c0, 0))[:2]) - (np.array([[np.cos(fix[2]), -np.sin(fix[2])], [np.sin(fix[2]), np.cos(fix[2])]]) @ c0 + fix[:2])))
        share = (d < .1).mean()
        if share > .55 and here < .3 and abs(step[2]) < .12:
            self.fix = self.fix + .6 * step
        return share

    def add(self, pts, eyes):
        """Mark squares the light passed through as free and the ones it hit as full."""
        c, s = np.cos(self.fix[2]), np.sin(self.fix[2])
        M = np.array([[c, s], [-s, c]])
        p, e = pts @ M + self.fix[:2], eyes @ M + self.fix[:2]
        d = p - e
        r = np.linalg.norm(d, axis=1)
        k = np.arange(0, 8, CELL)
        u = d / r[:, None]
        q = cells(e[:, None] + u[:, None] * k[None, :, None])[k[None] < (r - .08)[:, None]]
        hit = cells(p[r < 8])
        look = np.zeros((SIZE, SIZE), bool)
        q = q[((q >= 0) & (q < SIZE)).all(1)]
        look[q[:, 1], q[:, 0]] = True
        full = np.zeros((SIZE, SIZE), bool)
        hit = hit[((hit >= 0) & (hit < SIZE)).all(1)]
        full[hit[:, 1], hit[:, 0]] = True
        self.odds[look & ~full] -= .35
        self.odds[full] += .85
        np.clip(self.odds, -4, 5, self.odds)
        self.n += 1

    def scan(self, scan, poses):
        pts, eyes = self.level(scan, poses)
        share = self.match(pts) if self.n > 3 else 1.
        if share > .4:
            self.add(pts, eyes)
        self._fields()
        return share

    def depth(self, dist, zones, pose, z_low=.14, z_high=1.38):
        """Tables, boxes and lamps: above or below the scanner's flat view."""
        x, y, z, roll, pitch, yaw = pose
        x, y, yaw = self.corrected(x, y, yaw)
        ok = np.isfinite(dist) & (dist < 2.5) & (dist > .1)
        w = (zones[ok] * dist[ok, None] + DEPTH) @ turn(roll, pitch, yaw).T + (x, y, z)
        w = w[(w[:, 2] > z_low) & (w[:, 2] < z_high)]
        c = np.unique(cells(w[:, :2]), axis=0)
        c = c[((c >= 0) & (c < SIZE)).all(1)]
        self.low[c[:, 1], c[:, 0]] = np.minimum(self.low[c[:, 1], c[:, 0]] + 1, 5)
