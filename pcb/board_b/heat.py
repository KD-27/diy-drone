"""How warm board B gets: a calculation, not a measurement.

    python pcb/board_b/heat.py

Transistor values are the worst case in the AONR36366 datasheet. Values marked "assumed" are typical ones.
"""
R25, HOT = .0035, 1.4             # ohm at 10 V gate; 40% more when hot (assumed from typical curves)
SHUNT = .001                      # ohm
UPPER, LOWER = .0029, .0001       # ohm in the board's copper, transistor to motor pad (worst ones, calculated by copper.py)
SUPPLY = .00135 + .00196          # ohm from the battery to one driver and back (copper.py)
INPUT = .00086                    # ohm from the battery pad to the measuring resistor (copper.py)
EDGE, DEAD, DIODE = 30e-9, 500e-9, .8     # s to switch (assumed), s of dead time (AM32's setting), V lost in the diode meanwhile
FREQ = 48e3                       # AM32's highest default switching speed
STILL, WIND = 28., 14.            # deg C per W for a 42 x 42 mm board: still air, under the propellers (assumed)
STORE = 9.                        # J per deg C: board and parts together (from about 9 g)
AIR = 35.


def losses(volts, amps_battery, duty):
    i = amps_battery / duty       # current in the motor wires
    lead = i * i * (2 * R25 * HOT + UPPER + LOWER) + amps_battery ** 2 * SUPPLY
    switch = (.5 * volts * i * 2 * EDGE + DIODE * i * 2 * DEAD) * FREQ if duty < .98 else 0
    return i, lead + switch


if __name__ == "__main__":
    print("%-26s %9s %9s %9s %12s %10s" % ("", "battery", "per wire", "loss", "under props", "still air"))
    for name, volts, amps, duty in (("Hover", 14.8, 7.1 / 4, .45), ("Brisk flight", 14.8, 5., .7), ("Full throttle, held", 16., 14., 1.)):
        i, p = losses(volts, amps, duty)
        total = 4 * p + (4 * amps) ** 2 * (SHUNT + INPUT) + .4
        print("%-26s %7.1f A %7.1f A %7.1f W %9.0f C %8.0f C" % (name, 4 * amps, i, total, AIR + WIND * total, AIR + STILL * total))
    i, p = losses(16., 14., 1.)
    total = 4 * p + 56 ** 2 * (SHUNT + INPUT) + .4
    hot = AIR + WIND * (4 * losses(14.8, 7.1 / 4, .45)[1] + .45)
    print("Full throttle from hover reaches 100 C after about %.0f s, if none of the heat escapes" % ((100 - hot) * STORE / total))
    print("Shunt at full throttle: %.1f W (part is rated 3 W)" % (56 ** 2 * SHUNT))
