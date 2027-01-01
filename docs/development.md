# Building, testing and packaging

Reference for whoever works on Copper and Code Studio. The [user manual](manual.md) describes the IDE itself.

## From the sources

You need Python 3.12 or later (with Python 3.11 PySide6 6.12.0 crashes in the self-test), a C compiler, `pkg-config`, CMake, SDL2 with its development headers and, for SDL windows without a display, `xvfb`. CMake builds the static SDL2 of the single-file executable; the first `runtime/build.sh` also downloads the SDL2 sources.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

### On a Mac

macOS is experimental: there is no package, and nobody has tried Studio on a real Mac yet ([what was checked](status.md#how-each-area-was-checked)). With these commands the CI builds it on a Mac of GitHub and runs a part of the tests. They need the Xcode command line tools (`xcode-select --install`) and [Homebrew](https://brew.sh); on a Mac with an Intel processor Homebrew compiles SDL2 and CMake from their sources, which can take most of an hour.

```bash
brew install python@3.12 pkg-config sdl2
python3.12 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

What is different there:

- `build` creates `dist/<project>-macos-arm64/`, or `-macos-x86_64`, which needs the SDL2 of Homebrew on the Mac that runs it.
- There is no single-file executable for a Mac: Apple's signature does not accept a launcher with the game added at its end, so `runtime/build.sh` does not build it. `--for linux` and `--for windows` work with a launcher built on Linux.
- The fonts of a project are drawn by FreeType through `freetype-py`, so that a project gives the same pixels as on Linux.

If you try it, [open an issue](https://github.com/Copper-And-Code/copper-and-code-studio/issues), also when everything works. What helps:

- the model of the Mac, its processor and the version of macOS;
- the first step that failed, with the text of the terminal;
- the `report.txt` of `.venv/bin/copper-and-code-studio selftest --show`, where the IDE uses itself on the screen for some minutes;
- what you tried by hand: above all a board over USB, the trackpad, and how the window looks on a Retina screen.

## CLI

```bash
copper-and-code-studio generate project.json --target micropython
copper-and-code-studio generate project.json --target c
copper-and-code-studio run project.json --target micropython
copper-and-code-studio run project.json --target c
copper-and-code-studio build project.json --target micropython --profile debug
copper-and-code-studio build project.json --target micropython --profile release
copper-and-code-studio build project.json --target c
copper-and-code-studio test project.json --update
copper-and-code-studio test project.json
```

On Linux, `build` creates `dist/<project>-x86_64/run.sh`. The MicroPython `debug` profile uses the runtime with `.mpy` modules, and `release` freezes the app with `FROZEN_MANIFEST`. The C target produces a native binary. On Windows, the Debug profile creates `dist/<project>-win64/<project>.exe` and a ZIP, with SDL2 included and no console; stdout and errors go to `<project>.log`. The C target requires an [MSYS2 or w64devkit toolchain](windows-c.md); MicroPython Debug does not. All launchers use SDL and support:

```bash
dist/<project>-x86_64/run.sh --selftest
```

The self-test draws a headless RGB565 frame to `selftest.raw` and exits. C builds need GCC, Make and the SDL2 headers; MicroPython debug builds need no toolchain to run.

To send a game to someone, **Run → Build Single-File Executable…** or `copper-and-code-studio build project.json --profile release --single-file` creates `dist/<project>`, about 5 MB, or `dist/<project>.exe` on Windows: one file with the app, the runtime and SDL, which starts with a double click. `--for windows` or `--for linux` builds for the other system: the app inside is the same bytecode, so a Windows game can be built on Linux and the other way round. A Linux game built on Windows comes as `<project>.tar.gz`, because Windows files have no execute permission: extract it and start the game. It is a prebuilt launcher with the compiled app appended, so building takes under a second and needs no compiler, in the AppImage too. SDL is linked statically and loads X11, Wayland and audio from the system when they are present. `--licenses` prints the third-party notices that the folder build keeps in `licenses/`, and `--selftest` works as above. A Windows game has no console, so both write to `<project>.log` next to it, and it works in its own folder, like the folder build. Its launcher comes from `runtime/build_onefile_windows.sh`, which `runtime/build_windows.sh` runs, and needs only the DLLs that ship with Windows. The launcher comes from `runtime/build_onefile.sh`, which `runtime/build.sh` runs, and needs the glibc of the computer that built it. To send games to older systems, build it once with `runtime/build_onefile_portable.sh`, which compiles in an Ubuntu 22.04 container through Docker: games then need glibc 2.34 or later, so they start on Ubuntu 22.04, Debian 12, Fedora 35, Linux Mint 21 and newer. `packaging/build.sh` warns when the launcher would need a newer glibc.

## Games in the browser

**Run → Open in Browser** builds `dist/<project>-web/` and opens it in the browser through a small local server. The folder holds the page, a WebAssembly runtime of about 6 MB with MicroPython and LVGL, and the compiled game: copy it to any static host, such as GitHub Pages, to share the game with a link. The [publishing guide](publish-web.md) explains the steps.

## Visual tests

`copper-and-code-studio test` draws every page with the real runtime, project code included, and compares it pixel by pixel with a PNG baseline in `visual/<width>x<height>/` next to the project. Run it once with `--update` to write the baselines and commit them.

When a page differs, the command exits with status 1 and writes `<page>.actual.png` and `<page>.diff.png`, with the changed pixels in red. A missing baseline is also a failure, so CI cannot pass by accident. `--threshold` allows a number of different pixels per page, `--page` selects pages, `--baseline` picks another folder, and `--design-only` skips the project code. Add `*.actual.png` and `*.diff.png` to `.gitignore`.

Each page is captured once, right after it loads. To test touch input, add scenarios to `visual/<width>x<height>/scenarios.json`, next to the baselines, because coordinates depend on the resolution:

```json
{"scenarios": [{"name": "launch", "page": "main", "seed": 3, "steps": [
  {"action": "tap", "x": 512, "y": 300}, {"action": "wait", "ms": 1500},
  {"action": "screenshot", "label": "ball"}, {"action": "assert", "expr": "lives == 3"}]}]}
```

A scenario plays the same steps as the MCP `simulate` tool on the virtual clock, so every run is identical, dates and times included: simulated time always starts on 1 January 2026. Each `screenshot` step and the final screen become baselines named `<scenario>@<label>.png`. A failed `assert` or a Python traceback fails the scenario. `--scenario` chooses scenarios; with only `--page` or only `--scenario`, the other kind is skipped. `--update` refuses a page or a scenario that changes between two runs.

## C code

**Project → Export C Code…** writes `ui.c`, `ui.h`, `ui_events.c` and `ui_events.h` to `export_c/` next to the project. They depend only on `lvgl.h`, so you can copy them into any LVGL project. Handlers are stubs with the original Python as a comment, and there is no automatic Python to C translation. Your code in `ui_events.c` is kept on later exports.

**Project → Export MicroPython Code…** writes the sources for the project's board to `export_py/` next to the project, and in the IDE asks for a board if the project has none. The simulator files in `build/` would not run on a board. Copy the files to a folder on the board and run `app_main.py`: the firmware must provide LVGL and `display_driver`. Export overwrites the files, and the IDE asks first if you changed any of them. `copper-and-code-studio generate --target board` is the command-line form: it needs a board in the project or `--board-profile`, and refuses to overwrite changed files without `--force`.

## Simulator

MicroPython and C share `lvsim_io`: loopback TCP with a token in the IDE panel, a standalone SDL window, or a headless dump. The framebuffer is RGB565 and the protocol is documented in `native/lvsim/PROTOCOL.md`. For deterministic headless comparisons, `LVSIM_TICK_MS=0` fixes the tick delta; normal use does not need it.

## Limits of the tool

- Supported platforms: Linux and Windows 10 22H2/11 x86-64, RGB565.
- User code is Python. C boards are not supported yet: only MicroPython can be uploaded to a board.
- The designer does not run your code, so objects created by code do not appear on the canvas.
- The RAM budget is measured in the 64-bit simulator, so it is an overestimate for 32-bit boards.
- Built-in Montserrat fonts: 14, 16, 24, 32 and 40 in the simulator and in C; on a board, those its firmware has. Any other size needs a font added to the project.
- Images from the filesystem require a dedicated LVGL driver.

## Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q
```

The suite covers generation, fuzzing, the runtime, the GUI, the protocol, all 30 widgets and MicroPython/C pixel parity. The tests use a temporary configuration folder and never open serial ports. The whole suite takes about ten minutes; without `tests/test_windows_c.py` and `tests/test_parity.py`, about four. A CI workflow runs the suite and the self-test on Linux and on Windows at each push; it does not build packages. Another one runs a part of the suite and the self-test on a Mac, for each pull request.

```bash
.venv/bin/copper-and-code-studio selftest
```

The self-test opens the real IDE and drives it through thirteen scenarios; see the [manual](manual.md#self-test). [How it is tested](testing.md) has the whole picture.

### Suites run by hand

`tests/manual` holds suites too long for every push, skipped unless pytest gets `--manual`:

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q tests/manual --manual
tools/manual_on_x.sh          # the same, and the self-test, on a real X display (Xvfb)
```

[How it is tested](testing.md) describes them, with the other checks and what none of them sees.

## The home of a board and its kit

`tools/board_sd.py` writes the home of a board, or brings it up to date: the home (the shell and the touch menu, from [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards)), the programs of its menu, and the examples of this repository made for that screen, each generated as an upload does and put in a folder of `apps`. Where they go is the plan's `"card"`: `""`, the flash, on the ESP32-4848S040, whose 16 MB flash has room for them (`/home.json`, `/apps`, `/lib`, with `main.py`, `boot.py` and `cac_settings.py` at its top), so that the board needs no SD card; `/sd`, the SD card, on the STM32H7_CORE, whose flash is small; `""` on the Waveshare RP2350-Touch-LCD-4 too, whose firmware does not use its SD card. The home finds them the same way (`HOME` in `home.py`), and the apps through `cac_settings.home()`, where they keep their own files too (`weather.json`, `ha_panel.json`); the photos of the Photo Frame go on the SD card when there is one, else in the flash (`cac_settings.photos()`). What goes there is a plan of `tools/kits/`, one for each board, given with `--plan`: `esp32-4848s040`, the default, `stm32h7-core` and `rp2350-touch-lcd-4`. The menu, `home.json`, is written from the same plan: to add an app, add a line there and run the script again. The plan names its board profile (`"board"`). An entry can have a `"name_it"`, its name in the menu when the board speaks Italian. The list also puts `cac_settings.py` with the home, so that the home and the programs find the version with the language. Its `"start"`, when it has one, names the app of the first level of the menu that the home starts at power-on, until another is chosen on the Start page of the Settings app: Forecast on the ESP32-4848S040; the plans of the STM32H7_CORE and of the RP2350 have none, and those boards start the shell.

```bash
tools/board_sd.py --boards ~/copper-and-code-mcu-boards --port /dev/ttyUSB0   # the flash of an ESP32-4848S040: minutes the first time
tools/board_sd.py --boards ~/copper-and-code-mcu-boards --ftp 192.168.1.60     # the same over the WiFi, through the board's FTP Server
tools/board_sd.py --plan stm32h7-core --boards ~/copper-and-code-mcu-boards /media/you/CARD   # the card of an STM32H7_CORE in this computer
tools/board_sd.py --plan stm32h7-core --boards ~/copper-and-code-mcu-boards --ftp 192.168.1.60   # the same card in the board, by WiFi
tools/board_sd.py --boards ~/copper-and-code-mcu-boards --port /dev/ttyUSB0 --dry-run
```

Only the files that are missing or different are written. In the folder of an app the files it no longer has are removed; photos, settings and anything that is not in the list stay as they are. The menu that is replaced is kept as `home.json.previous`. Through the board the script restarts it at the end, so that the menu shows the new list.

With `--ftp` the card stays in the board and the files go over the WiFi, to the board's FTP Server app open on its screen, which shows the address and the password (`--password`, or the variable `CAC_FTP_PASSWORD`, or asked). On the board, *The clients see* must be *Flash and SD card*, or for a card *SD card*. The server has no checksum command: a file of the same size as the kit's is read back and compared, which costs the time of reading it. It uses one connection, as the companion of the STM32H7_CORE V1.3 has room for one client: there, whose serial port mpremote cannot use, it is the way to bring the card up to date without taking it out. The FTP Server's own files are written as well, and are new at its next start. Tried against the app's server run on the PC, not yet on a board.

On the ESP32-4848S040 the flash gets everything, `main.py` (`examples/home` of the board repository), `boot.py` and `cac_settings.py` of `examples/480x480/settings` included: after the firmware, one run of the script makes a board that works. Tried on 24 November 2026 with the home on the card (101 files and 740 kB through the board in a little more than four minutes); on 4 December 2026 with the home in the flash, on a new board without a card: the kit's `flash/` copied with the `mpremote cp -r` line of its README in seven minutes, then `board_sd.py --port --dry-run` found all 149 files there, and the home started.

### The kit

For a person without the repositories, `tools/board_kit.py` puts everything in one zip, which a release carries as `esp32-4848s040-kit-<tag>.zip`:

```bash
tools/board_kit.py --boards ~/copper-and-code-mcu-boards dist/esp32-4848s040-kit-v0.9.4.zip
tools/board_kit.py --plan stm32h7-core --boards ~/copper-and-code-mcu-boards dist/stm32h7-core-kit.zip
tools/board_kit.py --plan rp2350-touch-lcd-4 --boards ~/copper-and-code-mcu-boards dist/rp2350-touch-lcd-4-kit.zip
```

Inside, under one folder: `firmware/`, the firmware of the board, one file or one for each version of the board, downloaded from the release of the board repository that the `"kit"` section of the plan names and checked against that release's `SHA256SUMS` (`--firmware`, once for each, gives files already downloaded); `flash/`, the files of the flash: on the ESP32 the whole home as `tools/board_sd.py` writes it, with `main.py`, `boot.py` and `cac_settings.py`; on the STM32H7_CORE `main.py`, `boot.py`, `cac_settings.py` and the shell for a board with no card; `sd/`, the card: on the STM32H7_CORE the home as `tools/board_sd.py` writes it, and the empty folders the plan names (`photos`, which on the ESP32 is all of it); `licenses/`, the license texts of the firmware and of the files: the groups of `tools/kits/licenses/` that the plan's `"licenses"` names (`common` for MicroPython, LVGL and what they bring into the firmware, `esp32` for ESP-IDF, `stm32` for ST's code, `rp2` for the Pico SDK, TinyUSB, Mbed TLS and the maths library of the RP2350's firmware), texts of the board repository (its `LICENSE`, HomeDing's for the ESP32's panel, the OFL of the shell's font) and of this one (MicroPython's, LVGL's, the MIT of the generated code, the icons of the HA Panel), with `tools/kits/<plan>/LICENSES.md` as its `README.md`. The texts of `tools/kits/licenses/` were copied from the sources of the firmware the plan names (MicroPython v1.29.0, omnipython-lvgl 2e14f26 with LVGL v9.6.0, ESP-IDF v5.5.2), for the parts its linker's map shows; each one names its source on its first line. A new firmware asks to check them again: `LICENSES.md` names the release it is about, and a test holds it to the plan's. The texts are those the plan lists, from `tools/kits/<plan>/`: for the ESP32, `README.md` and `LEGGIMI.md` say how to put the kit on a board, `GUIDE.md` and `GUIDA.md` how to use the board, for whoever receives it. The same sources give the same zip, byte for byte: the kit of 0.9.4, made again by `board_kit.py` of that version, was the same file as the one of the release. A plan with a `"draft"` note makes a kit all the same and says the note.

### The STM32H7_CORE V1.0 and V1.3

`tools/kits/stm32h7-core.json` is a draft. What differs from the ESP32-4848S040, from the board
repository at `14c53f9` and MicroPython's `ports/stm32/main.c`:

| | ESP32-4848S040 | STM32H7_CORE V1.0 and V1.3 |
|---|---|---|
| Screen | 480×480 | 1024×600, the same panel on both |
| Firmware | one `.bin`, with esptool | `STM32H7_CORE-V10-*.dfu` and `-V13-*.dfu`, with dfu-util over the board's own USB; `.hex` too, for the UART bootloader |
| The card | mounted by the home's `main.py` | mounted by the firmware at boot, at `/sd` (SDMMC2 on the V1.0, SDMMC1 on the V1.3); reads tried on both, writes not yet |
| `boot.py` and `main.py` | from the flash | **from the card** when there is one (the card is then the current folder and the medium of USB storage), from `/flash` without: the plan puts them on the card and in the flash |
| Flash | `/`, 16 MB | `/flash`, a 16 MB QSPI; `/` is not a folder that can be written; `cac_settings.py` already keeps its file in `/flash` |
| Connection | serial port of the board | V1.0: its own USB; V1.3: its own USB too, or a USB-serial adapter on UART1 that resets it on DTR and RTS (`mpremote` does not work there, Studio's `stm32h7_uart` adapter does) |
| Backlight, sound | dimmed, a speaker | on or off (any level above 0 is on); the DAC on PA5 through `audio.py`, to an amplifier |
| Network | WiFi | V1.3 with the V13LINK firmware: WiFi, a Bluetooth keyboard and gamepad through a Copper and Code Link companion (a Pico W on USART2, with the experimental firmware of [its repository](https://github.com/Copper-And-Code/copper-and-code-link)); the firmware freezes `network` and `socket` over the link, so the apps use them as on the ESP32 |
| Input | touch | touch; on the V1.3 with the companion, a Bluetooth keyboard and gamepad too, in the home and in the apps (`keynav.py` of the home) |

The card is the same for both versions: what Studio generates for the two profiles differs only in
the adapter's name in `board_adapter.py` and the profile in `manifest.json`, which the app does not
read. The plan builds it with the V1.3 profile, and the kit carries the firmware of both.

What keeps the kit a draft: the home for these boards (`/flash/home.next`, tiles for 1024 px,
`keynav.py` for the keyboard and gamepad) is on the `main` of the board repository, but the kit
was tried on a board only in part (`docs/status.md`); the V13LINK firmware, experimental, is in the releases of the board repository since v0.1.19 but not in the kit: it is given with `--firmware`;
of Studio's examples only Settings (with a Bluetooth page), Forecast, Clock, EIM-01, FTP Server, Photo Frame and HA Panel, and the games Block
Drop, Crossword and Fifteen, have a 1024×600 page so far.
The programs, the shell and the firmware are what was tried on these boards. The card of the kit,
with the home and some apps, was tried on a V1.3 and on a V1.0; the kit as a whole was tried in the simulator only.

### The Waveshare RP2350-Touch-LCD-4

`tools/kits/rp2350-touch-lcd-4.json` is a draft, for a board with an 8 MB PSRAM (APS6404L) soldered
on U9, which Waveshare leaves empty. The firmware finds it at boot and then draws at 480×480, with
its GC heap in the PSRAM (8.2 MB); without it the firmware draws at 240×240, and the apps of the
kit, made for 480×480, do not fit. The plan is the ESP32-4848S040's with the profile
`waveshare_rp2350_touch_lcd_4_480`: the same menu, everything in the flash (12 MB for files),
as the firmware does not use the board's SD card. The board has no Wi-Fi nor Bluetooth: the apps
that need a network start without one, and the plan names no app for power-on. The firmware is
the `.uf2` of the board repository's release, copied to the drive the board shows with its BOOT
button held. Tried on 12 December 2026 on a board with the PSRAM: the home and its apps written
with `tools/board_sd.py --port`, then used by the owner.

## The website in two languages

The site is in English and Italian, with [mkdocs-static-i18n](https://github.com/ultrabug/mkdocs-static-i18n): the Italian version of `docs/<page>.md` is `docs/<page>.it.md`, and it is served under `it/`. The pages for whoever uses Studio are translated: the home, Getting started, the manual, the Chromebook, the PC programs, the boards, publishing on the web and the Home Assistant panel; `tools/build_site.py` writes the Italian gallery and Videos page, from `description_it` of each `demo.json` and the Italian texts of its `VIDEOS`. The other pages stay in English: in the Italian site they show the English text under a note that says so. The German guide of the Home Assistant panel is `docs/ha-panel-de.md`, a page of the English site.

When an English page changes, change its translation in the same commit. A test compares the headings and the code blocks of each translation with its English page, so a section added to one and not the other fails it. Inside a translation, link the pages with their English names (`manual.md`): the plugin points them at the page of the same language. A section is named in English too (`boards.md#boards-without-lvgl`): the build finds the heading at the same place in the translation, and stops at a link to a section that does not exist. Raw HTML links and links to the demos are not rewritten: from an Italian page the demos are at `../demos/<id>/`, one folder further up. Links between the languages, such as the line "Italiano" at the top of a page, use the full address of the site, so that they work on GitHub as well.

## Videos

`tools/showreel` makes the videos of the website: it drives the real IDE offscreen through a storyboard and encodes the frames with `ffmpeg`. See `tools/showreel/README.md`.

## Packages

[Building the packages](packaging.md) has the commands, what each runtime is for, and how to check a package before giving it out.
