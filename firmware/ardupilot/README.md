# ArduPilot for board A

`DIYDroneA/` tells [ArduPilot](https://ardupilot.org) which pin does what on [board A](../../pcb/board_a/README.md). It is based on ArduPilot's own MatekH743 definition and licensed under GPLv3.

GitHub compiles ArduPilot Copter 4.7.3 with it on every change: see the "Board A firmware" job under Actions. The finished files are attached to each run.

**Compiling proves the pin choices are possible for this processor. It does not prove the board works.** Nobody has built it yet.

To compile on Linux, copy `DIYDroneA` into `libraries/AP_HAL_ChibiOS/hwdef/` in ArduPilot's source, then:

    echo 'AP_HW_DIYDRONEA 29743' >> Tools/AP_Bootloader/board_types.txt
    Tools/scripts/build_bootloaders.py DIYDroneA
    ./waf configure --board DIYDroneA
    ./waf copter
