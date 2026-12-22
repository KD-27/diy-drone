"""Make the smaller, print-ready frame.stl and check it is one closed skin.

    freecadcmd cad/frame/finish.py
"""
import os

import Mesh

here = os.path.dirname(os.path.abspath(__file__))
m = Mesh.Mesh(os.path.join(here, "frame_full.stl"))
full, volume = m.CountFacets, m.Volume


def clean(m):
    return m.isSolid() and not m.hasNonManifolds() and not m.hasSelfIntersections() and m.countComponents() == 1


print("RESULT full detail: %d triangles, %s" % (full, "clean" if clean(m) else "NOT CLEAN"))
for amount in (0.6, 0.45, 0.3, 0):
    s = m.copy()
    if amount:
        s.decimate(0.01, amount)
    if clean(s):
        break
good = clean(s) and abs(s.Volume / volume - 1) < 0.005
text = "%d triangles, volume within %.2f%% of full detail" % (s.CountFacets, abs(s.Volume / volume - 1) * 100)
if good:
    s.write(os.path.join(here, "frame.stl"))
    print("RESULT PASS one closed skin, saved frame.stl: " + text)
else:
    print("RESULT FAIL not one closed skin, frame.stl not saved: " + text)
