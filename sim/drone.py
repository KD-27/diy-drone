"""The simulated drone: a MuJoCo model built from the CAD export, plus motors, air and wind.

Axes: x forward, y left, z up. Motor order follows ArduPilot: 1 front right, 2 rear left, 3 front left, 4 rear right.
"""
import json
import os

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(HERE, "..", "cad", "export")
with open(os.path.join(CAD, "drone.json")) as f:
    DATA = json.load(f)["printed"]
MASS = DATA["mass_kg"]
G = 9.81
ORDER = [1, 2, 0, 3]                       # ArduPilot's motors 1-4 as rows of drone.json
ARM = np.array(DATA["motors_m"])[ORDER]
SPIN = np.array([1, 1, -1, -1])            # +1: turns anticlockwise seen from above

# Motor and propeller. Thrust is calculated from EMAX's test of a sister motor (parts/README.md), not measured on ours.
THRUST_MAX = .619 * G                      # N per motor at full throttle
TORQUE_PER_THRUST = .0091                  # m. From 14 A at 16 V, 75% motor efficiency and about 29,000 rpm
DELAY = .025                               # s, how slowly thrust follows the command. Typical for this size; assumed
CURVE = .65                                # thrust = (1-CURVE) u + CURVE u^2
# Air drag. Assumed: a drone of this size tilts about 20 degrees at 8 m/s.
DRAG_LINEAR = np.array([.12, .12, .16])    # N per m/s, mostly the propellers
DRAG_SQUARE = np.array([.016, .016, .025])  # N per (m/s)^2
SPIN_DRAG = np.array([.0012, .0012, .0008])  # N m per rad/s


def quat_z(a):
    return "%.6f 0 0 %.6f" % (np.cos(a / 2), np.sin(a / 2))


def body_xml():
    """The drone as MuJoCo text. Weight and inertia come from the CAD; the shapes are for contact and display."""
    I = np.array(DATA["inertia_kg_m2"])
    c = DATA["centre_m"]
    parts = [("board b", "box", "0 0 .0068", ".021 .021 .0008", ".05 .2 .1 1"), ("board a", "box", "0 0 .0164", ".019 .019 .0008", ".05 .2 .1 1"),
             ("board c", "box", "-.0585 0 .0048", ".0325 .015 .0008", ".05 .2 .1 1"), ("computer", "box", "-.0585 0 .0175", ".0325 .015 .001", ".1 .35 .15 1"),
             ("battery", "box", "-.009 0 -.0195", ".0375 .0185 .0175", ".15 .15 .5 1"), ("camera", "box", ".046 0 0", ".004 .0125 .012", ".1 .3 .1 1")]
    shapes = "".join('<geom name="%s" type="%s" pos="%s" size="%s" rgba="%s" class="look"/>' % p for p in parts)
    shapes += '<geom name="scanner base" type="box" pos="0 0 .033" size=".023 .027 .007" rgba=".1 .1 .1 1" class="look"/><geom name="scanner" type="cylinder" pos="0 0 .0505" size=".019 .0105" rgba=".12 .12 .12 1" class="look"/>'
    for i, (x, y, z) in enumerate(ARM):     # the feet include 4 mm rubber pads, so the flow sensor can see the floor when parked
        shapes += '<geom type="mesh" mesh="guard" pos="%.4f %.4f 0" quat="%s" rgba=".45 .62 .4 1" class="look"/>' % (x, y, quat_z(np.arctan2(y, x)))
        shapes += '<geom type="cylinder" pos="%.4f %.4f .0055" size=".0123 .0073" rgba=".2 .2 .22 1" class="look"/>' % (x, y)
        shapes += '<geom name="ring%d" type="cylinder" pos="%.4f %.4f .010" size=".069 .008" class="touch"/>' % (i + 1, x, y)
        shapes += '<geom name="foot%d" type="capsule" fromto="%.4f %.4f -.040 %.4f %.4f 0" size=".006" class="touch"/>' % (i + 1, x * .8, y * .8, x * .8, y * .8)
        shapes += '<geom name="prop%d" type="cylinder" pos="%.4f %.4f %.4f" size=".0648 .0012" rgba=".75 .85 .95 .25" class="look"/>' % (i + 1, x, y, z)
    return f'''
    <body name="drone" pos="0 0 .045">
      <freejoint name="free"/>
      <inertial pos="{c[0]:.6f} {c[1]:.6f} {c[2]:.6f}" mass="{MASS:.6f}" fullinertia="{I[0][0]:.8f} {I[1][1]:.8f} {I[2][2]:.8f} {I[0][1]:.8f} {I[0][2]:.8f} {I[1][2]:.8f}"/>
      <geom type="mesh" mesh="frame" rgba=".93 .92 .88 1" class="look"/>
      {shapes}
      <geom name="belly" type="box" pos="-.009 0 -.0185" size=".0375 .0185 .0165" class="touch"/>
      <geom name="top" type="cylinder" pos="0 0 .05" size=".02 .011" class="touch"/>
      <site name="imu" pos="0 0 .0156" size=".002" group="5"/>
      <site name="flow" pos="-.05 0 -.024" size=".002" group="5"/>
      <site name="scan" pos="0 0 .0505" size=".002" group="5"/>
      <site name="depth" pos=".058 0 -.016" size=".002" group="5"/>
      <camera name="front" pos=".051 0 0" xyaxes="0 -1 0 0 0 1" fovy="41"/>
      <camera name="chase" mode="trackcom" pos="-.75 -.75 .5" xyaxes=".707 -.707 0 .3 .3 .9"/>
    </body>'''


def scene(world="", step=.001):
    """A whole MuJoCo scene; `world` adds walls and furniture."""
    if not world:
        world = '<geom name="floor" type="plane" size="6 6 .1" material="floor"/>'
    return f'''<mujoco model="diy drone">
  <compiler meshdir="{CAD.replace(os.sep, "/")}" angle="radian"/>
  <option timestep="{step}" integrator="implicitfast" gravity="0 0 -{G}"/>
  <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048"/><headlight ambient=".45 .45 .45" diffuse=".45 .45 .45"/></visual>
  <asset>
    <mesh name="frame" file="frame_sim.stl" scale=".001 .001 .001" inertia="shell"/><mesh name="guard" file="guard_sim.stl" scale=".001 .001 .001" inertia="shell"/>
    <texture name="sky" type="skybox" builtin="gradient" rgb1=".75 .83 .9" rgb2=".95 .96 .97" width="64" height="384"/>
    <texture name="grid" type="2d" builtin="checker" rgb1=".62 .6 .56" rgb2=".7 .68 .64" width="256" height="256"/>
    <texture name="marker" type="2d" file="{HERE.replace(os.sep, "/")}/marker.png"/><material name="marker" texture="marker" specular="0" shininess="0"/>
    <material name="floor" texture="grid" texrepeat="1 1" texuniform="true"/>
  </asset>
  <default>
    <default class="look"><geom contype="0" conaffinity="0" group="1" mass="0"/></default>
    <default class="touch"><geom contype="1" conaffinity="1" group="3" mass="0" friction=".7 .01 .001" solref=".008 1"/></default>
  </default>
  <worldbody>
    <light pos="0 0 4" dir="0 0 -1" diffuse=".5 .5 .5"/>
    {world}{body_xml()}
  </worldbody>
  <sensor><accelerometer name="acc" site="imu"/><gyro name="gyro" site="imu"/></sensor>
</mujoco>'''


class Wind:
    """A steady breeze with gusts (Ornstein-Uhlenbeck noise)."""

    def __init__(self, steady=(0, 0, 0), gust=0., seconds=1.5, seed=0):
        self.steady, self.gust, self.tau = np.array(steady, float), gust, seconds
        self.now, self.rng = np.zeros(3), np.random.default_rng(seed)

    def step(self, dt):
        self.now += -self.now * dt / self.tau + self.gust * np.sqrt(2 * dt / self.tau) * self.rng.normal(size=3) * (1, 1, .4)
        return self.steady + self.now


class Drone:
    """Runs the physics. `step(u)` takes four motor commands from 0 to 1."""

    def __init__(self, world="", step=.001, wind=None, start=(0, 0), voltage=1.):
        self.m = mujoco.MjModel.from_xml_string(scene(world, step))
        self.d = mujoco.MjData(self.m)
        self.b = self.m.body("drone").id
        self.wind, self.voltage, self.dt = wind or Wind(), voltage, step
        self.thrust = np.zeros(4)
        self.d.qpos[:2] = start
        mujoco.mj_forward(self.m, self.d)

    @property
    def R(self):
        return self.d.xmat[self.b].reshape(3, 3)

    @property
    def pos(self):
        return self.d.qpos[:3]

    @property
    def vel(self):
        return self.d.qvel[:3]          # world axes

    @property
    def rate(self):
        return self.d.qvel[3:6]         # body axes

    def step(self, u):
        u = np.clip(u, 0, 1)
        want = THRUST_MAX * self.voltage ** 2 * ((1 - CURVE) * u + CURVE * u * u)
        self.thrust += (want - self.thrust) * self.dt / DELAY
        R = self.R
        air = R.T @ (self.vel - self.wind.step(self.dt))
        force = np.array([0, 0, self.thrust.sum()]) - DRAG_LINEAR * air - DRAG_SQUARE * np.abs(air) * air
        at = ARM - DATA["centre_m"]
        torque = np.array([at[:, 1] @ self.thrust, -at[:, 0] @ self.thrust, -SPIN @ self.thrust * TORQUE_PER_THRUST]) - SPIN_DRAG * self.rate
        self.d.xfrc_applied[self.b, :3], self.d.xfrc_applied[self.b, 3:] = R @ force, R @ torque
        mujoco.mj_step(self.m, self.d)
