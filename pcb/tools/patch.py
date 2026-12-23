"""Finishes the last few connections the router could not find, on a fine 0.05 mm grid.

    python pcb/tools/patch.py board_b        (ordinary Python; it calls KiCad's own for reading and writing the board)

    python pcb/tools/patch.py board_b PC_2 -2.36 11.61 -2.15 12.65      joins two points of one wire (mm from the centre).
                                                                       Several groups of five may follow each other

It reads the open connections from the last design rules check, so run `layout.py <board> drc` before and after.
It never moves anything that is already there. With THROUGH=1 a via may pass through the wide power copper on top.
"""
import heapq
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = r"C:\Program Files\KiCad\10.0\bin\python.exe"
TRACK, GAP, VIA, HOLE = .127, .093, .4, .2           # mm


def dump(folder):
    """In KiCad's Python: every copper shape, grown by the space a new track or via needs."""
    import pcbnew
    from pcbnew import FromMM, ToMM
    b = pcbnew.LoadBoard(os.path.join(folder, os.path.basename(folder) + ".kicad_pcb"))
    layers = [k for k in (pcbnew.F_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu) if b.IsLayerEnabled(k)]
    out = {"track": [], "via": [], "own": [], "holes": []}

    def add(kind, item, grow, n, net):
        p = pcbnew.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(p, layers[n], FromMM(max(grow, 0)), FromMM(.005), pcbnew.ERROR_OUTSIDE)
        for i in range(p.OutlineCount()):
            o = p.Outline(i)
            out[kind].append((n, net, [(ToMM(o.CPoint(j).x), ToMM(o.CPoint(j).y)) for j in range(o.PointCount())]))
    for it in list(b.GetTracks()) + list(b.GetPads()):
        pad = it.Type() == pcbnew.PCB_PAD_T
        for n, k in enumerate(layers):
            if it.IsOnLayer(k):
                if pad and it.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    continue
                gap = max(GAP, ToMM(it.GetOwnClearance(k)) + .002)
                for kind, g in (("track", gap + TRACK / 2), ("via", gap + VIA / 2), ("own", 0)):
                    add(kind, it, g, n, it.GetNetname())
        d = it.GetDrillSizeX() if pad else it.GetDrillValue() if it.Type() == pcbnew.PCB_VIA_T else 0
        if d:
            out["holes"].append((ToMM(it.GetPosition().x), ToMM(it.GetPosition().y), ToMM(d) / 2))
    out["areas"] = [(layers.index(z.GetLayer()), z.GetNetname(), [(ToMM(z.Outline().Outline(0).CPoint(j).x), ToMM(z.Outline().Outline(0).CPoint(j).y)) for j in range(z.Outline().Outline(0).PointCount())])
                    for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer() in layers and z.GetAssignedPriority() > 0]
    r = b.GetBoardEdgesBoundingBox()
    out["box"] = [ToMM(r.GetX()), ToMM(r.GetY()), ToMM(r.GetRight()), ToMM(r.GetBottom())]
    with open(os.path.join(folder, "out", "patch_in.json"), "w") as f:
        json.dump(out, f)


def write(folder):
    import pcbnew
    from pcbnew import FromMM, VECTOR2I
    name = os.path.join(folder, os.path.basename(folder) + ".kicad_pcb")
    b = pcbnew.LoadBoard(name)
    layers = [pcbnew.F_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
    with open(os.path.join(folder, "out", "patch_out.json")) as f:
        for net, tracks, vias in json.load(f):
            n = b.FindNet(net)
            for k, a, c in tracks:
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(VECTOR2I(FromMM(a[0]), FromMM(a[1]))), t.SetEnd(VECTOR2I(FromMM(c[0]), FromMM(c[1])))
                t.SetLayer(layers[k]), t.SetWidth(FromMM(TRACK)), t.SetNet(n)
                b.Add(t)
            for x, y in vias:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(VECTOR2I(FromMM(x), FromMM(y))), v.SetWidth(FromMM(VIA)), v.SetDrill(FromMM(HOLE)), v.SetNet(n)
                b.Add(v)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(name, b)


def solve(folder, joins=()):
    import cv2
    import numpy as np
    with open(os.path.join(folder, "out", "patch_in.json")) as f:
        D = json.load(f)
    with open(os.path.join(folder, "out", "drc.json"), encoding="utf-8") as f:
        todo = [u for u in json.load(f)["unconnected_items"] if "Zone" not in u["items"][0]["description"]]
    if joins:
        todo = []
    for net, ax, ay, bx, by in joins[::-1]:
        todo.insert(0, {"items": [{"description": "Point [/%s]" % net, "pos": {"x": 100 + float(x), "y": 100 - float(y)}} for x, y in ((ax, ay), (bx, by))]})
    S = .05
    x0, y0, x1, y1 = D["box"]
    W, H = int((x1 - x0) / S) + 1, int((y1 - y0) / S) + 1
    q = lambda pts: np.round((np.array(pts) - (x0, y0)) / S * 16).astype(np.int32)

    def paint(shapes, keep):
        m = np.zeros((4, H, W), np.uint8)
        for n, net, p in shapes:
            if keep(net):
                cv2.fillPoly(m[n], [q(p)], 1, cv2.LINE_8, 4)
        return m.astype(bool)
    edge = np.zeros((H, W), bool)
    k = int((.25 + TRACK / 2) / S) + 2
    edge[:k], edge[-k:], edge[:, :k], edge[:, -k:] = True, True, True, True
    done, left = [], []
    for u in todo:
        a, c = u["items"][:2]
        net = a["description"].split("[")[1].split("]")[0]
        bad, badv, own = paint(D["track"], lambda n: n != net), paint(D["via"], lambda n: n != net), paint(D["own"], lambda n: n == net)
        area = paint(D["areas"], lambda n: n != net)
        wide = np.ones((9, 9), np.uint8)         # keep 0.2 mm from the edge of power areas
        bad |= np.array([cv2.dilate(q_.astype(np.uint8), wide) for q_ in area]).astype(bool) | edge
        noV = badv.any(0) | edge
        if not os.environ.get("THROUGH"):       # no holes in the wide power copper on top
            noV |= paint([s for s in D["areas"] if s[0] == 0], lambda n: n != net)[0]
        for hx, hy, r in D["holes"]:
            cv2.circle(h := noV.astype(np.uint8), (round((hx - x0) / S), round((hy - y0) / S)), int(np.ceil((r + HOLE / 2 + .25) / S)), 1, -1)
            noV = h.astype(bool)
        for hx, hy, r in D["holes"]:
            h = np.zeros((H, W), np.uint8)
            cv2.circle(h, (round((hx - x0) / S), round((hy - y0) / S)), int(np.ceil((r + .205 + TRACK / 2) / S)), 1, -1)
            bad |= h.astype(bool)
        bad &= ~own

        def cell(i):
            j = int(round((i["pos"]["y"] - y0) / S)), int(round((i["pos"]["x"] - x0) / S))
            ks = [n for n in range(4) if own[n][j]] or [3 if "B.Cu" in i["description"] else 0]
            return [(n, *j) for n in ks]
        starts, goals = cell(a), set(cell(c))
        gy, gx = next(iter(goals))[1:]
        dist, back, heap = {s: 0. for s in starts}, {}, [(0., s) for s in starts]
        end = None
        while heap:
            d, s = heapq.heappop(heap)
            if s in goals:
                end = s
                break
            n, y, x = s
            g = dist[s]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy or dx:
                        t = (n, y + dy, x + dx)
                        if 0 <= t[1] < H and 0 <= t[2] < W and not bad[t]:
                            v = g + (.05 if own[t] and own[s] else 1.) * (1.414 if dy and dx else 1.)
                            if v < dist.get(t, 1e9):
                                dist[t], back[t] = v, s
                                heapq.heappush(heap, (v, t))
            on = own[:, y, x].all()
            if not noV[y, x] or on:
                for m in range(4):
                    t = (m, y, x)
                    if m != n and not bad[t] and g + (0 if on else 25) < dist.get(t, 1e9):
                        dist[t], back[t] = g + (0 if on else 25), s
                        heapq.heappush(heap, (dist[t], t))
        what = "%s  %s -> %s" % (net, a["description"][:28], c["description"][:28])
        if end is None:
            left.append(what)
            continue
        path = [end]
        while path[-1] in back:
            path.append(back[path[-1]])
        at = lambda s: (round(x0 + s[2] * S, 4), round(y0 + s[1] * S, 4))
        tracks, vias = [], []
        i = 0
        while i < len(path) - 1:
            s, t = path[i], path[i + 1]
            if s[0] != t[0]:
                if not own[:, s[1], s[2]].all():
                    vias.append(at(s))
                i += 1
                continue
            step = (t[1] - s[1], t[2] - s[2])
            j = i + 1
            while j + 1 < len(path) and path[j + 1][0] == s[0] and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == step:
                j += 1
            if not all(own[p] for p in path[i:j + 1]):
                tracks.append((s[0], at(s), at(path[j])))
            i = j
        done.append((net, tracks, vias))
        for k, p, r in tracks:             # later connections must keep clear of this one
            for kind, g in (("track", GAP + TRACK), ("via", GAP + TRACK / 2 + VIA / 2), ("own", TRACK / 2)):
                p_, r_ = np.array(p), np.array(r)
                e = (r_ - p_) / max(np.linalg.norm(r_ - p_), 1e-9)
                o = np.array([-e[1], e[0]])
                D[kind].append((k, net, [tuple(p_ - e * g + o * g), tuple(r_ + e * g + o * g), tuple(r_ + e * g - o * g), tuple(p_ - e * g - o * g)]))
        for x, y in vias:
            for kind, g in (("track", VIA / 2 + GAP + TRACK / 2), ("via", VIA + GAP), ("own", VIA / 2)):
                D[kind] += [(k, net, [(x + g * np.cos(w) * 1.03, y + g * np.sin(w) * 1.03) for w in np.arange(0, 2 * np.pi, .4)]) for k in range(4)]
            D["holes"].append((x, y, HOLE / 2))
        print("found  ", what, "%d pieces, %d vias" % (len(tracks), len(vias)))
    for w in left:
        print("NO WAY ", w)
    with open(os.path.join(folder, "out", "patch_out.json"), "w") as f:
        json.dump(done, f)


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1]) if os.path.isdir(sys.argv[1]) else os.path.join(HERE, "..", sys.argv[1])
    folder = os.path.normpath(folder)
    if len(sys.argv) == 3:
        {"dump": dump, "write": write}[sys.argv[2]](folder)
    else:
        subprocess.run([KICAD, os.path.abspath(__file__), folder, "dump"], check=True)
        solve(folder, [sys.argv[i:i + 5] for i in range(2, len(sys.argv), 5)])
        subprocess.run([KICAD, os.path.abspath(__file__), folder, "write"], check=True)
