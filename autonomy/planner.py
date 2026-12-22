"""Where to go next, and how to get there without touching anything."""
import cv2
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from mapping import CELL, SIZE, cells, middle

BODY = .20                                 # m, centre to the far edge of a guard
KEEP = BODY + .08                          # never plan closer than this
LIKE = .60                                 # prefers to stay this far away


class Costs:
    """The cost of flying from here to every square we know is free."""

    def __init__(self, m, here):
        c = cells(here)
        ys, xs = np.nonzero(m.free | m.wall)
        self.x0, self.y0 = max(0, min(xs.min(), c[0]) - 2), max(0, min(ys.min(), c[1]) - 2)
        x1, y1 = min(SIZE, max(xs.max(), c[0]) + 3), min(SIZE, max(ys.max(), c[1]) + 3)
        win = np.s_[self.y0:y1, self.x0:x1]
        room, free = m.room[win], m.free[win] & ~m.block[win]
        h, w = room.shape
        Y, X = np.mgrid[:h, :w]
        near = np.hypot(X - (c[0] - self.x0), Y - (c[1] - self.y0)) * CELL < .45
        ok = free & (room > KEEP)
        cost = 1 + 8 * np.clip((LIKE - room) / (LIKE - KEEP), 0, 1) ** 2
        tight = near & ~ok & ~m.block[win]                   # allowed only to get away from where we are
        cost = np.where(tight, 40., cost)
        ok = ok | tight
        ok[c[1] - self.y0, c[0] - self.x0] = True
        idx = np.arange(h * w).reshape(h, w)
        I, J, V = [], [], []
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = np.s_[0:h - dy, max(0, -dx):w - max(0, dx)]
            b = np.s_[dy:h, max(0, dx):w - max(0, -dx)]
            both = ok[a] & ok[b]
            v = (np.hypot(dx, dy) * CELL * (cost[a] + cost[b]) / 2)[both]
            I += [idx[a][both], idx[b][both]]
            J += [idx[b][both], idx[a][both]]
            V += [v, v]
        g = csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(h * w, h * w))
        d, self.back = dijkstra(g, indices=idx[c[1] - self.y0, c[0] - self.x0], return_predecessors=True)
        self.cost = np.full((SIZE, SIZE), np.inf)
        self.cost[win] = d.reshape(h, w)
        self.w = w

    def path(self, goal_cell):
        k = (goal_cell[1] - self.y0) * self.w + goal_cell[0] - self.x0
        out = []
        while k >= 0:
            out.append((k % self.w + self.x0, k // self.w + self.y0))
            k = self.back[k]
        return middle(np.array(out[::-1]))


def frontier(m, costs, dull, at_least=9):
    """The cheapest place from which to look past the edge of what is known. None when everything is explored.
    `dull` marks edges we already stood at without learning more."""
    unknown = ~(m.free | m.wall)
    edge = m.free & ~m.block & (cv2.dilate(unknown.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (m.room > .12) & ~dull
    n, lab, stat, _ = cv2.connectedComponentsWithStats(edge.astype(np.uint8), connectivity=8)
    best = (np.inf, None, None)
    for k in range(1, n):
        if stat[k, cv2.CC_STAT_AREA] < at_least:
            continue
        x, y, w, h = stat[k, :4]
        r = 11                             # stand up to 55 cm away from the edge
        win = np.s_[max(0, y - r):y + h + r, max(0, x - r):x + w + r]
        d = cv2.distanceTransform((lab[win] != k).astype(np.uint8), cv2.DIST_L2, 5)
        c = np.where(d <= r, costs.cost[win], np.inf)
        j = np.unravel_index(np.argmin(c), c.shape)
        score = c[j] - .02 * stat[k, cv2.CC_STAT_AREA]
        if np.isfinite(c[j]) and score < best[0]:
            ys, xs = np.nonzero(lab == k)
            g = (j[1] + max(0, x - r), j[0] + max(0, y - r))
            i = np.argmin(np.hypot(xs - g[0], ys - g[1]))
            best = (score, g, middle((xs[i], ys[i])))
    return best[1:]


def normals(m):
    """For every wall square, the direction it faces."""
    v = cv2.GaussianBlur(m.wall.astype(np.float32) - m.free.astype(np.float32), (0, 0), 2)
    gy, gx = np.gradient(v)
    n = np.stack([-gx, -gy], -1)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)


def clear_line(m, a, b, keep=0.):
    n = max(2, int(np.hypot(*(np.asarray(b) - a)) / (CELL * .7)))
    c = cells(np.linspace(a, b, n))
    return bool((m.room[c[:, 1], c[:, 0]] > keep).all())


class Looked:
    """Remembers which parts of the walls the camera has seen well enough to have noticed the marker."""

    def __init__(self, reach=2.3):
        self.seen = np.zeros((SIZE, SIZE), bool)
        self.reach = reach

    def update(self, m, x, y, yaw):
        ys, xs = np.nonzero(m.wall & ~self.seen)
        if not len(xs):
            return
        p = middle(np.column_stack([xs, ys])) - (x, y)
        r = np.linalg.norm(p, axis=1)
        side = np.arctan2(p[:, 1], p[:, 0]) - yaw
        side = np.abs((side + np.pi) % (2 * np.pi) - np.pi)
        k = (r > .5) & (r < self.reach) & (side < np.radians(21))
        xs, ys, p, r = xs[k], ys[k], p[k], r[k]
        n = normals(m)[ys, xs]
        k = -(n * p).sum(1) / r > .5       # not from a sharp angle
        for i, j, q in zip(xs[k], ys[k], p[k]):
            L = np.linalg.norm(q)
            t = np.arange(.2, L - .12, CELL)[:, None] / L * q + (x, y)
            c = cells(t)
            if not m.wall[c[:, 1], c[:, 0]].any():
                self.seen[max(0, j - 1):j + 2, max(0, i - 1):i + 2] = True

    def next(self, m, costs):
        """The cheapest place to stand to see an unseen piece of wall, and which way to face."""
        todo = m.wall & ~self.seen
        n, lab, stat, _ = cv2.connectedComponentsWithStats(todo.astype(np.uint8), connectivity=8)
        big = np.isin(lab, 1 + np.nonzero(stat[1:, cv2.CC_STAT_AREA] >= 4)[0])
        ys, xs = np.nonzero(big)
        if not len(xs):
            return None
        N = normals(m)[ys, xs]
        P = middle(np.column_stack([xs, ys]))
        best = (np.inf, None, None, None)
        for r in (1.3, 1.6, 1., .75):
            s = cells(P + N * r)
            ok = ((s >= 0) & (s < SIZE)).all(1)
            c = np.where(ok, costs.cost[np.clip(s[:, 1], 0, SIZE - 1), np.clip(s[:, 0], 0, SIZE - 1)], np.inf)
            for i in np.argsort(c)[:12]:
                if np.isfinite(c[i]) and c[i] < best[0] and clear_line(m, P[i] + N[i] * r, P[i] + N[i] * .15):
                    best = (c[i], tuple(s[i]), P[i], (ys[i], xs[i]))
                    break
            if best[1]:
                break
        return best[1:] if best[1] else None

    def give_up(self, at, r=4):
        y, x = at
        self.seen[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1] = True
