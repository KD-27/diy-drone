"""Measure the frame concepts in the same way, so they can be compared.

    python cad/concepts/measure.py [names]

The strength numbers are for comparing shapes with each other. They assume
solid PETG that is equally strong in every direction, which prints are not.
"""
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import splu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from frames import CONCEPTS, DIM, M, build  # noqa: E402

E_MOD, POISSON, DENSITY = 2000.0, 0.38, 1.27e-6        # N/mm2, -, kg/mm3 (PETG)
MOTOR_MASS = (18.4 + 2.8) / 1000                       # kg, motor and propeller
THRUST = 0.619 * 9.81                                  # N, full power, one motor
LANDING = 0.636 * 9.81 * 20 / 4                        # N per foot: 20 g, flat on four feet

CRASH = 0.636 * 9.81 * 20 / 2                          # N per front motor: 20 g, straight into a wall


def brick(h):
    """Stiffness of one small cube, and the strain at its centre."""
    c = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]])
    lam = POISSON / ((1 + POISSON) * (1 - 2 * POISSON))
    mu = 1 / (2 * (1 + POISSON))
    D = np.diag([2 * mu] * 3 + [mu] * 3)
    D[:3, :3] += lam

    def B(p):
        s = 2 * c - 1
        d = np.array([[s[n, i] * np.prod([(1 + s[n, j] * p[j]) / 2 for j in range(3) if j != i]) / h
                       for i in range(3)] for n in range(8)])
        b = np.zeros((6, 24))
        for n in range(8):
            x, y, z = d[n]
            b[:, 3 * n:3 * n + 3] = [[x, 0, 0], [0, y, 0], [0, 0, z], [y, x, 0], [0, z, y], [z, 0, x]]
        return b
    q = 1 / np.sqrt(3)
    K = sum(B(p).T @ D @ B(p) for p in np.array(np.meshgrid(*[[-q, q]] * 3)).reshape(3, -1).T) * h**3 / 8
    # Softer middle term avoids cubes that act too stiff when bent.
    return K, D @ B((0, 0, 0)), c


def strength(s, h=2.0):
    f = s.f
    n = [(k - 1) // 2 * 2 for k in f.shape]
    solid = np.clip(.5 - f[:n[0], :n[1], :n[2]], 0, 1)
    frac = solid.reshape(n[0] // 2, 2, n[1] // 2, 2, n[2] // 2, 2).mean((1, 3, 5))
    lab, _ = ndimage.label(frac > .12)
    keep = lab == np.argmax(np.bincount(lab[lab > 0]))
    el = np.argwhere(keep)
    w = frac[keep]
    K, S, c = brick(h)
    ids = np.full([k + 1 for k in keep.shape], -1)
    nodes = (el[:, None, :] + c[None]).reshape(-1, 3)
    flat = np.unique(np.ravel_multi_index(nodes.T, ids.shape))
    ids.ravel()[flat] = np.arange(len(flat))
    conn = ids[tuple(nodes.T)].reshape(-1, 8)
    pos = np.stack(np.unravel_index(flat, ids.shape), 1) * h + [a[0] - .5 for a in s.axes]
    dof = (conn[:, :, None] * 3 + np.arange(3)).reshape(-1, 24)
    N = 3 * len(flat)
    A = sparse.coo_matrix(((E_MOD * w[:, None, None] * K).ravel(),
                           (np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel())), (N, N)).tocsc()
    x, y, z = pos.T
    # The drone floats freely: thrust or landing force pushes on the frame, and
    # the weight of every part pushes back where that part is attached.
    mass = np.zeros(len(flat))
    np.add.at(mass, conn, (w * h**3 * DENSITY / 8)[:, None])
    pads = [(z > -5) & (z < 1) & (np.hypot(x - i * M, y - M) < 9) for i in (1, -1)]
    stack = (z > -3) & (z < 5) & (np.hypot(np.abs(x) - 15.25, y - 15.25) < 5)
    for grams, where in [(21.2, pads[0]), (21.2, pads[1]),
                         (183, (np.abs(x - 9) < 38) & (y < 21) & (z > -4) & (z < 1)),          # battery
                         (32, stack),                                                         # boards A and B
                         (47, (z > 20) & (x > -14) & (x < 30)),                               # laser scanner
                         (32, (x < -26) & (y < 15) & (z > 1) & (z < 5)),                      # board C, Pi
                         (10, (x > 38) & (y < 14))]:                                          # camera, depth sensor
        assert where.any()
        mass[where] += grams / 1000 / where.sum() / (1 if grams == 21.2 else 2)
    fixed = np.zeros(N, bool)
    middle = np.flatnonzero(y < 1)
    fixed[middle * 3 + 1] = True                                       # left and right halves mirror
    ends = middle[[np.argmin(x[middle]), np.argmax(x[middle])]]
    fixed[ends * 3 + 2] = True                                         # only stops it drifting away
    fixed[ends[0] * 3] = True
    free = np.flatnonzero(~fixed)
    lu = splu(A[free][:, free], permc_spec="MMD_AT_PLUS_A", options={"SymmetricMode": True}, diag_pivot_thresh=0.0)
    feet = [(x * i > 0) & (z < z.min() + 2.5) for i in (1, -1)]
    res = {}
    for case, spots, force in (("fly", pads, THRUST), ("land", feet, LANDING), ("crash", pads[:1], CRASH)):
        F = np.zeros((len(flat), 3))
        for where in spots:
            F[where, 0 if case == "crash" else 2] += (-1 if case == "crash" else 1) * force / where.sum()
        # Balance lift and pitch with the weight of the drone.
        c0 = np.array([[mass.sum(), (mass * x).sum()], [(mass * x).sum(), (mass * x * x).sum()]])
        a0 = np.linalg.solve(c0, [F[:, 2].sum(), (F[:, 2] * x).sum()])
        F[:, 2] -= mass * (a0[0] + a0[1] * x)
        F[:, 0] -= mass * F[:, 0].sum() / mass.sum()
        if case == "crash":                                            # stop the drone pitching over
            F[:, 2] += mass * (x - (mass * x).sum() / mass.sum()) * (F[:, 0] * z).sum() / (
                (mass * x * x).sum() - (mass * x).sum()**2 / mass.sum())
        u = np.zeros(N)
        u[free] = lu.solve(F.ravel()[free])
        U = u.reshape(-1, 3)
        # Measure movement against the motion sensor in the middle.
        tilt = np.polyfit(x[stack], U[stack, 2], 1)
        U[:, 2] -= np.polyval(tilt, x)
        if case == "fly":
            res["bend_front"], res["bend_rear"] = (float(U[q, 2].mean()) for q in pads)
            V = U.copy()
            fit = np.linalg.solve(c0, [(mass * V[:, 2]).sum(), (mass * V[:, 2] * x).sum()])
            V[:, 2] -= fit[0] + fit[1] * x
            res["shake"] = float(np.sqrt((F * V).sum() * 1e3 / (mass[:, None] * V**2).sum()) / 2 / np.pi)
        else:
            sig = (S @ u[dof].T).T * E_MOD
            sx, sy, sz, a, b, d = sig.T
            vm = np.sqrt(((sx - sy)**2 + (sy - sz)**2 + (sz - sx)**2) / 2 + 3 * (a * a + b * b + d * d))
            ec = pos[conn].mean(1)
            ok = (w > .8) & (ec[:, 2] > z.min() + 6)
            top = np.argsort(np.where(ok, vm, 0))[::-1][:max(5, int(ok.sum() * .002))]
            res["stress" if case == "land" else "crash"] = float(vm[top[-1]])
            res["weakest" if case == "land" else "crash_at"] = [round(float(q)) for q in np.median(ec[top], 0)]
    return res


def measure(s):
    t = time.time()
    f, (ax, ay, az) = s.full()
    solid = np.clip(.5 - f, 0, 1)
    vol = solid.sum() / 1000
    r = {"weight": vol * 1.27, "pieces": ndimage.label(f < 0)[1]}
    ins = f < 0
    r["size"] = [int(np.ptp(a[np.flatnonzero(ins.any(tuple(j for j in range(3) if j != i)))])) + 1
                 for i, a in enumerate((ax, ay, az))]
    r["balance_x"] = float((solid.sum((1, 2)) * ax).sum() / solid.sum())
    # Airflow: how much of each propeller's circle the frame covers, seen from above.
    X, Y = np.meshgrid(ax, ay, indexing="ij")
    top = ins.any(2)
    d = np.minimum(np.hypot(X - M, Y - M), np.hypot(X + M, Y - M))
    zone = (d < 64.8) & (d > 12.35)
    r["blocked"] = 100 * top[zone].mean()
    # Sensor views: frame points inside each cone, and above the scanner's laser.
    P = np.argwhere(ins)
    px, py, pz = ax[P[:, 0]], ay[P[:, 1]], az[P[:, 2]]
    cam = (px > 52) & (np.abs(py) < (px - 51.7) * np.tan(np.radians(33))) & (np.abs(pz - 9.5) < (px - 51.7) * np.tan(np.radians(20.5)))
    dep = (px > 57.3) & (np.hypot(py, pz + 10.5) < (px - 57.3) * np.tan(np.radians(22.5)))
    low = (pz < -17) & (np.hypot(px + 50, py) < 9 + (-16.5 - pz) * np.tan(np.radians(21)))
    r["in_view"] = {"camera": int(cam.sum()), "depth": int(dep.sum()), "position": int(low.sum()), "laser": int((pz > 40).sum())}
    # Clearance: the deepest any part's surface goes into the frame.
    with open(os.path.join(HERE, "out", "part_points.json")) as fh:
        parts = json.load(fh)
    r["overlap"] = {}
    for n, pts in parts.items():
        q = ((np.array(pts) - [ax[0], ay[0], az[0]]) / s.h).T
        deep = -ndimage.map_coordinates(f, q, order=1, mode="nearest").min()
        if deep > .45:
            r["overlap"][n] = round(float(deep), 2)
    a = np.radians(np.arange(0, 360, 1.0))
    ring = np.array([[M + rad * np.cos(b), M + rad * np.sin(b), z] for rad in (30, 50, 64.8) for z in (14.7, 17.5, 20.2) for b in a])
    q = ((ring - [ax[0], ay[0], az[0]]) / s.h).T
    r["prop_gap"] = float(ndimage.map_coordinates(f, q, order=1, mode="nearest").min())
    r.update(strength(s))
    r["seconds"] = time.time() - t
    return r


if __name__ == "__main__":
    for name in sys.argv[1:] or CONCEPTS:
        r = measure(build(name))
        with open(os.path.join(HERE, "out", name + ".json"), "w") as fh:
            json.dump(r, fh, default=float)
        print(name, json.dumps({k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}), flush=True)
