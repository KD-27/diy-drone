"""Films a mission: the room on the left, the map the drone is building on the right.

    python sim/film.py 1       makes sim/mission.gif, four times real speed
"""
import os
import sys

import cv2
import mujoco
import numpy as np
from PIL import Image

import mission
from mapping import cells


class Film:
    def __init__(self):
        self.shots, self.r, self.next, self.view = [], None, 0., None

    def __call__(self, f, b, room, t):
        if t < self.next:
            return
        self.next = t + .4
        s = f.s
        if self.r is None:
            self.r = mujoco.Renderer(s.m, 400, 620)
            self.view = mujoco.MjvCamera()
        x0, y0, x1, y1 = room.lim
        c = self.view
        c.lookat[:], c.distance, c.azimuth, c.elevation = ((x0 + x1) / 2, (y0 + y1) / 2, .3), 1.12 * max(x1 - x0, (y1 - y0) * 1.3), 90, -62
        self.r.update_scene(s.d, c)
        left = self.r.render().copy()
        m = b.map
        g = np.full((*m.odds.shape, 3), 205, np.uint8)
        g[m.free], g[m.low > 1.9], g[m.wall] = (255, 255, 255), (240, 150, 60), (40, 70, 120)
        g[m.wall & b.looked.seen] = (60, 150, 110)
        a, e = cells((x0 - .3, y0 - .3)), cells((x1 + .3, y1 + .3))
        k = min(400 / (e[1] - a[1]), 400 / (e[0] - a[0]))
        g = cv2.resize(g[a[1]:e[1], a[0]:e[0]], None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
        q = lambda p: tuple(int(v) for v in ((cells(p) - a + .5) * k).T) if np.ndim(p) == 1 else ((cells(p) - a + .5) * k).astype(np.int32)
        if b.path is not None and len(b.path) > 1:
            cv2.polylines(g, [q(b.path)], False, (230, 160, 40), 2, cv2.LINE_AA)
        if len(b.track) > 1:
            cv2.polylines(g, [q(np.array(b.track)[:, 1:])], False, (90, 180, 90), 2, cv2.LINE_AA)
            cv2.circle(g, q(np.array(b.track[-1][1:])), 7, (30, 120, 40), -1, cv2.LINE_AA)
        if b.marker is not None:
            cv2.drawMarker(g, q(b.marker[:2]), (220, 30, 30), cv2.MARKER_TILTED_CROSS, 18, 3)
        g = g[::-1].copy()
        right = np.full((400, 400, 3), 205, np.uint8)
        o = (400 - g.shape[0]) // 2, (400 - g.shape[1]) // 2
        right[o[0]:o[0] + g.shape[0], o[1]:o[1] + g.shape[1]] = g
        both = np.hstack([left, right])
        say = {"look around": "Looking around", "explore": "Exploring", "go home": "Marker found, flying home", "land": "Landing"}[b.state]
        cv2.rectangle(both, (0, 0), (330, 30), (255, 255, 255), -1)
        cv2.putText(both, "%s  %d s" % (say, t), (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .6, (40, 40, 40), 1, cv2.LINE_AA)
        self.shots.append(both)

    def save(self, name):
        p = [Image.fromarray(s).quantize(64, dither=Image.Dither.NONE) for s in self.shots]
        p[0].save(name, save_all=True, append_images=p[1:] + [p[-1]] * 12, duration=100, loop=0, optimize=True)
        print("%d pictures, %.1f MB" % (len(p), os.path.getsize(name) / 1e6))


if __name__ == "__main__":
    film = Film()
    print(mission.line(mission.fly(int(sys.argv[1]) if len(sys.argv) > 1 else 1, film)))
    film.save(os.path.join(mission.HERE, "mission.gif"))
    cv2.imwrite(os.path.join(mission.OUT, "film.png"), film.shots[len(film.shots) // 2][:, :, ::-1])
