# EIM-01 (1024×600)

An industrial monitor: an operator panel that watches a temperature and controls a fan, for the
1024×600 screen of the STM32H7_CORE. There is no sensor and no fan: the values come from a
simulation inside the application, so it runs the same in the simulator and on a board. The same
application with a layout for 480×480 is in [examples/480x480/eim-01](../../480x480/eim-01/README.md).

Open `project.json` and press F5. The buttons at the bottom right change page, and **SETTINGS**
at the top right opens the settings:

- **Overview**: temperature, humidity, fan speed and power; a chart of the temperature with the
  alarm threshold; the fan command, with the requested and the confirmed speed shown apart.
- **Trends**: the history over 1, 5 and 15 minutes with minimum, maximum and average, and a pause.
- **Alarms**: a list with the states active, acknowledged and cleared.
- **Diagnostics**: the state of the link, the age of the data, uptime, free memory.
- **Settings**: thresholds, refresh rate, data source, and the scenario to simulate.

On the Settings page choose a scenario and run it: `NORMAL`, `TEMP_HIGH` (the temperature climbs
past the threshold), `FAN_STALL` (the confirmed speed stays at 300 RPM while the command does not change), `LINK_LOST` (the link is
lost for twelve seconds and comes back) and `RECOVERY`. Of the data sources only the simulation is
implemented; TCP, serial and BLE are choices of the interface with nothing behind them yet.

What to look at: the pages are made of widgets of the project, 256 with their timers, not of
objects created by code; the logic is in the general code and in 48 handlers.
The texts are English, and Italian when that is the language chosen in the Settings app of a board.

An AI agent built it from a prompt through the MCP server; how, what was checked and what is
missing to make it a device are in the [case study](../../../docs/case-study-eim-01.md). The
repository also holds its visual tests, in `visual/`, which `copper-and-code-studio test
project.json` replays; a copy made with File → Open Example does not carry them.
