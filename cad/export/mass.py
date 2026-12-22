"""Weight, balance and inertia of the whole drone, for the simulation.

    python cad/export/mass.py

Combines the measured meshes of our own parts with the weights in
parts/parts.csv. Bought parts count as solid boxes or cylinders. Units: kg, m.
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
with open(os.path.join(ROOT, "pcb", "dimensions.json")) as f:
    DIM = json.load(f)
with open(os.path.join(ROOT, "parts", "parts.csv"), encoding="utf-8") as f:
    GRAMS = {r["item"]: float(r["grams_each"]) for r in csv.DictReader(f)}
PETG = 1270.0            # kg/m3


def stl(path):
    raw = np.fromfile(os.path.join(ROOT, path), np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    return raw["p"].astype(float) / 1000


def solid(tri, density):
    """Mass, centre and inertia about the centre, exactly, from a closed mesh."""
    det = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2]))
    vol = det.sum() / 6
    s = tri.sum(1)
    c = (det[:, None] * s).sum(0) / 24 / vol
    xx = (np.einsum("i,ij,ik->jk", det, s, s) + np.einsum("i,inj,ink->jk", det, tri, tri)) / 120
    xx -= vol * np.outer(c, c)
    return density * vol, c, density * (np.trace(xx) * np.eye(3) - xx)


def box(mass, size, centre):
    x, y, z = np.array(size) / 1000
    return mass, np.array(centre, float) / 1000, mass / 12 * np.diag([y * y + z * z, x * x + z * z, x * x + y * y])


def combine(items):
    m = sum(i[0] for i in items)
    c = sum(i[0] * i[1] for i in items) / m
    out = np.zeros((3, 3))
    for q, p, i in items:
        d = p - c
        out += i + q * (d @ d * np.eye(3) - np.outer(d, d))
    return m, c, out


def common():
    b, k = DIM["bought_parts"], DIM["boards"]
    g = {n: v / 1000 for n, v in GRAMS.items()}

    def placed(name, mass):
        s, p = b[name]["size"], b[name]["position"]
        return box(mass, (*s, b[name].get("thickness", 1)) if len(s) == 2 else s, (p[0], p[1], p[2] + (s[2] / 2 if len(s) == 3 else 1)))
    items = {
        "battery": placed("battery", g["Battery"]), "laser scanner": placed("scanner", g["Laser scanner"]),
        "position sensor": placed("position_sensor", g["Optical flow and height sensor"]),
        "computer": placed("computer", g["Onboard computer"] + g["Memory card"]),
        "camera": placed("camera", g["Camera"] + g["Camera cable"]), "depth sensor": placed("depth_sensor", g["Forward depth sensor"]),
        "receiver": box(g["Radio receiver"], (13, 11, 3), (-80, 0, -4)),
        # Wire, screws and plug are spread through the body, a little behind the middle.
        "wiring and hardware": box(g["Wiring and hardware"], (120, 60, 20), (-15, 0, 2)),
    }
    for n in "ABC":
        s, p = k[n]["size"], k[n]["position"]
        items["board " + n] = box(g["Board " + n], (*s, 5), (p[0], p[1], p[2] + 1))
    guard = solid(stl("cad/guards/guard.stl"), PETG)
    for i, (x, y) in enumerate(b["motor"]["centres"]):
        a = np.arctan2(y, x)
        r = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        items["guard %d" % (i + 1)] = (guard[0], r @ guard[1] + np.array([x, y, 0]) / 1000, r @ guard[2] @ r.T)
        items["motor %d" % (i + 1)] = box(g["Motors"], (21, 21, 14.7), (x, y, 7.35))
        items["propeller %d" % (i + 1)] = box(g["Propellers"] / 4, (60, 60, 4), (x, y, 17.5))
    return items


def main():
    frame = {"printed": {"frame": solid(stl("cad/frame/frame.stl"), PETG)}}
    with open(os.path.join(ROOT, "cad", "carbon", "mass.json")) as f:
        c = json.load(f)
    # FreeCAD gives the carbon pieces in mm.
    frame["carbon"] = {n: (v["mass"], np.array(v["centre"]) / 1000, np.array(v["inertia"]) / 1e6) for n, v in c.items()}
    frame["carbon"]["screws"] = box(.012, (120, 90, 6), (0, 0, -3))
    out = {}
    for name, own in frame.items():
        items = {**common(), **own}
        m, c, i = combine(list(items.values()))
        fm = combine(list(own.values()))[0]
        # Same sum with the origin moved: catches mistakes in the shifting.
        move = np.array([.3, -.2, .1])
        again = combine([(q, p + move, j) for q, p, j in items.values()])
        assert np.allclose(again[2], i) and np.allclose(again[1] - move, c)
        w = np.linalg.eigvalsh(i)
        assert w.min() > 0 and w[0] + w[1] >= w[2]
        out[name] = {"mass_kg": m, "frame_kg": fm, "centre_m": c.tolist(), "inertia_kg_m2": i.tolist(),
                     "motors_m": [[x / 1000, y / 1000, .0175] for x, y in DIM["bought_parts"]["motor"]["centres"]]}
        print("%-8s %.0f g in total, frame %.0f g, balance %.1f / %.1f / %.1f mm, inertia %.5f %.5f %.5f kg m2" % (
            name, m * 1e3, fm * 1e3, *(c * 1e3), *np.diag(i)))
        assert m <= .8 and abs(c[0]) < .01 and abs(c[1]) < .001
    with open(os.path.join(HERE, "drone.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
