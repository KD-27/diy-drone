"""Put the four concepts side by side: python cad/concepts/sheet.py"""
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
NAMES = [("bone", "A  Bone"), ("branch", "B  Branch"), ("dragonfly", "C  Dragonfly"), ("manta", "D  Manta")]


def view(name, which, w, h):
    i = cv2.imread(os.path.join(OUT, "%s_%s.png" % (name, which)))
    i[:190, 1190:] = 255                                   # hide FreeCAD's view cube
    ys, xs = np.where(i.min(2) < 250)
    i = i[ys.min():ys.max(), xs.min():xs.max()]
    s = min(w / i.shape[1], h / i.shape[0])
    i = cv2.resize(i, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    c = np.full((h, w, 3), 255, np.uint8)
    y, x = (h - i.shape[0]) // 2, (w - i.shape[1]) // 2
    c[y:y + i.shape[0], x:x + i.shape[1]] = i
    return c


cells = []
for name, title in NAMES:
    r = json.load(open(os.path.join(OUT, name + ".json")))
    c = np.full((640, 960, 3), 255, np.uint8)
    c[70:510, 20:600] = view(name, "iso", 580, 440)
    c[100:470, 610:940] = view(name, "top", 330, 370)
    cv2.putText(c, title, (24, 48), 0, 1.15, (50, 50, 50), 2, cv2.LINE_AA)
    guards = "guards included" if name == "dragonfly" else "guards not included"
    lines = ["Weight %d g, %s" % (round(r["weight"]), guards),
             "Shakes at %d per second (higher is better)" % round(r["shake"]),
             "Blocks %.0f%% of the propellers' air, prints at %d x %d mm" % (r["blocked"], r["size"][0], r["size"][1])]
    for k, s in enumerate(lines):
        cv2.putText(c, s, (26, 550 + 32 * k), 0, .68, (90, 90, 90), 1, cv2.LINE_AA)
    cv2.rectangle(c, (6, 6), (953, 633), (215, 215, 215), 2)
    cells.append(c)
cv2.imwrite(os.path.join(HERE, "comparison.png"), np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])]))
