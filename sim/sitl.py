"""Connects ArduPilot's own simulator to the MuJoCo drone.

ArduPilot runs as it would on board A: it reads our simulated sensors and sends four motor commands.
MuJoCo moves the drone. Both advance together, 1,000 steps for every simulated second.
Needs ArduPilot's Windows simulator in ~/.drone-tools/sitl (see README.md).
"""
import collections
import json
import os
import socket
import struct
import subprocess
import tempfile
import time

os.environ["MAVLINK20"] = "1"
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from pymavlink import mavutil  # noqa: E402

import drone as D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITL = os.path.expanduser("~/.drone-tools/sitl/ArduCopter.exe")
M = mavutil.mavlink
REST = .06                                 # m. ArduPilot's height starts at about 0 when parked; the drone's own zero point sits this much higher
FLIP = np.array([1, -1, -1])               # our axes (forward, left, up) to ArduPilot's (forward, right, down)


class Flight:
    def __init__(self, world="", wind=None, start=(0, 0), parm="drone.parm", extra=None, seed=0, instance=0, noise=True):
        self.s = D.Drone(world, wind=wind, start=start)
        self.rng, self.noise = np.random.default_rng(seed), noise
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 9002 + 10 * instance))
        self.sock.settimeout(5)
        self.dir = tempfile.mkdtemp(prefix="drone-sitl-")
        text = open(os.path.join(HERE, parm)).read()
        self.settings = {ln.split()[0]: float(ln.split()[1]) for ln in text.splitlines() if ln.strip() and ln[0] != "#"} | (extra or {})
        with open(os.path.join(self.dir, "all.parm"), "w") as f:
            f.write("SIM_RATE_HZ 1000\nSIM_GPS1_ENABLE 0\nINS_ACCOFFS_X 0.001\nINS_ACCOFFS_Y 0.001\nINS_ACCOFFS_Z 0.001\nINS_ACCSCAL_X 1.001\nINS_ACCSCAL_Y 1.001\nINS_ACCSCAL_Z 1.001\n")
            f.write("INS_ACC2OFFS_X 0.001\nINS_ACC2OFFS_Y 0.001\nINS_ACC2OFFS_Z 0.001\nINS_ACC2SCAL_X 1.001\nINS_ACC2SCAL_Y 1.001\nINS_ACC2SCAL_Z 1.001\n")
            f.writelines("%s %g\n" % kv for kv in self.settings.items())
        self.out = open(os.path.join(self.dir, "sitl.txt"), "w")
        self.proc = subprocess.Popen([SITL, "--model", "JSON:127.0.0.1", "--speedup", "50", "--home", "6.9,79.86,5,0", "--defaults", "all.parm", "-I%d" % instance, "--rc-in-port", str(5501 + 10 * instance)],
                                     cwd=self.dir, stdout=self.out, stderr=self.out)
        self.radio, self.radio_port, self.sticks = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), 5501 + 10 * instance, None
        self.t, self.n, self.u, self.mav, self.port = 0., 0, np.zeros(4), None, 5760 + 10 * instance
        self.messages, self.latest, self.hooks, self.trace, self.frames = [], {}, [], [], 0
        self.poses, self.hits = collections.deque(maxlen=200), set()
        self.flow_scale = 1 + (self.rng.normal(0, .02, 2) if noise else np.zeros(2))     # assumed: 2% wrong
        self.gyro_drift = np.radians(self.rng.normal(0, .02)) if noise else 0             # assumed: 0.02 deg/s after calibration
        for _ in range(100):               # ArduPilot waits for this connection before it starts
            try:
                self.mav = mavutil.mavlink_connection("tcp:127.0.0.1:%d" % self.port, source_system=1, source_component=M.MAV_COMP_ID_ONBOARD_COMPUTER, retries=0)
                break
            except OSError:
                time.sleep(.1)

    # --- one step of everything ------------------------------------------
    def _state(self):
        s = self.s
        acc, gyro = s.d.sensor("acc").data * FLIP, s.d.sensor("gyro").data * FLIP
        if self.noise:                     # from the ICM-42688-P datasheet: 2.8 mdps and 65 ug per root Hz, over 500 Hz
            gyro = gyro + [0, 0, self.gyro_drift if self.t > 10 else 0] + self.rng.normal(0, np.radians(.0028) * 22, 3)
            acc = acc + self.rng.normal(0, 65e-6 * 9.81 * 22, 3)
        q = s.d.qpos[3:7]
        return "\n" + json.dumps({"timestamp": self.t, "imu": {"gyro": gyro.tolist(), "accel_body": acc.tolist()}, "position": (s.pos * FLIP).tolist(),
                                  "velocity": (s.vel * FLIP).tolist(), "quaternion": [q[0], q[1], -q[2], -q[3]]}) + "\n"

    def step(self):
        try:
            data, who = self.sock.recvfrom(256)
        except (socket.timeout, ConnectionResetError):
            if self.proc.poll() is not None:
                raise RuntimeError("ArduPilot stopped: " + open(self.out.name).read()[-600:])
            return
        magic, rate, count, *pwm = struct.unpack("<HHI16H", data[:40])
        assert magic == 18458
        self.frames += 1
        self.u = (np.array(pwm[:4]) - 1000) / 1000.
        self.s.step(np.clip(self.u, 0, 1))
        self.t += self.s.dt
        for c in self.s.d.contact[:self.s.d.ncon] if self.s.d.ncon else ():      # anything touched, except the floor
            names = {self.s.m.geom(c.geom1).name, self.s.m.geom(c.geom2).name}
            if "floor" not in names:
                self.hits.add((round(self.t, 1), *sorted(names)))
        self.n += 1
        self.sock.sendto(self._state().encode(), who)
        if self.n % 10 == 0:
            self._talk()

    def _talk(self):
        while True:
            m = self.mav.recv_msg()
            if m is None:
                break
            k = m.get_type()
            self.latest[k] = m
            if k == "ATTITUDE" and "LOCAL_POSITION_NED" in self.latest:
                e = self.latest["LOCAL_POSITION_NED"]
                self.poses.append((m.time_boot_ms / 1000, e.x, -e.y, REST - e.z, m.roll, -m.pitch, -m.yaw))   # our axes
            if k == "STATUSTEXT":
                self.messages.append((round(self.t, 1), m.text))
        if self.sticks is not None and self.n % 20 == 0:                 # the radio receiver, 50 times a second
            self.radio.sendto(struct.pack("<16H", *self.sticks, *[1500] * (16 - len(self.sticks))), ("127.0.0.1", self.radio_port))
        if self.n % 1000 == 0:
            self.mav.mav.heartbeat_send(M.MAV_TYPE_ONBOARD_CONTROLLER, M.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        if self.n % 20 == 0:
            self.flow()
        if self.n % 50 == 0:
            e = self.latest.get("LOCAL_POSITION_NED")
            self.trace.append([self.t, *self.s.pos, *(np.array([e.x, -e.y, -e.z]) if e else [np.nan] * 3), np.degrees(np.arccos(np.clip(self.s.R[2, 2], -1, 1)))])
        for h in self.hooks:
            h(self)

    # --- simulated MTF-01: movement over the ground, and distance down -----
    def ray(self, at, way):
        g = np.zeros(1, np.int32)
        return mujoco.mj_ray(self.s.m, self.s.d, at, way, np.array([1, 0, 0, 1, 0, 0], np.uint8), 1, self.s.b, g, None)

    def flow(self):
        s = self.s
        at = s.d.site("flow").xpos
        h = self.ray(at, -s.R[:, 2])
        good = .02 < h < 8
        if good:
            h = max(.02, h * (1 + self.rng.normal(0, .01)) + self.rng.normal(0, .003)) if self.noise else h
        self.mav.mav.distance_sensor_send(int(self.t * 1000), 2, 800, int(round((h if good else 9) * 100)), M.MAV_DISTANCE_SENSOR_LASER, 1, M.MAV_SENSOR_ROTATION_PITCH_270, 0)
        if .08 < h < 8:
            w = s.rate * FLIP
            v = (s.R.T @ s.vel + np.cross(s.rate, s.R.T @ (at - s.pos))) * FLIP
            f = np.array([w[0] - v[1] / h, w[1] + v[0] / h])
            if self.noise:
                f = f * self.flow_scale * (1 + self.rng.normal(0, .03, 2)) + self.rng.normal(0, .03, 2)
            q = 150
        else:                              # too close (or too far) to focus: a blur without movement. Assumed
            f, q = self.rng.normal(0, .01, 2) if self.noise else np.zeros(2), 40 if h > 0 and h <= .08 else 0
        f = f + 1e-6
        self.mav.mav.optical_flow_send(int(self.t * 1e6), 0, 0, 0, 0, 0, q, -1, float(f[0]), float(f[1]))

    # --- things a mission script asks for ---------------------------------
    def run(self, seconds=None, until=None, limit=60):
        end = self.t + (seconds if seconds is not None else limit)
        while self.t < end:
            self.step()
            if until and self.n % 50 == 0 and until():
                return True
        return until is None

    def connect(self):
        t0 = time.time()
        while "HEARTBEAT" not in self.latest:
            self.step()
            if time.time() - t0 > 60:
                raise RuntimeError("no answer from ArduPilot")
        self.mav.target_system, self.mav.target_component = 1, 1
        for i, hz in ((M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 50), (M.MAVLINK_MSG_ID_ATTITUDE, 50), (M.MAVLINK_MSG_ID_EKF_STATUS_REPORT, 5), (M.MAVLINK_MSG_ID_EXTENDED_SYS_STATE, 5)):
            self.command(M.MAV_CMD_SET_MESSAGE_INTERVAL, i, 1e6 / hz)
        self.run(1)
        self.mav.mav.set_gps_global_origin_send(1, 69000000, 798600000, 5000)

    def command(self, what, *p):
        self.mav.mav.command_long_send(1, 1, what, 0, *(list(p) + [0] * (7 - len(p))))

    def set(self, name, value):
        self.mav.mav.param_set_send(1, 1, name.encode(), value, M.MAV_PARAM_TYPE_REAL32)

    def mode(self, name):
        self.mav.mav.set_mode_send(1, 1, {"STABILIZE": 0, "ALT_HOLD": 2, "GUIDED": 4, "LOITER": 5, "LAND": 9}[name])

    @property
    def armed(self):
        return bool(self.latest["HEARTBEAT"].base_mode & 128)

    def ready(self, limit=60):
        """Wait until ArduPilot trusts its position estimate."""
        return self.run(until=lambda: "EKF_STATUS_REPORT" in self.latest and (self.latest["EKF_STATUS_REPORT"].flags & (1 | 2 | 8 | 32)) == 43, limit=limit)

    def takeoff(self, z=1.):
        self.mode("GUIDED")
        self.run(.5)
        for _ in range(20):
            self.command(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
            if self.run(until=lambda: self.armed, limit=2):
                break
        else:
            return False
        self.run(1.)
        self.command(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, z)
        return self.run(until=lambda: self.s.pos[2] > z - .08, limit=15)

    def goto(self, x, y, z, yaw=0.):
        self.mav.mav.set_position_target_local_ned_send(0, 1, 1, M.MAV_FRAME_LOCAL_NED, 0b100111111000, x, -y, -z, 0, 0, 0, 0, 0, 0, -yaw, 0)

    def velocity(self, vx, vy, z, yaw_rate=0.):
        """Fly at a speed (ArduPilot's own idea of forward and left) while holding a height."""
        e = self.latest["LOCAL_POSITION_NED"]
        vz = float(np.clip(1.2 * (z - REST + e.z), -.4, .4))
        self.mav.mav.set_position_target_local_ned_send(0, 1, 1, M.MAV_FRAME_LOCAL_NED, 0b010111000111, 0, 0, 0, vx, -vy, -vz, 0, 0, 0, 0, -yaw_rate)

    def land(self):
        self.mode("LAND")
        return self.run(until=lambda: not self.armed, limit=30)

    def close(self):
        if self.mav:
            self.mav.close()
        self.proc.kill()
        self.proc.wait()
        self.sock.close()
        self.radio.close()
        self.out.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
