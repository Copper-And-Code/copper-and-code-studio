# Clock (1024×600)

The [Clock](../../480x480/clock/README.md) on the 1024×600 screen of the STM32H7_CORE: the same
code, which scales the face to the screen. On this wide screen the face, with a radius of 277, is
on the left, and on the right the time in digits, the day of the week and the date in words, in
English or Italian. At night all of it turns dark red and the backlight goes down, as on the
480×480 screen (the STM32H7_CORE has a backlight that is only on or off).

The time comes from the network (NTP): on the V1.3 through the WiFi of a Copper and Code Link
companion, with the V13LINK firmware, which has `ntptime`.

Checked in the simulator, not on a board.
