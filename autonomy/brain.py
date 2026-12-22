"""The drone's own decisions: look around, explore, find the marker, fly home, land.

This is the part that would run on the Raspberry Pi. It only sees sensor readings and ArduPilot's own
position estimate, so it does not know whether it is in the simulator or in a real room.
"""
import numpy as np

import planner
from mapping import SIZE, Map, cells
from marker import Finder

HEIGHT = 1.0
FAST, SLOW = .55, .28                      # m/s
TURN = np.radians(55)                      # rad/s


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


class Brain:
    def __init__(self, zones, home=(0., 0.), explore=True):
        self.home, self.explore = home, explore           # without exploring it just flies to `home` and lands
        self.map, self.finder, self.looked, self.zones = Map(), Finder(), planner.Looked(), zones
        self.state, self.goal, self.face, self.path, self.wall = "look around", None, None, None, None
        self.hold = np.zeros(2)
        self.turned, self.last_yaw, self.t_plan, self.t_goal = 0., None, -9., 0.
        self.sights, self.marker, self.points = [], None, np.zeros((0, 2))
        self.dull, self.t_there = np.zeros((SIZE, SIZE), bool), None
        self.log, self.track, self.stuck, self.passes = [], [], 0, 0

    def say(self, t, text):
        self.log.append((round(t, 1), text))

    # --- readings ---------------------------------------------------------
    def scan(self, scan, poses):
        pts, eyes = self.map.level(scan, poses)
        self.share = self.map.scan(scan, poses)
        c, s = np.cos(self.map.fix[2]), np.sin(self.map.fix[2])
        self.points = pts @ np.array([[c, s], [-s, c]]) + self.map.fix[:2]

    def depth(self, dist, pose):
        self.map.depth(dist, self.zones, pose)

    def photo(self, t, grey, pose):
        x, y, yaw = self.map.corrected(pose[0], pose[1], pose[5])
        at = self.finder.look(grey, (x, y, pose[2], pose[3], pose[4], yaw))
        if at is not None and self.marker is None:
            self.sights.append(at)
            near = [q for q in self.sights if np.linalg.norm(q - at) < .25]
            if len(near) >= 3:
                self.marker = np.median(near, 0)
                self.say(t, "marker found at %.2f, %.2f" % tuple(self.marker[:2]))
                self.state, self.goal, self.path = "go home", None, None
        self.looked.update(self.map, x, y, yaw)

    # --- choosing ---------------------------------------------------------
    def choose(self, t, here):
        """Once a second: is the goal still worth it? Which way?"""
        m = self.map
        costs = planner.Costs(m, here)
        if self.state == "explore":
            # Standing at an edge for 4 s without it going away: there is nothing more to see from here
            if self.goal is not None and self.wall is None and np.hypot(*(planner.middle(self.goal) - here)) < .3:
                self.t_there = self.t_there or t
                if t - self.t_there > 4:
                    c = cells(self.goal_edge)
                    self.dull[c[1] - 8:c[1] + 9, c[0] - 8:c[0] + 9] = True
                    self.goal, self.t_there = None, None
            else:
                self.t_there = None
            g, edge = planner.frontier(m, costs, self.dull)
            if g is not None:
                keep = self.goal is not None and self.wall is None and self.goal_edge is not None and t - self.t_goal < 25
                if keep:                   # stay with the old goal while there is still something to see there
                    c = cells(self.goal_edge)
                    w = np.s_[c[1] - 6:c[1] + 7, c[0] - 6:c[0] + 7]
                    keep = (~(m.free | m.wall))[w].sum() > 12 and np.isfinite(costs.cost[self.goal[1], self.goal[0]]) and costs.cost[self.goal[1], self.goal[0]] > .15
                if not keep:
                    self.goal, self.goal_edge, self.t_goal = g, edge, t
                self.face, self.wall = self.goal_edge, None
            else:
                if self.wall is not None and (self.looked.seen[self.wall] or not m.wall[self.wall]):
                    self.wall = None
                if self.wall is not None and t - self.t_goal > 22:
                    self.looked.give_up(self.wall)
                    self.wall = None
                if self.wall is None:
                    q = self.looked.next(m, costs)
                    if q is None:
                        self.passes += 1
                        self.say(t, "every wall seen, no marker")
                        if self.passes < 2:            # look again, from closer
                            self.looked = planner.Looked(1.7)
                        else:
                            self.state = "go home"
                        self.goal = self.path = None
                        return
                    self.goal, self.face, self.wall = q
                    self.t_goal = t
        if self.state == "go home":
            self.goal, self.face = tuple(cells(self.home)), None
        if self.goal is not None and np.isfinite(costs.cost[self.goal[1], self.goal[0]]):
            self.path, self.stuck = costs.path(self.goal), 0
        elif self.goal is not None:
            self.stuck += 1
            self.path = None
            if self.state == "explore":
                if self.wall is not None:
                    self.looked.give_up(self.wall)
                self.goal = self.wall = None

    # --- flying -----------------------------------------------------------
    def fly(self, t, pose):
        """Ten times a second. Returns speed forward and left in ArduPilot's frame, turn speed, and whether to land."""
        x, y, yaw = self.map.corrected(pose[0], pose[1], pose[5])
        here = np.array([x, y])
        self.track.append((t, x, y))
        want_yaw, v = None, None
        if self.state == "look around":
            if self.last_yaw is not None:
                self.turned += wrap(yaw - self.last_yaw)
            self.last_yaw = yaw
            v, w = 1.2 * (self.hold - here), .8 * TURN
            if self.turned > 2 * np.pi:
                self.state = "explore" if self.explore else "go home"
                self.say(t, "looked around")
        else:
            if t - self.t_plan > 1.:
                self.t_plan = t
                self.choose(t, here)
            w = 0.
            if self.path is not None:
                d = np.hypot(*(self.path - here).T)
                i = int(np.argmin(d))
                left = np.hypot(*(self.path[-1] - here))
                ahead = i
                while ahead < len(self.path) - 1 and d[ahead] < .55 and planner.clear_line(self.map, here, self.path[ahead + 1], planner.KEEP - .05):
                    ahead += 1
                aim = self.path[max(ahead, min(i + 2, len(self.path) - 1))]
                go = aim - here
                dist = np.hypot(*go)
                if left > .18:
                    want_yaw = np.arctan2(go[1], go[0]) if left > .35 or self.face is None else None
                    off = 0 if want_yaw is None else abs(wrap(want_yaw - yaw))
                    if off < np.radians(28):           # only ever fly where the sensors look
                        c = cells(here)
                        room = self.map.room[c[1], c[0]]
                        top = min(FAST if room > .5 else SLOW, .15 + .8 * left)
                        v = go / max(dist, 1e-6) * top * np.cos(off)
                        self.hold = here + v * .35
                    else:
                        v = 1.2 * (self.hold - here)
                else:
                    self.hold = self.path[-1]
                    v = 1.2 * (self.hold - here)
                    if self.state == "go home":
                        want_yaw = 0.
                        if left < .10 and abs(wrap(yaw)) < .15:
                            self.say(t, "home, landing")
                            self.state = "land"
                    elif self.face is not None:
                        want_yaw = np.arctan2(*(self.face - here)[::-1])
                if want_yaw is None and self.face is not None:
                    want_yaw = np.arctan2(*(self.face - here)[::-1])
            if v is None:
                v = 1.2 * (self.hold - here)
            if want_yaw is not None:
                w = np.clip(1.8 * wrap(want_yaw - yaw), -TURN, TURN)
        # last safety: push away from anything the scanner sees too close
        if len(self.points):
            q = here - self.points
            r = np.hypot(*q.T)
            i = np.argmin(r)
            if r[i] < planner.KEEP + .02:
                v = v + q[i] / r[i] * min(.35, 3. * (planner.KEEP + .02 - r[i]))
        n = np.hypot(*v)
        v = v * min(1, FAST / max(n, 1e-6))
        c, s = np.cos(self.map.fix[2]), np.sin(self.map.fix[2])
        return c * v[0] + s * v[1], -s * v[0] + c * v[1], w, self.state == "land"
