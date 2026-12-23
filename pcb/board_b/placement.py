"""Where every part of board B sits: x, y in mm from the centre, seen from above, turn in degrees, side.

One driver is laid out for the edge at the top (+y) and then turned round the centre for the other three.
Top: power transistors, wires, supplies. Underneath: processors, gate drivers, plug.
"""
import math

SIZE = (42, 42, 4)
LAYERS = 6
WHOLE = ["1", "2"]    # layers with no tracks: ground, and battery power
ZOOM = .8
PASSES = 45
MINUTES = 170
MIN_VIA = .4
MIN_TRACK, MIN_RING, SPARE = .09, .099, .015       # JLCPCB makes 0.09 mm on boards with 4 or more layers
POLISH = False
CLASSES = {  # name: track, clearance, via, drill, nets
    "Default": (.127, .09, .4, .2, []),
    "Gate": (.2, .09, .4, .2, ["/GH?_*", "/GL?_*", "/BST?_*", "/P?_*", "/10V"]),
    "Power": (.4, .15, .55, .3, ["/BAT", "/VBAT", "/5V", "/SW"]),
    "Supply": (.25, .09, .4, .2, ["/3V3"]),
}
B = "B"
PLACE = {"H1": (-15.25, 15.25, 0), "H2": (15.25, 15.25, 0), "H3": (-15.25, -15.25, 0), "H4": (15.25, -15.25, 0),
         # Battery wires come in at the back edge, then the current passes R1
         # Battery wires come in at the back edge, then the current passes R1
         "J1": (-16.3, 3.9, 90), "J2": (-16.3, 8.6, 90), "R1": (-4.2, 3.9, 0), "U1": (0, 0, 0), "C1": (-.3, -2.4, 0), "D1": (14.9, -4.6, 90),
         "U3": (4.8, .95, 0), "L1": (4.8, 4.95, 90), "C5": (5, -2.05, 0), "C6": (1.65, -2.4, 0), "C7": (4.6, .25, 0, B), "C8": (.8, -4.1, 0), "C9": (.8, -6.1, 0), "U4": (4.8, -5.7, 0), "C10": (-1.9, -5.8, 90),
         "J3": (0, -3.9, 0, B), "U2": (-4, 3.6, 0, B), "C3": (-4, .5, 0, B), "C4": (.15, 6.2, 0, B), "D2": (4, 2.55, 0, B), "D3": (4, 6.1, 0, B),
         "R4": (6.6, 1.6, 90, B), "R2": (6.6, 3.6, 90, B), "R3": (6.6, 5.6, 90, B), "C2": (.9, .9, 0, B)}
ZONES = [("GND", "1", None), ("VBAT", "2", None), ("GND", "3", None), ("3V3", "4", None), ("GND", "F", None), ("GND", "B", None),
         ("BAT", "F", [(-20.6, 1.7), (-5.8, 1.7), (-5.8, 6.1), (-20.6, 6.1)], 3, True), ("VBAT", "F", [(-2.6, 2), (1.9, 2), (1.9, 5.8), (-2.6, 5.8)], 3, True),
         ("GND", "F", [(-20.6, 6.4), (-11.5, 6.4), (-11.5, 13.1), (-20.6, 13.1)], 1, True)]
VIAS = [("VBAT", x, y) for x in (.2, .9, 1.6) for y in (2.4, 3.15, 3.9, 4.65)] + [("GND", x, y) for x in [-19.6 + .85 * i for i in range(10)] for y in (11.85, 12.6) if (round(x, 2), y) != (-14.5, 11.85)]
MORE = []                                  # extra power vias, added after routing wherever they fit
TRACKS, KEEP, LATE = [], [], []       # LATE: extra copper areas added after routing, around whatever tracks are there
EDGE = {2: 0, 3: 270, 1: 180, 4: 90}      # driver: how far its edge is turned from the top edge
COL = (-8.85, -4.75, -.65)               # the three motor wires of one driver


def turn(x, y, a):
    c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
    return x * c - y * s, x * s + y * c


for k, a in EDGE.items():
    r = 100 * k
    part = {"U%d" % (r + 1): (4.55, 17, 270, B), "U%d" % (r + 2): (4.55, 11.1, 180, B)}
    for i, x in enumerate(COL):
        part["J%d" % (r + 1 + i)] = (x, 19.6, 0)
        part["Q%d" % (r + 2 + 2 * i)] = (x, 16.2, 90)     # low side: drain towards the motor wire
        part["Q%d" % (r + 1 + 2 * i)] = (x, 10.2, 270)    # high side: drain towards the centre
        ph = "P%s_%d" % ("ABC"[i], k)
        f = 1.9
        zone = [(ph, "F", [(x - f, 15.35), (x + f, 15.35), (x + f, 20.6), (x - f, 20.6)], 2, True),
                (ph, "F", [(x - f, 11.4), (x + f, 11.4), (x + f, 13), (x - f, 13)], 2, True),
                ("GND", "F", [(x - f, 13.2), (x + f, 13.2), (x + f, 15.1), (x - f, 15.1)], 1, True),
                (ph, "4", [(x - f, 11.9), (x + f, 11.9), (x + f, 19.2), (x - f, 19.2)], 2, True)]
        for n, l, pts, *o in zone:
            ZONES.append((n, l, [turn(*q, a) for q in pts], *o))
        KEEP.append(("4", [turn(*q, a) for q in ((x - f, 11.9), (x + f, 11.9), (x + f, 19.2), (x - f, 19.2))]))
        for q in (-1.5, -.75, 0, .75, 1.5):
            VIAS.append((ph, *turn(x + q, 12.65, a)))
            VIAS.append((ph, *turn(x + q, 18.4, a)))
        # Ground vias bunched to one side, so the phase current has a clear path beside them on the inner layers
        for q in (-1.5, -.85, -.2):
            VIAS.append(("GND", *turn(x + q, 13.65, a)))
        KEEP.append(("*", [turn(*q, a) for q in ((x + .3, 13), (x + f, 13), (x + f, 14.2), (x + .3, 14.2))]))       # no vias here either
        KEEP.append(("F", [turn(*q, a) for q in ((x - 1.7, 15.6), (x + 1.7, 15.6), (x + 1.7, 20.6), (x - 1.7, 20.6))]))
        VIAS += [(ph, *turn(x + u, v, a), .4, .2) for v in (15.7, 16.3) for u in (-.75, -.25, .25, .75)]      # under the lower transistor
        MORE += [(ph, *turn(x + u, 16.8, a)) for u in (-.75, -.25, .25, .75)]
        MORE += [(ph, *turn(x + u, 12.05, a)) for u in (-1.6, -1.05, -.5, .05, .6, 1.15, 1.7)]
        MORE += [("GND", *turn(x + u, 14.65, a)) for u in (-.98, -.33, .33)]
        for l in "3B":
            LATE.append((ph, l, [turn(*q, a) for q in ((x - f, 11.9), (x + f, 11.9), (x + f, 19.2), (x - f, 19.2))], 2, True))
    KEEP.append(("F", [turn(*q, a) for q in ((-10.8, 7.1), (1.3, 7.1), (1.3, 10.5), (-10.8, 10.5))]))
    ZONES.append(("VBAT", "F", [turn(*q, a) for q in ((-10.8, 7.1), (1.3, 7.1), (1.3, 11.1), (-10.8, 11.1))], 2, True))
    VIAS += [("VBAT", *turn(-10.4 + .85 * i, 7.45, a)) for i in range(14)]
    # Small parts in two columns beside the chips
    slot = ["C%d" % (r + 4), "C%d" % (r + 6)] + ["R%d" % (r + i) for i in range(1, 10)] + ["C%d" % (r + i) for i in (5, 7)]
    part["C%d" % (r + 8)] = (.75, 19.8, 180, B)
    part["C%d" % (r + 1)], part["C%d" % (r + 2)], part["C%d" % (r + 3)] = (.3, 14.95, 180, B), (.05, 11.6, 180, B), (.05, 10.2, 180, B)     # boost capacitors, beside their pins
    for i, n in enumerate(slot):
        part[n] = (9.25 if i % 2 == 0 else 11.25, 8.7 + 1.3 * (i // 2), 0, B)
    part["TP%d" % (r + 1)], part["TP%d" % (r + 2)] = (8.9, 19.6, 0, B), (10.95, 19.6, 0, B)
    if k == 4:                                            # the battery wires take the usual place of these two
        part["C406"] = (-7.9, 6, 270, B)                  # found by hand after routing: its usual place could not be reached
        part["C409"], part["C410"] = (-1, 4.9, 270), (-3.6, 4.9, 270)
        ZONES.append(("VBAT", "F", [turn(*q, a) for q in ((-5, 5.5), (.2, 5.5), (.2, 7.5), (-5, 7.5))], 4, True))
    else:
        part["C%d" % (r + 9)], part["C%d" % (r + 10)] = (4.3, 8.7, 0), (4.3, 11.2, 0)
        ZONES.append(("VBAT", "F", [turn(*q, a) for q in ((1.2, 7.5), (3.6, 7.5), (3.6, 12.3), (1.2, 12.3))], 4, True))
    for n, (x, y, t, *s) in part.items():
        PLACE[n] = (*[round(v, 3) for v in turn(x, y, a)], (t + a) % 360, *s)
SHOW = set()
SEVERITY = {"silk_edge_clearance": "ignore", "silk_over_copper": "ignore", "silk_overlap": "ignore"}    # printing only
TEXT = [("+", -11.6, 3.9, 1.6, "F"), ("-", -11.6, 8.6, 1.6, "F"), ("Board B rev 1", 0, 8.2, .7, "B")]
