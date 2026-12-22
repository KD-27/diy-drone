"""Measure every guard in the same way: python cad/guards/measure_guards.py [names]"""
import json
import os
import sys

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import LinearOperator, eigsh, splu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "concepts")]
import shapes  # noqa: E402
FRAME_LOW = tuple(shapes.LOW)
import concepts  # noqa: E402
from concepts import CONCEPTS, DIM, HUB_R, M, TIP, grow  # noqa: E402
import importlib.util as _u  # noqa: E402
_s = _u.spec_from_file_location("frame_measure", os.path.join(HERE, "..", "concepts", "measure.py"))
_m = _u.module_from_spec(_s)
_s.loader.exec_module(_m)
E_MOD, DENSITY, brick = _m.E_MOD, _m.DENSITY, _m.brick

DRONE = .636                     # kg


def solve(f, axes, group=2):
    """Push on the rim with 10 N at many angles and see how it gives way."""
    h = float(axes[0][1] - axes[0][0])
    n = [k // group * group for k in f.shape]
    solid = np.clip(.5 - f[:n[0], :n[1], :n[2]] / h, 0, 1)
    frac = solid.reshape(n[0] // group, group, n[1] // group, group, n[2] // group, group).mean((1, 3, 5))
    H = h * group
    lab, _ = ndimage.label(frac > .1)
    keep = lab == np.argmax(np.bincount(lab[lab > 0]))
    el, w = np.argwhere(keep), frac[keep]
    K, S, c = brick(H)
    ids = np.full([k + 1 for k in keep.shape], -1)
    nodes = (el[:, None] + c[None]).reshape(-1, 3)
    flat = np.unique(np.ravel_multi_index(nodes.T, ids.shape))
    ids.ravel()[flat] = np.arange(len(flat))
    conn = ids[tuple(nodes.T)].reshape(-1, 8)
    pos = np.stack(np.unravel_index(flat, ids.shape), 1) * H + [a[0] - h / 2 for a in axes]
    dof = (conn[:, :, None] * 3 + np.arange(3)).reshape(-1, 24)
    N = 3 * len(flat)
    A = sparse.coo_matrix(((E_MOD * w[:, None, None] * K).ravel(), (np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel())), (N, N)).tocsc()
    mass = np.zeros(len(flat))
    np.add.at(mass, conn, (w * H**3 * DENSITY / 8)[:, None])
    r, a = np.hypot(pos[:, 0], pos[:, 1]), np.degrees(np.arctan2(pos[:, 1], pos[:, 0]))
    fixed = np.repeat(r < 9, 3)                                 # clamped under the motor
    free = np.flatnonzero(~fixed)
    lu = splu(A[free][:, free], permc_spec="MMD_AT_PLUS_A", options={"SymmetricMode": True}, diag_pivot_thresh=0.0)
    out = {"in": {}, "down": {}}
    stress = {}
    for b in range(0, 181, 15):
        spot = (r > concepts.edge(np.radians(b)) - 1.6) & (np.abs(a - b) < 4)
        if not spot.any():
            continue
        t = np.radians(b)
        for kind, d in (("in", (-np.cos(t), -np.sin(t), 0)), ("down", (0, 0, -1))):
            F = np.zeros((len(flat), 3))
            F[spot] = np.array(d) * 10 / spot.sum()
            u = np.zeros(N)
            u[free] = lu.solve(F.ravel()[free])
            out[kind][b] = float((u.reshape(-1, 3)[spot] @ np.array(d)).mean())
            if kind == "in":
                sig = (S @ u[dof].T).T * E_MOD
                x, y, z, p, q, s = sig.T
                vm = np.sqrt(((x - y)**2 + (y - z)**2 + (z - x)**2) / 2 + 3 * (p * p + q * q + s * s))
                stress[b] = float(np.sort(vm[w > .7])[-max(5, int(.001 * len(w)))])
    m3 = np.repeat(mass, 3)[free]
    s = np.sqrt(m3)
    op = LinearOperator((len(free),) * 2, matvec=lambda v: s * lu.solve(s * v.ravel()), dtype=float)
    lam = eigsh(op, k=3, which="LA", return_eigenvectors=False, tol=1e-4)
    out["shake"] = sorted(float(np.sqrt(1e3 / v) / 2 / np.pi) for v in lam)
    out["stress"] = stress
    out["elements"] = len(el)
    return out


def measure(name, grid=None):
    f, axes = grid or grow(name)
    h = float(axes[0][1] - axes[0][0])
    X, Y, Z = np.meshgrid(*axes, indexing="ij", sparse=True)
    ins = f < 0
    r = {"weight": float(np.clip(.5 - f / h, 0, 1).sum()) * h**3 * DENSITY * 1e6 / 1000, "pieces": int(ndimage.label(ins)[1])}
    rho = np.hypot(X, Y)[:, :, 0]
    r["blocked"] = float(100 * ins.any(2)[(rho < TIP) & (rho > 12.35)].mean())
    # Room around the spinning blades.
    v, t = shapes.mesh(f, axes)
    d = np.hypot(v[:, 0], v[:, 1])
    side = (v[:, 2] > 12.7) & (v[:, 2] < 22.2)
    r["tip_gap"] = float(d[side].min() - TIP)
    ang = np.abs(np.degrees(np.arctan2(v[:, 1], v[:, 0])))
    r["tip_gap_front"] = float(d[side & (ang < 46)].min() - TIP)
    r["below_gap"] = float(14.7 - v[(d < TIP) & (d > 14), 2].max())
    r["top"] = float(v[:, 2].max())
    # Place it on all four motors and compare with everything else on the drone.
    world = {}
    for sx in (1, -1):
        for sy in (1, -1):
            c, s = np.array([sx, sy]) / np.sqrt(2)
            world[sx, sy] = np.stack([sx * M + c * v[:, 0] - s * v[:, 1], sy * M + s * v[:, 0] + c * v[:, 1], v[:, 2]], 1)
    fine = np.load(os.path.join(HERE, "..", "concepts", "out", "fine.npz"))
    fh = float(fine["h"])
    deep = 0
    for (sx, sy), p in world.items():
        p = p[np.hypot(p[:, 0] - sx * M, p[:, 1] - sy * M) > 12.5]
        q = ((np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], 1) - FRAME_LOW) / fh).T
        deep = max(deep, -float(ndimage.map_coordinates(fine["f"].astype(np.float32), q, order=1, mode="nearest").min()))
    r["into_frame"] = deep
    from scipy.spatial import cKDTree
    with open(os.path.join(HERE, "..", "concepts", "out", "part_points.json")) as fh_:
        parts = json.load(fh_)
    tree = cKDTree(np.concatenate(list(world.values())))
    gaps = {n: float(tree.query(np.array(p))[0].min()) for n, p in parts.items() if not n.startswith(("motor", "propeller"))}
    near = min(gaps, key=gaps.get)
    r["part_gap"], r["part_near"] = gaps[near], near
    p = np.concatenate(list(world.values()))
    x = p[:, 0] - 57.3
    slope = np.tan(np.radians(22.5))
    r["in_depth_view"] = int(((x > 0) & (np.abs(p[:, 1]) < x * slope) & (np.abs(p[:, 2] + 10.5) < x * slope)).sum())
    r["span"] = float(2 * np.hypot(p[:, 0], p[:, 1]).max())
    r["print"] = [float(np.ptp(v[:, i])) for i in range(3)]
    q = solve(f, axes)
    r.update(q)
    # A flat wall can only touch the rim within 45 degrees of its outer point.
    wall = {b: 10 / k for b, k in q["in"].items() if b <= 45}
    k = min(wall.values())                                     # N per mm
    r["stiff_wall"] = k
    r["stiff_all"] = min(10 / b for b in q["in"].values())
    # Straight into a wall both front guards share the push. Speed that uses up the gap:
    gap = max(r["tip_gap_front"] - .5, .1)
    r["bump"] = float(gap / 1000 * np.sqrt(2 * k * 1000 / DRONE))
    r["breaks_at"] = min(10 * 25 / s for b, s in q["stress"].items() if b <= 45)
    return r


if __name__ == "__main__":
    for name in sys.argv[1:] or CONCEPTS:
        r = measure(name)
        with open(os.path.join(HERE, "out", name + ".json"), "w") as fh:
            json.dump(r, fh, indent=1)
        print(name, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k not in ("in", "down", "stress")}, flush=True)
        print("   in ", {b: round(v, 2) for b, v in r["in"].items()}, "\n   down", {b: round(v, 2) for b, v in r["down"].items()}, flush=True)
