"""Board B, motor drivers: what is on it and how it is connected.

    python pcb/board_b/design.py

Four identical drivers. Their pins follow AM32's AT32DEV_F421 target, so AM32 runs with small changes.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from schematic import Board  # noqa: E402

b = Board(HERE, "board_b", "Board B: four motor drivers", "A1")
K100, U1, U10, U10_50, U22 = "C307331", "C52923", "C15850", "C13585", "C45783"
b.notes = ["Four copies of the same driver, one per motor. Battery current passes through the 1 milliohm resistor R1 so board A can measure it.",
           "Solder a 470 uF 35 V capacitor across the battery pads by hand."]
QFN = "1 VDD power_in, 17 VDD2 power_in, 5 VDDA power_in, 33 GND power_in, 31 BOOT0 input, 4 NRST input, 23 SWDIO bidirectional, 24 SWCLK input, 27 PB4_IN input, 29 PB6_TLM output, 9 PA3 input, 12 PA6_VOLT input, 2 PF0 input, 3 PF1 input, 8 PA2 input, 16 PB2 input"
b.symbol("AT32F421K8U7", QFN, "20 PA10_HA output, 19 PA9_HB output, 18 PA8_HC output, 15 PB1_LA output, 14 PB0_LB output, 13 PA7_LC output, 6 PA0_CA input, 10 PA4_CB input, 11 PA5_CC input, 7 PA1_CN input, 21 PA11 input, 22 PA12 input, 25 PA15 input, 26 PB3 input, 28 PB5 input, 30 PB7 input, 32 PB8 input")
b.symbol("DRV8300D", "22 INHA input, 23 INHB input, 24 INHC input, 1 INLA input, 2 INLB input, 3 INLC input, 4 GVDD power_in, 5 MODE passive, 21 DT passive, 6 GND power_in, 25 EP passive, 7 NC1 passive, 8 NC2 passive",
         "20 BSTA passive, 19 GHA output, 18 SHA passive, 11 GLA output, 17 BSTB passive, 16 GHB output, 15 SHB passive, 10 GLB output, 14 BSTC passive, 13 GHC output, 12 SHC passive, 9 GLC output")
b.symbol("AONR36366", "4 G input", "5 D passive, 6 D2 passive, 7 D3 passive, 8 D4 passive, 9 D5 passive, 1 S passive, 2 S2 passive, 3 S3 passive")
b.symbol("INA186DDF", "7 IN+ input, 8 IN- input, 2 EN input, 3 REF input", "1 VS power_in, 4 GND power_in, 5 OUT output, 6 NC passive")

# --- Battery, current sensing and small supplies -------------------------
g = "Battery input and current sensor"
b.add("J1", "Connector_Generic:Conn_01x01", "drone:BatteryPad", "Battery +", {"1": "BAT"}, "", g)
b.add("J2", "Connector_Generic:Conn_01x01", "drone:BatteryPad", "Battery -", {"1": "GND"}, "", g)
b.add("R1", "Device:R", "Resistor_SMD:R_2512_6332Metric", "1mR 3W", {"1": "BAT", "2": "VBAT"}, "C2903470", g, "HoJLR2512-3W-1mR-1%")
b.add("U1", "own:INA186DDF", "Package_TO_SOT_SMD:TSOT-23-8", "INA186A1IDDFR", {"7": "BAT", "8": "VBAT", "2": "3V3", "3": "GND", "1": "3V3", "4": "GND", "5": "CURR", "6": None}, "C1852082", g, "INA186A1IDDFR")
b.c("C1", "100nF 50V", "3V3", "GND", K100, g)
b.add("D1", "Device:D_TVS", "Diode_SMD:D_SMA", "SMAJ18A", {"1": "VBAT", "2": "GND"}, "C152119", g, "SMAJ18A")
b.r("R2", "10k", "VBAT", "VOLT", "C25744", g)
b.r("R3", "1k", "VOLT", "GND", "C11702", g)
b.c("C2", "100nF 50V", "VOLT", "GND", K100, g)
g = "Small supplies: 10 V for the gates, 3.3 V for the processors"
b.symbol("78L10", "3 IN power_in, 2 GND power_in", "1 OUT power_out")
b.add("U2", "own:78L10", "Package_TO_SOT_SMD:SOT-89-3", "78L10", {"1": "10V", "2": "GND", "3": "VBAT"}, "C122848", g, "78L10")
b.c("C3", "1uF 25V", "VBAT", "GND", U1, g)
b.c("C4", "10uF 25V", "10V", "GND", U10, g, "0805_2012Metric")
b.add("U3", "Regulator_Switching:AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6", "AP63205WU-7", {"FB": "5V", "EN": "VBAT", "IN": "VBAT", "GND": "GND", "SW": "SW", "BST": "BST"}, "C2071056", g, "AP63205WU-7")
b.c("C5", "10uF 50V", "VBAT", "GND", U10_50, g, "1206_3216Metric")
b.c("C6", "100nF 50V", "VBAT", "GND", K100, g)
b.c("C7", "100nF 50V", "BST", "SW", K100, g)
b.add("L1", "Device:L", "Inductor_SMD:L_Changjiang_FNR4020S", "4.7uH 3.3A", {"1": "SW", "2": "5V"}, "C602031", g, "FHD4020S-4R7MT")
b.c("C8", "22uF 25V", "5V", "GND", U22, g, "0805_2012Metric")
b.c("C9", "22uF 25V", "5V", "GND", U22, g, "0805_2012Metric")
b.add("U4", "Regulator_Linear:TLV75733PDBV", "Package_TO_SOT_SMD:SOT-23-5", "TLV75733PDBVR", {"IN": "5V", "GND": "GND", "EN": "5V", "NC": None, "OUT": "3V3"}, "C485517", g, "TLV75733PDBVR")
b.c("C10", "1uF 25V", "3V3", "GND", U1, g)
g = "Plug to board A, shared report wire, holes"
b.add("J3", "Connector_Generic:Conn_01x08", "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal", "To board A",
      {"1": "GND", "2": "VOLT", "3": "CURR", "4": "TLM", "5": "SIG1", "6": "SIG2", "7": "SIG3", "8": "SIG4"}, "C160407", g, "SM08B-SRSS-TB")
b.add("D2", "Diode:BAT54A", "Package_TO_SOT_SMD:SOT-23", "BAT54A", {"1": "TLM1", "2": "TLM2", "3": "TLM"}, "C12743", g, "LBAT54ALT1G")
b.add("D3", "Diode:BAT54A", "Package_TO_SOT_SMD:SOT-23", "BAT54A", {"1": "TLM3", "2": "TLM4", "3": "TLM"}, "C12743", g, "LBAT54ALT1G")
b.r("R4", "2.2k", "TLM", "3V3", "C25879", g)
for i in range(1, 5):
    b.add("H%d" % i, "Mechanical:MountingHole", "MountingHole:MountingHole_4mm", "M3 grommet", {}, "", g)

# --- Four drivers --------------------------------------------------------
WHERE = {1: "front right", 2: "rear left", 3: "front left", 4: "rear right"}
for k in range(1, 5):
    g = "Driver %d: %s motor" % (k, WHERE[k])
    n, r = (lambda s: "%s_%d" % (s, k)), k * 100
    b.add("U%d" % (r + 1), "own:AT32F421K8U7", "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm", "AT32F421K8U7", {
        "1": "3V3", "17": "3V3", "5": "3V3", "33": "GND", "31": "GND", "4": n("RST"), "23": n("DIO"), "24": n("CLK"), "27": "SIG%d" % k, "29": "TLM%d" % k, "9": "GND", "12": "VOLT",
        "20": n("INHA"), "19": n("INHB"), "18": n("INHC"), "15": n("INLA"), "14": n("INLB"), "13": n("INLC"), "6": n("CA"), "10": n("CB"), "11": n("CC"), "7": n("CN"),
        **{str(i): None for i in (2, 3, 8, 16, 21, 22, 25, 26, 28, 30, 32)}}, "C2965611", g, "AT32F421K8U7")
    b.add("U%d" % (r + 2), "own:DRV8300D", "Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.45x2.45mm", "DRV8300DRGER", {
        "22": n("INHA"), "23": n("INHB"), "24": n("INHC"), "1": n("INLA"), "2": n("INLB"), "3": n("INLC"), "4": "10V", "5": None, "21": None, "6": "GND", "25": "GND", "7": "GND", "8": "GND",
        "20": n("BSTA"), "19": n("GHA"), "18": n("PA"), "11": n("GLA"), "17": n("BSTB"), "16": n("GHB"), "15": n("PB"), "10": n("GLB"), "14": n("BSTC"), "13": n("GHC"), "12": n("PC"), "9": n("GLC")}, "C3655801", g, "DRV8300DRGER")
    for i, p in enumerate("ABC"):
        ph = n("P" + p)
        for j, (gate, d, s) in enumerate(((n("GH" + p), "VBAT", ph), (n("GL" + p), ph, "GND"))):
            b.add("Q%d" % (r + 1 + 2 * i + j), "own:AONR36366", "Package_DFN_QFN:DFN-8-1EP_3x3mm_P0.65mm_EP1.55x2.4mm", "AONR36366", {"4": gate, **{str(q): d for q in range(5, 10)}, "1": s, "2": s, "3": s}, "C541715", g, "AONR36366")
        b.add("J%d" % (r + 1 + i), "Connector_Generic:Conn_01x01", "drone:MotorPad", "Motor %d%s" % (k, p), {"1": ph}, "", g)
        b.c("C%d" % (r + 1 + i), "1uF 25V", n("BST" + p), ph, U1, g)
        b.r("R%d" % (r + 1 + i), "10k", ph, n("C" + p), "C25744", g)
        b.r("R%d" % (r + 4 + i), "2.2k", n("C" + p), "GND", "C25879", g)
        b.r("R%d" % (r + 7 + i), "10k", n("C" + p), n("CN"), "C25744", g)
    b.c("C%d" % (r + 4), "1uF 25V", "10V", "GND", U1, g)
    for i in (5, 6, 7):
        b.c("C%d" % (r + i), "100nF 50V", "3V3", "GND", K100, g)
    b.c("C%d" % (r + 8), "100nF 50V", n("RST"), "GND", K100, g)
    for i in (9, 10):
        b.c("C%d" % (r + i), "10uF 50V", "VBAT", "GND", U10_50, g, "1206_3216Metric")
    b.add("TP%d" % (r + 1), "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", "DIO", {"1": n("DIO")}, "", g)
    b.add("TP%d" % (r + 2), "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", "CLK", {"1": n("CLK")}, "", g)

if __name__ == "__main__":
    b.write(flags=("BAT", "VBAT", "GND", "5V"))
    print(len(b.parts), "parts")
