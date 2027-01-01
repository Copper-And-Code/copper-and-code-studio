# The kit of the JC1060P470C-I-W-Y

Everything the JC1060P470C-I-W-Y of Guition (a 7" 1024×600 touch screen with an ESP32-P4, Wi-Fi
and Bluetooth through an ESP32-C6, a speaker connector) needs to work as a weather station, a
clock, a photo frame and a few games, with no PC once it is set up. Made with
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio); the
firmware comes from [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In Italian: [LEGGIMI.md](LEGGIMI.md).

The kit was put on a board from scratch as this guide says, on 16 December 2026, and brought up to
date with the firmware v0.1.16 on 19 December 2026. The firmware it has now, v0.1.20, was tried on
this board on its own on 29 December 2026; the kit with it has not been put on a board.

| Folder | What it is | Where it goes |
|---|---|---|
| `firmware/` | MicroPython 1.29 with LVGL 9.6 for this board | the flash of the board, with `esptool` |
| `flash/` | everything else: `main.py`, `boot.py` and `cac_settings.py`, the home and its menu, the apps, the games, the shell | the flash of the board, with `mpremote` |
| `sd/` | an empty `photos` folder | a microSD card, FAT32: only for the photos, and only if you want one |
| `licenses/` | the licenses of the firmware and of the files, with a `README.md` that says which is which | keep it with the kit when you pass it on |

You need a computer with Python 3 and a USB-C cable that carries data, in the board's USB port
that shows up as "USB JTAG/serial debug unit" (Espressif, `303a:1001`): `/dev/ttyACM0` on Linux,
`COM3` or similar on Windows (Device Manager, "Ports"), `/dev/cu.usbmodem…` on a Mac. Below it
is `PORT`. If the board restarts when the screen lights up, connect its other USB port too: on one cable
one of our boards did, with two it did not.

The firmware is for boards with an ESP32-P4 of revision 3 or later, the ones with the panel the
maker calls "New Panel". esptool prints the revision when it connects (`Chip is ESP32-P4 (revision
v3.2)`); on an older one esptool refuses the file.

## 1. The firmware

Once for each board. It erases everything in the flash, the maker's demo included: to keep it,
copy it first (16 MB, a few minutes).

```bash
pip install esptool
esptool.py --chip esp32p4 -p PORT read_flash 0 0x1000000 factory.bin      # only to keep the demo
esptool.py --chip esp32p4 -p PORT erase_flash
esptool.py --chip esp32p4 -p PORT -b 921600 write_flash 0x2000 firmware/JC1060P470-v0.1.20.bin
```

The address is `0x2000`, not `0x0`: on the ESP32-P4 that is where the file starts. (With a recent
esptool the command is `esptool` and the subcommands `read-flash`, `erase-flash` and
`write-flash`.) Without Python, [ESP Tool](https://espressif.github.io/esptool-js/) of Espressif
does the same from Chrome or Edge: Connect, Erase Flash, then the file at address `0x2000`.

If the board does not show up on the USB port, or esptool cannot connect: hold BOOT, press and
release RESET, release BOOT. The chip then waits for esptool, and the port is there. This is
also the way out for a board whose firmware does not start after a power-on: firmware for an
ESP32-P4 v3.2 built with ESP-IDF before 5.5.3 runs after a reset from the USB but not after a
power-on, and the board stays off the USB. The kit's firmware is built with ESP-IDF 5.5.5.

## 2. The files of the flash

The whole content of `flash/`, folders included, to the top of the flash (a few minutes):

```bash
pip install mpremote
cd flash
mpremote connect PORT cp -r main.py boot.py cac_settings.py home.json apps bin lib :
mpremote connect PORT reset
```

[Thonny](https://thonny.org/) does it too: interpreter "MicroPython (ESP32)" on that port, then
the content of `flash/` with **Upload to /**.

## 3. The SD card, for the photos

Not needed: without a card the photos of the Photo Frame go in the flash. With a microSD card of
up to 32 GB, formatted FAT32, with a `photos` folder at its top, they go on the card. Put it in
the board with the board unplugged.

## 4. Power on

Plug the board in: Forecast starts. Then, on the board, the Settings app (pull down from the
top edge, the home button, Settings): **WiFi** for the network, **Display** for the language,
English or Italian, **Start** for the app of power-on. The same apps as on the ESP32-4848S040:
its [GUIDE.md](../esp32-4848s040/GUIDE.md) tells how to use them.

## Updating

A newer kit: copy the content of its `flash/` again, as in step 2. Photos and settings stay:
photos are in `photos/`, which the kit does not fill, and the settings are in files the kit
does not have. The firmware needs writing again only when the notes of the release say so.

Whoever has the repositories can do the same with `tools/board_sd.py --plan jc1060p470` of
Copper and Code Studio, which writes only what changed: through the serial port (`--port`), or
over the WiFi with the board's FTP Server app open (`--ftp`).
