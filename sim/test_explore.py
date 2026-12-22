"""Exploring with no marker to find: it must map the whole place, look at every wall, then come home by itself.

    python sim/test_explore.py
"""
from concurrent.futures import ProcessPoolExecutor

import mission
import rooms


def fly(n):
    room = rooms.Room(n)
    room.tag = room.tag + [0, 0, 20]       # out of sight
    return mission.fly(n + 220, room=room)


if __name__ == "__main__":
    good = 0
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(fly, (1, 5, 9)):
            ok = r["covered"] > .97 and r["home_cm"] < 50 and r["landed"] and not r["hits"]
            good += ok
            print("PASS" if ok else "FAIL", "room %d: %.1f%% of the floor mapped in %d s, home within %d cm, touched %s" % (r["room"] - 220, 100 * r["covered"], r["seconds"], r["home_cm"], r["hits"] or "nothing"), r["log"], flush=True)
    print("%d of 3 passed" % good)
