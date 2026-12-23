# Motor driver firmware

Each of the four drivers on [board B](../../pcb/board_b/README.md) runs [AM32](https://github.com/am32-firmware/AM32), an open-source motor driver firmware.

The wiring follows AM32's own `AT32DEV_F421` target, so its pins need no changes. Only two numbers and the name differ. Add this to AM32's `Inc/targets.h`:

```c
#ifdef DIYDRONE_B_F421
#define FIRMWARE_NAME "DIYDrone B  "
#define FILE_NAME "DIYDRONE_B_F421"
#define DEAD_TIME 60                  // 0.5 us
#define HARDWARE_GROUP_AT_B
#define HARDWARE_GROUP_AT_045
#define USE_SERIAL_TELEMETRY
#define TARGET_VOLTAGE_DIVIDER 110    // 10k over 1k
#define VOLTAGE_ADC_CHANNEL ADC_CHANNEL_6
#define VOLTAGE_ADC_PIN GPIO_PINS_6
#define CURRENT_ADC_CHANNEL ADC_CHANNEL_3   // tied to ground: board B measures the total current instead
#define CURRENT_ADC_PIN GPIO_PINS_3
#endif
```

This snippet is under AM32's licence (GPLv3). It has not been compiled or run.

- **Loading it the first time:** through the two test pads of each driver, DIO and CLK, with an ST-Link or similar.
- **After that:** through the flight controller, with AM32's configuration tool.
