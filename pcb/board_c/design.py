"""Board C, power and sensors: what is on it and how it is connected.

    python pcb/board_c/design.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from schematic import Board  # noqa: E402

b = Board(HERE, "board_c", "Board C: power and sensors")
K100, U10_50, U22 = "C307331", "C13585", "C45783"
b.notes = ["4S battery in (12 to 16.8 V). Two separate 5 V supplies, 2 A each, so a sensor fault cannot restart the computer.",
           "The Raspberry Pi has one free serial port on its header. It listens to the laser scanner; U3 adds a second one for the flight controller."]

# --- Battery input -------------------------------------------------------
g = "Battery input: fuse, reversed-plug and spike protection"
b.add("J1", "Connector_Generic:Conn_01x02", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "Battery 4S", {"1": "BAT_IN", "2": "GND"}, "C54582899", g, "S2B-PH-SM4-TB")
b.add("F1", "Device:Fuse", "Fuse:Fuse_1206_3216Metric", "3A 32V", {"1": "BAT_IN", "2": "BAT_F"}, "C14165", g, "0466003.NRHF")
b.add("Q1", "Transistor_FET:Q_PMOS_GSD", "Package_TO_SOT_SMD:SOT-23", "DMP3056L-7", {"G": "RP_G", "S": "VBAT", "D": "BAT_F"}, "C150724", g, "DMP3056L-7")
b.r("R1", "10k", "RP_G", "GND", "C25744", g)
b.add("D1", "Device:D_TVS", "Diode_SMD:D_SMA", "SMAJ18A", {"1": "VBAT", "2": "GND"}, "C152119", g, "SMAJ18A")

# --- Two 5 V supplies ----------------------------------------------------
for n, (u, out, name, led) in enumerate((("U1", "5V_PI", "5 V for the Raspberry Pi and camera", "D2"), ("U2", "5V_SENS", "5 V for the sensors", "D3"))):
    g = "Supply %d: %s" % (n + 1, name)
    k = n * 6
    sw, bst = "SW%d" % (n + 1), "BST%d" % (n + 1)
    b.add(u, "Regulator_Switching:AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6", "AP63205WU-7",
          {"FB": out, "EN": "VBAT", "IN": "VBAT", "GND": "GND", "SW": sw, "BST": bst}, "C2071056", g, "AP63205WU-7")
    b.c("C%d" % (k + 1), "10uF 50V", "VBAT", "GND", U10_50, g, "1206_3216Metric")
    b.c("C%d" % (k + 2), "100nF 50V", "VBAT", "GND", K100, g)
    b.c("C%d" % (k + 3), "100nF 50V", bst, sw, K100, g)
    b.add("L%d" % (n + 1), "Device:L", "Inductor_SMD:L_Changjiang_FNR4020S", "4.7uH 3.3A", {"1": sw, "2": out}, "C602031", g, "FHD4020S-4R7MT")
    b.c("C%d" % (k + 4), "22uF 25V", out, "GND", U22, g, "0805_2012Metric")
    b.c("C%d" % (k + 5), "22uF 25V", out, "GND", U22, g, "0805_2012Metric")
    b.r("R%d" % (n + 2), "1k", out, "LED%d" % (n + 1), "C11702", g)
    b.add(led, "Device:LED", "LED_SMD:LED_0603_1608Metric", "Red", {"A": "LED%d" % (n + 1), "K": "GND"}, "C2286", g, "KT-0603R")

# --- Raspberry Pi --------------------------------------------------------
g = "Raspberry Pi Zero 2 W, plugs in from above"
pi = {str(i): None for i in range(1, 41)}
pi.update({"1": "3V3_PI", "17": "3V3_PI", "2": "5V_PI", "4": "5V_PI", **{str(i): "GND" for i in (6, 9, 14, 20, 25, 30, 34, 39)},
           "3": "PI_SDA", "5": "PI_SCL", "10": "LIDAR_PI", "19": "SPI_MOSI", "21": "SPI_MISO", "23": "SPI_SCK", "24": "SPI_CS", "22": "UART_IRQ", "18": "UART_RST"})
b.add("J2", "Connector_Generic:Conn_02x20_Odd_Even", "Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical", "2x20 socket, 8.5 mm tall, fit by hand", pi, "", g)   # seen from above the pins match the Pi, so not the mirrored socket outline

# --- Second serial port --------------------------------------------------
g = "Second serial port for the flight controller link"
b.retype("Interface_UART:SC16IS752IPW", "14", "passive")    # tied to ground when the chip talks SPI
b.add("U3", "Interface_UART:SC16IS752IPW", "Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm", "SC16IS752IPW", {
    **{str(n): None for n in (1, 17, 18, 19, 20, 21, 23, 25, 26, 27, 28)}, "2": "GND", "16": "GND", "24": "3V3_PI", "3": "FC_RX", "4": "FC_TX",
    "5": "UART_RST", "6": "X1", "7": "X2", "8": "3V3_PI", "9": "GND", "10": "SPI_CS", "11": "SPI_MOSI", "12": "SPI_MISO", "13": "SPI_SCK",
    "14": "GND", "15": "UART_IRQ", "22": "GND"}, "C57156", g, "SC16IS752IPW,128")
b.c("C13", "100nF 50V", "3V3_PI", "GND", K100, g)
b.c("C14", "1uF 25V", "3V3_PI", "GND", "C52923", g)
b.add("Y1", "Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "8MHz", {"1": "X1", "3": "X2", "2": "GND", "4": "GND"}, "C2875274", g, "CJ13-080001210B20")
b.c("C15", "22pF", "X1", "GND", "C1555", g)
b.c("C16", "22pF", "X2", "GND", "C1555", g)
b.r("R4", "10k", "UART_IRQ", "3V3_PI", "C25744", g)
b.r("R5", "10k", "UART_RST", "3V3_PI", "C25744", g)
b.r("R6", "10k", "FC_TX", "3V3_PI", "C25744", g)

# --- Sensors and the flight controller -----------------------------------
g = "Connectors: sensors and flight controller"
SH4 = "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal"
b.add("J3", "Connector_Generic:Conn_01x04", "Connector_JST:JST_ZH_S4B-ZR-SM4A-TF_1x04-1MP_P1.50mm_Horizontal", "Laser scanner LD19",
      {"1": "LIDAR_TX", "2": "GND", "3": "GND", "4": "5V_SENS"}, "C485354", g, "S4B-ZR-SM4A-TF")
b.r("R7", "1k", "LIDAR_TX", "LIDAR_PI", "C11702", g)
b.add("J4", "Connector_Generic:Conn_01x04", SH4, "Flow sensor MTF-01", {"1": "5V_SENS", "2": "GND", "3": "FLOW_TX", "4": "FLOW_RX"}, "C160404", g, "SM04B-SRSS-TB")
b.add("J5", "Connector_Generic:Conn_01x04", SH4, "Depth sensor", {"1": "GND", "2": "3V3_PI", "3": "PI_SDA", "4": "PI_SCL"}, "C160404", g, "SM04B-SRSS-TB")
b.add("J6", "Connector_Generic:Conn_01x08", "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal", "To board A",
      {"1": "5V_SENS", "2": "GND", "3": "FC_TX", "4": "FC_RX", "5": "FLOW_TX", "6": "FLOW_RX", "7": "LIDAR_TX", "8": "GND"}, "C160407", g, "SM08B-SRSS-TB")
b.c("C17", "10uF 25V", "5V_SENS", "GND", "C15850", g, "0805_2012Metric")
b.c("C18", "10uF 25V", "3V3_PI", "GND", "C15850", g, "0805_2012Metric")
for i in range(1, 5):
    b.add("H%d" % i, "Mechanical:MountingHole", "MountingHole:MountingHole_2.7mm_M2.5", "M2.5", {}, "", "Mounting holes")

if __name__ == "__main__":
    b.write(flags=("BAT_IN", "BAT_F", "VBAT", "GND", "5V_PI", "5V_SENS", "3V3_PI"))
    print(len(b.parts), "parts")
