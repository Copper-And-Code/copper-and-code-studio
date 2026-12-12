# The kit of the Waveshare RP2350-Touch-LCD-4

**A draft, for trying only: for a board with a PSRAM added.** Everything the Waveshare
RP2350-Touch-LCD-4 (a 4" 480×480 touch screen with an RP2350) needs to show the home of
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio) and its
apps; the firmware comes from [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In Italian: [LEGGIMI.md](LEGGIMI.md).

The board as Waveshare sells it has no PSRAM: its place, U9, is empty. These apps need an 8 MB
PSRAM (APS6404L) soldered on U9: with it the firmware finds it at power-on and draws at 480×480.
Without it the firmware draws at 240×240, and the apps of this kit do not fit.

The board has no Wi-Fi nor Bluetooth: Forecast, HA Panel, FTP Server and the photos sent from a
phone start, but reach nothing. The Clock, EIM-01, the Photo Frame with the photos in the flash
and the games work. The firmware does not use the board's SD card: everything is in the flash.

| Folder | What it is | Where it goes |
|---|---|---|
| `firmware/` | MicroPython 1.29 with LVGL 9.6 for this board | the flash of the board, as a drive |
| `flash/` | everything else: `main.py`, `boot.py` and `cac_settings.py`, the home and its menu, the apps, the games, the shell | the flash of the board, with `mpremote` |
| `licenses/` | the licenses of the firmware and of the files, with a `README.md` that says which is which | keep it with the kit when you pass it on |

You need a computer with Python 3 and a USB-C cable that carries data. The board shows up as a
serial port: `/dev/ttyACM0` on Linux, `COM3` or similar on Windows (Device Manager, "Ports"),
`/dev/cu.usbmodem…` on a Mac. Below it is `PORT`.

## 1. The firmware

Once for each board. Hold the BOOT button of the board while you plug it in: it shows up as a
drive named `RP2350`. Copy `firmware/WAVESHARE_RP2350_TOUCH_LCD_4-v0.1.14.uf2` onto it: the
board restarts by itself with the new firmware. The files already in the flash stay.

## 2. The files of the flash

The whole content of `flash/`, folders included, to the top of the flash (a few minutes):

```bash
pip install mpremote
cd flash
mpremote connect PORT cp -r main.py boot.py cac_settings.py home.json apps bin lib :
mpremote connect PORT reset
```

[Thonny](https://thonny.org/) does it too: interpreter "MicroPython (Raspberry Pi Pico)" on that
port, then the content of `flash/` with **Upload to /**.

## 3. Power on

Plug the board in: the shell shows, on the display. A tap on it opens the menu of the apps; in
an app, a pull down from the top edge of the screen shows the home button, which goes back to
the menu. The Settings app: **Display** for the language, English or Italian, **Start** for an
app that starts at power-on instead of the shell.

## Updating

A newer kit: copy the content of its `flash/` again, as in step 2. Photos and settings stay:
photos are in `photos/`, which the kit does not fill, and the settings are in files the kit
does not have. The firmware needs writing again only when the notes of the release say so.

Whoever has the repositories can do the same with `tools/board_sd.py` of Copper and Code
Studio, which writes only what changed through the serial port:
`tools/board_sd.py --plan rp2350-touch-lcd-4 --boards <the board repository> --port PORT`.
