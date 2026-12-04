# HA Panel (1024×600)

The [HA Panel](../../480x480/ha-panel/README.md) on the 1024×600 screen of the STM32H7_CORE: the
same modules and code, which take the width of the screen. The cards of the lights, the plugs and
the automations are two side by side, the rooms and the scenes four in a row, every tab shows its
name under its icon, and the five days of the forecast and the energy fill the wider tabs. The
windows over the screen (a question, a notice, a QR code) are as big as on the 480×480 screen, in
the middle.

Everything else is as in the [480×480 panel](../../480x480/ha-panel/README.md): `ha_panel.json`
on the SD card (`/sd/ha_panel.json`) with the board's own entities and its encryption key, the actions and the sounds.

On the STM32H7_CORE V1.3 the network is a Copper and Code Link companion, with the V13LINK
firmware: Home Assistant connects to the panel on port 6053 through the companion's TCP server.
To Home Assistant it is a new device, with its own address: add it with that address and the
encryption key of its `ha_panel.json`.

Checked in the simulator, not on a board.
