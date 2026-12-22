"""One whole mission in a random room: take off, explore, find the marker, come back, land.

    python sim/mission.py 1            room 1
    python sim/mission.py 1 2 3 4      several rooms, three at a time
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "autonomy")]
import cv2  # noqa: E402
import numpy as np  # noqa: E402

import rooms  # noqa: E402
import sitl  # noqa: E402
from brain import HEIGHT, Brain  # noqa: E402
from mapping import CELL, ORIGIN, middle  # noqa: E402
from sensors import Sensors  # noqa: E402

OUT = os.path.join(HERE, "out")
LIMIT = 420                                # s. The battery gives about 10 minutes; keep some back


def map_error(m, room):
    """How far each wall square in the map is from the nearest real surface at scanner height (m)."""
    grid, o = room.truth(1.04, 1.06)
    d = cv2.distanceTransform(1 - grid, cv2.DIST_L2, 5) * CELL
    ys, xs = np.nonzero(m.wall)
    c = np.clip(((middle(np.column_stack([xs, ys])) - o) / CELL).astype(int), 0, np.array(d.shape)[::-1] - 1)
    return d[c[:, 1], c[:, 0]]


def covered(m, room):
    """How much of the floor that can be reached is on the map (0 to 1)."""
    grid, o = room.truth(.02, 1.9)
    n, lab = cv2.connectedComponents(1 - grid, connectivity=4)
    c = ((0 - o) / CELL).astype(int)
    ys, xs = np.nonzero(lab == lab[c[1], c[0]])
    q = np.floor((np.column_stack([xs, ys]) * CELL + CELL / 2 + o - ORIGIN) / CELL).astype(int)
    return float((m.free | m.wall)[q[:, 1], q[:, 0]].mean())


def fly(number, film=None, room=None, home=(0., 0.), explore=True, forward=True):
    """forward=False switches the forward depth sensor off, for comparison."""
    t0, room = time.time(), room or rooms.Room(number)
    res = {"room": number, "found": False, "home_cm": None, "marker_error_cm": None, "hits": [], "seconds": None, "ok": False}
    with sitl.Flight(room.xml(), seed=number, instance=number % 50) as f:
        f.connect()
        s = Sensors(f)
        b = Brain(s.zones, home, explore)
        if not f.ready() or not f.takeoff(HEIGHT):
            return res | {"why": "no take-off: %s" % f.messages[-3:]}
        f.run(1.5)
        s.scans.clear(), s.depths.clear()
        start, k, true = f.t, 0, []
        while f.t - start < LIMIT:
            f.run(.1)
            k += 1
            pose = f.poses[-1][1:]
            for d in s.depths if forward else ():
                b.depth(d[1], pose)
            s.depths.clear()
            if len(s.scans) > 1:           # 5 maps a second, as budgeted for the Pi
                b.scan(s.scans[-1], list(f.poses))
                s.scans.clear()
            if k % 5 == 0:
                b.photo(f.t - start, s.photo()[1], pose)
            vx, vy, w, down = b.fly(f.t - start, pose)
            true.append((*f.s.pos,))
            if film:
                film(f, b, room, f.t - start)
            if down:
                break
            f.velocity(vx, vy, HEIGHT, w)
            if f.s.R[2, 2] < .5:
                break
        res["seconds"] = round(f.t - start)
        landed = f.land() and f.s.R[2, 2] > .99
        if film:
            film(f, b, room, f.t - start)
        home = np.hypot(*(f.s.pos[:2] - home))
        res["track"] = np.round(true, 3).tolist()
        e = map_error(b.map, room)
        res["covered"] = round(covered(b.map, room), 3)
        res |= {"found": b.marker is not None, "home_cm": round(home * 100), "hits": sorted({h[1:] for h in f.hits}), "landed": bool(landed),
                "map_error_cm": [round(float(np.median(e)) * 100, 1), round(float(np.percentile(e, 95)) * 100, 1)], "log": b.log}
        if b.marker is not None:
            res["marker_error_cm"] = round(float(np.linalg.norm(b.marker - room.tag)) * 100)
        res["first_hit"] = min(f.hits)[0] - start if f.hits else None
        res["ok"] = bool(res["found"] and landed and not f.hits and home < .5 and res["marker_error_cm"] < 30)
        res["wall_seconds"] = round(time.time() - t0)
        draw(b, room, np.array(true), number)
    return res


def draw(b, room, true, number):
    im, q = rooms.picture(room)
    for x, y in middle(np.argwhere(b.map.wall)[:, ::-1]):
        cv2.circle(im, q(x, y), 1, (200, 80, 30), -1)
    for x, y in middle(np.argwhere(b.map.low > 1.9)[:, ::-1]):
        cv2.circle(im, q(x, y), 1, (30, 120, 230), -1)
    cv2.polylines(im, [np.array([q(x, y) for x, y, _ in true])], False, (60, 160, 60), 2, cv2.LINE_AA)
    if b.marker is not None:
        cv2.drawMarker(im, q(*b.marker[:2]), (40, 40, 220), cv2.MARKER_TILTED_CROSS, 22, 3)
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, "room_%d.png" % number), im)


def line(r):
    return "%s room %d: marker %s, home within %s cm, %s s, touched %s, map off by %s cm (middle, 95%%)" % (
        "PASS" if r["ok"] else "FAIL", r["room"], "found, %s cm off" % r["marker_error_cm"] if r["found"] else "NOT FOUND", r["home_cm"], r["seconds"], r["hits"] or "nothing", r.get("map_error_cm"))


if __name__ == "__main__":
    todo = [int(a) for a in sys.argv[1:]] or [1]
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(min(3, len(todo))) as pool:
        for r in pool.map(fly, todo):
            print(line(r), "| computer time", r.get("wall_seconds"), "s", r.get("why", ""), flush=True)
            with open(os.path.join(OUT, "room_%d.json" % r["room"]), "w") as f:
                json.dump({k: v for k, v in r.items() if k != "track"}, f, indent=1)
