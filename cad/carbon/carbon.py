"""The alternative frame: carbon fibre plates and arms with a few printed parts.

    freecadcmd cad/carbon/carbon.py

It holds every bought part, and the propeller guards, at the same points as the
printed frame. Saves STEP, DXF and STL files and prints its checks.
"""
import json
import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(HERE, "..", "bought_parts.py")
g = {"__file__": src, "__name__": "bought_parts_module"}
with open(src, encoding="utf-8") as f:
    exec(compile(f.read(), src, "exec"), g)
DIM = g["DIM"]
M = 88.4

# --- Sizes you can change (mm) -------------------------------------------
PLATE = 2.0          # main plate, from z = -2 to 0
RAIL = 3.0           # one rail along each side ties the arms' roots together
ARM = 4.0            # arms sit under it, from z = -6 to -2
ARM_W = 13.0         # width of an arm at its root
ARM_TIP = 10.0       # width near the motor
PAD_R = 10.0
ROOT = (29, 32)      # inner end of an arm; the battery is 37 wide
BOLTS = (4, 24)      # where the two M3 bolts sit along the arm, from ROOT
CARBON, PLASTIC = 1.6e-3, 1.27e-3     # g per mm3
E_CARBON = 50000.0   # N/mm2: careful value for cross-ply sheet, bent along an arm at 45 degrees to the drone

along = V(M - ROOT[0], M - ROOT[1], 0)
LENGTH = along.Length
along.normalize()
side = V(-along.y, along.x, 0)


def face(points):
    p = [V(*q) if not isinstance(q, V) else q for q in points]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(p, p[1:] + p[:1])) < 0:
        p.reverse()                                    # all outlines face up, so they merge
    return Part.Face(Part.makePolygon(p + p[:1]))


def one(s):
    """The single face inside a result, whatever it is wrapped in."""
    assert len(s.Faces) == 1, "expected one outline, got %d" % len(s.Faces)
    return s.Faces[0]


def round_off(f, inner, outer):
    """Round every inside corner, then every outside corner."""
    for r in (inner, -inner, -outer, outer):
        f = one(f.makeOffset2D(r))
    return f


def disc(x, y, r):
    return Part.Face(Part.Wire(Part.makeCircle(r, V(x, y, 0))))


def join(shapes):
    s = shapes[0].fuse(shapes[1:]).removeSplitter()
    return one(s)


def slab(f, z0, z1):
    f = f.copy()
    f.translate(V(0, 0, z0 - f.BoundBox.ZMin))
    return f.extrude(V(0, 0, z1 - z0))


def drill(f, holes):
    return f.cut([disc(x, y, d / 2) for x, y, d in holes])


def arm_face():
    a, b = V(*ROOT, 0), V(M, M, 0)
    body = face([a + side * ARM_W / 2, b + side * ARM_TIP / 2, b - side * ARM_TIP / 2, a - side * ARM_W / 2])
    f = round_off(join([body, disc(*ROOT, ARM_W / 2), disc(M, M, PAD_R)]), 14, 2)
    base = math.radians(45 + 180)
    holes = [(M, M, 5.6)] + [(M + 6 * math.cos(base + math.pi / 4 + i * math.pi / 2), M + 6 * math.sin(base + math.pi / 4 + i * math.pi / 2), 2.3) for i in range(4)]
    holes += [((a + along * q).x, (a + along * q).y, 3.2) for q in BOLTS]
    foot = a + along * (LENGTH - 19)
    return drill(f, holes + [(foot.x, foot.y, 3.2)])


def plate_face():
    a = V(*ROOT, 0)
    parts = [face([(-34, -24, 0), (38, -24, 0), (38, 24, 0), (-34, 24, 0)]),
             face([(-34, -15.5, 0), (-91, -15.5, 0), (-91, 15.5, 0), (-34, 15.5, 0)]),       # tail
             face([(38, -13, 0), (52.5, -9, 0), (52.5, 9, 0), (38, 13, 0)])]                 # nose
    for sx in (1, -1):
        for sy in (1, -1):
            def q(v):
                return V(sx * v.x, sy * v.y, 0)
            e = a + along * (BOLTS[1] + 1)
            w = ARM_W / 2 + .5
            s = V(12, 14, 0)
            parts.append(face([q(s + side * w), q(e + side * w), q(e - side * w), q(s - side * w)]))
            parts.append(disc(sx * e.x, sy * e.y, w))
    f = round_off(join(parts), 9, 2.5)
    holes = []
    for sx in (1, -1):
        for sy in (1, -1):
            holes += [(sx * (a + along * q).x, sy * (a + along * q).y, 3.2) for q in BOLTS]
            holes.append((sx * 15.25, sy * 15.25, 3.2))
        holes += [(x, sx * 11.5, 2.7) for x in (-87.5, -29.5)] + [(x, sx * 6, 2.3) for x in (-62.15, -37.85)]
        holes += [(34, sx * 8, 2.3), (49, sx * 6, 2.3)]
    holes += [(23.3, 0, 2.7), (-8.62, 23.4, 2.7), (-8.62, -23.4, 2.7)]
    f = drill(f, holes)
    slots = [face([(1, s * 19.6, 0), (19, s * 19.6, 0), (19, s * 22.4, 0), (1, s * 22.4, 0)]) for s in (1, -1)]
    # Openings that save weight and let air through.
    slots += [round_off(face([(-9, -9, 0), (12, -9, 0), (12, 9, 0), (-9, 9, 0)]), 1, 5),
              round_off(face([(-82, -9, 0), (-68, -9, 0), (-68, 9, 0), (-82, 9, 0)]), 1, 4),
              round_off(face([(-57, -9, 0), (-43, -9, 0), (-43, 9, 0), (-57, 9, 0)]), 1, 4)]
    return f.cut(slots)


def rail_face():
    a = V(*ROOT, 0)
    w = ARM_W / 2
    parts = [face([(-ROOT[0], 26, 0), (ROOT[0], 26, 0), (ROOT[0], 38, 0), (-ROOT[0], 38, 0)])]
    holes = []
    for sx in (1, -1):
        p, q = (V(sx * (a + along * b).x, (a + along * b).y, 0) for b in BOLTS)
        d = V(sx * side.x, side.y, 0) * w
        parts += [face([p + d, q + d, q - d, p - d]), disc(q.x, q.y, w), disc(p.x, p.y, w)]
        holes += [(v.x, v.y, 3.2) for v in (p, q)]
    f = round_off(join(parts), 9, 2)
    return drill(f, holes).cut([round_off(face([(-15, 30, 0), (15, 30, 0), (15, 34, 0), (-15, 34, 0)]), .5, 1.9)])


def turned(s, sx, sy):
    m = FreeCAD.Matrix()
    m.scale(sx, sy, 1)
    return s.transformGeometry(m) if (sx, sy) != (1, 1) else s


def rod(x, y, z0, z1, d, hole=0):
    c = Part.makeCylinder(d / 2, z1 - z0, V(x, y, z0))
    return c.cut(Part.makeCylinder(hole / 2, z1 - z0, V(x, y, z0))) if hole else c


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def tube_x(y, z, x0, x1, d):
    return Part.makeCylinder(d / 2, x1 - x0, V(x0, y, z), V(1, 0, 0))


arm_f, plate_f = arm_face(), plate_face()
arm = slab(arm_f, -PLATE - ARM, -PLATE)
plate = slab(plate_f, -PLATE, 0)
# Printed: camera post, depth sensor clip, feet.
post = box(34, -13, 0, 42.2, 13, 24.5).fuse(box(30, -12, 0, 39, 12, 2.6)).removeSplitter()
post = post.cut([box(33, -8, 2.6, 43, 8, 25), box(39.1, -12.4, -1, 43, 12.4, 7.7)] + [tube_x(s * 10.5, z, 33, 43, 2.2) for s in (1, -1) for z in (9.36, 21.86)] + [rod(34, s * 8, -1, 4, 2.3) for s in (1, -1)])
post = post.Solids[0]
clip = box(47.3, -8.5, -9, 54, 8.5, -PLATE).cut([box(47, -4, -10, 55, 4, -5)] + [tube_x(s * 6.35, -5.84, 47, 55, 2.2) for s in (1, -1)] + [rod(49, s * 6, -10, 0, 2.3) for s in (1, -1)]).removeSplitter()
ft = V(*ROOT, 0) + along * (LENGTH - 19)
foot = Part.makeCone(3.2, 5.5, 36, V(ft.x, ft.y, -42)).cut(Part.makeCylinder(2, 6, V(ft.x, ft.y, -12)))
four = ((1, 1), (1, -1), (-1, 1), (-1, -1))
metal = [rod(x, y, 0, 26, 4.5, 2.5) for x, y in ((23.3, 0), (-8.62, 23.4), (-8.62, -23.4))]        # aluminium
metal += [rod(sx * 15.25, sy * 15.25, 0, 3, 5.5, 3) for sx, sy in four]
nylon = [rod(x, s * 11.5, 0, 4, 5, 2.5) for x in (-87.5, -29.5) for s in (1, -1)]
nylon += [rod(x, s * 6, -5.2, -PLATE, 4.5, 2.3) for x in (-62.15, -37.85) for s in (1, -1)]
rail = slab(one(rail_face()), 0, RAIL)
pieces = {"main plate": plate, "side rail 1": rail, "side rail 2": turned(rail, 1, -1), "camera post": post, "depth sensor clip": clip}
for i, (sx, sy) in enumerate(four):
    pieces["arm %d" % (i + 1)] = turned(arm, sx, sy)
    pieces["foot %d" % (i + 1)] = turned(foot, sx, sy)
for i, s in enumerate(metal + nylon):
    pieces["spacer %d" % (i + 1)] = s

ok = True


def check(text, good):
    global ok
    ok &= bool(good)
    print(("RESULT PASS  " if good else "RESULT FAIL  ") + text)


check("every piece is one valid solid", all(s.isValid() and len(s.Solids) == 1 for s in pieces.values()))
shapes = {n: v[0]() for n, v in g["PARTS"].items()}
clash = []
for n, p in g["placed"](shapes):
    for k, s in pieces.items():
        if p.BoundBox.intersect(s.BoundBox):
            c = p.common(s).Volume
            if c > .5:
                clash.append("%s / %s %.1f mm3" % (n, k, c))
names = list(pieces)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        if pieces[a].BoundBox.intersect(pieces[b].BoundBox) and pieces[a].common(pieces[b]).Volume > .5:
            clash.append(a + " / " + b)
check("nothing overlaps %s" % (clash or ""), not clash)
grams = {n: s.Volume * (CARBON if n.startswith(("main", "arm", "side")) else PLASTIC) for n, s in pieces.items()}
for i in range(len(metal)):
    grams["spacer %d" % (i + 1)] *= 2.7 / 1.27
SCREWS = 12.0
total = sum(grams.values()) + SCREWS
check("weight %.0f g with about %d g of screws, limit 160 g" % (total, SCREWS), total <= 160)
# Bending: an arm held at its outer bolt, and the short plate wing that holds the arm.
free = LENGTH - BOLTS[1]
thrust, crash = .619 * 9.81, .636 * 9.81 * 20 / 2
w = (ARM_W + ARM_TIP) / 2
I = w * ARM**3 / 12
root_i = (2 * ARM_W * PLATE**3 + 12 * RAIL**3) / 12
bend_arm = thrust * free**3 / (3 * E_CARBON * I)
wing = BOLTS[1] - BOLTS[0]
both = ARM_W * (ARM**3 + PLATE**3 + RAIL**3) / 12          # not glued, so the layers slide
moment = thrust * (free + wing)
bend_wing = moment * wing / (E_CARBON * both) * (free + wing / 2)
inner = 14.0                                     # plate alone, from the arm's inner bolt to the board stack
bend_plate = thrust * LENGTH * inner / (E_CARBON * root_i) * (LENGTH + inner / 2)
bend = bend_arm + bend_wing + bend_plate
check("arms bend %.2f mm at full power (arm %.2f, joint %.2f, plate %.2f), at most 1" % (bend, bend_arm, bend_wing, bend_plate), bend <= 1)
mass = (18.4 + 2.8 + 11.4 + grams["arm 1"] * .3) / 1000
shake = math.sqrt(thrust / bend * 1000 / mass) / 2 / math.pi
check("arms shake at about %.0f per second, at least 80" % shake, shake >= 80)
stress = crash * math.sin(math.pi / 4) * free * 6 / (ARM * w**2)
check("20 g head-on crash: %.0f N/mm2 in the arm, carbon sheet takes 300" % stress, stress < 150)
bb = plate.BoundBox
print("RESULT main plate %.0f x %.0f mm, each arm %.0f mm long" % (bb.XLength, bb.YLength, LENGTH + PAD_R + ARM_W / 2))
print("RESULT weights " + ", ".join("%s %.1f" % (n, w_) for n, w_ in grams.items() if not n.endswith((" 2", " 3", " 4"))))

out = lambda n: os.path.join(HERE, n)
Part.makeCompound(list(pieces.values())).exportStep(out("carbon_frame.step"))
for n, s in (("camera_post", post), ("depth_clip", clip), ("foot", foot)):
    s.exportStl(out(n + ".stl"))


def dxf(path, face_, name):
    """Plain DXF with lines, arcs and circles, in mm."""
    t = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    count = 0
    for wire in face_.Wires:
        for e in wire.Edges:
            c, a, b = e.Curve, e.valueAt(e.FirstParameter), e.valueAt(e.LastParameter)
            if isinstance(c, Part.Circle):
                o = c.Center
                if len(wire.Edges) == 1:
                    t += ["0", "CIRCLE", "8", name, "10", "%.4f" % o.x, "20", "%.4f" % o.y, "40", "%.4f" % c.Radius]
                else:
                    mid = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
                    s, m_, q = (math.degrees(math.atan2(p.y - o.y, p.x - o.x)) % 360 for p in (a, mid, b))
                    if (m_ - s) % 360 > (q - s) % 360:
                        s, q = q, s
                    t += ["0", "ARC", "8", name, "10", "%.4f" % o.x, "20", "%.4f" % o.y, "40", "%.4f" % c.Radius, "50", "%.4f" % s, "51", "%.4f" % q]
            else:
                pts = [a, b] if isinstance(c, Part.Line) else e.discretize(Deflection=.01)
                for p, q in zip(pts[:-1], pts[1:]):
                    t += ["0", "LINE", "8", name, "10", "%.4f" % p.x, "20", "%.4f" % p.y, "11", "%.4f" % q.x, "21", "%.4f" % q.y]
            count += 1
    with open(path, "w", newline="\r\n") as fh:
        fh.write("\n".join(t + ["0", "ENDSEC", "0", "EOF", ""]))
    return count


print("RESULT DXF edges: plate %d, arm %d, rail %d" % (dxf(out("main_plate_2mm.dxf"), plate_f, "CUT"), dxf(out("arm_4mm_cut_4.dxf"), arm_f, "CUT"), dxf(out("side_rail_3mm_cut_2.dxf"), one(rail_face()), "CUT")))
mm = {n: {"mass": grams[n] / 1000, "centre": list(s.Solids[0].CenterOfMass),
          "inertia": [[s.Solids[0].MatrixOfInertia.A[4 * i + j] * grams[n] / 1000 / s.Volume for j in range(3)] for i in range(3)]} for n, s in pieces.items()}
with open(out("mass.json"), "w") as fh:
    json.dump(mm, fh, indent=1)
print("RESULT " + ("ALL PASS" if ok else "SOMETHING FAILED"))
