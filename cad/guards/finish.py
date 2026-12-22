"""Make the print-ready guard: freecadcmd cad/guards/finish.py"""
import os

import Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
m = Mesh.Mesh(os.path.join(HERE, "out", "guard_full.stl"))
full = m.CountFacets


def clean(q):
    return q.isSolid() and q.countComponents() == 1 and not q.hasNonManifolds() and not q.hasSelfIntersections()


for amount in (0.6, 0.45, 0.3, 0):
    s = m.copy()
    if amount:
        s.decimate(0.01, amount)
    if clean(s):
        break
good = clean(s) and abs(s.Volume / m.Volume - 1) < 0.005
if good:
    s.write(os.path.join(HERE, "guard.stl"))
print("RESULT %s %d of %d triangles, volume %.2f cm3" % ("PASS one closed skin, saved guard.stl:" if good else "FAIL", s.CountFacets, full, s.Volume / 1000))
