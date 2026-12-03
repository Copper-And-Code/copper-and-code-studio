# Settings (1024×600)

The [Settings](../../480x480/settings/README.md) of the STM32H7_CORE V1.0 and V1.3: the same app,
with its pages laid out for 1024×600, and one more page, **Bluetooth**. `boot.py` and
`cac_settings.py`, which go in `/flash`, are those of the 480×480 folder.

**Bluetooth** lists the keyboard and the gamepad of a board with a Copper and Code Link companion
(the V1.3 with the V13LINK firmware), through its module `cclink`. **Pair** lets the companion
accept a new device for 60 seconds, and shows how pairing goes: a keyboard asks for a PIN, typed
on it as 0000 and Enter. **Forget** removes the device chosen in the list, which then has to pair
again. Without the companion the page says so; in the simulator it lists two example devices.

The welcome page also says how many devices are connected, and that F12 on the keyboard or Home on
the gamepad goes back to the menu from any app.

Checked in the simulator, not on a board.
