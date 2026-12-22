"""Save points on the surface of every placed part, for the clearance check.

    freecadcmd cad/concepts/part_points.py
"""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, "..", "bought_parts.py")
g = {"__file__": src, "__name__": "bought_parts_module"}
with open(src, encoding="utf-8") as f:
    exec(compile(f.read(), src, "exec"), g)
shapes = {n: v[0]() for n, v in g["PARTS"].items()}
out = {}
for name, s in g["placed"](shapes):
    pts = set()
    v, tris = s.tessellate(0.2)
    for t in tris:
        a, b, c = (v[i] for i in t)
        n = min(60, int(max((a - b).Length, (b - c).Length, (c - a).Length) / 1.5) + 1)
        for i in range(n + 1):
            for j in range(n + 1 - i):
                p = a + (b - a) * (i / n) + (c - a) * (j / n)
                pts.add((round(p.x, 1), round(p.y, 1), round(p.z, 1)))
    out[name] = sorted(pts)
os.makedirs(os.path.join(here, "out"), exist_ok=True)
with open(os.path.join(here, "out", "part_points.json"), "w") as f:
    json.dump(out, f)
print("saved", {k: len(v) for k, v in out.items()})
