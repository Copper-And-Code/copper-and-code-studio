# Licenses of the kit

The texts of the licenses of what this kit holds. Keep this folder with the kit, or with the
firmware, when you pass them on.

## The firmware: `firmware/JC1060P470-v0.1.16.bin`

Built by [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards)
v0.1.16 from MicroPython v1.29.0, omnipython-lvgl 2e14f26 (v9.6.3-cac.1) with LVGL v9.6.0, and
ESP-IDF v5.5.5. What it links, read from the linker's map of a build of 2026-12-17 and
checked against the licenses of the release: no binary library of Espressif, as Wi-Fi and Bluetooth run
on the board's ESP32-C6, in its own firmware.

| Part | License | Text |
|---|---|---|
| copper-and-code-mcu-boards: the board and its drivers | MIT | `copper-and-code-mcu-boards.txt` |
| The JD9165 init sequence of the panel, from Espressif's board support for the ESP32-P4 Function EV Board | Apache-2.0 | `esp32_p4_function_ev_board.txt` |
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
| ESP-IDF | Apache-2.0 | `ESP-IDF.txt` |
| ESP-Hosted and esp_wifi_remote: Wi-Fi and Bluetooth through the ESP32-C6 of the board | Apache-2.0 | `esp_hosted.txt`, `esp_wifi_remote.txt` |
| TinyUSB, MicroPython's copy for the ESP32 ports (tinyusb-espressif) | MIT | `TinyUSB.txt` |
| esp_cam_sensor and esp_sccb_intf: the camera's sensor framework and its I2C access | Apache-2.0 | `esp_cam_sensor.txt`, `esp_sccb_intf.txt` |
| The OV02C10 driver of the camera, Espressif's, from the demo of the board maker | Apache-2.0 | `OV02C10.txt` |
| The third-party code of ESP-IDF and of the chip's ROM, summarised by Espressif | various | `ESP-IDF-COPYRIGHT.txt` |
| In ESP-IDF: FreeRTOS, lwIP, Mbed TLS, newlib, NimBLE, mDNS, TLSF, the SD/MMC driver | MIT, BSD-3-Clause, Apache-2.0, BSD, Apache-2.0, Apache-2.0, BSD-3-Clause, ISC | `FreeRTOS.txt`, `lwIP.txt`, `MbedTLS.txt`, `newlib.txt`, `NimBLE.txt`, `mdns.txt`, `TLSF.txt`, `sdmmc.txt` |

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
