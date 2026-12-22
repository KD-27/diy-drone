"""Four ideas for propeller guards that grow from the motor like a leaf from a twig.

One guard is drawn on its own. Its x axis points away from the drone's centre,
z = 0 is where the motor sits, and all four guards on the drone are the same.
The hub is a thin plate held between the motor and the frame.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "concepts")]
import shapes  # noqa: E402
from frames import DIM, M  # noqa: E402


# --- Sizes you can change (mm) -------------------------------------------
TIP = DIM["bought_parts"]["propeller"]["diameter"] / 2
INNER = DIM["guard_outer_radius"]      # outer edge on the side facing the drone
BULGE = 3.0                            # extra room on the side that meets walls
WALL = 1.0                             # half thickness of the rim
TALL = 4.2                             # half height of the rim
RIM_Z = 16.5                           # middle of the rim; blades turn at 15 to 20
HUB = 2.0                              # thickness of the plate under the motor
HUB_R = 10.4
SOFT = .7
STEP = .5


def edge(a):
    """Distance from the motor to the rim's outer edge; a = 0 points away from the drone."""
    return INNER + BULGE * ((1 + np.cos(a)) / 2)**2.5


class Guard(shapes.Shape):
    low, high = (-76, 0, -9), (80, 78, 31)

    def rim(self, z=lambda a: RIM_Z, wall=lambda a: WALL, tall=lambda a: TALL, end=np.pi, k=3.0):
        """A band around the propeller, from angle 0 to `end`."""
        X, Y, Z = np.meshgrid(*self.axes, indexing="ij", sparse=True)
        a = np.minimum(np.arctan2(Y, X), end)
        w, t = wall(a), tall(a)
        r = edge(a) - WALL
        flat = np.hypot(X - r * np.cos(a), Y - r * np.sin(a))
        d = np.sqrt(flat**2 + np.maximum(np.abs(Z - z(a)) - (t - w), 0)**2) - w
        h = np.maximum(k - np.abs(self.f - d), 0) / k
        self.f = (np.minimum(self.f, d) - h * h * k / 4).astype(np.float32)

    def stem(self, points, radii, flat=1.9, k=3.0):
        """points are (angle in degrees, distance from motor, height)."""
        p = [(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)), z) for a, r, z in points]
        self.limb(p, [q + SOFT**2 / 2 / q for q in radii], k=k, flat=flat, n=24, ease=True)


def at(a):
    return float(edge(np.radians(a))) - WALL


def foot(g, a):
    """Where a stem meets the rim: it stays below the blade tips, then turns up."""
    g.stem([(a, at(a) - 9, 4.6), (a, at(a) + .4, 4.4), (a, at(a), RIM_Z - 1)], [1.2, 1.25, 1.2], flat=1.3)
    return a, at(a) - 7, 4.7


def fork(g, a, split, spread, r0=1.7, r1=1.15, low=5.0):
    """A stem that divides in two before it reaches the rim."""
    g.stem([(a, 6, -1), (a, 24, -1.5), (a, split, low)], [r0 + .3, r0, r0 - .2])
    for b in (a - spread, a + spread):
        g.stem([(a, split - 4, low - .8), (a + (b - a) * .4, split + 12, low + 1), foot(g, b)], [r0 - .2, r1, r1])


def twig(g):
    """A: a full rim on three forked twigs."""
    g.rim()
    fork(g, 52, 32, 24)
    fork(g, 180, 30, 26)


def claw(g):
    """B: an open crescent on the side that can meet a wall."""
    end = np.radians(122)
    g.rim(tall=lambda a: TALL - 2.0 * (a / end)**4, wall=lambda a: WALL + .15 - .15 * (a / end), end=end)
    fork(g, 30, 34, 17, r0=1.6)
    g.stem([(100, 6, -1), (94, 42, 1), foot(g, 102)], [2, 1.5, 1.2])


def vine(g):
    """C: two thin vines that cross each other around the propeller."""
    for s in (1, -1):
        g.rim(z=lambda a: RIM_Z + s * 3.4 * np.cos(7 * a), wall=lambda a: WALL * 1.0, tall=lambda a: WALL * 1.35, k=2)
    for a in (25.7, 77.1, 128.6, 180):
        g.stem([(a, 6, -1), (a, 40, -1), foot(g, a)], [1.9, 1.5, 1.25])


def leaf(g):
    """D: a leaf, with one long rib and side veins that curve to the rim."""
    g.rim(tall=lambda a: TALL - .9 * np.sin(a)**2)
    g.stem([(0, 0, -1), (0, 40, -1), foot(g, 0)], [2, 1.7, 1.3])
    g.stem([(180, 0, -1), (180, 40, -1), foot(g, 180)], [2, 1.7, 1.3])
    for x0, bend, a in ((22, 38, 36), (4, 70, 78), (-16, 108, 118)):
        p = (0 if x0 > 0 else 180, abs(x0), 0)
        g.stem([p, (bend, 42, 0), foot(g, a)], [1.6, 1.3, 1.15])


CONCEPTS = {"twig": twig, "claw": claw, "vine": vine, "leaf": leaf}


def grow(name, step=STEP):
    g = Guard(step)
    CONCEPTS[name](g)
    g.disc(0, 0, -HUB - 1, 1.2, HUB_R + .3, k=3)
    g.soften(SOFT)
    # Keep out of the spinning blades, and make the hub flat for the motor.
    k = 1.2
    g.disc(0, 0, 0, 40, 14, cut=True, k=k)                    # motor
    X, Y, Z = np.meshgrid(*g.axes, indexing="ij", sparse=True)
    inside = np.maximum(np.hypot(X, Y) - (edge(np.arctan2(Y, X)) - 2 * WALL - .3), 10 - Z)
    h = np.maximum(k - np.abs(g.f + inside), 0) / k           # blades, with room below
    g.f = (np.maximum(g.f, -inside) + h * h * k / 4).astype(np.float32)
    g.disc(0, 0, -30, -HUB, 100, cut=True, k=.3)              # nothing below the frame's top
    f, axes = g.full()
    # Four motor screws and the shaft, placed like the holes in the motor.
    X, Y = np.meshgrid(axes[0], axes[1], indexing="ij")
    turn = np.radians(180 + DIM["bought_parts"]["motor"]["holes"]["degrees_from_wires"])
    hole = np.hypot(X, Y) - 2.8
    for i in range(4):
        b = turn + i * np.pi / 2
        hole = np.minimum(hole, np.hypot(X - 6 * np.cos(b), Y - 6 * np.sin(b)) - 1.15)
    f = np.maximum(f, -hole[:, :, None]).astype(np.float32)
    return f, axes


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    for name in sys.argv[1:] or CONCEPTS:
        f, axes = grow(name)
        v, t = shapes.mesh(f, axes)
        shapes.write_stl(os.path.join(HERE, "out", name + ".stl"), v, t)
        np.savez(os.path.join(HERE, "out", name + ".npz"), f=f.astype(np.float16), axes=np.array(axes, dtype=object), allow_pickle=True)
        print(name, len(t), "triangles")
