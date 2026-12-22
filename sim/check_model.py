"""Check the simulated drone against the CAD export and against simple physics: python sim/check_model.py"""
import mujoco
import numpy as np

import drone as D

ok = True


def check(text, good):
    global ok
    ok &= bool(good)
    print("PASS" if good else "FAIL", text)


s = D.Drone()
m, d, b = s.m, s.d, s.b
check("weight %.1f g (CAD %.1f g)" % (m.body_mass[b] * 1000, D.MASS * 1000), abs(m.body_mass[b] - D.MASS) < 1e-5)
check("balance point within 0.01 mm", np.abs(m.body_ipos[b] - D.DATA["centre_m"]).max() < 1e-5)
R = np.zeros(9)
mujoco.mju_quat2Mat(R, m.body_iquat[b])
R = R.reshape(3, 3)
I = R @ np.diag(m.body_inertia[b]) @ R.T
check("inertia within 0.1%", np.abs(I - D.DATA["inertia_kg_m2"]).max() < 2e-6)

for _ in range(1500):
    s.step(np.zeros(4))
check("rests on its feet, level, not moving (height %.1f mm, tilt %.2f deg)" % (s.pos[2] * 1000, np.degrees(np.arccos(s.R[2, 2]))), s.R[2, 2] > .9995 and np.abs(s.vel).max() < 1e-3)

s = D.Drone(); s.d.qpos[2] = 20
for _ in range(100):      # short, because without a controller it slowly tips over
    s.step(np.ones(4))
a0 = 4 * D.THRUST_MAX / D.MASS - D.G
v0 = s.vel[2]
s.step(np.ones(4))
a = (s.vel[2] - v0) / s.dt
check("full throttle: %.1f to 1 thrust to weight (parts list says 3.9), acceleration %.1f of %.1f m/s2 with drag" % (4 * D.THRUST_MAX / D.MASS / D.G, a, a0), .9 * a0 < a <= a0)

s = D.Drone(); s.d.qpos[2] = 20; t63 = None
for i in range(200):
    s.step(np.ones(4))
    if t63 is None and s.thrust[0] > .632 * D.THRUST_MAX:
        t63 = (i + 1) * s.dt
check("motor delay %.0f ms (set to %.0f ms)" % (t63 * 1000, D.DELAY * 1000), abs(t63 - D.DELAY) < .003)



def spin_up(u):
    s = D.Drone(); s.d.qpos[2] = 20
    for _ in range(40):
        s.step(.35 + .05 * np.array(u))
    return s.rate.copy()


for name, u, axis, sign in (("roll right", (0, 1, 1, 0), 0, 1), ("pitch nose up", (1, 0, 1, 0), 1, -1), ("turn left", (0, 0, 1, 1), 2, 1)):
    w = spin_up(u) - spin_up((.5,) * 4)        # compared with all motors equal
    check("motors for '%s' turn it the right way, with little of the other two turns" % name, w[axis] * sign > .01 and abs(w[axis]) > 5 * np.abs(np.delete(w, axis)).max())

s = D.Drone(wind=D.Wind((3, 0, 0))); s.d.qpos[2] = 50; s.m.opt.gravity[:] = 0
for _ in range(1000):
    s.step(np.zeros(4))
check("a 3 m/s wind pushes it downwind (%.2f m/s after 1 s)" % s.vel[0], .3 < s.vel[0] < 3)
print("ALL PASS" if ok else "SOMETHING FAILED")
