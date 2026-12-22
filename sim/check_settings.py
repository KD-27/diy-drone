"""Checks that ArduPilot really knows and uses every setting we give it. It ignores unknown names without a word.

    python sim/check_settings.py
"""
import os

import sitl
from test_remote import extra


def main():
    got = {}
    with sitl.Flight(extra=extra(), instance=46) as f:
        f.connect()
        receive = f.mav.recv_msg

        def spy():
            m = receive()
            if m is not None and m.get_type() == "PARAM_VALUE":
                got[m.param_id] = m.param_value
            return m
        f.mav.recv_msg = spy
        f.mav.mav.param_request_list_send(1, 1)
        f.run(until=lambda: "PARAM_VALUE" in f.latest and len(got) >= f.latest["PARAM_VALUE"].param_count, limit=60)
        bad = ["%s: %s" % (k, "unknown name" if k not in got else "is %g, not %g" % (got[k], v)) for k, v in f.settings.items() if abs(got.get(k, 1e9) - v) > 1e-4 * max(1, abs(v))]
        print("ArduPilot has %d settings. Checked our %d." % (len(got), len(f.settings)))
    # The board's own defaults may name things only the real board has
    with open(os.path.join(sitl.HERE, "..", "firmware", "ardupilot", "DIYDroneA", "defaults.parm")) as q:
        names = [n.split()[0] for n in q if n.strip() and n[0] != "#"]
    bad += ["defaults.parm %s: unknown name" % n for n in names if n not in got and not n.startswith("SERVO_BLH")]
    print("\n".join(bad) or "ALL PASS")


if __name__ == "__main__":
    main()
