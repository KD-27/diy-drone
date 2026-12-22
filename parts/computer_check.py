"""Can the Raspberry Pi Zero 2 W run the drone's three heavy jobs at once?

Times simple versions of each job on this PC, then scales them to the Zero 2 W.
The jobs are stand-ins to measure speed and memory, not the final autonomy code.

pip install numpy opencv-python psutil
python parts/computer_check.py
"""
import heapq
import time

import cv2
import numpy as np
import psutil

SLOWDOWN = 10            # Zero 2 W against an Intel i5-1035G1; three comparisons gave 7 to 9
N, CELL = 400, 0.05      # 20 x 20 m map with 5 cm cells
rng = np.random.default_rng(0)
cv2.setNumThreads(1)

world = np.zeros((N, N), bool)
world[[40, -40], 40:-40] = world[40:-40, [40, -40]] = True
for x, y, w, h in ((120, 40, 4, 150), (200, 180, 4, 180), (260, 60, 4, 140), (300, 250, 60, 4), (90, 260, 50, 4)):
    world[y:y + h, x:x + w] = True
grid = np.zeros((N, N), np.float32)


def cell(metres):
    return (metres / CELL).astype(int).clip(0, N - 1)


def scan(x, y, heading, beams=450):
    """One LD19 turn: beam angles and distances."""
    a = np.linspace(0, 2 * np.pi, beams, endpoint=False)
    r = np.arange(0, 12, CELL / 2)
    hit = world[cell(y + np.outer(np.sin(a + heading), r)), cell(x + np.outer(np.cos(a + heading), r))]
    return a, r[np.where(hit.any(1), hit.argmax(1), len(r) - 1)] + rng.normal(0, 0.01, beams)


def locate(x, y, heading, a, d):
    """Try 9 x 9 positions and 9 headings around the predicted position."""
    walls = cv2.distanceTransform((grid < 1).astype(np.uint8), cv2.DIST_L2, 3)
    ox, oy = (v.ravel() for v in np.meshgrid(*[np.arange(-4, 5) * CELL / 2] * 2))
    best = (1e9,)
    for turn in np.arange(-4, 5) * 0.01:
        t = a + heading + turn
        cost = np.minimum(walls[cell(y + np.sin(t) * d + oy[:, None]), cell(x + np.cos(t) * d + ox[:, None])], 5).mean(1)
        i = cost.argmin()
        best = min(best, (cost[i], x + ox[i], y + oy[i], heading + turn))
    return best[1:]


def add_to_map(x, y, heading, a, d):
    c, s = np.cos(a + heading), np.sin(a + heading)
    free = np.zeros((N, N), np.uint8)
    cv2.fillPoly(free, [np.stack([(x + c * (d - CELL)) / CELL, (y + s * (d - CELL)) / CELL], 1).astype(np.int32)], 1)
    grid[free > 0] -= 0.4
    grid[cell(y + s * d), cell(x + c * d)] += 0.9
    np.clip(grid, -4, 4, grid)


def route(start, goal):
    """A* on 10 cm cells, with walls widened by the drone's radius."""
    m = N // 2
    blocked = cv2.resize(cv2.dilate(world.astype(np.uint8), np.ones((9, 9), np.uint8)), (m, m), interpolation=cv2.INTER_NEAREST).tolist()
    queue, cost, done = [(0, start)], {start: 0}, set()
    while queue:
        _, u = heapq.heappop(queue)
        if u == goal:
            return True
        if u in done:
            continue
        done.add(u)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                v = (u[0] + dx, u[1] + dy)
                if (dx or dy) and 0 <= v[0] < m and 0 <= v[1] < m and not blocked[v[1]][v[0]]:
                    c = cost[u] + (1.414 if dx and dy else 1)
                    if c < cost.get(v, 1e9):
                        cost[v] = c
                        heapq.heappush(queue, (c + ((v[0] - goal[0]) ** 2 + (v[1] - goal[1]) ** 2) ** 0.5, v))
    return False


tags = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
settings = cv2.aruco.DetectorParameters()
settings.adaptiveThreshWinSizeMin = settings.adaptiveThreshWinSizeMax = 13
detector = cv2.aruco.ArucoDetector(tags, settings)


def picture(size):
    """A cluttered 640 x 480 picture with marker 7 in it, size pixels wide."""
    p = cv2.GaussianBlur(rng.integers(60, 200, (480, 640), np.uint8), (0, 0), 3)
    for x, y, w, h, shade in rng.integers((0, 0, 10, 10, 0), (600, 440, 90, 90, 255), (40, 5)).tolist():
        cv2.rectangle(p, (x, y), (x + w, y + h), shade, -1)
    e = size // 6
    t = cv2.copyMakeBorder(cv2.aruco.generateImageMarker(tags, 7, size), e, e, e, e, cv2.BORDER_CONSTANT, value=255)
    p[200:200 + len(t), 300:300 + len(t)] = t
    return cv2.add(p, rng.integers(0, 12, p.shape, np.uint8))


def find_marker(p):
    ids = detector.detectMarkers(p)[1]
    return ids is not None and 7 in ids


def timed(job, items):
    job(items[0])
    start = time.perf_counter()
    results = [job(i) for i in items]
    return 1000 * (time.perf_counter() - start) / len(items), results


if __name__ == "__main__":
    path = [(8 + 0.02 * i, 8 + 0.01 * i, 0.005 * i) for i in range(60)]
    scans = [scan(*p) for p in path]

    def mapping(i):
        found = locate(*path[i], *scans[i])
        add_to_map(*path[i], *scans[i])
        return found

    jobs = [("Mapping and position", *timed(mapping, range(60)), 5),
            ("Route planning", *timed(lambda i: route((30, 30), (170, 170)), range(6)), 1),
            ("Marker search, 20 cm marker 4 m away", *timed(find_marker, [picture(24) for _ in range(40)]), 2)]
    total = 0
    for name, ms, _, hz in jobs:
        share = ms * SLOWDOWN * hz / 10
        total += share
        print(f"{name:38s} {ms:5.1f} ms here, about {ms * SLOWDOWN:4.0f} ms on the Zero 2 W, {hz} per second: {share:3.0f}% of one core")
    print(f"Total: {total:.0f}% of 400% (four cores)")
    print(f"Routes found: {sum(jobs[1][2])}/6. Markers found: {sum(jobs[2][2])}/40")
    print(f"Memory with all three loaded: {psutil.Process().memory_info().rss / 1e6:.0f} MB")
