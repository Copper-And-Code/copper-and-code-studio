# EIM-01 (480×480)

The [EIM-01](../../1024x600/eim-01/README.md) industrial monitor with a layout of its own for the
480×480 screen of the ESP32-4848S040: the same five pages (Overview, Trends, Alarms, Diagnostics,
Settings), the same general code and the same simulated values, with no sensor and no fan.

Open `project.json` and press F5. On the Settings page choose a scenario and run it: `NORMAL`,
`TEMP_HIGH`, `FAN_STALL`, `LINK_LOST` and `RECOVERY`. What each page shows, and what to look at in
the project, is in the [README of the 1024×600 version](../../1024x600/eim-01/README.md); how the
application was built and checked is in the [case study](../../../docs/case-study-eim-01.md).
