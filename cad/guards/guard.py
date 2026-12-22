"""The propeller guard: two vines woven around the propeller.

    python cad/guards/guard.py            draw it and run every check
    python cad/guards/guard.py --quick    checks on a coarse grid only

Drawn on its own: x points away from the drone's centre, z = 0 is where the
motor sits. All four guards are the same part.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import concepts  # noqa: E402
from concepts import INNER, RIM_Z, Guard, at, shapes  # noqa: E402

# --- Sizes you can change (mm) -------------------------------------------
VINE = 1.36           # half thickness of the two vines
SWING = 3.2           # how far each vine climbs and dips
CROSSINGS = 16        # how often they cross on the way round
STEMS = (22.5, 67.5, 112.5, 157.5)     # degrees, on both sides
STEM = 1.25           # half width of a stem in the middle
TWIG = 1.1            # half width of a stem near the rim
ROOT = 5.0            # how far the stems reach below the motor's seat
WALL = concepts.WALL = VINE
BULGE = 4.2           # extra room on the side that meets walls
HUB = 2.0             # plate between the motor and the frame
HUB_R = 10.4
SOFT = .7


def edge(a):
    """Outer edge of the rim. It swells only on the outside, clear of the depth sensor's view."""
    return INNER + BULGE * ((1 + np.cos(a)) / 2)**4


concepts.edge = edge


def grow(step=.5):
    g = Guard(step)
    for s in (1, -1):
        g.rim(z=lambda a: RIM_Z + s * SWING * np.cos(CROSSINGS / 2 * a), wall=lambda a: VINE + 0 * a, tall=lambda a: VINE + .01 + 0 * a, k=2)
    for a in STEMS:
        back = a > 150                                                # these two pass over the arm
        low = RIM_Z - SWING
        g.stem([(a, at(a) - 14, 3.9), (a, at(a) + 1.2, 4.4), (a, at(a), low)], [TWIG, TWIG, TWIG], flat=1.25, k=.6)
        g.stem([(a, 8, -.6 if back else -1.6), (a, 24, 1 if back else -2.8), (a, 44, 2.6), (a, at(a) - 10, 4.1)],
               [STEM + .5, STEM + .1, STEM - .1, TWIG - .25], flat=1.6 if back else 2.1, k=.6)
    g.disc(0, 0, -HUB - 1, 1.2, HUB_R + .3, k=3)
    g.soften(SOFT)
    k = 1.2
    g.disc(0, 0, 0, 40, 13.6, cut=True, k=k)                          # motor
    X, Y, Z = np.meshgrid(*g.axes, indexing="ij", sparse=True)
    inside = np.maximum(np.hypot(X, Y) - (edge(np.arctan2(Y, X)) - 2 * WALL), 10 - Z)
    h = np.maximum(k - np.abs(g.f + inside), 0) / k                   # blades, with room below
    g.f = (np.maximum(g.f, -inside) + h * h * k / 4).astype(np.float32)
    g.disc(0, 0, -30, -HUB, 11.2, cut=True, k=.4)                     # the frame's motor pad
    g.disc(0, 0, -30, -ROOT, 100, cut=True, k=.8)
    f, axes = g.full()
    X, Y = np.meshgrid(axes[0], axes[1], indexing="ij")
    turn = np.radians(45)
    hole = np.hypot(X, Y) - 2.8
    for i in range(4):
        b = turn + i * np.pi / 2
        hole = np.minimum(hole, np.hypot(X - 6 * np.cos(b), Y - 6 * np.sin(b)) - 1.15)
    return np.maximum(f, -hole[:, :, None]).astype(np.float32), axes


def main():
    from measure_guards import measure
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--quick" not in sys.argv:
        v, t = shapes.mesh(*grow(.4))
        shapes.write_stl(os.path.join(out, "guard_full.stl"), v, t)
        print("made guard_full.stl, %d triangles" % len(t))
    r = measure("guard", grow())
    ok = True

    def check(text, good):
        nonlocal ok
        ok &= bool(good)
        print(("PASS  " if good else "FAIL  ") + text)
    check("one solid piece", r["pieces"] == 1)
    check("weight %.1f g each, limit 15.5 g" % r["weight"], r["weight"] <= 15.5)
    check("rim is %.1f mm from the blade tips, %.1f mm where walls touch, at least 1.5 and 3.5" % (r["tip_gap"], r["tip_gap_front"]), r["tip_gap"] >= 1.5 and r["tip_gap_front"] >= 3.5)
    check("stems stay %.1f mm below the blades, at least 4" % r["below_gap"], r["below_gap"] >= 4)
    check("does not run into the frame (%.2f mm)" % r["into_frame"], r["into_frame"] < .2)
    check("closest part: %s, %.1f mm away, at least 3" % (r["part_near"], r["part_gap"]), r["part_gap"] >= 3)
    check("top at %.1f mm, below the laser beam at 40 mm or more" % r["top"], r["top"] < 35)
    check("nothing in the depth sensor's view", r["in_depth_view"] == 0)
    check("covers %.1f%% of the propeller's area, at most 10" % r["blocked"], r["blocked"] <= 10)
    check("shakes at %.0f per second or more, at least 80" % r["shake"][0], r["shake"][0] >= 80)
    # The rim is printed lying flat, so a push from the side pulls along the layers: 40 MPa, not 25.
    push = r["breaks_at"] * 40 / 25
    check("a flat wall needs %.0f N to break it, at least 25" % push, push >= 25)
    print("Stiffness against a wall %.1f N/mm. Straight bump that uses up the gap to the blades: %.2f m/s" % (r["stiff_wall"], r["bump"]))
    print("in", {b: round(v, 2) for b, v in r["in"].items()}, "\ndown", {b: round(v, 1) for b, v in r["down"].items()})
    print("Drone across the diagonal with guards: %.0f mm. Prints flat in %.0f x %.0f x %.0f mm" % (r["span"], *r["print"]))
    with open(os.path.join(out, "guard.json"), "w") as fh:
        json.dump(r, fh, indent=1)
    print("ALL PASS" if ok else "SOMETHING FAILED")


if __name__ == "__main__":
    main()
