"""Resistance and heat of board B's high-current copper, from the real shapes on all six layers.

    python pcb/board_b/copper.py        (ordinary Python with numpy, scipy and opencv; calls KiCad's own to read the board)

A design rules check only sees whether copper touches, not whether a wide path shrinks to a thread. This does.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = r"C:\Program Files\KiCad\10.0\bin\python.exe"
TMP = os.path.join(HERE, "out", "copper.json")
STEP = .1                                       # mm
SHEET = [.00049, .00098, .00098, .00098, .00098, .00049]     # ohm per square: 35 um outside, 17.5 um inside (JLCPCB's standard)
DEPTH = [0, .1, .65, .95, 1.5, 1.6]             # mm from the top, roughly
WARM = 1.25                                     # copper at about 85 C
PLATING = .018                                  # mm of copper inside a via (JLCPCB's minimum average)


def dump():
    import pcbnew
    from pcbnew import ToMM
    b = pcbnew.LoadBoard(os.path.join(HERE, "board_b.kicad_pcb"))
    layers = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
    out = {"shapes": [], "holes": [], "pads": {}}

    def poly(p, n, net, pad=None):
        for i in range(p.OutlineCount()):
            f = lambda o: [(ToMM(o.CPoint(j).x) - 100, 100 - ToMM(o.CPoint(j).y)) for j in range(o.PointCount())]
            out["shapes"].append((n, net, f(p.Outline(i)), [f(p.Hole(i, h)) for h in range(p.HoleCount(i))]))
            if pad:
                out["pads"].setdefault(pad, []).append((n, f(p.Outline(i))))
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for n, k in enumerate(layers):
                if z.IsOnLayer(k):
                    poly(z.GetFilledPolysList(k), n, z.GetNetname())
    for t in list(b.GetTracks()) + list(b.GetPads()):
        pad = "%s.%s" % (t.GetParentFootprint().GetReference(), t.GetNumber()) if t.Type() == pcbnew.PCB_PAD_T else None
        for n, k in enumerate(layers):
            if t.IsOnLayer(k):
                p = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(p, k, 0, pcbnew.FromMM(.01), pcbnew.ERROR_INSIDE)
                poly(p, n, t.GetNetname(), pad)
        d = t.GetDrillValue() if t.Type() == pcbnew.PCB_VIA_T else 0
        if d:
            out["holes"].append((ToMM(t.GetPosition().x) - 100, 100 - ToMM(t.GetPosition().y), ToMM(d), t.GetNetname()))
    with open(TMP, "w") as f:
        json.dump(out, f)


def main():
    import cv2
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    subprocess.run([KICAD, os.path.abspath(__file__), "dump"], check=True, stderr=subprocess.DEVNULL)
    with open(TMP) as f:
        D = json.load(f)
    N = int(43 / STEP)
    q = lambda p: np.round((np.array(p) + 21.5) / STEP * 16 - 8).astype(np.int32)

    def fill(p, holes=()):
        m = np.zeros((N, N), np.uint8)
        cv2.fillPoly(m, [q(p)] + [q(h) for h in holes], 1, cv2.LINE_8, 4)
        return m.astype(bool)

    def path(net, start, end):
        """Resistance between two groups of pads (ohm)."""
        cu = np.zeros((6, N, N), bool)
        for n, k, p, h in D["shapes"]:
            if k == net:
                cu[n] |= fill(p, h)
        idx = np.full(cu.shape, -1)
        idx[cu] = np.arange(cu.sum())
        I, J, G = [], [], []

        def link(a, b, g):
            ok = (a >= 0) & (b >= 0)
            I.append(a[ok]), J.append(b[ok]), G.append(np.full(ok.sum(), g))
        for n in range(6):
            g = 1 / (SHEET[n] * WARM)
            link(idx[n, 1:].ravel(), idx[n, :-1].ravel(), g), link(idx[n, :, 1:].ravel(), idx[n, :, :-1].ravel(), g)
        for x, y, d, k in D["holes"]:
            if k == net:
                j, i = int((y + 21.5) / STEP), int((x + 21.5) / STEP)
                for n in range(5):
                    r = 1.72e-5 * WARM * (DEPTH[n + 1] - DEPTH[n]) / (np.pi * d * PLATING)
                    a, b = idx[n, j - 1:j + 2, i - 1:i + 2].ravel(), idx[n + 1, j - 1:j + 2, i - 1:i + 2].ravel()
                    link(a, b, 1 / r / 9)
        I, J, G = np.concatenate(I), np.concatenate(J), np.concatenate(G)
        size = int(cu.sum())
        fixed = np.full(size, np.nan)
        for group, v in ((start, 1.), (end, 0.)):
            for name in group:
                for n, p in D["pads"].get(name, []):
                    k = idx[n][fill(p)]
                    fixed[k[k >= 0]] = v
        A = coo_matrix((np.concatenate([-G, -G, G, G]), (np.concatenate([I, J, I, J]), np.concatenate([J, I, I, J]))), shape=(size, size)).tocsr()
        A = A + coo_matrix((np.full(size, 1e-6), (range(size), range(size))), shape=(size, size)).tocsr()
        free = np.isnan(fixed)
        v = fixed.copy()
        v[free] = spsolve(A[free][:, free], -A[free][:, ~free] @ fixed[~free])
        amps = (G * np.abs(v[I] - v[J]))[(v[I] == 1) != (v[J] == 1)].sum()
        return 1 / amps

    rows, worst = [], {}
    for k in range(1, 5):
        for i, p in enumerate("ABC"):
            n, hi, lo, pad = "/P%s_%d" % (p, k), "Q%d" % (100 * k + 1 + 2 * i), "Q%d" % (100 * k + 2 + 2 * i), "J%d.1" % (100 * k + 1 + i)
            a = path(n, ["%s.%d" % (hi, j) for j in (1, 2, 3)], [pad])
            b = path(n, ["%s.%d" % (lo, j) for j in range(5, 10)], [pad])
            rows.append(("motor %d wire %s, upper transistor" % (k, p), a, 14)), rows.append(("motor %d wire %s, lower transistor" % (k, p), b, 14))
        up = path("/VBAT", ["R1.2"], ["Q%d.%d" % (100 * k + 1 + 2 * i, j) for i in range(3) for j in range(5, 10)])
        dn = path("/GND", ["J2.1"], ["Q%d.%d" % (100 * k + 2 + 2 * i, j) for i in range(3) for j in (1, 2, 3)])
        rows += [("battery + to driver %d" % k, up, 14), ("driver %d to battery -" % k, dn, 14)]
    rows.append(("battery wire to measuring resistor", path("/BAT", ["J1.1"], ["R1.1"]), 56))
    for what, r, i in rows:
        key = what if "motor" not in what else what.split(", ")[1]
        key = key if "driver" not in key else ("battery + to a driver" if "+" in key else "a driver to battery -")
        if r > worst.get(key, (0,))[0]:
            worst[key] = (r, i, what)
    print("%-38s %10s %8s %10s   %s" % ("Worst path of each kind", "resistance", "current", "heat", "where"))
    for key, (r, i, what) in worst.items():
        print("%-38s %7.2f mR %6.0f A %8.2f W   %s" % (key, r * 1000, i, r * i * i, what))
    bad = [w for w, r, i in rows if not r * i * i < (3.5 if i > 50 else .6)]      # W; full throttle is only for bursts
    print("PASS" if not bad else "FAIL: too much heat in %s" % bad)


if __name__ == "__main__":
    dump() if "dump" in sys.argv else main()
