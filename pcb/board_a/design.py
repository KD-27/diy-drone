"""Board A, flight controller: what is on it and how it is connected.

    python pcb/board_a/design.py

The processor's pins follow ArduPilot's MatekH743 board, so ArduPilot needs few changes.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from schematic import Board, library_symbol, pins_of  # noqa: E402

b = Board(HERE, "board_a", "Board A: flight controller", "A2")
K100, U1, U10, U22 = "C307331", "C52923", "C15850", "C45783"
b.notes = ["Power comes from board C or from USB; two diodes stop one from feeding the other.",
           "The motion and pressure sensors have their own quiet 3.3 V supply (U3)."]

# --- Power ---------------------------------------------------------------
g = "Power: 5 V from board C or USB, then 3.3 V"
for d, n in (("D1", "5V_SENS"), ("D2", "VBUS")):
    b.add(d, "Device:D_Schottky", "Diode_SMD:D_SOD-123", "B5819W", {"A": n, "K": "5V"}, "C8598", g, "B5819W SL")
b.c("C1", "10uF 25V", "5V", "GND", U10, g, "0805_2012Metric")
b.c("C2", "100nF 50V", "5V", "GND", K100, g)
b.add("U2", "Regulator_Switching:TLV62569DBV", "Package_TO_SOT_SMD:SOT-23-5", "TLV62569DBVR", {"EN": "5V", "GND": "GND", "SW": "SW", "VIN": "5V", "FB": "FB"}, "C141836", g, "TLV62569DBVR")
b.add("L1", "Device:L", "Inductor_SMD:L_Changjiang_FNR4020S", "2.2uH", {"1": "SW", "2": "3V3"}, "C2926400", g, "YHNR4020-2R2M")
b.r("R1", "100k", "3V3", "FB", "C25741", g)
b.r("R2", "22k", "FB", "GND", "C25768", g)
b.c("C3", "22uF 25V", "3V3", "GND", U22, g, "0805_2012Metric")
b.c("C4", "22uF 25V", "3V3", "GND", U22, g, "0805_2012Metric")
b.add("U3", "Regulator_Linear:TLV75733PDBV", "Package_TO_SOT_SMD:SOT-23-5", "TLV75733PDBVR", {"IN": "5V", "GND": "GND", "EN": "5V", "NC": None, "OUT": "3V3_S"}, "C485517", g, "TLV75733PDBVR")
b.c("C5", "1uF 25V", "5V", "GND", U1, g)
b.c("C6", "1uF 25V", "3V3_S", "GND", U1, g)

# --- Processor -----------------------------------------------------------
g = b.side = "Processor"
use = {"PC0": "VBAT_ADC", "PC1": "CURR_ADC", "PA0": "M1", "PA1": "M2", "PA2": "M3", "PA3": "M4",
       "PC15": "IMU_CS", "PA5": "IMU_SCK", "PA6": "IMU_MISO", "PD7": "IMU_MOSI", "PB10": "BARO_SCL", "PB11": "BARO_SDA",
       "PE7": "FC_RX", "PE8": "FC_TX", "PA10": "LIDAR_TX", "PD5": "FLOW_RX", "PD6": "FLOW_TX", "PE0": "ESC_TLM", "PC6": "RC_TX", "PC7": "RC_RX",
       "PA8": "LED_OUT", "PA15": "BUZZ", "PE3": "LED_A", "PE4": "LED_B",
       "PA11": "USB_DM", "PA12": "USB_DP", "PA13": "SWDIO", "PA14": "SWCLK", "PC8": "SD_D0", "PC9": "SD_D1", "PC10": "SD_D2", "PC11": "SD_D3", "PC12": "SD_CLK", "PD2": "SD_CMD",
       "PH0": "OSC_IN", "PH1": "OSC_OUT", "NRST": "NRST", "BOOT0": "BOOT0", "VDDA": "VDDA", "VREF+": "VDDA", "VSSA": "GND", "VSS": "GND", "VDD": "3V3", "VBAT": "3V3"}
MCU = "MCU_ST_STM32H7:STM32H743VITx"
nets, left = {}, set(use)
for num, pin in pins_of(library_symbol(MCU)).items():
    name = pin[3].split("_")[0].split("/")[0] if pin[3] != "VREF+" else pin[3]
    left.discard(name)
    nets[num] = use.get(name)
nets["48"], nets["73"] = "VCAP1", "VCAP2"
assert not left, left
b.add("U1", MCU, "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6", nets, "C114409", g, "STM32H743VIT6")
g = "Processor support: decoupling, clock, reset, boot"
for i in range(7, 13):
    b.c("C%d" % i, "100nF 50V", "3V3", "GND", K100, g)
b.c("C13", "10uF 25V", "3V3", "GND", U10, g, "0805_2012Metric")
b.c("C14", "2.2uF", "VCAP1", "GND", "C12530", g)
b.c("C15", "2.2uF", "VCAP2", "GND", "C12530", g)
b.add("FB1", "Device:FerriteBead", "Inductor_SMD:L_0805_2012Metric", "100R 800mA", {"1": "3V3", "2": "VDDA"}, "C1015", g, "GZ2012D101TF")
b.c("C16", "1uF 25V", "VDDA", "GND", U1, g)
b.c("C17", "100nF 50V", "VDDA", "GND", K100, g)
b.add("Y1", "Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "8MHz", {"1": "OSC_IN", "3": "OSC_OUT", "2": "GND", "4": "GND"}, "C2875274", g, "CJ13-080001210B20")
b.c("C18", "22pF", "OSC_IN", "GND", "C1555", g)
b.c("C19", "22pF", "OSC_OUT", "GND", "C1555", g)
b.c("C20", "100nF 50V", "NRST", "GND", K100, g)
b.r("R3", "10k", "BOOT0", "GND", "C25744", g)
b.add("SW1", "Switch:SW_Push", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "BOOT", {"1": "3V3", "2": "BOOT0"}, "C318884", g, "TS-1187A-B-A-B")

# --- Sensors -------------------------------------------------------------
g = "Motion sensor and pressure sensor"
b.symbol("ICM-42688-P", "1 SDO output, 14 SDI input, 13 SCLK input, 12 CS input, 4 INT1 output, 9 FSYNC input",
         "8 VDD power_in, 5 VDDIO power_in, 6 GND power_in, 7 RESV passive, 2 RESV2 passive, 3 RESV3 passive, 10 RESV10 passive, 11 RESV11 passive")
b.add("U4", "own:ICM-42688-P", "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "ICM-42688-P",
      {"1": "IMU_MISO", "14": "IMU_MOSI", "13": "IMU_SCK", "12": "IMU_CS", "4": None, "9": "GND", "8": "3V3_S", "5": "3V3_S", "6": "GND", "7": "GND", "2": "GND", "3": "GND", "10": "GND", "11": "GND"}, "C1850418", g, "ICM-42688-P")
b.c("C21", "2.2uF", "3V3_S", "GND", "C12530", g)
b.c("C22", "100nF 50V", "3V3_S", "GND", K100, g)
b.c("C23", "100nF 50V", "3V3_S", "GND", K100, g)
b.retype("Sensor_Pressure:BMP280", "5", "passive")    # tied to ground to set the address
b.add("U5", "Sensor_Pressure:BMP280", "Package_LGA:Bosch_LGA-8_2x2.5mm_P0.65mm_ClockwisePinNumbering", "SPA06-003",
      {"1": "GND", "2": "3V3_S", "3": "BARO_SDA", "4": "BARO_SCL", "5": "GND", "6": "3V3_S", "7": "GND", "8": "3V3_S"}, "C30589048", g, "SPA06-003")
b.c("C24", "100nF 50V", "3V3_S", "GND", K100, g)
b.r("R4", "4.7k", "BARO_SCL", "3V3_S", "C25900", g)
b.r("R5", "4.7k", "BARO_SDA", "3V3_S", "C25900", g)

# --- Memory card ---------------------------------------------------------
g = "Memory card for flight logs"
b.add("J5", "Connector:Micro_SD_Card_Det_Hirose_DM3AT", "Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5", "microSD",
      {"1": "SD_D2", "2": "SD_D3", "3": "SD_CMD", "4": "3V3", "5": "SD_CLK", "6": "GND", "7": "SD_D0", "8": "SD_D1", "9": None, "10": None, "SH": "GND"}, "C114218", g, "DM3AT-SF-PEJM5")
for i, n in enumerate(("SD_D0", "SD_D1", "SD_D2", "SD_D3", "SD_CMD")):
    b.r("R%d" % (6 + i), "47k", n, "3V3", "C25792", g)
b.c("C25", "10uF 25V", "3V3", "GND", U10, g, "0805_2012Metric")

# --- USB -----------------------------------------------------------------
g = "USB for set-up"
b.add("J4", "Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB-C",
      {"GND": "GND", "VBUS": "VBUS", "CC1": "CC1", "CC2": "CC2", "D+": "USB_P", "D-": "USB_N", "SBU1": None, "SBU2": None, "SHIELD": "GND"}, "C165948", g, "TYPE-C-31-M-12")
b.r("R11", "5.1k", "CC1", "GND", "C25905", g)
b.r("R12", "5.1k", "CC2", "GND", "C25905", g)
b.add("U6", "Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6",
      {"1": "USB_N", "6": "USB_N", "3": "USB_P", "4": "USB_P", "2": "GND", "5": "VBUS"}, "C7519", g, "USBLC6-2SC6")
b.r("R13", "22R", "USB_N", "USB_DM", "C25092", g)
b.r("R14", "22R", "USB_P", "USB_DP", "C25092", g)

# --- Lights and sound ----------------------------------------------------
g = "Lights and buzzer"
b.r("R15", "1k", "3V3", "LA", "C11702", g)
b.add("D3", "Device:LED", "LED_SMD:LED_0603_1608Metric", "Blue", {"A": "LA", "K": "LED_A"}, "C965807", g, "XL-1608UBC-04")
b.r("R16", "1k", "3V3", "LB", "C11702", g)
b.add("D4", "Device:LED", "LED_SMD:LED_0603_1608Metric", "Green", {"A": "LB", "K": "LED_B"}, "C965804", g, "XL-1608UGC-04")
b.r("R17", "1k", "BUZZ", "BUZZ_B", "C11702", g)
b.add("Q1", "Transistor_BJT:SS8050", "Package_TO_SOT_SMD:SOT-23", "SS8050", {"B": "BUZZ_B", "E": "GND", "C": "BUZZ_N"}, "C2150", g, "SS8050")
b.add("D5", "Device:D", "Diode_SMD:D_SOD-123", "1N4148W", {"A": "BUZZ_N", "K": "5V"}, "C81598", g, "1N4148W")

# --- Plugs ---------------------------------------------------------------
g = "Plugs"
SH = "Connector_JST:JST_SH_SM0%dB-SRSS-TB_1x0%d-1MP_P1.00mm_Horizontal"
b.add("J1", "Connector_Generic:Conn_01x08", SH % (8, 8), "To board C", {"1": "5V_SENS", "2": "GND", "3": "FC_TX", "4": "FC_RX", "5": "FLOW_TX", "6": "FLOW_RX", "7": "LIDAR_TX", "8": "GND"}, "C160407", g, "SM08B-SRSS-TB")
b.add("J2", "Connector_Generic:Conn_01x08", SH % (8, 8), "To board B", {"1": "GND", "2": "VBAT_S", "3": "CURR_S", "4": "TLM", "5": "ESC1", "6": "ESC2", "7": "ESC3", "8": "ESC4"}, "C160407", g, "SM08B-SRSS-TB")
b.add("J3", "Connector_Generic:Conn_01x04", SH % (4, 4), "Radio receiver", {"1": "GND", "2": "5V", "3": "RC_RX", "4": "RC_TX"}, "C160404", g, "SM04B-SRSS-TB")
b.add("J6", "Connector_Generic:Conn_01x04", SH % (4, 4), "Buzzer and lights", {"1": "5V", "2": "BUZZ_N", "3": "LED_O", "4": "GND"}, "C160404", g, "SM04B-SRSS-TB")
g = "Signal resistors and filters"
for i in range(4):
    b.r("R%d" % (18 + i), "100R", "M%d" % (i + 1), "ESC%d" % (i + 1), "C25076", g)
b.r("R22", "100R", "LED_OUT", "LED_O", "C25076", g)
b.r("R23", "1k", "VBAT_S", "VBAT_ADC", "C11702", g)
b.c("C26", "100nF 50V", "VBAT_ADC", "GND", K100, g)
b.r("R24", "1k", "CURR_S", "CURR_ADC", "C11702", g)
b.c("C27", "100nF 50V", "CURR_ADC", "GND", K100, g)
b.r("R25", "1k", "TLM", "ESC_TLM", "C11702", g)
g = "Programming pads and holes"
for i, n in enumerate(("3V3", "SWDIO", "SWCLK", "NRST", "GND")):
    b.add("TP%d" % (i + 1), "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", n, {"1": n}, "", g)
for i in range(1, 5):
    b.add("H%d" % i, "Mechanical:MountingHole", "MountingHole:MountingHole_4mm", "M3 grommet", {}, "", g)

if __name__ == "__main__":
    b.write(flags=("5V_SENS", "VBUS", "5V", "GND", "3V3", "VDDA"))
    print(len(b.parts), "parts")
