# MicroPython boards

[Italiano](https://copper-and-code.github.io/copper-and-code-studio/it/boards/)

### Requirements and first run

The first profile is **Waveshare RP2350-Touch-LCD-4**: 480×480 ST7701S panel, 240×240 RGB565 LVGL UI, GT911 touch and 2× hardware scaling. You need a MicroPython firmware with LVGL and the `display_driver`, `rgbpanel` and `gt911` modules already installed. Copying files to generic MicroPython does not install LVGL or its drivers: **Device → Install Firmware…** writes the firmware of the [board repository](https://github.com/Copper-And-Code/copper-and-code-mcu-boards), see [Installing the firmware](#installing-the-firmware). Uploading an app does not modify `boot.py`.

1. Pick the board in the selector next to **Run**. Its profile and the 240×240 resolution are applied to the project as one undoable operation; widget positions, sizes and fonts scale to the new resolution, each axis on its own, and widgets that remain out of bounds are reported. The points of a Line widget do not scale.
2. Press **Run** (F5): a single serial port is used automatically, otherwise you are asked once. The choice is a local per-board preference and is not saved in the project; **Change Port…** updates it. C code is available through **Project → Export C Code…** and cannot be uploaded to a board.
3. The connection opens by itself and stays open for the console and REPL. **Disconnect** in the status bar releases the port for other tools.
4. **Device → Connect** and **Device Information** check firmware, LVGL, memory, buffers, touch and compatibility without starting anything. This check imports `display_driver` and may initialize the display; port enumeration alone does not do it.
5. **Upload Project** copies without running; **Upload and Run** copies and starts. F5 uses the entry chosen in the selector and Shift+F5 stops it.

The **Buzzer** component uses the pin from the `buzzer` key of the board profile: GPIO1 on the Waveshare RP2350, the speaker through `audio.py` on the ESP32-4848S040 and the JC1060P470C-I-W-Y, and the DAC on PA5 through `audio.py` on the STM32H7_CORE V1.0 and V1.3. They have it from firmware v0.1.14 of the board repository on; **Device → Install Firmware…** and their kits give v0.1.20. With v0.1.14 or later the DAC plays the sound, which is heard with an amplifier wired to PA5; with no amplifier the DAC plays all the same and nothing is heard. On an older firmware the calls do nothing. In both cases the app goes on. When the profile has no such key, as on the DEV190806042 and the FK743M5-XIH6, calls do nothing and the IDE reports it. A project whose saved profile predates this key uses the one from the built-in profile with the same id.

The selector choice and the board profile are saved in the project (`runTarget`, `board`) and travel with the file; the serial port does not, because it depends on the computer. **Use as default for new projects**, in the same selector, stores run target, board and resolution in local preferences; **Remove default** restores the initial behavior.

The application is generated in `build/board/<profile-id>/` and installed under `/lms_apps/app_<hash>/`. The hash comes from the `projectId` saved in the project, so projects with the same name do not replace each other; **Save As** creates a new id. Projects created before the id receive one the next time they are saved in the IDE, and their old directory stays on the board. The CLI does not save, so it keeps using the name-based directory for those files. All sources are compiled before reset and transfer; errors are mapped to the original handler and line and do not activate the new version. The probe checks minimum MicroPython/LVGL versions, modules, APIs, resolution and touch against the project profile. Upload uses a staging directory, verifies file sizes and keeps the previous version in `.previous`. A file that the board already has, the same size and SHA-256 in the active version, is copied inside the board instead of being sent again, so a second upload after a small change sends only what changed. The fonts and images of the project are files of their own (`lms_font_<hash>.bin`, `lms_image_<hash>.png`), read by `ui.py` at start, so they travel only when they change; a firmware without `hashlib` gets every file. **Export MicroPython Code** keeps them inside `ui.py`, so that an export is made of sources alone. It does not delete unrelated directories or user files. After an interrupted upload, retry: staging is recreated and the active version is not replaced until verification succeeds.

The firmware driver owns the framebuffers, touch and LVGL timer. Generated code does not import `lvsim`, allocate another framebuffer or create a second event loop. The application remains active through the driver timer after bootstrap finishes.

### STM32H7_CORE V1.3

The **STM32H7_CORE V1.3 (1024×600)** profile uses the 1024×600 RGB565 LTDC IPS panel, GT911 touch and 1× scaling. It requires MicroPython 1.29 or later, LVGL 9.5 or later, and the `display_driver`, `gt911` and `st_ltdc` modules. Pick the board in the selector next to **Run**; the logical resolution is 1024×600.

The connection uses UART1 through a CH340 adapter at **115200 8N1**, normally `/dev/ttyUSB0` on Linux. Native USB is not used. The IDE sets DTR=1 and RTS=0 before opening the port, waits 3 seconds for boot and keeps the same port open for probing, upload, execution and console. Do not use `mpremote` or another program on the same port: RTS=1 holds the board in reset and every reopening causes a hard reset. **Restart** uses a soft reset without reopening the port. Applications are installed under `/flash/lms_apps/`; autostart only affects `/flash/main.py` and does not modify `display_config.py` or other user files.

### Other STM32 boards, and the RP2350 at 480×480

These profiles come with the IDE for the other boards of the [board repository](https://github.com/Copper-And-Code/copper-and-code-mcu-boards). Their firmware has run on each board. **Trying the IDE with them is in progress**, in the author's lab: until its results are in the [status page](status.md), treat these profiles as not tried.

- **STM32H7_CORE V1.0, DEV190806042 and FK743M5-XIH6 (1024×600)**: the same LTDC panel, GT911 touch and modules as the V1.3 (`display_driver`, `gt911`, `st_ltdc`), reached on the board's own USB (`/dev/ttyACM0` on Linux) through `mpremote`, as the ESP32 and the RP2350. Applications are installed under `/flash/lms_apps/`, and autostart writes `/flash/main.py`.
- **STM32F769I-DISCO (800×480)**, with the MB1166 display: MIPI-DSI through the LTDC, FT6206 touch, audio codec; it needs the `display_driver`, `ft6x06`, `st_ltdc` and `audio` modules, and is reached on its USB. Its firmware is in development and in no release of the board repository yet. A profile of the same id imported before from that repository becomes a customization of the built-in one.
- **Waveshare RP2350-Touch-LCD-4 with PSRAM (480×480)**: the RP2350 with an 8 MB QSPI PSRAM soldered on the empty U9 footprint, at 1× scaling. The firmware (v0.1.8 or later) chooses 480×480 at boot when the PSRAM is there, and 240×240 otherwise: the probe of **Device Information** reports a board whose resolution is not that of the profile.

### ESP32-4848S040

The **ESP32-4848S040 (480×480)** profile uses native 480×480 RGB565 resolution, GT911 touch and 1× scaling. It requires MicroPython 1.29 or later, LVGL 9.5 or later, and the `display_driver` and `gt911` modules. Panel support is integrated into the display driver: a separate `rgbpanel` module is not required. The USB serial connection uses `mpremote`, normally on `/dev/ttyUSB0`; applications are installed under `/lms_apps/` without modifying `boot.py` or `main.py`.

On this board an installed app can also be started from a menu: the home of the board repository ([`examples/home`](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/tree/main/examples/home)) starts at power-on the app chosen on the Start page of Settings, Forecast until another is chosen, or else a shell on the display, where a tap opens a menu of apps listed in `home.json` (in the flash of this board), with folders such as Games. Each app has a home button that goes back to the menu, hidden until a pull down from the top edge, so that it covers nothing of the app. The Studio's examples Settings, Forecast, Clock, FTP Server and Photo Frame are written for it: the menu reads the WiFi networks, the brightness and the language that Settings keeps in `cac_settings.json`. The [Settings example](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/settings) shows the lines of `home.json` for them.

### JC1060P470C-I-W-Y

The **JC1060P470C-I-W-Y (1024×600)** profile is for Guition's board with an ESP32-P4, a 7" MIPI-DSI panel and an ESP32-C6 for Wi-Fi and Bluetooth: native 1024×600 RGB565, GT911 touch, 1× scaling. It needs the firmware v0.1.16 of the board repository or later, and an ESP32-P4 of revision 3 or later. Use the USB port that shows up as "USB JTAG/serial debug unit", normally `/dev/ttyACM0` on Linux. One of our boards restarted on one USB cable when the backlight came on: with both USB ports connected it did not. Home, menu and apps work as on the ESP32-4848S040, and its [kit](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/tools/kits/jc1060p470) has the apps with a 1024×600 page.

### Installing the firmware

**Device → Install Firmware…** writes MicroPython with LVGL to a board. The firmware comes from the release v0.1.20 of the [board repository](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.20), downloaded once and checked against the `SHA256SUMS` of that release, or from a file you choose, whose header is checked before anything is written. The dialog asks before writing and shows what the tool prints.

| Board | Tool | How the board gets there |
|---|---|---|
| ESP32-4848S040, JC1060P470C-I-W-Y | esptool, which comes with the IDE, over the serial port | esptool restarts the board in its bootloader by itself; if it does not answer, hold BOOT, press RESET, release BOOT |
| STM32H7_CORE V1.0 and V1.3, DEV190806042, FK743M5-XIH6 | dfu-util, a program of the system, over the board's own USB | **Restart in Bootloader** from a running firmware of the board repository, or hold BOOT0, press and release RESET, release BOOT0; after writing, press RESET |
| Waveshare RP2350-Touch-LCD-4 | a copy of the `.uf2` file to the drive named RP2350 | **Restart in Bootloader**, or hold BOOT and press RESET; the board restarts by itself |

The STM32F769I-DISCO has no firmware in the releases yet.

- **What is kept.** On the ESP32 the files on the board are kept unless **Erase the whole flash first** is ticked: tick it on a board that had another firmware, otherwise it can stop at boot with "The filesystem appears to be corrupted". DFU writes only the internal flash of the STM32, so `/flash` keeps its files; the RP2350 keeps them too.
- **dfu-util** is not part of the IDE: `sudo apt install dfu-util` on Debian and Ubuntu, which also installs the udev rule; your user must be in the `plugdev` group. On Windows the board in DFU mode needs the WinUSB driver, installed with [Zadig](https://zadig.akeo.ie), and `dfu-util.exe` must be on the `PATH`.
- **The serial port.** Before a tool opens it, the IDE closes its own connection to the board.
- The procedures come from the board repository: [DFU](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/flash-dfu.md), [ESP32-4848S040](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/esp32-4848s040.md), [JC1060P470C-I-W-Y](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/jc1060p470.md). Installing from the IDE was tried on the ESP32-4848S040 only, with the firmware v0.1.18 and v0.1.20, and not yet on the other boards: the [status page](status.md) has the details.

### Live editing

While an application started from the IDE is running, **Device → Live Editing** sends design changes to the board about half a second after the last edit, with no restart. It rebuilds all pages off screen, shows the page open in the designer, and then deletes the old ones. Python module state survives, but widget state such as a typed text or a slider position returns to the design values. Code, Buzzer or Timer changes are not sent: the status bar asks you to press F5.

### Console, Stop and autostart

The **Device Console** incrementally shows output and tracebacks produced after bootstrap and accepts REPL commands while the session is ready. The continuous reader pauses during commands that need the port, ensuring a single serial owner. **Cancel operation** interrupts a blocked command. **Stop** in the Device menu always targets the board, even when the simulator is selected; F5 and Shift+F5 use the selected destination. Stop removes application modules from the import cache and calls `display_driver.stop()`. The last image may remain visible because scan-out continues after the timer stops. Every new run performs a soft reset to avoid stale timers and modules.

**Install Autostart…** is separate from F5. It replaces `/main.py` with a recognizable launcher and backs up an existing `main.py` under `~/.config/copper-and-code-studio/autostart-backups/<board-id>/<app>/<transaction>/` (or `XDG_CONFIG_HOME`). Identity uses `machine.unique_id()`, not the USB port. Every transaction verifies launcher and backup hashes; manual edits, invalid manifests or missing backups block restoration without overwriting files. **Remove Autostart…** only acts on the current transaction launcher for the selected app.

If an autostart application becomes unresponsive, use the safe/recovery mode provided by the board firmware, or power it down, open another MicroPython tool and remove only the recognizable `/main.py` launcher. Do not format the filesystem: application files remain under `/lms_apps/`.

### CLI

```bash
copper-and-code-studio --language en device list
copper-and-code-studio --language en device info --port /dev/ttyACM0
copper-and-code-studio device upload project.json --port /dev/ttyACM0
copper-and-code-studio device run project.json --port /dev/ttyACM0
copper-and-code-studio device stop --port /dev/ttyACM0
copper-and-code-studio device reset --port /dev/ttyACM0
copper-and-code-studio device repl --port /dev/ttyACM0
copper-and-code-studio device autostart-install project.json --port /dev/ttyACM0
copper-and-code-studio device autostart-remove project.json --port /dev/ttyACM0
```

Subcommand and option names are always in English. If a project has no embedded profile, add `--board-profile <id>`. `upload` and `run` accept `--output <directory>`. Projects contain a portable profile copy and can be opened without the corresponding local catalog entry.

Ctrl+C returns status 130 for non-interactive commands. In the interactive REPL it interrupts the remote program; leave the REPL with Ctrl+] as documented by `mpremote`. The port is released when the command exits. Do not open the IDE, a REPL and another serial monitor on the same port at once.

### Language and profiles

**Settings → Language** switches Italian/English immediately and saves the preference without changing the project. **Device → Manage Board Profiles…** provides create, edit, duplicate, delete and restore operations. Changes persist only with **Apply**. Editing a built-in profile creates a user customization; deleting it hides it. Projects retain their portable copy and are updated only through **Update Project Profile**, with undo.

### Board definitions from a file

A board the IDE does not ship can be added from a file, with no change to the IDE. The file is a `.json` board definition with the same fields as the profiles in `copper_and_code_studio/boards/` (`schemaVersion` 1), at most 64 KiB, in UTF-8.

```json
{
  "schemaVersion": 1,
  "id": "my_board_320x240",
  "revision": 1,
  "name": "My board (320×240)",
  "adapter": "my_board",
  "firmware": {"microPython": "1.29.0", "lvgl": "9.5.0", "modules": ["lvgl", "display_driver"]},
  "physicalWidth": 320, "physicalHeight": 240, "logicalWidth": 320, "logicalHeight": 240, "scale": 1,
  "colorFormat": "RGB565",
  "fonts": [14, 16, 24],
  "orientations": [0],
  "config": {"driver": "display_driver", "buffers": "driver", "eventLoop": "driver", "appRoot": "/lms_apps", "mainPath": "/main.py"}
}
```

`adapter` names the firmware side of the board. An adapter the IDE has no code for is accepted when it is an identifier (`a-z`, `0-9` and `_`, up to 64 characters): the board then needs the modules of `firmware.modules` and the color format of the profile, and the IDE reaches it through `mpremote`, as every board except the STM32 over UART. The firmware must provide `display_driver` as the built-in boards do.

- **Device → Manage Board Profiles… → Import…** reads the file and shows the board as *Imported*; **Apply** keeps it. A board with the id of a built-in one is refused; one with the id of a board already imported is replaced after a question. **Export…** writes the selected board to a file that imports back as the same board. **Delete** removes an imported board; a built-in one is hidden and can be restored.
- From the command line:

  ```bash
  copper-and-code-studio board list
  copper-and-code-studio board import my_board.json            # --replace to replace an imported board of the same id
  copper-and-code-studio board export my_board_320x240 copy.json
  copper-and-code-studio board delete my_board_320x240
  ```

- For agents, the MCP tools `import_board` and `delete_board`; `list_boards` shows imported boards with `"origin": "imported"`, and `set_board` selects them.

Imported boards are kept in `board-profiles.json`, in the settings folder (`~/.config/copper-and-code-studio/` or `XDG_CONFIG_HOME`). A project keeps its own copy of its board: it still opens and works after the board is deleted, or on a computer where the board was never imported, and the Output panel says so.

### Boards without LVGL

A board with plain MicroPython, without LVGL and without a display, can be used for programs and files. It cannot run a project with pages. The firmware is the one of the board's maker or of [micropython.org](https://micropython.org/download/): **Install Firmware…** does not offer it.

**Device → Connect to** lists the boards in two groups, **With LVGL** and **Without LVGL**. Choose **Generic MicroPython board (no LVGL)**: the board is the one of the connection only, and the open project keeps its own. Choosing a board with LVGL there makes it the project's board, as the selector next to **Start** does.

| With a board without LVGL | |
|---|---|
| Works | Device Console and REPL, Stop, Device Information, Upload Files…, Run File on Board…, Run on the Board…, the board in the **Files** panel: list, open, edit, save |
| Not available | Upload Project, Upload and Run, Live Editing, Install Autostart… and Remove Autostart…; a `main.py` copied with Upload Files… starts at power-on, and the IDE asks before it replaces one |
| **Start** (F5) | runs what the current tab shows: in **Code**, the code of **(General)**, from the memory of the board with no file written; a `.py` file, as Run on the Board… does. Event code and Python modules of the project are not sent, and the Output panel says so. **Stop** (Shift+F5) ends the program |
| Run Program… | the program runs in the simulator without a screen, see [Programs without pages](manual.md#programs-without-pages) |

Tried on: Raspberry Pi Pico (RP2040) with MicroPython 1.19.1, on 19 December 2026. Other boards that `mpremote` can reach should work and have not been tried; the [status page](status.md) keeps the list.

A profile of your own is made in **Device → Manage Board Profiles…** with **New without LVGL**, or imported from a file:

```json
{
  "schemaVersion": 2,
  "kind": "plain",
  "id": "my_plain_board",
  "revision": 1,
  "name": "My board (no LVGL)",
  "adapter": "mpremote",
  "firmware": {"modules": []},
  "config": {"appRoot": "/"}
}
```

`firmware.modules` names the modules the board must have, and may be empty. A plain profile has no display fields: one with a size or fonts is refused. Version 0.9.11 and earlier refuse these files.

### Fonts

A profile can list the Montserrat sizes of its firmware in `fonts`, for example `"fonts": [14, 16, 24, 32, 40]`. Text asked in a size the board lacks is drawn in the nearest one, in the designer preview, in the simulator and on the board alike. A profile without the list is taken to have 14, 16 and 24; a project without a board uses the five sizes of the simulator, 14, 16, 24, 32 and 40.

On every upload the IDE reads the fonts the firmware really has. If they differ from the profile, the code is generated for the fonts of the board and a notice says so: add the list to the profile to see the same text in the preview. **Device → Device Information** shows the list as `fonts`.

Common errors:

- `device.busy`: close REPLs, serial monitors or other IDEs using the port.
- `device.permissions`: check the serial port permissions and your distribution's rules; do not copy files as root.
- `device.absent`: reconnect the board and select the port again after a reset or USB disconnection.
- `device.timeout`: check that the board responds; interrupt any blocked program before retrying. After an upload the message names the file that did not pass: the app was not activated.
- `device.prerequisites`: install a firmware with the required modules, or fix the profile resolution or touch setting.
- `device.resolution`: set the project to the profile's logical size; 240×240 for this Waveshare, not 480×480.
- `device.transfer.incomplete`: repeat the upload and check free space and the USB connection.
- `device.autostart.not-owned`: `/main.py` is not a recognizable IDE launcher, so it is not removed.

Raw MicroPython tracebacks are preserved in the console.
