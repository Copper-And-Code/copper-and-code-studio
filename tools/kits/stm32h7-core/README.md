# The kit of the STM32H7_CORE V1.0 and V1.3

**A draft, for trying only, tried on a board only in part:** its card on a version 1.3 and on a version 1.0, not put on a board from scratch as below. The menu has Settings, with a page for
Bluetooth, Forecast, Clock, EIM-01, FTP Server, Photo Frame, HA Panel and some games: the other apps of Copper and Code Studio have no page for this
screen yet. On the version 1.3 with a Copper and Code Link companion, a Bluetooth keyboard and
gamepad work next to the touch screen: the arrows or the D-pad move the focus, Enter or A
presses, Esc or B goes back, F12 or the gamepad's Home goes to the menu. That needs the firmware
V13LINK, experimental, which is not in this kit: it is in the [release v0.1.20](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.20) of the board repository.

Everything an STM32H7_CORE board (an STM32H743 with a 7" 1024×600 touch screen, version 1.0
or 1.3) needs, in one zip. Made with
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio); the
firmware comes from [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In Italian: [LEGGIMI.md](LEGGIMI.md).

| Folder | What it is | Where it goes |
|---|---|---|
| `firmware/` | MicroPython 1.29 with LVGL 9.6: `-V10-` for the version 1.0, `-V13-` for the version 1.3 | the flash of the board, with `dfu-util` |
| `flash/` | the same `main.py` and `boot.py` as on the card, `cac_settings.py`, and the shell: for a board with no card | `/flash` on the board, with `mpremote` |
| `sd/` | `main.py` and `boot.py`, the home and its menu, the games | a microSD card, FAT32 |
| `licenses/` | the licenses of the firmware and of the files, with a `README.md` that says which is which | keep it with the kit when you pass it on |

With a card in, the board starts `boot.py` and `main.py` from the card, not from `/flash`:
that is why the card has them too.

## 1. The firmware

With a USB data cable on the board's own USB port, the board in DFU mode: hold BOOT0, press
and release RESET, release BOOT0. Then, with the file of your version:

```bash
dfu-util --alt 0 -D firmware/STM32H7_CORE-V10-v0.1.20.dfu    # version 1.0
dfu-util --alt 0 -D firmware/STM32H7_CORE-V13-v0.1.20.dfu    # version 1.3
```

Press RESET when it has finished. Copper and Code Studio does the same with **Device →
Install Firmware…**.

## 2. The files of the flash

Below, `PORT` is the serial port of the board's own USB: `/dev/ttyACM0` on Linux, `COM3` or
similar on Windows. `mpremote` does not work through a USB-serial adapter on the UART that resets
the board on its DTR and RTS lines: use the board's own USB.

```bash
pip install mpremote
cd flash
mpremote connect PORT cp main.py boot.py cac_settings.py shell.py ansiterm.py ansifont.py OFL.txt :/flash/
mpremote connect PORT reset
```

## 3. The SD card

A microSD card of up to 32 GB, formatted FAT32. Copy **the content** of `sd/` to the top of the
card, not the folder itself. Put it in the board with the board unplugged.

To bring the card up to date later without taking it out: open **FTP Server** on the board, set
*The clients see* to *Flash and SD card*, and on a PC on the same WiFi, with Copper and Code Studio's
repository and a copy of the board repository:

```bash
python tools/board_sd.py --plan stm32h7-core --boards COPY-OF-THE-BOARD-REPOSITORY --ftp ADDRESS-ON-THE-SCREEN
```

It asks the password shown on the screen, and writes only what is new or changed.
