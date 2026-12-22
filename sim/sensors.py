"""Simulated laser scanner (LD19), forward depth sensor (VL53L5CX) and camera (Camera Module 3).

They return only what the real parts return. Accuracy numbers come from the datasheets unless marked as assumed.
"""
import mujoco
import numpy as np

SEEN = np.array([1, 0, 0, 1, 0, 0], np.uint8)


class Sensors:
    def __init__(self, flight, camera=True):
        self.f, self.rng = flight, np.random.default_rng(flight.rng.integers(1 << 30))
        self.part, self.scan, self.scans, self.depths = 0, [], [], []
        a = np.arange(8) * np.radians(45 / 8) - np.radians(45 / 8 * 3.5)
        y, z = np.meshgrid(np.tan(a), np.tan(a))
        self.zones = np.column_stack([np.ones(64), y.ravel(), z.ravel()])
        self.zones /= np.linalg.norm(self.zones, axis=1)[:, None]
        self.cam = mujoco.Renderer(flight.s.m, 480, 640) if camera else None
        flight.hooks.append(self.tick)

    def rays(self, at, ways):
        s = self.f.s
        n = len(ways)
        dist, geom = np.zeros(n), np.zeros(n, np.int32)
        mujoco.mj_multiRay(s.m, s.d, at, (ways @ s.R.T).ravel(), SEEN, 1, s.b, geom, dist, None, n, 12.)
        return np.where(geom < 0, np.inf, dist)

    def tick(self, f):
        """Every 10 ms. The scanner turns ten times a second, so one turn is ten slices of 45 points."""
        a = -2 * np.pi * (self.part * 45 + np.arange(45)) / 450          # turns clockwise
        r = self.rays(f.s.d.site("scan").xpos, np.column_stack([np.cos(a), np.sin(a), 0 * a]))
        r = r + self.rng.normal(0, .01, 45)                              # LD19: about 10 mm spread
        r[(r < .03) | (r > 12) | (self.rng.random(45) < .01)] = np.nan   # 1% lost, assumed
        self.scan.append((f.t, a, r))
        self.part = (self.part + 1) % 10
        if self.part == 0:
            self.scans.append(self.scan)
            self.scan = []
        if f.n % 70 == 0:                                                # 8 x 8 zones, about 15 times a second
            d = self.rays(f.s.d.site("depth").xpos, self.zones)
            d = d * (1 + self.rng.normal(0, .02, 64)) + self.rng.normal(0, .008, 64)
            d[d > 3.5] = np.nan                                          # 4 m in the dark, less in light
            self.depths.append((f.t, d))

    def photo(self):
        self.cam.update_scene(self.f.s.d, "front")
        return self.f.t, self.cam.render()[:, :, 1]
