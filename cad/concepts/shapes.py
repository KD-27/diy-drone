"""Small toolkit for organic shapes: forms that melt into each other.

A shape is a 3D grid of distances to its surface (negative inside). Only the
left half (y >= 0) is stored, because the drone is the same on both sides.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

STEP = 1.0                                   # grid spacing in mm
LOW, HIGH = (-164, 0, -44), (164, 164, 34)   # x, y, z limits of the grid
REACH = 14.0                                 # how far a form can blend


class Shape:
    low, high = LOW, HIGH

    def __init__(self, step=STEP):
        self.h = step
        self.axes = [np.arange(a, b + step / 2, step, dtype=np.float32) for a, b in zip(self.low, self.high)]
        self.f = np.full([len(a) for a in self.axes], 20.0, np.float32)

    def _window(self, lo, hi, reach=REACH):
        s, g = [], []
        for i, (a, l, u) in enumerate(zip(self.axes, lo, hi)):
            n0, n1 = np.searchsorted(a, l - reach), np.searchsorted(a, u + reach)
            s.append(slice(n0, max(n1, n0)))
            g.append(a[s[-1]].reshape([-1 if j == i else 1 for j in range(3)]))
        return tuple(s), g

    def add(self, lo, hi, dist, k=6.0):
        """Melt a form into the shape; k is how softly it blends."""
        s, g = self._window(lo, hi)
        if 0 in self.f[s].shape:
            return
        a, b = self.f[s], dist(*g).astype(np.float32)
        h = np.maximum(k - np.abs(a - b), 0) / k
        self.f[s] = np.minimum(a, b) - h * h * k / 4

    def cut(self, lo, hi, dist, k=1.0):
        s, g = self._window(lo, hi, 4)
        if 0 in self.f[s].shape:
            return
        a, b = self.f[s], -dist(*g).astype(np.float32)
        h = np.maximum(k - np.abs(a - b), 0) / k
        self.f[s] = np.maximum(a, b) + h * h * k / 4

    # --- forms -----------------------------------------------------------
    def limb(self, points, radii, k=6.0, flat=1.0, n=10, cut=False, ease=False):
        """A smooth limb through 2 to 4 control points, with changing thickness.

        flat < 1 makes it lower than it is wide, > 1 taller than it is wide.
        """
        p = np.array(points, float)
        t = np.linspace(0, 1, n + 1)
        while len(p.shape) == 2 or p.shape[0] > 1:          # De Casteljau
            q = p if p.ndim == 3 else np.repeat(p[:, None, :], n + 1, 1)
            p = q[:-1] * (1 - t)[None, :, None] + q[1:] * t[None, :, None]
            if p.shape[0] == 1:
                break
        c = p[0]
        knots = np.linspace(0, 1, len(radii))
        r = PchipInterpolator(knots, radii)(t) if ease and len(radii) > 2 else np.interp(t, knots, radii)
        rm = r.max() * max(1, flat)

        def dist(x, y, z):
            best = None
            for a, b, ra, rb in zip(c[:-1], c[1:], r[:-1], r[1:]):
                d = b - a
                dz = d[2] / flat
                px, py, pz = x - a[0], y - a[1], (z - a[2]) / flat
                u = np.clip((px * d[0] + py * d[1] + pz * dz) / (d[0]**2 + d[1]**2 + dz**2 + 1e-9), 0, 1)
                e = np.sqrt((px - u * d[0])**2 + (py - u * d[1])**2 + (pz - u * dz)**2) - (ra + (rb - ra) * u)
                best = e if best is None else np.minimum(best, e)
            return best * min(1, flat)
        lo, hi = c.min(0) - rm, c.max(0) + rm
        (self.cut if cut else self.add)(lo, hi, dist, k)

    def disc(self, x, y, z0, z1, r, k=3.0, cut=False, hole=0):
        def dist(X, Y, Z):
            q = np.sqrt((X - x)**2 + (Y - y)**2) - r
            w = np.maximum(z0 - Z, Z - z1)
            d = np.maximum(q, w)
            return np.maximum(d, hole - r - q) if hole else d
        (self.cut if cut else self.add)((x - r, y - r, z0), (x + r, y + r, z1), dist, k)

    def tunnel_x(self, y, z, x0, x1, r, k=0.6):
        self.cut((x0, y - r, z - r), (x1, y + r, z + r),
                 lambda X, Y, Z: np.maximum(np.sqrt((Y - y)**2 + (Z - z)**2) - r, np.maximum(x0 - X, X - x1)), k)

    def block(self, lo, hi, r=1.0, k=3.0, cut=False):
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        e = [(b - a) / 2 - r for a, b in zip(lo, hi)]

        def dist(X, Y, Z):
            q = [np.abs(P - m) - s for P, m, s in zip((X, Y, Z), c, e)]
            out = np.sqrt(sum(np.maximum(v, 0)**2 for v in q))
            return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
        (self.cut if cut else self.add)(lo, hi, dist, k)

    def ring(self, x, y, z, radius, wide, tall, k=3.0):
        self.add((x - radius - wide, y - radius - wide, z - tall), (x + radius + wide, y + radius + wide, z + tall),
                 lambda X, Y, Z: (np.sqrt(((np.sqrt((X - x)**2 + (Y - y)**2) - radius) / wide)**2
                                          + ((Z - z) / tall)**2) - 1) * min(wide, tall), k)

    def soften(self, size, grow=0.0):
        """Iron out every bump smaller than about twice this size (mm)."""
        half = self.f
        pad = int(4 * size / self.h) + 1
        both = np.concatenate([half[:, pad:0:-1], half], 1)          # the mirrored half counts too
        self.f = gaussian_filter(both, size / self.h, truncate=3.0)[:, pad:] - np.float32(grow)

    # --- results ---------------------------------------------------------
    def full(self):
        """Both halves, with matching y positions."""
        return np.concatenate([self.f[:, :0:-1], self.f], 1), (
            self.axes[0], np.concatenate([-self.axes[1][:0:-1], self.axes[1]]), self.axes[2])


def tidy(f):
    """Fill the rare spots where two bits of surface touch only at an edge or a
    corner. A printer needs one clean, closed skin."""
    f = f.copy()
    for _ in range(20):
        ins = f < 0
        todo = np.zeros(f.shape, bool)
        for a, b in ((0, 1), (0, 2), (1, 2)):
            def at(i, j, src):
                s = [slice(None)] * 3
                s[a] = slice(i, src.shape[a] - 1 + i)
                s[b] = slice(j, src.shape[b] - 1 + j)
                return src[tuple(s)]
            for (p, q), (r, s) in ((((0, 0), (1, 1)), ((0, 1), (1, 0))), (((0, 1), (1, 0)), ((0, 0), (1, 1)))):
                bad = at(*p, ins) & at(*q, ins) & ~at(*r, ins) & ~at(*s, ins)
                first = at(*r, f) <= at(*s, f)
                at(*r, todo)[bad & first] = True
                at(*s, todo)[bad & ~first] = True

        def corner(c, src):
            return src[tuple(slice(k, n - 1 + k) for k, n in zip(c, src.shape))]
        cubes = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        count = sum(corner(c, ins).astype(np.int8) for c in cubes)
        for c in cubes[:4]:
            o = tuple(1 - k for k in c)
            corner((c[0], c[1], o[2]), todo)[(count == 2) & corner(c, ins) & corner(o, ins)] = True
            hollow = (count == 6) & ~corner(c, ins) & ~corner(o, ins)
            corner(c, todo)[hollow] = True
        if not todo.any():
            break
        f[todo] = -0.05
    # Never exactly on a grid point, or neighbouring corners would coincide.
    return np.where(np.abs(f) < 0.03, np.where(f < 0, -0.03, 0.03), f).astype(np.float32)


def mesh(f, axes):
    """Triangles around everything inside (surface nets)."""
    f = tidy(np.pad(f, 1, constant_values=5.0))
    h = float(axes[0][1] - axes[0][0])
    org = np.array([a[0] - h for a in axes])
    ins = f < 0
    n = [s - 1 for s in f.shape]
    total = np.zeros(n + [3], np.float32)
    count = np.zeros(n, np.uint8)
    cells = [slice(0, m) for m in n]
    grid = np.indices(n, dtype=np.float32)
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for u in (0, 1):
            for v in (0, 1):
                a = [slice(0, n[i]) for i in range(3)]
                a[o[0]] = slice(u, n[o[0]] + u)
                a[o[1]] = slice(v, n[o[1]] + v)
                b = list(a)
                b[ax] = slice(1, n[ax] + 1)
                fa, fb = f[tuple(a)], f[tuple(b)]
                x = ins[tuple(a)] != ins[tuple(b)]
                t = fa[x] / (fa[x] - fb[x])
                p = np.zeros((len(t), 3), np.float32)
                p[:, ax], p[:, o[0]], p[:, o[1]] = t, u, v
                total[x] += p
                count[x] += 1
    used = count > 0
    idx = np.full(n, -1, np.int64)
    idx[used] = np.arange(used.sum())
    at = (total[used] / count[used][:, None] + np.stack([g[used] for g in grid], 1)).astype(np.float64)
    # Slide every point onto the exact surface, so the grid leaves no pattern.
    home, slope = at.copy(), np.gradient(f)
    for _ in range(3):
        d = map_coordinates(f, at.T, order=1)
        g = np.stack([map_coordinates(q, at.T, order=1) for q in slope], 1)
        at -= d[:, None] * g / np.maximum((g * g).sum(1), .05 * h * h)[:, None]
        at = np.clip(at, home - .45, home + .45)
    tris = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]
        a = [slice(1, m) for m in n]
        a[ax] = slice(0, n[ax])
        b = list(a)
        b[ax] = slice(1, n[ax] + 1)
        ia, ib = ins[tuple(a)], ins[tuple(b)]
        for flip, m in ((False, ia & ~ib), (True, ib & ~ia)):
            c = np.argwhere(m)
            for i in range(3):
                if i != ax:
                    c[:, i] += 1
            q = []
            for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
                e = c.copy()
                e[:, o[0]] -= du
                e[:, o[1]] -= dv
                q.append(idx[tuple(e.T)])
            if flip:
                q.reverse()
            tris += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    tris = np.concatenate(tris)
    # Space the points evenly along the surface, so the triangles don't zigzag.
    a, b = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]).T
    near = np.maximum(np.bincount(a, minlength=len(at)), 1)[:, None]
    for _ in range(6):
        g = np.stack([map_coordinates(q, at.T, order=1) for q in slope], 1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
        pull = np.stack([np.bincount(a, at[b, i], len(at)) for i in range(3)], 1) / near - at
        at += .5 * (pull - g * (g * pull).sum(1, keepdims=True))
        at -= (map_coordinates(f, at.T, order=1) / h)[:, None] * g * .8
        at = np.clip(at, home - .7, home + .7)
    return at * h + org, tris


def write_stl(path, v, t):
    p = v[t].astype(np.float32)
    nrm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    d = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")]))
    d["n"], d["p"] = nrm, p
    with open(path, "wb") as f:
        f.write(b"DIY drone frame concept".ljust(80, b" "))
        f.write(np.uint32(len(t)).tobytes())
        f.write(d.tobytes())
