"""Simple, exact 3D models of every bought part.

Run it with FreeCAD, no window needed:
    freecadcmd cad/bought_parts.py

It draws each part, compares it with the maker's sizes, checks that nothing
overlaps in the drone's layout, and saves the parts in cad/parts/.

Sizes come from pcb/dimensions.json. Every part is drawn the way it sits in the
drone (x forward, y left, z up), centred on x and y, with its lowest point at
z = 0. The scanner is centred on the point it turns around. Values marked "estimate" are not in the maker's documents.
"""
import json
import math
import os

import Part
from FreeCAD import Placement, Rotation, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "..", "pcb", "dimensions.json"), encoding="utf-8") as f:
    DIM = json.load(f)
BOUGHT = DIM["bought_parts"]
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rod(d, h, x=0, y=0, z=0, axis=Z):
    return Part.makeCylinder(d / 2, h, V(x, y, z), axis)


def rounded(size, r, edges="z"):
    """A box centred on x and y, rounded on its upright edges or on all of them."""
    x, y, z = size
    b = box(-x / 2, x / 2, -y / 2, y / 2, 0, z)
    es = [e for e in b.Edges if edges == "all" or abs(e.tangentAt(e.FirstParameter).z) > 0.9]
    return b.makeFillet(r, es)


def corners(px, py):
    return [(sx * px / 2, sy * py / 2) for sx in (1, -1) for sy in (1, -1)]


def computer():
    p = BOUGHT["computer"]
    (x, y), t = p["size"], p["thickness"]
    s = rounded((x, y, t), 3)
    for cx, cy in corners(*p["holes"]["pattern"]):
        s = s.cut(rod(p["holes"]["diameter"], t, cx, cy))
    # Processor, HDMI and two USB sockets. They overhang the long edge by 1 mm.
    # Heights are within the 4 mm we reserve above the board.
    s = s.fuse(box(-9, 6, -6, 9, t, t + 1.2))
    for cx, w in ((-20.1, 10.5), (8.9, 8), (21.5, 8)):
        s = s.fuse(box(cx - w / 2, cx + w / 2, -y / 2 - 1, -y / 2 + 5, t, t + 3))
    return s


def battery():
    return rounded(BOUGHT["battery"]["size"], 3, "all")


def scanner():
    """Origin is the turning centre. The single ear points forward, the plug faces back."""
    x, y, h = BOUGHT["scanner"]["size"]
    w, head_h, head_d = 38.5, 12.6, 35.29
    front = 26.87
    middle = front - x + w / 2
    s = rounded((w, w, h - head_h), 3)
    s.translate(V(middle, 0, 0))
    holes = [(23.3, 0), (-8.62, 23.4), (-8.62, -23.4)]
    for hx, hy in holes:
        # An ear: a round end joined to the body.
        r = (front - hx) if hy == 0 else y / 2 - abs(hy)
        s = s.fuse(rod(2 * r, 3.5, hx, hy))
        inner = box(hx - 8, hx, -r, r, 0, 3.5) if hy == 0 else box(
            hx - r, hx + r, min(hy, hy * 0.7), max(hy, hy * 0.7), 0, 3.5)
        s = s.fuse(inner)
    for hx, hy in holes:
        s = s.cut(rod(2.5, 3.5, hx, hy))
    wide = head_d / 2 + head_h * math.tan(math.radians(2))
    return s.fuse(Part.makeCone(wide, head_d / 2, head_h, V(0, 0, h - head_h)))


def position_sensor():
    """Looks down: the two lens tubes are at the bottom."""
    p = BOUGHT["position_sensor"]
    x, y, h = p["size"]
    tube, t = 10.0, 1.28
    s = rounded((x, y, t), 2.5)
    for cx, cy in corners(*p["holes"]["pattern"]):
        s = s.cut(rod(p["holes"]["diameter"], t, cx, cy))
    s.translate(V(0, 0, tube))
    for cx in (-5.02, 5.02):
        s = s.fuse(rod(8, tube, cx, -3.0).cut(rod(5, tube, cx, -3.0)))
    # Plug on the back, height taken up to the maker's overall size.
    return s.fuse(box(-4, 4, 1, 7, tube + t, h))


def camera():
    """Looks forward: the lens is at the front, the cable socket at the top."""
    p = BOUGHT["camera"]
    depth, y, z = p["size"]
    z = 23.86
    back = -depth / 2 + 2.6
    s = box(back, back + 1.1, -y / 2, y / 2, 0, z)
    hz = 9.36          # lower pair of holes; the upper pair is 12.5 mm higher
    for cy in (-10.5, 10.5):
        for cz in (hz, hz + p["holes"]["pattern"][1]):
            s = s.cut(rod(p["holes"]["diameter"], 1.1, back, cy, cz, X))
    lens = 23.86 - 14.4
    s = s.fuse(box(back + 1.1, back + 5.5, -5.45, 5.45, lens - 5.45, lens + 5.45))
    s = s.fuse(rod(8.5, depth / 2 - back - 5.5, back + 5.5, 0, lens, X))
    return s.fuse(box(-depth / 2, back, -11.5, 11.5, 0.4, 6.9))


def depth_sensor():
    """Looks forward, stands on its long edge."""
    t, y, z = 1.6, 17.78, 12.7
    s = box(-1.285, -1.285 + t, -y / 2, y / 2, 0, z)
    for cy in (-6.35, 6.35):
        s = s.cut(rod(2.18, t, -1.285, cy, 10.16, X))
    return s.fuse(box(-1.285 + t, 1.285, -3.2, 3.2, 4, 7))


def motor():
    p = BOUGHT["motor"]
    h, d = p["body_height"], p["diameter"]
    holes = p["holes"]
    s = rod(16.5, 2.2).fuse(rod(9, 5.5))
    s = s.fuse(rod(20, 2, z=3.4).fuse(rod(d, 5.14, z=5.4)))
    s = s.fuse(Part.makeCone(d / 2, d / 2 - 3, h - 10.54, V(0, 0, 10.54)))
    s = s.fuse(rod(p["shaft_diameter"], p["shaft_above_body"], z=h))
    # Wires leave towards +x.
    s = s.fuse(box(5, 14.4, -3.2, 3.2, 0.1, 3.2))
    for i in range(holes["count"]):
        a = math.radians(holes["degrees_from_wires"] + 90 * i)
        r = holes["circle_diameter"] / 2
        s = s.cut(rod(holes["diameter"], 2.2, r * math.cos(a), r * math.sin(a)))
    return s


def propeller(direction=1):
    """direction 1 turns anticlockwise seen from above, -1 clockwise."""
    p = BOUGHT["propeller"]
    tip, hub_h = p["diameter"] / 2, p["hub_thickness"]
    hub_d = 13.0                                        # estimate
    outline = [(0.07, 8), (0.3, 13), (0.55, 13.5), (0.8, 11), (0.95, 7), (0.9995, 4)]   # estimate
    sections = []
    for i in range(15):
        frac = 0.07 + i * (0.9995 - 0.07) / 14
        (f0, c0), (f1, c1) = next(q for q in zip(outline, outline[1:]) if frac <= q[1][0] + 1e-9)
        chord = c0 + (c1 - c0) * (frac - f0) / (f1 - f0)
        r = frac * tip
        # The blade twists so that every part of it climbs one pitch per turn.
        angle = min(math.degrees(math.atan2(p["pitch"], 2 * math.pi * r)), 32)
        e = Part.Wire(Part.Ellipse(V(), chord / 2, max(0.45, 0.075 * chord)).toShape())
        upright = Rotation(Y, Z, X, "ZXY")
        e.Placement = Placement(V(r, 0, hub_h / 2), Rotation(X, direction * angle).multiply(upright))
        sections.append(e)
    blade = Part.makeLoft(sections, True, True)
    s = rod(hub_d, hub_h)
    for i in range(p["blades"]):
        b = blade.copy()
        b.rotate(V(), Z, 360 / p["blades"] * i)
        s = s.fuse(b)
    return s.cut(rod(1.5, hub_h))


def receiver():
    return rounded(BOUGHT["receiver"]["size"], 0.8)


# part: (how to draw it, expected x, y, z size, how close it must be)
m, pr = BOUGHT["motor"], BOUGHT["propeller"]
PARTS = {
    "computer": (computer, (65, 31, 4.4), 0.05),
    "battery": (battery, BOUGHT["battery"]["size"], 0.05),
    "scanner": (scanner, BOUGHT["scanner"]["size"], 0.05),
    "position_sensor": (position_sensor, BOUGHT["position_sensor"]["size"], 0.05),
    "camera": (camera, (11.5, 25, 23.86), 0.05),
    "depth_sensor": (depth_sensor, (2.57, 17.78, 12.7), 0.05),
    "motor": (motor, (26.75, 24.7, 19.2), 0.05),
    "propeller": (propeller, None, None),
    "receiver": (receiver, BOUGHT["receiver"]["size"], 0.05),
}


def placed(shapes):
    """Every positioned part in the drone, as (name, shape)."""
    out = []
    for name, s in shapes.items():
        if "position" in BOUGHT[name]:
            s = s.copy()
            s.translate(V(*BOUGHT[name]["position"]))
            out.append((name, s))
    for i, (x, y) in enumerate(m["centres"]):
        mo = shapes["motor"].copy()
        # Wires point to the middle, turned a little so the screws sit evenly about the arm.
        mo.rotate(V(), Z, math.degrees(math.atan2(-y, -x)) + 45 - m["holes"]["degrees_from_wires"])
        mo.translate(V(x, y, 0))
        p = propeller(1 if x * y > 0 else -1)
        p.translate(V(x, y, m["body_height"]))
        out += [("motor %d" % (i + 1), mo), ("propeller %d" % (i + 1), p)]
    for k, b in DIM["boards"].items():
        s = rounded((*b["size"], b["thickness"]), b["corner_radius"])
        for cx, cy in corners(*b["holes"]["pattern"]):
            s = s.cut(rod(b["holes"]["diameter"], b["thickness"], cx, cy))
        s.translate(V(*b["position"]))
        out.append(("board " + k, s))
    return out


def radius(shape):
    return max(math.hypot(v.x, v.y) for v in shape.tessellate(0.05)[0])


def main():
    ok = True

    def check(text, good):
        nonlocal ok
        ok &= bool(good)
        print(("PASS  " if good else "FAIL  ") + text)

    shapes = {}
    os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
    for name, (draw, size, tol) in PARTS.items():
        s = shapes[name] = draw().removeSplitter()
        b = s.BoundBox
        got = (b.XLength, b.YLength, b.ZLength)
        good = s.isValid() and len(s.Solids) == 1
        if size:
            good &= all(abs(g - w) <= tol for g, w in zip(got, size))
            check("%-16s %.2f x %.2f x %.2f mm, wanted %s" % (name, *got, " x ".join("%g" % w for w in size)), good)
        else:
            d = 2 * radius(s)
            check("%-16s diameter %.2f mm, wanted %g" % (name, d, pr["diameter"]), good and abs(d - pr["diameter"]) < 0.1)
            for d in (1, -1):
                zs = [v.z for v in propeller(d).tessellate(0.05)[0]]
                check("%-16s blades %.1f mm tall, turning %s" % (name, max(zs) - min(zs), "left" if d > 0 else "right"),
                      max(zs) - min(zs) < 7)
        s.exportStep(os.path.join(HERE, "parts", name + ".step"))

    everything = placed(shapes)
    clashes = []
    for i, (n1, s1) in enumerate(everything):
        for n2, s2 in everything[i + 1:]:
            if s1.BoundBox.intersect(s2.BoundBox) and s1.common(s2).Volume > 0.01:
                clashes.append("%s and %s" % (n1, n2))
    check("%d parts in place, overlaps: %s" % (len(everything), ", ".join(clashes) or "none"), not clashes)
    # Guards are rings around the propellers, so nothing may come near them.
    guard = DIM["guard_outer_radius"]
    gap, who = min((min(math.hypot(v.x - x, v.y - y) for v in s.tessellate(0.1)[0]) - guard, n)
                   for n, s in everything if not n.startswith(("motor", "propeller"))
                   for x, y in m["centres"])
    check("closest to a propeller guard: %s, %.1f mm away" % (who, gap), gap >= 3)
    print("ALL PASS" if ok else "SOMETHING FAILED")


if os.path.basename(__file__) == "bought_parts.py" and __name__ != "bought_parts_module":
    main()
