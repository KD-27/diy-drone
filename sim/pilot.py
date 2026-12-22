"""Fly the simulated drone yourself, live on the screen.

    python sim/pilot.py 1          room 1 (leave the number out for an empty floor)

With a USB game controller or a radio transmitter plugged in by USB:
    left stick: power and turning. Right stick: forward, back and sideways. Buttons 1, 2, 3: manual, assisted, autonomy
With the keyboard (keep this window in front):
    arrows: forward, back, left, right. W and S: up and down. A and D: turn. 1, 2, 3: manual, assisted, autonomy
    Space: start the motors. L: pretend the radio signal is lost. Q: quit
"""
import ctypes
import sys
import time

import mujoco.viewer

import sitl
from test_remote import DOWN, MIDDLE, UP, extra, sticks



class Joy(ctypes.Structure):               # Windows' own joystick reading, so nothing extra to install
    _fields_ = [(n, ctypes.c_uint32) for n in "size flags x y z r u v buttons number pov a b".split()]


def controller():
    """x, y, z, r from -1 to 1 and the buttons, or None when nothing is plugged in."""
    j = Joy(size=ctypes.sizeof(Joy), flags=255)
    if ctypes.windll.winmm.joyGetPosEx(0, ctypes.byref(j)):
        return None
    dead = lambda v: 0. if abs(v / 32767.5 - 1) < .06 else v / 32767.5 - 1
    return dead(j.x), dead(j.y), dead(j.z), dead(j.r), j.buttons


def key(k):
    return bool(ctypes.windll.user32.GetAsyncKeyState(k) & 0x8000)


def main():
    world = ""
    if len(sys.argv) > 1:
        import rooms
        world = rooms.Room(int(sys.argv[1])).xml()
    with sitl.Flight(world, extra=extra(), instance=48) as f:
        f.sticks = sticks()
        f.connect()
        print("ArduPilot is starting and settling its sensors, about 15 seconds...", flush=True)
        print("Ready" if f.ready() and f.run(20) else "ArduPilot is not ready")
        with mujoco.viewer.launch_passive(f.s.m, f.s.d, show_left_ui=False, show_right_ui=False) as v:
            v.cam.type, v.cam.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, f.s.m.camera("chase").id
            window = ctypes.windll.user32.GetForegroundWindow      # the keyboard only counts while our window is in front
            time.sleep(1)
            ours, switch, lost = window(), MIDDLE, False
            while v.is_running():
                t = time.time()
                c = controller()
                if c:
                    x, y, z, r, b = c
                    s = [z, -r, (1 - y) / 2, x]
                    switch = DOWN if b & 1 else MIDDLE if b & 2 else UP if b & 4 else switch
                else:
                    on = window() == ours
                    k = lambda n: float(on and key(n))
                    s = [.5 * (k(39) - k(37)), .5 * (k(38) - k(40)), .5 + .4 * (k(87) - k(83)), .6 * (k(68) - k(65))]
                    if k(32):
                        s = [0, 0, 0, 1]   # sticks low and right: starts the motors
                    switch = DOWN if k(49) else MIDDLE if k(50) else UP if k(51) else switch
                    if k(76) and not lost:
                        lost = True
                        f.set("SIM_RC_FAIL", 1)
                    if k(81):
                        break
                f.sticks = sticks(*s, switch)
                f.run(.02)
                v.sync()
                time.sleep(max(0, .02 - (time.time() - t)))


if __name__ == "__main__":
    main()
