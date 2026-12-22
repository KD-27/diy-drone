"""Lighter copies of the frame and guard for the simulation, and a last check of
every file for printing and cutting: freecadcmd cad/export/meshes.py"""
import os
import re

import Mesh
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(HERE, "..")
ok = True
for name, src, keep in (("frame", "frame/frame.stl", 16000), ("guard", "guards/guard.stl", 9000)):
    m = Mesh.Mesh(os.path.join(CAD, src))
    s = m.copy()
    s.decimate(keep)
    good = abs(s.Volume / m.Volume - 1) < .02
    ok &= good
    s.write(os.path.join(HERE, name + "_sim.stl"))
    print("RESULT %s %s_sim.stl %d triangles, volume within %.2f%%" % ("PASS" if good else "FAIL", name, s.CountFacets, 100 * abs(s.Volume / m.Volume - 1)))
for f in ("frame/frame.stl", "guards/guard.stl", "carbon/camera_post.stl", "carbon/depth_clip.stl", "carbon/foot.stl"):
    m = Mesh.Mesh(os.path.join(CAD, f))
    b = m.BoundBox
    good = m.isSolid() and m.countComponents() == 1 and max(b.XLength, b.YLength) < 220
    ok &= good
    print("RESULT %s print %s: closed, %.0f x %.0f x %.0f mm" % ("PASS" if good else "FAIL", f, b.XLength, b.YLength, b.ZLength))
s = Part.read(os.path.join(CAD, "carbon", "carbon_frame.step"))
good = s.isValid() and len(s.Solids) > 10
ok &= good
print("RESULT %s carbon_frame.step: %d solids" % ("PASS" if good else "FAIL", len(s.Solids)))
for f in ("main_plate_2mm", "side_rail_3mm_cut_2", "arm_4mm_cut_4"):
    t = open(os.path.join(CAD, "carbon", f + ".dxf")).read().split("\n")
    ends = {}
    circles = 0
    import math
    for i, w in enumerate(t):
        if w in ("LINE", "ARC", "CIRCLE") and t[i - 1] == "0":
            d = {}
            for a, b in zip(t[i + 3::2], t[i + 4::2]):
                if a == "0":
                    break
                d[a] = float(b)
            if w == "CIRCLE":
                circles += 1
                continue
            p = [(d["10"], d["20"]), (d["11"], d["21"])] if w == "LINE" else [
                (d["10"] + d["40"] * math.cos(math.radians(d[k])), d["20"] + d["40"] * math.sin(math.radians(d[k]))) for k in ("50", "51")]
            for q in p:
                hit = next((e for e in ends if math.dist(e, q) < .003), None)
                ends[hit or q] = ends.get(hit or q, 0) + 1
    good = bool(ends) and all(n == 2 for n in ends.values())
    ok &= good
    print("RESULT %s cut %s.dxf: outline closed, %d round holes" % ("PASS" if good else "FAIL", f, circles))
print("RESULT " + ("ALL PASS" if ok else "SOMETHING FAILED"))
