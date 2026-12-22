"""Where every part of board C sits: x, y in mm from the centre, seen from above, then turn in degrees."""
SIZE = (65, 30, 3)
LAYERS = 4
WHOLE = ["1"]    # layers with no tracks: ground
ZOOM = 1.35
CLASSES = {  # name: track, clearance, via, drill, nets
    "Default": (.2, .15, .5, .3, []),
    "Power": (.8, .15, .6, .3, ["/BAT_IN", "/BAT_F", "/VBAT", "/5V_PI", "/5V_SENS", "/SW1", "/SW2"]),
    "Supply3": (.35, .15, .5, .3, ["/3V3_PI"]),
}
PLACE = {"H1": (-29, 11.5, 0), "H2": (29, 11.5, 0), "H3": (-29, -11.5, 0), "H4": (29, -11.5, 0),
         "J2": (-24.13, 10.23, 90),
         "J1": (-27.6, 0, 270), "F1": (-20.5, 4.2, 90), "Q1": (-20.3, -.6, 90), "R1": (-22.3, 7.4, 0), "D1": (-19.5, -6.9, 90),
         "J3": (-9.5, -10.4, 0), "J4": (4, -11.9, 0), "J5": (13.5, -11.9, 0), "J6": (29.4, 0, 90),
         "U3": (19.6, 1.5, 0), "C13": (14.8, 2.5, 90), "C14": (14.8, 5, 90), "Y1": (18.2, -5.8, 0), "C15": (15.2, -5.8, 90), "C16": (21.2, -5.8, 90),
         "R4": (24.6, 5.6, 90), "R5": (24.6, 3.4, 90), "R6": (24.6, -6.2, 90), "R7": (22.8, -7.6, 0), "C17": (-1.6, -12.4, 90), "C18": (22.4, -11.6, 90)}
for k, (x, y) in enumerate(((-13.4, 2.6), (1.2, 2.6))):
    n = k * 6
    PLACE.update({"U%d" % (k + 1): (x, y, 0), "C%d" % (n + 1): (x, y - 4.2, 0), "C%d" % (n + 2): (x, y - 2.3, 0), "C%d" % (n + 3): (x + .6, y + 2.3, 180),
                  "L%d" % (k + 1): (x + 4.6, y + .4, 0), "C%d" % (n + 4): (x + 4.3, y - 3.2, 180), "C%d" % (n + 5): (x + 4.3, y - 5.4, 180),
                  "R%d" % (k + 2): (x + 8, y + 1.9, 90), "D%d" % (k + 2): (x + 8, y - 1.2, 270)})
# The ground layer is whole. The second inner layer carries 5 V to where it is used.
ZONES = [("GND", "1", None), ("GND", "F", None), ("GND", "B", None),
         ("5V_PI", "2", [(-32.5, -15), (-3, -15), (-3, 15), (-32.5, 15)]), ("5V_SENS", "2", [(-2.5, -15), (32.5, -15), (32.5, 15), (-2.5, 15)])]
# Each supply gets a copper area with several vias, so its current never relies on one.
VIAS = []
for net, x, y in (("5V_PI", -13.4, 2.6), ("5V_SENS", 1.2, 2.6)):
    ZONES.append((net, "F", [(x + 4.85, y + 2.2), (x + 7.25, y + 2.2), (x + 7.25, y - 6.3), (x + 4.85, y - 6.3)], 2, True))
    VIAS += [(net, x + 6.6, y + q) for q in (-2, -3.4, -4.6, -5.8)] + [("GND", x + 1.9, y - 1.9), ("GND", x + 1.3, y - 5.8), ("GND", x + 2.2, y - 5.8), ("GND", x + .4, y - 5.8)]
SHOW = set()
TEXT = [("BATTERY", -28, 5.6, .8, "F"), ("SCANNER", -9.5, -6.7, .8, "F"), ("FLOW", 4, -8.3, .8, "F"), ("DEPTH", 11.5, -8.3, .8, "F"), ("BOARD A", 28.6, 6.6, .8, "F"),
        ("Board C  power and sensors  rev 1", 0, 6.6, .9, "B"), ("CERN-OHL-P-2.0  not flight-tested", 0, 4.8, .9, "B")]
