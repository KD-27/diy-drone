# Board B: motor drivers

Four motor drivers and the main battery input on one board. 42 × 42 mm, 6 layers. Power parts are on top, control parts underneath.

![Top](board_b_top.png) ![Underneath](board_b_bottom.png)

**Status:** passes KiCad's electrical rules check (ERC) and design rules check (DRC) with no errors. Not built or tested.

## Main parts and why

| Part | Reason |
|---|---|
| 24 × AONR36366 transistor | 30 V, and only 3.5 mΩ (worst case), so little heat. Small: 3 × 3 mm |
| 4 × DRV8300DRGER gate driver | Switches the six transistors of one motor. Its own dead time stops both sides from being on together |
| 4 × AT32F421K8U7 processor | One per motor. Wired like AM32's `AT32DEV_F421`, so the open [AM32 firmware](../../firmware/am32/README.md) fits |
| INA186A1 and a 1 mΩ resistor | Measure the total battery current for the flight controller: 40 A for each volt |
| SMAJ18A | Absorbs voltage spikes |
| AP63205 and TLV75733 | 5 V, then 3.3 V for the processors |
| 78L10 | 10 V for the transistor gates |

All parts were in JLCPCB's parts library on 23 December 2026.

## Current and voltage margins

| | Needed | Part's limit |
|---|---|---|
| Battery voltage | 16.8 V full, spikes clamped at about 29 V | Transistors 30 V, gate drivers 100 V |
| Current for each motor | 3.9 A at hover, 14 A at full throttle | 34 A with good cooling |
| Total battery current | 7.1 A at hover, 56 A at full throttle | Measuring resistor 3 W, uses 3.1 W at 56 A |

The spike margin is thin: 1 V. The 470 µF capacitor in the assembly steps below is what keeps spikes low, so it is not optional.

## Heat

Calculated with [`heat.py`](heat.py), not measured. The air is at 35 °C. The resistance of the board's own copper comes from [`copper.py`](copper.py), which works it out from the real copper shapes.

| Flying | Heat made | Under the propellers | In still air |
|---|---|---|---|
| Hover | 2.3 W | 67 °C | 99 °C |
| Brisk flight, 20 A in total | 5.8 W | 116 °C | too hot |
| Full throttle, held | 18.9 W | too hot | too hot |

- **Full throttle is for bursts.** From hover the board reaches 100 °C after about 16 s.
- **Don't run the motors for long on a bench** without airflow.
- How well the board sheds heat is assumed (14 °C for each watt under the propellers), and it matters most. Measure it first.

## Connections

- **Battery:** two large pads at the rear edge. 14 AWG wire, soldered by hand.
- **Capacitor:** 470 µF, 35 V, low resistance, soldered across the battery pads.
- **Motors:** three pads for each motor at the edges. Swapping any two wires reverses a motor.
- **Plug to board A** (JST-SH, 8 pins), underneath. Pin order is in `design.py` and matches board A.

| Driver | Motor | Edge |
|---|---|---|
| 1 | Front right | Right |
| 2 | Rear left | Left |
| 3 | Front left | Front |
| 4 | Rear right | Rear |

## Design review

- [x] ERC and DRC pass
- [x] Whole ground layer and whole battery layer: no tracks cross them
- [x] Wide copper on every motor path. An earlier version passed DRC but had 6.6 mΩ in one motor wire, almost twice the transistor. `copper.py` found it, and now fails any motor path that makes more than 0.6 W at 14 A
- [x] Plug order matches board A
- [ ] **Capacitor C406** sits 6.7 mm from its processor. Closer is better, but there was no room
- [ ] **No resistors at the transistor gates.** Look at the switching with an oscilloscope before full power
- [ ] **Measuring resistor** is slightly over its 3 W rating at a full 56 A, so again only for bursts
- [ ] **Smallest holes and tracks** are 0.2 mm and 0.09 mm. Check JLCPCB's price for these
- [ ] **Part rotation:** compare every part with JLCPCB's preview before ordering
- [ ] **AM32 firmware** is not compiled for this board yet

## Files

`design.py` is the source: every part and connection. `placement.py` says where parts sit. `factory/` holds the files for JLCPCB. To rebuild:

    python pcb/board_b/design.py
    bash pcb/tools/erc.sh board_b
    "C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/layout.py board_b drc export
    python pcb/board_b/copper.py

**Don't run `place` or `route` on this board** unless you want to start the layout again. The automatic router took 85 minutes, and the last few 3.3 V connections were then finished with `pcb/tools/patch.py` and small edits by script. So `board_b.kicad_pcb` is the source for the layout.
