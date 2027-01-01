# Licenses of the kit

The texts of the licenses of what this kit holds. Keep this folder with the kit, or with the
firmware, when you pass them on.

## The firmware: `firmware/ESP32_4848S040-v0.1.20.bin`

Built by [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards)
v0.1.20 from MicroPython v1.29.0, omnipython-lvgl 4e54885 (v9.6.4) with LVGL v9.6.0, and
ESP-IDF v5.5.2. What it links, read from the linker's map of a build of the same sources:

| Part | License | Text |
|---|---|---|
| copper-and-code-mcu-boards: the board and its drivers | MIT | `copper-and-code-mcu-boards.txt` |
| The ST7701 init sequence of the panel, from HomeDing | BSD-3-Clause | `HomeDing.txt` |
| MicroPython | MIT, with the third-party parts it lists | `MicroPython.txt` |
| littlefs, the file system of the flash | BSD-3-Clause | `littlefs.txt` |
| FatFs (oofatfs), the file system of the card | BSD-1-Clause | `oofatfs.txt` |
| uzlib, for `deflate` | Zlib | `uzlib.txt` |
| re1.5, for `re` | BSD-3-Clause | `re1.5.txt` |
| Berkeley DB 1.x, for `btree` | BSD | `berkeley-db.txt` |
| omnipython-lvgl, the binding of LVGL | MIT | `omnipython-lvgl.txt` |
| LVGL | MIT | `LVGL.txt` |
| In LVGL: LodePNG, QR Code generator, AnimatedGIF, code128, printf, TLSF (the allocator of the pools) | Zlib, MIT, Apache-2.0, BSD-2-Clause, MIT, BSD-3-Clause | `lodepng.txt`, `qrcodegen.txt`, `AnimatedGIF.txt`, `code128.txt`, `printf.txt`, `lv_tlsf.txt` |
| In LVGL's built-in fonts: Montserrat and the symbols of Font Awesome 5 | SIL OFL 1.1 | `Montserrat-OFL.txt`, `FontAwesome5.txt` |
| ESP-IDF, and Espressif's Wi-Fi, PHY and Bluetooth controller libraries | Apache-2.0 | `ESP-IDF.txt` |
| The third-party code of ESP-IDF and of the chip's ROM, summarised by Espressif | various | `ESP-IDF-COPYRIGHT.txt` |
| In ESP-IDF: FreeRTOS, lwIP, Mbed TLS, wpa_supplicant, newlib, NimBLE, mDNS, TLSF, the SD/MMC driver | MIT, BSD-3-Clause, Apache-2.0, BSD-3-Clause, BSD, Apache-2.0, Apache-2.0, BSD-3-Clause, ISC | `FreeRTOS.txt`, `lwIP.txt`, `MbedTLS.txt`, `wpa_supplicant.txt`, `newlib.txt`, `NimBLE.txt`, `mdns.txt`, `TLSF.txt`, `sdmmc.txt` |

The GCC runtime libraries (libgcc, libstdc++) are under the GCC Runtime Library Exception,
which asks for no notice.

## The files of the flash: `flash/`

| Part | License | Text |
|---|---|---|
| The home, its menu, the shell and its programs, from copper-and-code-mcu-boards | MIT | `copper-and-code-mcu-boards.txt` |
| The font of the shell (`lib/ansifont.py`), from Terminus Font | SIL OFL 1.1 | `Terminus-OFL.txt` |
| The apps: the code of the examples of Copper and Code Studio, the code it generates and the runtime it adds | MIT | `copper-and-code-studio-MIT.txt` |
| The icons of the HA Panel, a subset of Material Design Icons 6.9.96 | Apache-2.0 | `MaterialDesignIcons.txt` |

A text taken from a source of the firmware names it on its first line; the texts copied from the board repository and from Copper and Code Studio (`copper-and-code-mcu-boards.txt`, the OFL of the shell's font, those of Studio) are the files as they are, named in the table above.
