# Changelog

## Unreleased

### Added

- **The Buzzer sounds in the apps exported for Linux and Windows**, as a folder and as a single file: until now only on a board, in the simulator and in the browser. Projects do not change, but **an app you have already exported stays silent until you export it again**. Without a sound card the app is silent and goes on. Apps exported in C do not have the Buzzer, as before.

### Fixed

- **The notes of the Buzzer in the simulator have the frequency asked.** Many of those above 600 Hz were too high, by up to a semitone: 880 Hz sounded at 919. **High notes in the simulator are now lower than before**, and the same as on a board, in the browser and in an exported app: if you chose them by ear in Studio, listen to them again.
- **`tone()` sounds in the simulator until `off()`**, as the manual says and as on a board and in the browser. It stopped by itself after 3 seconds. A note also ends when the app ends, for any reason, and when you press Stop.
- On Windows, what an app exported in C writes to `stderr` reaches `<project>.log`, as what it writes with `printf` already did, and the lines are in the order in which they are written. Export the app again to have it.
- An exported app no longer holds the name of the folder in which its launcher was built.
- **A folder exported with the Release profile on Linux has the engine in use.** Studio kept the launcher it had built for an app and used it again as long as the app was the same, also after an update of the engine. This concerns only people who run Studio from its sources, with `build --profile release` or the `build` tool of an agent: the window and the packages do not make this kind of folder.
- The licence texts of an exported app include those of the other parts inside its SDL2: `imKStoUCS`, `edid-parse`, PipeWire and Wayland in the single file for Linux, the mathematical functions of Sun Microsystems beside `SDL2.dll` on Windows.

## 0.10.2 — 2027-01-01

**If you have published an app exported with Studio 0.10.1 or earlier, export it again with this version and replace the files you gave out.** There are three reasons:

- **The licences.** An exported app holds LVGL, MicroPython and other parts whose licences ask that their text goes with every copy. Up to 0.10.1 the texts of some of them were missing, for the browser, for Linux and for Windows ([#47](https://github.com/Copper-And-Code/copper-and-code-studio/pull/47)). A new export has them all.
- **Your user name.** An app exported to a single file, for the browser or in debug held the path of the folder it was built in, such as `/home/<name>/…/main.py`: whoever received it could read there your user name ([#46](https://github.com/Copper-And-Code/copper-and-code-studio/pull/46)). A new export no longer holds that path.
- **On Windows, `print`.** In an app exported for Windows a `print` stopped the function that called it, with no message: an app that printed while it starts did not start. Its `<project>.log` stayed empty, also with `--licenses` ([#48](https://github.com/Copper-And-Code/copper-and-code-studio/pull/48)). A new export goes on, and its log has what it prints, its errors and the licence texts.

Apps uploaded to a board and projects are not touched by this.

### Changed

- **Install Firmware and the four kits give the firmware v0.1.20**, in place of v0.1.18 and of v0.1.15 and v0.1.16. It is the first built on omnipython-lvgl 9.6.4, as the simulator is since 0.10.1: the simulator and the boards have the same binding again. On the STM32 boards it also corrects the panel, which could stay out of sync, or hang the chip, when a program stopped it and started it again ([its notes](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.20)). A board keeps the firmware it has until you install the new one, with Device → Install Firmware.
- **The kits have the home and the shell of the same release.** In those of the ESP32-4848S040, the STM32H7_CORE and the RP2350-Touch-LCD-4, going from an app or the menu to another app no longer restarts the whole board, as already in that of the JC1060P470C-I-W-Y.

### Fixed

- **An app exported for the browser has the licence texts of all it contains.** `licenses/` had those of LVGL, MicroPython, omnipython-lvgl and SDL2; now also those of the parts inside them (AnimatedGIF, code128, LodePNG, printf, qrcodegen, the fonts Montserrat and Font Awesome 5, re1.5, uzlib, yuv2rgb) and those of Emscripten and of its C library, musl. The parts inside LVGL, MicroPython and SDL2 are in the exports for Linux and Windows too, and their `licenses/` folder and `--licenses` have these texts as well.
- **The same for the exports for Linux and Windows.** Those for Linux now also have the texts of the parts that only their MicroPython holds, Berkeley DB, littlefs, Mbed TLS and oofatfs; those for Windows the text of the runtime of MinGW-w64.
- **A game exported to a single file, or for the browser, no longer holds the path of the folder it was built in.** The bytecode kept the whole path of each source file. Now it keeps the file name only, as the files uploaded to a board already did.
- **An app exported for Windows prints, and writes its `<project>.log`**, as a folder and as a single file. A program without a console has no output, and the launcher did not send that of MicroPython to the file. It was so since 0.5.0: the tests gave the app an output, and now they start it as a person does, on Windows too.

## 0.10.1 — 2026-12-31

Smaller packages, which say what they hold of others and come with the sources of the LGPL and GPL parts; and a simulator that starts also on a Linux computer without GTK.

### Changed

- **The simulator, the browser's runtime and the C export are on omnipython-lvgl 9.6.4**, PyDevices' own release, and no longer on the fork of Copper and Code: our fixes are in it (contributor: [#6](https://github.com/PyDevices/omnipython-lvgl/pull/6), [#58](https://github.com/PyDevices/omnipython-lvgl/pull/58), [#60](https://github.com/PyDevices/omnipython-lvgl/pull/60)). LVGL is the same, 9.6.0.
- **The packages are smaller.** The AppImage goes from 97 to 76 MB, the portable package for Windows from 284 to 52 MB, and from 774 to 145 MB once extracted. They carried modules of Qt that Studio does not use: WebEngine, which is a whole browser, Quick and QML, PDF, 3D and charts, the virtual keyboard, the Designer; and FFmpeg and a software OpenGL. The sound of the simulator does not need FFmpeg.
- **The AppImage is built in a clean Ubuntu 24.04**, no longer with the libraries of the author's computer, and each package is compared with a written list of its files: a library that is not in the list, or one that is missing, stops the build. The tool that makes the AppImage and the small program at its head have a fixed version, checked by its SHA-256: before, they were the newest of the day.
- **Each package says what it holds of others**: the list of every program and library, with its version, its licence, the text and the sources, in `licenses/third-party/LIST.md` on Windows and in `share/doc/copper-and-code-studio/licenses/third-party/LIST.md` in the AppImage. The build writes it, and stops if a library has no notice. It says how each version was found, read in the package or reconstructed. Until now the notices did not name the libraries of Ubuntu in the AppImage, ICU, what Qt and Python have inside, the runtime of the AppImage, and three Python packages: argcomplete, packaging and platformdirs.
- **The sources of the parts under the LGPL and the GPL are in one archive**, `Copper_and_Code_Studio-<version>-sources.tar`, in each release from this one on: Qt and PySide6, esptool, the libraries of Ubuntu in the AppImage, in the versions it has, and the runtime of the AppImage. The build of the AppImage makes it, and checks each file by its SHA-256. `NOTICE.txt` and `LIST.md` say where it is, and the new `packaging/release.py`, which makes the release, makes none without it.

### Removed

- **The scripts of the installer for Windows** and of the package PyInstaller made there: not run since 0.4, and in no release. The portable package is the only one for Windows, as before.

### Fixed

- **The simulator of the AppImage did not start on a Linux computer without GTK**, and the IDE did not open there on Wayland: two small libraries of Wayland, which SDL2 needs, were left to the system. The package carries them now. A new check runs the AppImage on an Ubuntu with next to nothing installed.
- **`set_style_transition(None)` and `set_transition(None)` stopped the simulator** at the next change of state of the widget. They now remove the transition. A board needs a firmware built on 9.6.4 for this, and the releases up to v0.1.19 are not.

## 0.10.0 — 2026-12-23

The IDE follows an AI agent that works on the project open in it, and the two take turns; a new board, the JC1060P470C-I-W-Y with an ESP32-P4; and macOS, as an experiment, built from the sources.

### Added

- **The JC1060P470C-I-W-Y**, Guition's board with an ESP32-P4 and a 7" 1024×600 touch display: its board profile, its firmware in Install Firmware, and a kit (`tools/board_kit.py --plan jc1060p470`).
- **The IDE says when the open project changed on disk**, by an AI agent, Git or another program, when it cannot show the new version at once. A bar over the pages has Load It, Save a copy… or Later. Until now it noticed only when saving. A file deleted, or that cannot be opened, is told too, and the project in the IDE stays as it is.
- **The IDE follows changes made outside**: with no unsaved changes here, the new version of the project appears by itself, as a step of Undo. The selection, the cursor in the code and the zoom stay; a drag, a value being typed, a dialog or the simulator make it wait. Live Editing never sends such a change to a board. Settings → Follow Changes Made Outside turns it off.
- **What changed outside is shown**: a border on the canvas for a moment, yellow around new widgets and orange around changed ones, one for a group, and one line in the Output. Settings → Go to the Page Changed Outside, off by default, opens the page that changed.
- **The IDE offers to open the project an agent creates**, or works on, when another one is open here: a bar with Open and Not Now. It never opens it by itself.
- **The person and an AI agent take turns on a project open in the IDE.** While the agent works, a bar says so and the project cannot be changed; **Take Over** gives it to the person at once, and **Give Back** returns it. While the person has the turn, or unsaved changes, the tools of the MCP server that change the project write nothing and answer `person_editing`.
- **macOS, as an experiment**: Studio is built from its sources on a Mac, with the commands of [Building, testing and packaging](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md#on-a-mac), and a part of its tests runs there for each pull request. There is no package, and nobody has tried it on a real Mac yet: reports are welcome.

### Changed

- **Install Firmware gives the board firmware v0.1.18**: a memory fault of MicroPython 1.29.0 corrected for every board, a Ctrl-C no longer lost while the display driver is at work, and, on the ESP32 boards, a screen that goes on after the schedule queue of MicroPython was full. The kits keep the firmware they had, v0.1.15, and the new one of the JC1060P470C-I-W-Y has v0.1.16.

### Fixed

- **The upload of a project with a large font stopped at a time limit** on a board behind a USB serial adapter, such as the ESP32-4848S040, and the app did not start. The limit followed the size of the file, while `mpremote` sends a zero byte as four characters: it follows what travels.
- **An upload that fails names the file that was not copied and says that the app was not activated**, in the IDE, in the CLI and through the MCP server. The IDE no longer shows "app active" for the app that ran before, which the upload had stopped.
- **Fit to Window could leave a thin strip of the page under a scroll bar**, which the new scale had brought in.
- **The display of a program without pages stopped in the simulator** while the program waited for a key, when drawing it took longer than 5 ms: it moved again only at the next key.
- **The self-test changed the settings of the person who ran it**, on Windows: the recent files, the layout of the window. It keeps its own now, as on Linux.
- **Undo and Redo changed the project while the simulator was running it.** They are off until it stops, like every other change.
- **Photo Frame and FTP Server tried to mount again an SD card the home had mounted**, when the card was empty. They and Forecast now mount it only when `/sd` is not a mounted card, and with the right pins on the JC1060P470C-I-W-Y.

## 0.9.12 — 2026-12-19

Boards without LVGL, such as a Raspberry Pi Pico with plain MicroPython: programs and files from the IDE and through the MCP server.

### Fixed

- **File → Open Example asked "Save changes?" twice** when the open project had unsaved changes and the answer was Discard; Cancel at the second question left the copied folder behind, with nothing opened. It asks once, before the copy.
- **Every copy of an example had the `projectId` of the example**, from which the IDE names the folder of an app on a board: two copies changed in different ways were one app there, and the second replaced the first. A copy gets an id of its own, as Save As gives one.
- **A copy of the other resolution was taken for the example.** Forecast and Clock have the same name at 480×480 and at 1024×600: with the folder of one given for the other, the IDE offered to open the copy that was there. The size of the display is compared too.
- **The links in the README of a copied example led nowhere**: those to the other examples and to the documentation were relative paths. In a copy and in the packages they are addresses on GitHub, at the tag of the version; in the repository they stay relative.
- **EIM-01 at 480×480 showed "ECOSISTEMA" with English too**: the text was Italian in the project, while the app translates its texts from English. Its project is named "EIM-01 — Ecosystem Industrial Monitor", as at 1024×600.
- **The copy dialog of Open Example took a relative folder**, which started from the folder the IDE was started in: it asks for a full path.
- **A Ctrl-C could be lost in a program with a display, in the simulator on Linux**, or leave the program stuck until Stop, when it arrived while LVGL was drawing: under load, 38 of 900. It now waits for LVGL to finish and then reaches the program: 0 of 900. A function that LVGL calls and that never returns is ended by Stop, no longer by Ctrl-C. Who builds from the sources has to run `runtime/build.sh` again.
- **The status bar said "Connected to …" with the cable pulled out.** It says that the port does not answer, until it does.

### Added

- **Boards without LVGL.** Device → Connect to → Generic MicroPython board (no LVGL) opens a session with a board that has plain MicroPython: console, Files panel, Upload Files, Run File on Board, Run on the Board and Stop. Start runs the code of (General) there, from memory and with no file written, or the `.py` file of the current tab. The project keeps its own board, and projects with pages are refused there. Run Program then runs in the simulator with the terminal alone and without `lvgl`. Tried on a Raspberry Pi Pico with MicroPython 1.19.1 ([guide](docs/boards.md#boards-without-lvgl)).
- **The MCP server writes programs for boards without LVGL**, with six more tools: `run_program` tries one in the simulator, `device_upload_files`, `device_run_program`, `device_list_files`, `device_read_file` and `device_delete_file` work on the board ([guide](docs/mcp.md#programs-for-a-board-without-lvgl)).
- **File → Open takes `.py` files too**: the file opens in a tab and its folder in the Files panel, and the open project stays.
- **Board profiles have a kind**: those without LVGL are `"kind": "plain"` with `schemaVersion` 2, made with New without LVGL or imported; version 1 files are unchanged. 0.9.11 and earlier refuse version 2. `list_boards` and `import_board` of the MCP server give `kind`.
- **READMEs for EIM-01, at both resolutions, and for Bricks**: every example of the packages has one.

### Changed

- **A package built from a git checkout takes only the example files that git tracks**: a note or a trial left in an example folder stays out, and `python -m copper_and_code_studio.core.examples` names what it left out.
- **The names in the code of Bricks and Repeat follow the names of the games**: `bricks_init`, `repeat_start` and the others.

## 0.9.11 — 2026-12-14

File → Open Example, with five examples in the packages; the games get generic names, in the examples and in the kits, which give the firmware v0.1.15 of the boards.

### Added

- **File → Open Example.** The Linux and Windows packages carry five examples: the shell, Forecast and Clock (480×480 and 1024×600), Bricks (1024×600) and EIM-01 (480×480 and 1024×600), with their READMEs where they have one (Bricks and EIM-01 have none) and the licence texts, without the files of the tests. The menu lists them by resolution; the chosen one is copied to a folder of the user, proposed in the documents folder under `Copper and Code Studio/examples`, and the copy opens, since the AppImage is read-only. A folder that exists is never written over: the IDE offers to open the copy that is there. The shell, a program without pages, is copied and then run with Run Program on Linux; on Windows the IDE says how to run it on a board. The last entry opens the examples of this version's tag on GitHub. From a clone, the menu reads the examples of the repository.
- **The self-test copies, opens and starts every bundled example** (`selftest examples`), without the network. On Windows the shell is copied and not run, since programs without pages run in the simulator only on Linux.
- **A README for the Weather example**, the result of the recorded MCP session, with fixed data.

### Changed

- **The games Breakout and Simon are renamed Bricks and Repeat**: their folders, `examples/1024x600/bricks` and `examples/1024x600/repeat`, their names and the texts they show, the demos of the site, whose old addresses lead to the new ones, and the guide to publishing on the web. The kits of the boards name the games of the board repository Bricks, Paddles and Repeat (its `bricks.py`, `paddles.py` and `repeat.py`, formerly Breakout, Pong and Simon).
- **The READMEs of Forecast name its weather service**: it connects to `api.open-meteo.com` and `geocoding-api.open-meteo.com` on a board; the data is by Open-Meteo under CC BY 4.0, and their free API is for non-commercial use. With real data the status line of Forecast ends with `- Open-Meteo.com`.
- **Getting started** starts from a package and opens EIM-01 with File → Open Example.
- **The firmware v0.1.15.** **Device → Install Firmware…** and the kits give the firmware v0.1.15 of the boards, the first release with the games' new names. It is built from the same sources as v0.1.14; no v0.1.15 image was tried on a board. Its license files are those of v0.1.14 but for the version, so the kits' license texts do not change.
- **`tools/board_sd.py` removes the games under their old names** when it brings a card or a flash up to date (`tools/kits/retired.json`): only a file that is the same as one of a release of the boards (its sha256), from v0.1.0 to v0.1.14. A file that differs stays where it is and is reported. If the app of power-on is one of them, it is moved to the new name first, and the output says so, where the settings in the flash are reached (a folder of the flash, the serial port, or FTP on a board that shows its flash); where they are not, as with a card in this computer, the output says to choose the app again in the Settings app. Tried on folders in the tests, not on a board's card or flash.

## 0.9.10 — 2026-12-12

Sound on the STM32H7_CORE V1.0 and V1.3, with the firmware v0.1.14 of the boards in Install Firmware and in the kits. The Windows package is that of 0.9.9.

### Added

- **The Buzzer block on the STM32H7_CORE V1.0 and V1.3**, through their DAC on PA5 and `audio.py` of the firmware v0.1.14, to an amplifier wired to PA5. Their profiles have the `buzzer` key (V1.0 revision 2, V1.3 revision 4). With an older firmware the beeps are silent and the app goes on.

### Changed

- **The firmware v0.1.14.** **Device → Install Firmware…** and the kits of the ESP32-4848S040 and of the STM32H7_CORE give the firmware v0.1.14 of the boards, the one with the sound of the STM32H7_CORE; the binding of LVGL is the same as in v0.1.12.
- **Texts after an audit:** the version in the READMEs, kept equal to the package's by a test; the names of the board repositories; the binding of LVGL in `docs/stack.md`; `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` and issue templates; SPDX headers on the files of the IDE that had none. The READMEs state the author's employer.

### Fixed

- **The license texts in the kits**, checked against the license files of the release v0.1.14 of the boards: the TLSF allocator of LVGL's pools (`lv_tlsf.txt`), in the firmware from the start, was missing; the notices of the maths library of the STM32H7_CORE are complete; code128 is named BSD-2-Clause, as its text is.

## 0.9.9 — 2026-12-07

`lv.obj()` before the display stops with an error again instead of crashing the simulator, with the firmware v0.1.12 of the boards in the kits.

### Fixed

- **`lv.obj()` before the display crashed the simulator** in 0.9.8, and the board with the firmware v0.1.11: LVGL 9.6 gives no object there, and the binding read the `None` it made of it as one. A program that makes an object before the display now stops with `RuntimeError: LVGL could not create the object: is there a display?`, as it stopped with an error with LVGL 9.5. The RAM budget runs the general code of a project before there is a display, so a line such as `x = lv.obj()` typed there was enough. The fix is in omnipython-lvgl, on our fork (v9.6.3-cac.1); the kits and Install Firmware give the firmware v0.1.12, which has it; v0.1.12 is not tried on a board yet.

## 0.9.8 — 2026-12-07

LVGL 9.6 in the simulator, in the browser and in the C export, as in the firmware v0.1.11 of the boards, which the kits now give. The Windows package is that of 0.9.0.

### Changed

- **LVGL 9.6.** The simulator, the browser's runtime and the C export are on omnipython-lvgl 9.6.3 with LVGL 9.6.0, the binding of the firmware v0.1.11 of the boards, taken from the fork of Copper and Code. The kits and **Device → Install Firmware…** give the firmware v0.1.11. The code completion knows the functions of LVGL 9.6.

## 0.9.7 — 2026-12-07

The simulator on the same binding of LVGL as the boards, since PyDevices' old binding left GitHub; the kits of the boards with the license texts of their firmware. The firmware in the kits is still v0.1.10 (LVGL 9.5), the one the simulator matches. The Windows package is that of 0.9.0.

### Changed

- **The simulator on omnipython-lvgl**, the binding of LVGL of the firmware of the boards, at the same commit (a13f5c7, LVGL 9.5.0). It was still built on PyDevices' lvgl-micropython and lvgl-bindings, which are no longer on GitHub: from a clean checkout the runtime could not be built, on Linux or for Windows. The simulator and the board now run the same binding. The license text of omnipython-lvgl replaces the two of the old binding in the packages.

### Fixed

- **The license texts in the kits.** The kits of the ESP32-4848S040 and of the STM32H7_CORE gave the firmware and the files of the board without the licenses of MicroPython, LVGL, ESP-IDF and the rest. Each kit now has a `licenses/` folder: the texts of what its firmware links (read from the linker's map of the firmware v0.1.10) and of its files, with a `README.md` that says which text is of which part.

## 0.9.6 — 2026-12-05

A crash of Install Firmware fixed, and the example apps in the browser of the web IDE kept their files as on a PC. The kit of the ESP32-4848S040 has the new `cac_settings.py`; the firmware is still v0.1.10. The Windows package is that of 0.9.0.

### Fixed

- **Install Firmware could crash the IDE** after esptool or dfu-util had ended: the dialog deleted the tool's process from that process's own `finished`, and it was now and then destroyed twice. The process now goes with the dialog, and the dialog when it is closed: before, each one opened stayed until the IDE was closed.
- **`cac_settings` in the browser.** `path()` and `home()` of the example apps take the web IDE for a PC, as the desktop: its simulator (`sys.platform` `webassembly`) and Pyodide (`emscripten`). There the apps kept their files at the root of the simulator's file system instead of next to the program, and `home()` answered the flash of a board.

## 0.9.5 — 2026-12-04

The ESP32-4848S040 without an SD card, photos framed by hand on the phone, the firmware v0.1.10 with no coloured specks; apps at 1024×600 and a draft kit for the STM32H7_CORE. The Windows package is that of 0.9.0.

### Changed

- **The examples in a folder for each screen size**: `examples/480x480/` and `examples/1024x600/`, with the same name for an app drawn for both sizes (`eim-01-480` is now `examples/480x480/eim-01`). The kit of a board takes the apps of its menu from the folder of its screen, so a plan names `clock`, not a path. The examples of the shell and of the blocks stay where they were, and the addresses of the demos on the site do not change. On a card brought up to date for the ESP32-4848S040, EIM-01 moves from `/sd/apps/eim-01-480` to `/sd/apps/eim-01`.
- **The SD card and the kit of any board.** `tools/esp32_sd.py` and `tools/esp32_kit.py` are now `tools/board_sd.py` and `tools/board_kit.py`, with a plan for each board in `tools/kits/` (`--plan`, `esp32-4848s040` by default). A plan names where the board mounts its card, the texts of its kit, and one firmware or one for each version of the board. The kit of the ESP32-4848S040 made by the new tool is the same zip, byte for byte, as the one of 0.9.4.

- **The firmware of the release v0.1.10** of the board repository, in **Install Firmware** and in the kits of the ESP32-4848S040 and of the STM32H7_CORE. On the ESP32-4848S040 v0.1.8 drives the data lines of the panel too hard, which puts coloured specks along the edges of photos: v0.1.9 lowered the drive by one step, which was enough on one board but not on another, and v0.1.10 by one more, clean on both. On the STM32H7_CORE V1.3 the SDRAM bursts are of one word, as the reference manual asks (since v0.1.9).

- **Photos framed on the phone** (Photo Frame, Add photos): the page shows each photo in a frame of the shape of the screen, where it can be dragged, zoomed with two fingers, the mouse wheel or a slider, turned by a quarter turn either way, or kept whole; what the frame shows is what the board gets. **Skip** passes a photo, **Send the others as they are** sends the rest cut to the middle as before. Tried in Chromium with a test that sends photos as they come, turned and dragged, and on a phone with the board.

### Added

- **The ESP32-4848S040 without an SD card**: the home, its menu and every app in the flash, which has room for them (13 MB free, the apps take 1.3 MB); a card, when there is one, holds only the photos of the Photo Frame, which otherwise go in the flash. The kit has it all in `flash/`, copied with one `mpremote cp -r`; `tools/board_sd.py --port` (or `--ftp`) writes a whole board after the firmware, `main.py` and `boot.py` included. The apps find their files through `cac_settings.home()` and `cac_settings.photos()`; the STM32H7_CORE, whose flash is small, keeps everything on the card. A board set up with the home on the card needs the new kit: erase and install it again.
- **The card of a board brought up to date over the WiFi** (`tools/board_sd.py --ftp ADDRESS`): through the board's FTP Server app, with the card in the board; only the files that are new or changed are written, as with a card in the PC. For the STM32H7_CORE V1.3, whose serial port mpremote cannot use. Tried against the app's server run on the PC, not yet on a board.
- **Block Drop, Crossword and Fifteen at 1024×600** (`examples/1024x600/`): the games of 480×480 in the middle of the wider screen, with the same code; Fifteen now takes the place of its board from the board panel, and draws the same pixels as before at 480×480. In the Games folder of the kit of the STM32H7_CORE. Tried in the simulator only.
- **FTP Server at 1024×600** (`examples/1024x600/ftp-server`): the same code as the 480×480 one, the access and the state side by side and a longer log under them. In the kit of the STM32H7_CORE; the companion of the V1.3 has four sockets, so one client at a time. Tried in the simulator only.
- **Photo Frame at 1024×600** (`examples/1024x600/photo-frame`): the same code as the 480×480 one; its web server now takes photos of the size of the display (`photo_web.size()`), so the page on the phone cuts them to 1024×600, and the QR code is in the middle of the screen. At 480×480 it draws the same pixels as before. In the kit of the STM32H7_CORE. Tried in the simulator only.
- **Forecast at 1024×600** (`examples/1024x600/forecast`): the same code as the 480×480 one, whose icons and compass now take the size of their cards: the weather now and the wind side by side, the five days under them with bigger icons, the setup pages in a column with the buttons at the top right. At 480×480 it draws the same pixels as before. In the kit of the STM32H7_CORE, where it reaches Open-Meteo through the companion. Tried in the simulator only.
- **HA Panel at 1024×600** (`examples/1024x600/ha-panel`): the same modules as the 480×480 panel, which now take the width of the screen: two cards of lights, plugs and automations side by side, four rooms and scenes in a row, the names under all seven tabs, the windows over the screen in its middle. At 480×480 it draws the same pixels as before. In the kit of the STM32H7_CORE, where Home Assistant reaches it through the companion's TCP server. Tried in the simulator only.
- **Clock at 1024×600** (`examples/1024x600/clock`): the same code as the 480×480 one, which now scales its face to the screen; on a wide screen the face goes to the left and the time, the day and the date in words fill the right. At 480×480 it draws the same pixels as before. In the kit of the STM32H7_CORE. Tried in the simulator only.
- **Settings at 1024×600** (`examples/1024x600/settings`), for the STM32H7_CORE: the same app laid out for the wider screen, with a **Bluetooth** page that lists, pairs and forgets the keyboard and gamepad of a Copper and Code Link companion (the V1.3 with the V13LINK firmware). In the kit of the STM32H7_CORE with EIM-01, now in English and Italian at 1024×600 too. Tried in the simulator only.
- **A draft kit for the STM32H7_CORE V1.0 and V1.3** (`--plan stm32h7-core`): the firmware of both versions, `boot.py` and `main.py` on the card too (an STM32 runs them from the card when it has one), the shell and the programs of the board repository, the home of the board repository and its menu with the apps at 1024×600 above: the differences from the ESP32 are in [the development notes](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md#the-stm32h7_core-v10-and-v13). Not tried on a board.

## 0.9.4 — 2026-12-02

HA Panel, a Home Assistant wall panel for the ESP32-4848S040; the website in Italian too; Device → Install Firmware. The Windows package is that of 0.9.0.

### Added

- **HA Panel**, an example for the ESP32-4848S040: lights, plugs, rooms, weather and energy of Home Assistant on the screen, in five tabs, with five days of forecast and the power of the last hour. The board is a device that Home Assistant adds by its address: `native_api`, a MicroPython module written for it, speaks the ESPHome native API (not ESPHome, not affiliated with it), encrypted when the board has a key. Home Assistant sends the states, performs the actions of the panel, and drives the board: backlight, tab shown, next tab, and the sound, with a volume, touch sounds, a chime and the actions `play_sound`, `play_tone` and `stop_sound`. The lights, plugs and rooms are lists that scroll, made from `ha_entities` or from a list of the board's own in `cac_settings.json`, with names from Home Assistant; a plug asks before it is switched; a long press puts the cards in order. The energy tab names its cards after the entities, and works out the energy of today from a meter that only counts up. A board's own entities are in `ha_panel.json` on the SD card, written on a PC. With `"encryption_key"` in `ha_panel.json` every connection is encrypted with the Noise protocol of the native API, as Home Assistant expects of an ESPHome device with a key: `native_noise` does X25519, ChaCha20-Poly1305 and the handshake in MicroPython, without changing the firmware (about 2 s per connection on the ESP32-4848S040, without stopping the screen). `native_api` spreads a burst of messages over several polls, so that Home Assistant connecting should no longer hold the screen for most of a second (to be measured on the board). In the simulator it shows invented values. Tried by the author on the board with Home Assistant: lights, plugs with the question, rooms, weather, energy, the order of the cards and the sound worked; the measures of time and memory are not done yet ([guide](docs/ha-panel.md)). A sixth tab, **Alerts**: the notices Home Assistant sends with the board's actions `notify` and `notify_full` (an icon of 64 from Material Design Icons, a level, a sound, up to two answers), over the whole screen when they matter, kept on the SD card; an answer fires the event `esphome.copper_panel_answer`, an alarm repeats until it is answered, quiet hours silence all but alarms, and `show_qr` shows a QR code. `native_api` declares optional arguments and fires events. It is in the board's menu, written by `tools/esp32_sd.py`. A guide in English, Italian and German, with how an AI agent builds such a panel through the MCP server; a browser demo and a video.
- **HA Panel: a Scenes tab, and a tab bar of icons.** A button for each scene or script, with its icon from Home Assistant, run with a tap (a script stays lit while it runs); the automations, with when they last ran, ▶ to run one now (`automation.trigger`) and a switch, both asking first. New keys `scenes` and `automations` of `ha_panel.json`. The tabs are icons, with the name under each one when they are five or fewer, and under the tab shown when they are more; a tab with nothing to show is hidden, and a key left out of `ha_panel.json` now hides its tab instead of showing invented entities. Nine more icons in `ha_icons.ttf`.
- **Your Home Assistant entities in the simulator.** The simulator gives the app the folder of the project in `LVSIM_PROJECT_DIR`, from the IDE and from the MCP tools `render_page` and `simulate` (not in visual tests and scenarios), and HA Panel reads `ha_panel.json` from there, so a list of entities can be tried before it goes on the card. `.gitignore` leaves out every `ha_panel.json`. The guide of HA Panel, in its three languages, shows how to find the entity ids with a template of Home Assistant, how to connect an agent to Home Assistant's MCP server read-only, and a full request to give it.
- **The website in Italian** too, with a language switcher: the home, Getting started, the manual, the Chromebook, the PC programs, the boards, publishing on the web, the Home Assistant panel, and the gallery and Videos pages; the other pages show the English text under a note. The Italian guide of HA Panel moved to `it/ha-panel/` and the German one to `ha-panel-de/`; the old addresses redirect. A test checks that each translation keeps the sections of its English page.
- **Device → Install Firmware…** writes MicroPython with LVGL to a board: with esptool, which now comes with the IDE, on the ESP32-4848S040; with dfu-util of the system on the STM32H743 boards; by copying the `.uf2` file to the drive of the RP2350. The firmware is that of the release v0.1.8 of the board repository, downloaded once and checked against its checksums, or a file you choose. Not tried on a board yet ([guide](docs/boards.md#installing-the-firmware)).

### Fixed

- **HA Panel: the option `name` of a light or a plug is the name shown**, as the guide says. Before, the name of Home Assistant took its place as soon as Home Assistant connected.

## 0.9.3 — 2026-11-29

The size of the text, in Settings. The Windows package is that of 0.9.0.

### Added

- **Settings → Text Size…**: the size of the code, 8 to 24 points, in the code editors and the terminals at once, also with Ctrl+wheel in an editor; and the size of the interface, 90% to 150% of the system font, from the next start. The canvas of the designer keeps the fonts of the project.

## 0.9.2 — 2026-11-28

For the IDE in the browser: a game runs in a sandboxed frame with the files its page hands over, and FTP Server and Photo Frame start in the browser. The Windows package is that of 0.9.0.

### Added

- **A game in a sandboxed frame of a page of your own.** `lms_web.js` and `lms_program.js` take their files and MicroPython from the page when it offers them (`window.lmsFiles(name)`, `window.lmsRuntime`), and fetch them as before otherwise: a frame with `sandbox="allow-scripts"` and nothing next to it runs the game ([publishing guide](docs/publish-web.md#7-a-game-inside-a-page-of-your-own)). Asked by the web IDE.

### Fixed

- **FTP Server and Photo Frame start in the browser.** They imported `socket`, which the WebAssembly runtime does not have, and stopped there; now they start without the server, as they already did without `network`.
- **The tests of `cac_settings` pass on any platform**, Pyodide included: the fixture says where the file is.

## 0.9.1 — 2026-11-28

Profiles for the other boards of the board repository, whose test with the IDE is in progress, and the website with the new examples. The Windows package is that of 0.9.0.

### Added

- **The website shows the new examples:** Block Drop, Star Guard, Frog, Orbit, Sandwich Tower, Crossword and Clock run in the browser among the demos, and the Videos page has Block Drop, Crossword and Clock, each with its `showreel.toml`.
- **Profiles of the other boards of the board repository**, being tried with the IDE in the author's lab: STM32H7_CORE V1.0, DEV190806042 and FK743M5-XIH6 at 1024×600 on their own USB (adapter `stm32h7_usb`), the STM32F769I-DISCO at 800×480 (adapter `stm32f769i_disco`), and the Waveshare RP2350-Touch-LCD-4 with PSRAM at 480×480.
- **The board firmware in an emulator**: the [status page](docs/status.md#the-board-firmware-in-an-emulator) says what the [Velxio fork](https://github.com/Copper-And-Code/velxio) runs of the firmware of the ESP32-4848S040, the RP2350 and the STM32H7_CORE, and what it does not show. The IDE does not depend on it.
- **A portable package for Windows in the release of 0.9.0**, `Copper_and_Code_Studio-0.9.0-portable-win64.zip`, the first under the new name, with the Windows runtime built again under that name.

### Changed

- **The thumbnails of the website show an app after it has run for a second and a half**, not its first frame: Crossword showed an empty grid while its puzzle was being made.

## 0.9.0 — 2026-11-24

The ESP32-4848S040 as a finished device: an app at power-on, a clock, photos sent from a phone, every app in English or Italian, and a kit with the firmware, the flash and the SD card in one zip. An upload sends only what changed. The Windows package is that of 0.7.1, under the old name.

### Added

- **Five more examples:** the games Frog, Orbit and Sandwich Tower for a 480×480 touch screen, a touch C64 Keyboard that sends the key matrix on a UART, and Forecast, a weather station for the ESP32-4848S040 over WiFi. Each has a README.
- **Settings, the WiFi networks of a board kept once for every app.** The Settings example keeps up to five networks in `cac_settings.json` in the flash; `cac_settings.py` connects to the best one in range, and a `boot.py` does it at power-on. Forecast uses it instead of its own network page. A Display page keeps the brightness in the same file.
- **FTP Server**, an example for the ESP32-4848S040: the files of the flash and of the SD card for a PC on the same WiFi network, with FileZilla, WinSCP, a file manager or `curl`. The network comes from the Settings example, the password stays in `cac_settings.json`.
- **Photo Frame**, an example for the ESP32-4848S040: the photos of `/sd/photos` one after the other in a random order, swiped by hand, with the display off at night (22:00 to 5:30 by default) in Italian time from the network. `convert_photos.py` makes the photos on the PC, cut to the display and dithered to RGB565.
- **Three more games for a 480×480 touch screen:** Block Drop, falling pieces of four blocks that fill rows; Star Guard, a squadron of drones to shoot down before it lands; and Crossword, a new puzzle built on the board each time from a list of words with clues, in English or in Italian, with the language kept in `cac_settings.json`.
- **An app at power-on on the ESP32-4848S040.** The Settings example has a Start page: the app of the menu of the board that starts at power-on instead of the shell, or the shell. `tools/esp32_sd.py` makes Forecast the one before a choice. It needs the home of the board repository from 24 November 2026.
- **Clock**, an analog clock for a 480×480 touch screen: a dark face with the date in English or Italian, dark red with the backlight down at night, the time from the network in Italian time. The Settings example has a language for the apps that speak more than one.
- **Photo Frame: photos from a phone.** Add photos, in Options, shows a QR code: a phone on the same WiFi opens a page that fits its photos to the frame in the browser and sends them ready, with a PIN shown on the screen. The page also lists and deletes the photos. Nothing has to be installed on a PC.
- **The apps of the ESP32-4848S040 speak English and Italian**, as chosen on the Display page of Settings, English by default: Settings, Forecast, Clock, EIM-01, FTP Server, Photo Frame and the games, and the names in the menu of the board. `cac_settings` has `language()`, `translator()` and `translate()` for it: an app keeps an `IT` dict from each English text to its Italian, and the texts of its pages are translated when it starts. Forecast and Crossword no longer keep a language of their own.
- **A kit for the ESP32-4848S040**, `esp32-4848s040-kit-<tag>.zip` among the files of a release: the firmware of the board, the files of its flash and the content of its SD card, with how to install them and a guide for the person who uses the board, in English and Italian. `tools/esp32_kit.py` makes it from `tools/esp32_sd.json`.
- **Settings opens on a welcome page**: what is set now (the WiFi, the language, the app of power-on), a short help, and the buttons WiFi, Start and Display. It opened on the WiFi networks, which looked like a request to connect.

### Changed

- **A second upload sends only what changed.** A file that the board already has, with the same size and SHA-256, is copied inside the board instead of through the serial link; the IDE says how many were not sent again. A firmware without `hashlib` gets every file, as before, and so does a board that cannot read one of its files.
- **A first upload is faster too.** The small files of an app, up to 8 kB each, are written by one script for every 16 kB instead of one copy each, which was several exchanges with the board for every file. On the ESP32-4848S040 a project with 30 pictures, 37 files, took 15 s where it took 35, and Weather 10 s where it took 18.
- **The memory budget counts fonts and pictures as a board holds them**, in files of their own, no longer also as text in `ui.py`: for a font of 59 kB the status bar showed 139 kB of RAM and 79 kB of flash more, and now shows 60 kB of each.
- **A warning when the general code uses the name of a handler.** A function or variable of **(General)** named like a handler, such as `button1_clicked`, was replaced by the handler without a word, and a handler that called it called itself. The output now says so at Run, at Upload and in the MCP `validate` tool, with the line.
- **An upload puts the fonts and images of the project in files of their own on the board**, next to the app, instead of base64 text in `ui.py`. After a change to the pages they stay on the board: on the ESP32-4848S040, a project with a font in three sizes and three images took 50 s to upload and 12 s after a change to a text, with 6 kB of 90 kB sent. They also take less RAM: on that board 70 kB of fonts took 103 kB where before they took 196 kB. The warning about the memory of the fonts counts their size, the largest once more while it loads, and 64 kB by which LVGL grows its memory. The simulator, **Export MicroPython Code** and live editing still embed them in `ui.py`.

### Fixed

- **Forecast: a swipe left or right changes the place.** It did nothing: a function of the example had the name of the handler generated for the gesture of the page, `forecast_gesture`, so the handler replaced it and called itself. Found on the ESP32-4848S040 with two places set. A test now checks that no example defines a function twice.

## 0.8.0 — 2026-11-20

Renamed from LVGL MPY Studio to Copper and Code Studio. Settings, the configuration folder and projects are kept, and the old commands still work. The Windows package is that of 0.7.1, under the old name.

### Changed

- **Renamed from LVGL MPY Studio to Copper and Code Studio**, a visual GUI builder for MicroPython and LVGL. The old name began with the name of somebody else's project. A user has nothing to do: settings and projects are kept, and the old command still works.
- **New names for the command, the packages and the settings.** The command is `copper-and-code-studio` (`lvgl-mpy-studio` and `lvgl-ide` still work), the packages are `Copper_and_Code_Studio-x86_64.AppImage` and `Copper_and_Code_Studio-<version>-Setup-win64.exe`, and the MCP server calls itself `copper-and-code-studio`. Settings and the configuration folder are copied once from the old name. The Windows installer upgrades an installation of LVGL MPY Studio.
- **The lines the IDE reads back from a board begin with `LMS_`**, as everything else it puts on a board, instead of `LVGL_MPY_STUDIO_`; so do the environment variables `LMS_TOOLCHAIN` and `LMS_MPREMOTE` (the old names are still read) and the include guards of the exported C headers. [The new name](https://copper-and-code.github.io/copper-and-code-studio/renamed/) lists every change.

### Fixed

- **The self-test no longer fails at random at Upload Files.** Its watcher of dialogs took the Upload Files dialog for an unexpected one when the dialog it opens, to choose a folder, had just closed: on a slow computer, as in the CI, the step failed now and then. The self-test of the 0.7.2 package has this fault.

## 0.7.2 — 2026-11-18

Board definitions from a file, and fixes found by new automated tests of the user interface: a property of several widgets changed by looking at it, a crash dragging a tab of the Output panel, a simulator crash with a timer in the general code, large projects that did not start, files of the Files panel half written after a failed save, and more. The Windows package is that of 0.7.1.

### Added

- **Videos** of the IDE building and running `eim-01`, `weather` and `snake`, on a new page of the website, and a short one at the top of the README. They are made by `tools/showreel`, which drives the real IDE offscreen through a storyboard (`examples/<name>/showreel.toml`) with comic-style balloons; they say they are a scripted replay, sped up.
- **A virtual board for the tests** (`tests/virtual_board.py`): the MicroPython of the runtime behind a pseudo-terminal, with its flash in a folder it cannot leave. The IDE's board code talks to it with the real `mpremote`: connect, file operations, Upload and Run of an example, Cancel and a cable pulled during a copy. It counts soft resets, and catches the reset that copying files used to cause.
- **Four scenarios of the self-test** (now 13 scenarios, 105 steps): the Files panel and its tabs; programs without pages and their terminal (Linux); Project Settings and board profiles; the files of a board with Upload Files and Run File on Board, on a board the self-test keeps in memory, so no real board is touched.
- **Random use** (`tests/manual/test_random_use.py`): random sequences of what a person does in the window, checked after every step, shortened to the fewest steps when a check fails.
- **Suites run by hand** (`tests/manual`, `pytest --manual`), for checks too long for every push. The first triggers every menu entry and toolbar button in five states of the IDE, answering every dialog with Cancel and with OK, and checks that nothing breaks. See [How it is tested](docs/testing.md), a new page of the documentation.
- **More suites run by hand**: every keyboard shortcut pressed with the focus in each place a person has it; the language changed in each state; the window at five sizes and its docks floated, closed and restored; a long session that must not grow; every property of every widget changed through the Properties panel; every example started and touched in the simulator; random events anywhere in the window; the canvas under the mouse (drops, moves at three zooms, every handle, selection); typing in the code editor; what is saved opened again and compared; hard texts (long, quoted, foreign, emoji) in every text property; files and text dropped from outside; programs printing without pause into every console; a large project timed; an agent working through MCP while the window has the project open; the IDE killed while it saves; the IDE used with the keyboard only; `tools/mutation_probe.py`, which shows where the tests are blind, and tests where it found them; redo after undo for every action; every entry of every context menu (canvas, project tree, Files panel, files of the board, terminals, code editor) in the same five states; every dialog in English and Italian, photographed and checked for size, text cut off, Tab and Escape; pictures of the window and its panels in light and dark theme against the last accepted ones; faults such as a full disk, a read-only folder, the runtime killed or hanging and a board pulled out during an upload. `tools/manual_on_x.sh` runs them, and the self-test, on a real X display.
- **Checks of the main window in the CI**, in English and Italian: no shortcut used twice, no menu with two entries on the same underlined letter, no text cut off at 1280×800, no window or large dialog bigger than the screen, and nothing left in English after switching to Italian.

- **Boards from a file.** A board the IDE does not ship is added from a `.json` board definition, with no change to the IDE: **Import…** and **Export…** in the Board Profile Manager, `lvgl-mpy-studio board list|import|export|delete`, and the MCP tools `import_board` and `delete_board`. A board can name an adapter the IDE has no code for; it then needs what its profile lists. A project whose board was deleted keeps its copy and opens with a notice. See [Board definitions from a file](docs/boards.md#board-definitions-from-a-file).

### Fixed

- **Windows fit the screen.** The main window opened at 1400×900 and the Board Profile Manager at 1050×600 whatever the screen, so on a small laptop their edges and buttons were out of sight; they now open no larger than the screen has room for, as do the Block Manager and Upload Files. The Board Profile Manager shows the whole name and adapter of each board, and puts its buttons on two rows, which in Italian needed more than 800 pixels on one. Found by the new suite of every dialog.
- **The Files panel without a folder shows its whole message** when the panel is narrow: it had one line for two, cut in half. Found by the new suite of the looks.
- **A property shared by several selected widgets is not changed by looking at it.** With two widgets at different positions selected, the x cell is empty; clicking it opened a field on 0, and leaving the field without typing moved both widgets to 0. A field left as it opened now changes nothing; typing a value still gives it to all. Found by the new suite of every shortcut.
- **A screen reader can name every list and field of the window.** The toolbox, the project tree, the files of the PC and of the board, the Properties panel and its order, the Components, the Output, the Errors, the code editor and its lists, and the terminals had no name, so a screen reader said only "list" or "text". They are named, in the language of the IDE. Found by the new keyboard suite.
- **A file saved from a tab of the Files panel is never left half written.** Save emptied the file, then wrote it: a full disk, a crash or a power cut in between left the program empty or cut. It is now written to a copy next to it, which then replaces it, keeping its permissions.
- **A large project starts in the simulator.** A project of 30 pages and about 2000 widgets did not start: mpy-cross said `MemoryError` on its 838 KB `ui.py`, then the simulator ran out of its 2 MB heap. mpy-cross now gets 64 MB, and projects with pages the same 32 MB heap as programs without pages, about the RAM of the STM32H7_CORE. Found by the new suite of a large project.
- **A timer or a style created in the general code works in the simulator.** The general code ran before LVGL was initialised there, so `lv.timer_create` at start-up crashed the simulator, while on a board it works. LVGL is now initialised first, as on a board.
- **The Device Console keeps up with a board that prints without pause.** Each few bytes the board printed queued a message for the window, which stopped answering and went on showing old output long after Ctrl-C. The output now reaches the window in bounded pieces; if the board prints faster than the console can show, the oldest is left out and a grey line says how much.
- **The terminals take a tenth of the memory.** A full history of 10,000 lines took over 100 MB; equal characters are now shared.
- **No more crash when dragging a tab of the Output panel.** Qt 6.11 and 6.12 leave on the screen an old tab bar of a group of docks when a second group is made: at the start the IDE showed "Output | Errors" twice, once over the Output panel, and dragging a tab of that old bar crashed the IDE. The old bar is now hidden. Found by the monkey suite, run for hours by `tools/monkey_night.sh`.
- **Names MicroPython cannot take are refused.** A widget or a page could get a name of hundreds of letters; MicroPython refuses names over 255 characters, so the project no longer compiled. Names of widgets and pages are now limited to 200 characters, with a message. Found by the new suite of hard texts.
- **A thin widget keeps its size when moved or pulled sideways.** A widget under 8 pixels, such as a line 5 pixels high, is drawn 8 pixels high so that the mouse can grab it; moving it with the mouse wrote those 8 pixels into the project, and so did a handle pulled sideways. Found by the new suite of the canvas.
- **Add Page no longer makes a page with the name of another.** It named the new page after the number of pages, so after a deletion it could make a second `page3`, and the project could no longer be validated or started. It now takes the first free name. Found by the new monkey suite.
- **Stop no longer prints a traceback in the Output.** Stopping the simulator interrupts the app as Ctrl-C does on a board, and its `KeyboardInterrupt` showed as a Python error each time. It is now left out; what the app printed is kept. A program without pages still shows it in its terminal, as a board does.
- **Opening a project no longer keeps the pages of the last one in memory.** Their designers were taken out of the tabs but not deleted, with their scenes and items: about 1.7 MB for each project opened in a session. Found by the new soak suite.
- **Save, Cancel, Close and the other standard buttons are in Italian** when the IDE is: Qt's own translation, which PySide carries, was not loaded. Found by the new check of the dialogs in Italian.
- **Changing the language keeps what the IDE wrote since.** A label the IDE changes, such as the folder of the Files panel, went back to the text it had at the first change of language: open a folder, switch to Italian, open another, switch back, and the panel named the first. The tooltips of the resolution menu and of the Ctrl-C and Ctrl-D buttons of the Device Console stayed in English. Found by a new check of the visible texts.

- `eim-01` and `eim-01-480` asked for font sizes their boards do not have (193 and 194 labels), so the Output panel filled with warnings at each Start. They now ask for the size that was drawn anyway, so they look the same; a test checks that no example has such warnings. The visual baselines of `eim-01` were still those before the em dash fix of 0.7.1, and are updated.
- **Files copied to the board no longer restart it.** Uploading files, or saving a file of the board, went through `mpremote fs cp` without `resume`, so the board was soft-reset before each file and an app running there stopped while the IDE still showed it as active. Large files also had a fixed 30 s limit: the limit now grows with the size, and Cancel stops the copy.
- **A file of the board is closed only when the board has it.** Saving a `[board]` tab writes it in the background; closing the tab or the window right after Save could lose the changes. The tab and the window now close when the write is done, and stay open with the changes if it fails. What is typed while the file is being written stays marked as unsaved.
- **The Properties panel shows only what is selected on the page in front.** It kept showing, and editing, a widget that was not selected: after File → New or Open, when a project with a widget of the same name was opened; after the widget was cut or deleted and brought back by Undo; and on another page, where the widget was not. Found by the new random use suite.
- **Run → Stop stops a program without pages while the target is a board.** The program runs in the simulator whatever the target, but Stop was disabled and would have stopped the board: the program could not be stopped. Found by the suite of every action, on the virtual board.
- **The console of the board opens after Device → Connect.** It stayed “Console not available” until another operation on the board ended. Found by the new board scenario of the self-test.
- **Device → Run File on Board…** failed at once when chosen from the menu, without asking which file: the menu passed its checked state where the file was expected. Found by the new suite of every action.
- **Run on the Board uploads a program, not whatever folder it is in.** For `~/test.py` it walked the whole home folder on the window's thread and queued every file for the board. A folder with more than 2000 files or 64 MB is now refused at once, as the simulator already did by size; hidden folders, caches and version control are not walked. A path with a space or a parenthesis, such as `my project/main.py`, now runs on the board instead of being typed at its prompt as Python.
- **Open tabs follow a rename in the Files panel.** After renaming a file, or a folder above it, Save wrote the old file again next to the new one. Deleting closes the tabs of the deleted files that have nothing unsaved. A rename or a new file that the system refuses shows why, instead of an error in the log.
- **A folder under a hidden one shows its files.** Open Folder, or Run Program, in `~/.config/x` or `~/.local/share/x` showed the whole filesystem, and New, Rename and Delete acted there.
- **`machine.reset()` in a program keeps its flash, as on a board.** The simulator started the program again by copying its folder over the flash, so a file the program had written was put back as shipped.
- **Text from a program is not broken in the terminal.** A character of more than one byte cut between two reads of the simulator's output showed as two `�`.
- **A board whose files cannot be read is not asked again and again.** If listing the board failed, or the board had no files, the Files panel asked again after each answer, without end, stopping the console every time. It now asks once per connection; Refresh asks again.

## 0.7.1 — 2026-11-15

Fixes to the examples and to the C export, the System Monitor example, and documentation for the PC, Chromebooks and the IDE in the browser. The release also carries the two files the IDE in the browser downloads.

### Added

- **System Monitor** (`examples/1024x600/sysmon`), the seventh demo of the website: CPU, memory and disk from `/proc`, a chart, and the busiest processes from `ps` through `os.system`; on a board or in the browser it shows what MicroPython knows there. Its gallery entry carries a prompt for an agent, written afterwards and marked as such.
- **Documentation:** [files, commands and the network on the PC](docs/pc-programs.md), what MicroPython can do in the simulator and the executables; [running on a Chromebook](docs/chromebook.md); the IDE in the browser, work in progress, in the README and on the website; [the files for the IDE in the browser](https://github.com/Copper-And-Code/lvgl-mpy-studio/blob/main/docs/packaging.md) in a release.

### Changed

- Python 3.12 or later is required to run from the sources: with Python 3.11, PySide6 6.12.0 crashed in the self-test. The documentation states that the AppImage needs glibc 2.38 or later, that is Ubuntu 24.04, Debian 13, Fedora 39, Linux Mint 22 or newer.

### Fixed

- The examples `eim-01`, `eim-01-480` and `weather` start in the simulator: they carried the board as run target from the session that uploaded them, so Start asked for a serial port, in the browser IDE too. Three labels of `eim-01` showed an empty box in place of an em dash, which the built-in font does not have. A test checks both for every example.
- The C export builds with GCC of Ubuntu 26.04: its Makefile, and the script of the Windows C library, compiled the LVGL sources with `-Werror`, and that GCC warns about `lv_sprintf_builtin.c`. `-Werror` now applies to the generated code only.

## 0.7.0 — 2026-11-14

The Files panel, programs without pages in the simulator, in the browser and on the board, and contract 1 of the boards' display driver.

### Added

- **Files panel and file tabs**, as in Thonny: the folder of a program next to the project tree, and its files in tabs of their own with the editor of the Code tab (completion of `lv.`, syntax check with mpy-cross while typing). Ctrl+S saves the current file; a file changed on disk is reloaded, or the tab asks; Run Program and Run in the Browser save the folder's files first; new, rename and move to the trash from the panel. The panel also shows the connected board, as Thonny does: its files open in tabs marked `[board]` and are saved back with the safe write of Upload Files; download, upload, new folder, rename, delete (never `/`, `/flash`, `/sd`) and run on the board from the menu. **Run → Run on the Board…**, also in the panel's menu of a `.py` file, uploads the program's folder and runs the file there in one step, as Run Program does in the simulator. While the panel reads the board, an operation asked by the user waits for it instead of being refused. The window layout of earlier versions is reset once, to place the panel.

- **Programs without pages in the browser.** The site has a sixth demo, the shell of `examples/shell` with its editors, running in WebAssembly as an STM32H7_CORE at 1024×600: the keyboard of the page is its serial port and its files live in the browser's memory. `build_program_web` builds such a page; the site builder knows the demo kind `program`. No change to the WebAssembly runtime: the program gets through `sys.modules` a `sys`, `time`, `select`, `micropython` and `machine` that wait by serving LVGL and letting the browser run, and `print` reaches `os.dupterm`. In the browser LVGL runs only while the program waits, and native code is not available: `ansiterm.py` draws with `framebuf` there, identical byte for byte to its viper functions, which it still uses on boards.

- **Device → Upload Files…** copies files or folders of the PC to a folder of the board, outside any project, binaries included: each file is written under a temporary name and renamed, nothing else on the board changes, the space is checked first, and Python files can become bytecode. **Device → Run File on Board…** starts a file of the board from its prompt, so that it reads its keys from the Device Console.

- **Programs without pages in the simulator** (Linux). **Run → Run Program…** runs a MicroPython file and its folder as a board would: a flash of its own that keeps the files the program writes, `/` limited to that flash, a terminal under the screen as the serial port, LVGL served in the background while the program waits for a key, `os.dupterm`, `os.uname()` and `machine.reset()`, and a REPL when the program ends. The Linux-like shell of `mpy-lvgl-boards`, with its two editors, runs this way. Projects with pages start as before.

### Changed

- **The display driver of programs follows contract 1 of the boards** (firmware v0.1.7 of mpy-lvgl-boards). It has `CONTRACT`, `running()`, `backlight()` and `PERIOD_MS`. A Ctrl-C reaches the program and the screen goes on, in the simulator and in the browser. Before, the driver had a "stopped by Ctrl-C" path that stopped the screen. `_task`, `_timer` and `_arm()` stay for one version. `examples/shell` has the fixes of the same work: a Ctrl-C after a command has ended no longer leaves the shell, and one during a long `cat` no longer turns off the terminal on the display.
- **An upload asks first when a folder would hide a module.** MicroPython's `import shell` finds a folder `shell/` before `shell.py`. Upload Files, Run on the Board and the Files panel now name the folder and the module, and wait for a yes. This happened with the shell on an ESP32-S3.
- **A new project is for the STM32H7_CORE V1.3, 1024×600**, and runs in the simulator, unless other defaults were saved with **Use as default for new projects**. It was 800×480 without a board. Programs without pages always run as that board.
- **The screen of the simulator grows only by whole multiples** (×1, ×2…) and shrinks smoothly: at 1.4 times some rows of pixels were doubled and others not, and small bitmap fonts were hard to read.
- **The Device Console is a terminal.** Every key goes to the board as it is typed, as in PuTTY or picocom: arrows, Tab, Home and End, the Ctrl keys, the history of the prompt. It shows the colours and the cursor movements of ANSI sequences, so a full-screen program on the board, such as an editor, works in it. It follows the board whenever it is connected and the IDE is not using it, not only while an app runs. Copy and paste are on Ctrl+Shift+C and Ctrl+Shift+V, because Ctrl+C goes to the board; Ctrl-C and Ctrl-D also have buttons. The IDE's own messages are grey.
- The console opens the serial port itself, as mpremote opens it, instead of running `mpremote repl`. On Windows `mpremote repl` reads the keyboard of a console window that the IDE does not have, so nothing typed could have reached the board.

## 0.6.1 — 2026-11-12

The first release with packages: an AppImage for Linux and a portable package for Windows.

### Added

- **Project website** with the English documentation and five demos that run in the browser: Fifteen, Weather, Breakout, Simon and EIM-01.
- **One engine, four places it runs**, in `docs/stack.md`: the board, the simulator, the executables and the browser version run the same compiled MicroPython and LVGL, so upstream fixes reach all of them.
- **`docs/packaging.md`**: how to build the packages, in which order, and what to check before handing one out.

### Fixed

- The self-test accepts a relative `--output` folder: the projects are saved through the file dialog, which read a relative path from its own folder.
- The page of a game exported for the browser declares English as its language.
- The recorded MCP session is checked again against its own result, `examples/480x480/weather/mcp-result.json`. The Weather example had been reworked for the website, with icons and a new layout, and no longer matched; the pages now say which version is which.
- The tests import `tools/build_site.py` also when started as `pytest`, as continuous integration does.

## 0.6.0 — 2026-11-12

### Added

- **Hardware blocks.** Two new components under **Hardware** in the toolbox: **Digital Output** (a pin on or off: LED, relay) and **Digital Input** (a pin that is read, with debounce and the events PRESSED, RELEASED and CHANGED). The pin is typed as a number or as a name such as `PA5`. They work in the simulator, where the output writes its changes in the Output panel and the input is set from code with `simulate()`. Both were tried on the STM32H7_CORE board, with its two LEDs and its two keys.
- **Blocks from other people.** **Settings → Manage Blocks…** lists the blocks with their origin, author and licence, adds one from a folder, removes it, reloads them and opens the blocks folder; the toolbox follows at once. A project keeps a copy of such blocks, so it opens on a computer that lacks them; a project that uses blocks is saved as version 4, which earlier IDEs refuse instead of misreading. The module a block provides for the simulator runs on the PC, like the code of a project: use blocks from people you trust.
- **Pages for whoever evaluates the project**: the stack from the display controller to the agent, how the project was built and by whom, what is verified and how, and a case study. The README is now a front page; its reference material moved to `docs/development.md`.
- **`examples/1024x600/eim-01`**: an industrial monitor of 5 pages and 256 widgets with simulated data, built by an AI agent through the MCP server, with a 480×480 version and visual tests.
- **Help → Online Documentation** (F1) opens the pages of the project, `https://copper-and-code.github.io/lvgl-mpy-studio/`; the address is also in the About window. The English documentation and five playable browser demos are published on GitHub Pages.
- **Writing a block.** `docs/blocks.md` builds one step by step, and `examples/blocks/blinker` is the finished example, ready to install.
- MCP: `list_blocks` describes the blocks with their properties, methods and events; `project_info` says which blocks the project uses.
- The self-test has a ninth scenario for the blocks, and now fails a step when the IDE raises an error that it would otherwise only print.

### Changed

- The launcher of single-file executables no longer carries the old name: its modules are `lms_boot` and `lms_licenses`, its marker is `LMSAPP01`, and the Windows runtimes describe themselves as LVGL MPY Studio. Games already built keep working, because each carries its own launcher.
- **Blocks, first step** (see `docs/plugins-plan.md`). The Buzzer is no longer written inside the IDE: it is a block, a folder with a description and its MicroPython modules, read by the new `core/blocks.py`. Nothing changes for projects and for the generated files, which are the same byte for byte. Blocks copied into the `blocks` folder of the settings are read and checked, but not offered yet.

## 0.5.1 — 2026-11-12

### Added

- **Self-test.** `lvgl-mpy-studio selftest` uses the IDE as a person would — toolbox, page, Properties panel, code editor, Save As, simulator and touch — and writes a report with `PASSED` or `FAILED` for each step, with pictures of what failed. `--show` shows the IDE at work. Eight scenarios: the full tour, save and open again, pages, resolution, pictures and fonts, Python modules, Timer and Buzzer, and errors.
- **Print Sources.** **File → Print Sources…** (Ctrl+P) prints the source open in the editor or all the sources of the project, with line numbers, the colours of the editor, wrapped long lines, and a header and footer on each page. It has a preview, and a PDF comes from the system print dialog.

### Changed

- **Upload progress.** Sending an application to a board opens a small window with a bar that follows the bytes sent, the file being written, the time elapsed and an estimate of the time left, and a Cancel button. On boards reached through mpremote the bar moves inside a file by estimate, from the speed of the last upload to that board. It appears when the upload lasts more than a moment. Until now the only sign was a file count in the status bar, which stood still for most of a long upload.
- Changing the resolution, or the board of the project, fits the page to the window again, as **View → Fit to Window** does. Each page is fitted when it is shown; other changes keep the zoom.

### Fixed

- A widget chosen with a double click in the toolbox was placed twice in a project with several pages: once where you clicked, and again at the first click on another page. Found by the self-test.
- On Windows, started from `LVGL_MPY_STUDIO.exe`, a console window flashed four times at almost every operation: the IDE compiles four files with `mpy-cross` and each run opened its own window. The compiler, the C toolchain and `mpremote` are now started without a window. It had been so since the first Windows package.
- On Windows, closing the IDE or ending a command while the RAM measurement or a page preview was running left a simulator process alive for some seconds and printed an error, because its temporary folder could not be removed. Such processes are now stopped first. Found by running the self-test on Windows 11.
- The warning about fonts and free RAM appeared by mistake from the second upload on: the memory was read while the previous application was still running. It is now read after the reset, with the display driver loaded.
- When the application did not start after an upload, the warnings found before were lost; they are now shown with the error, in the IDE, on the command line and through MCP.
- The portable Windows package did not start on Windows: it carried a copy of ICU 72 next to Qt, which hid the `icuuc.dll` of the system and lacks the functions Qt asks for. The package no longer includes ICU; the package of 0.6.0 starts on a real Windows. Wine did not show the fault, because it starts a program even when imported functions are missing.
- The Windows packages had no icon: the program file, the taskbar and the windows showed a generic one. The windows have the icon on Linux too.

## 0.5.0 — not released

### Added

- **Images.** A picture chosen for an Image widget is converted to PNG, made no larger than the screen and stored inside the project file. It is drawn in the simulator, on boards, in executables, in the browser version and in the C export. MCP tools `add_image` and `remove_image`; `project_info` lists the images. Pictures that cost much memory, and image widgets whose picture is missing, are reported as warnings. Until now a chosen file path was written into the generated code and never drawn, and a project with assets could not be uploaded to a board.
- **Fonts.** A TrueType or OpenType file chosen for the `font` property is stored in the project and converted to LVGL's format for each size in use, by a converter written for the IDE on top of Qt: no Node.js or other tool is needed. Compared with LVGL's built-in Montserrat, made by the official converter from the same file, the metrics are the same and fewer than two pixels in a thousand differ, by one level of sixteen. Kerning is converted too, with the same values wherever the built-in font has it. On upload a warning says when the fonts would take more than half the free RAM of the board. MCP tools `add_font` and `remove_font`. The C export includes them too, loaded from memory, which needs `LV_USE_FS_MEMFS`.
- **From a prompt to an app.** `examples/480x480/weather` is a weather station built by an AI agent through the MCP server, with the recorded session of its 24 tool calls; `docs/mcp-demo.md` describes it and a test replays it.
- MCP: `list_widget_types` takes `names_only` and `types` and returns the default values; `list_boards` returns the font sizes of each board.
- A font size the target lacks and characters outside the built-in font are reported as warnings, by the MCP tools and when generating.

### Changed

- **Shorter names on the board and in generated files.** Applications are installed under `/lms_apps` instead of `/lvgl_ide_apps`; the generated modules are `lms_buzzer` and `lms_probe`; the web page loads `lms_web.js`; the markers in exported C are `lms:new-handlers`. An autostart installed by 0.4 is still recognised, and C files exported by 0.4 keep working with their markers. Applications already on a board under the old folder are left there: remove the folder by hand. Module names starting with `lms_` are reserved.
- The ESP32-4848S040 and Waveshare RP2350 profiles list the Montserrat sizes read from the real boards: 14, 16, 24, 32 and 40.
- A new project is named “Untitled”.
- MCP answers are compact JSON instead of indented: an agent reads about half the characters.
- **The product is now LVGL MPY Studio.** The command is `lvgl-mpy-studio` (`lvgl-ide` still works), the Python package is `lvgl_mpy_studio`, and the packages are named `LVGL_MPY_STUDIO-…`. Settings and the `~/.config/lvgl-ide` folder of earlier versions are copied on first start.
- English is the language of the code: interface texts, comments, messages, examples and documents. The Italian interface is unchanged and the Italian documents remain next to the new English manual and web publishing guide.
- Three English interface texts changed: the F5 action is **Start**, the toolbar is **Run toolbar** and a custom board profile is **Custom profile**.
- The examples are `examples/<game>/project.json`, with English names and comments; `tris` is now `tictactoe`.
- The IDE, the command line and the MCP server start in English. Italian is still available under **Settings → Language** and with `--language it`.
- Deleting a container deletes the widgets inside it. Copy, cut and duplicate take them too, and they keep their place inside the copy.
- `lvgl-mpy-studio build` writes to `dist/` next to the project, as the IDE does, when `--output` is not given.
- App packages no longer contain `project.json`.
- A handler set on a page without an event is `SCREEN_LOADED`. An event the object does not have is refused.
- The MCP tool `remove_widget` returns the names of everything it removed.
- The IDE package is 4.7 MB smaller: it ships only the names the code editor completes instead of the whole binding API.
- The Simulator panel no longer has an unused path for running the C build.

### Fixed

- Choosing a picture that is still above 512 kB once converted to PNG raised an error inside the undo step instead of showing a message.
- The free space of an STM32H7 board was reported as zero: it was read from the root instead of the filesystem apps are written to.
- Text in sizes 32 and 40 was drawn at 24 in the simulator and on boards, although the runtime has those fonts. The sizes now come from the target: a board profile can list them in `fonts`, the upload reads them from the board, and a project without a board uses the five sizes of the simulator. The STM32H7_CORE profile lists the five its firmware has.
- The order of the widget declarations in the exported `ui.c` changed from one export to the next.
- Deleting a container left its children on the page at the wrong position.
- Widgets inside a container were checked against the screen with coordinates relative to the container, so `outOfBounds` and the "outside the screen" notice were wrong for them.
- The simulator always started from the first page, while boards started from the initial page of the project.
- `simulate` and visual scenarios could not read a widget the project code never names (`ui.<name>` raised `AttributeError`).
- About eighty error messages reached agents and the command line in Italian whatever the language.
- An unexpected error could end the MCP server.
- After an unexpected error during an upload, every later upload answered `device.session.busy`.
- A traceback of the app on the board containing words such as "resource" or "not found" was reported as a busy or missing serial port.
- A board profile without minimum firmware versions raised an error when the board answered.
- A broken custom board profile file stopped the IDE from starting.
- A simulated wait could block for a very long time when the app stopped answering.
- Uploads over UART are about 4.5 times faster: measured on the STM32H7 board, 100 kB take 22 s.

## 0.4.0 — 2026-11-10

### Added

- **Python modules.** A project can hold its own `.py` modules, which handlers, the general code and other modules import by name (`import utils`).
  - The project tree has a **Python Modules** node. Its context menu offers New, Open, Rename and Delete, and a double click opens a module.
  - Modules are edited in the existing code editor, with undo and redo, highlighting, completion and syntax checks.
  - Module names cannot be paths, MicroPython modules, files the IDE generates or handler names.
  - A module created in the editor starts with `import lvgl as lv` and `import ui`, and a hint explains why they are needed.
  - **What do you want to do?** lists each module like a component: import it, call its public functions, classes and upper-case constants. The open module shows its own functions.
- **Modules in every pipeline.** Modules are included in the simulator, the upload to boards (as bytecode, with precompilation) and the MicroPython export for a board. They are also included in Debug and Release folder builds, in the single-file executables for Linux and Windows, and in the browser version.
  - The generated folder has a `manifest.json` with the ordered list of modules. Every build takes its modules from it, and stops with a clear error if it is missing or inconsistent.
  - A module that was removed or renamed is deleted from the generated folder, together with its bytecode.
  - The C export warns that Python modules are not part of it.
- **MCP tools for modules.** The new tools are `list_modules`, `create_module`, `rename_module` and `delete_module`; `get_code` and `patch_code` take `module` as an alternative to `handler`. `project_info` lists the modules. Existing tools keep their arguments and answers.
- **Project revisions.**
  - `project_info`, `get_code` and `list_modules` return a SHA-256 revision of the project file.
  - Every MCP tool that writes the project accepts `expected_revision` and returns the revision it wrote. A file changed in the meantime is reported as a structured `revision_conflict` error, and nothing is written.
- **Changes made outside the IDE.**
  - Before saving, the IDE checks that the file on disk is still the one it opened or last saved, for example when an MCP agent or the command line wrote it meanwhile. If the file changed, the IDE asks whether to reload it, save a copy, overwrite it or cancel; Cancel is the default. A deleted file can be recreated or saved elsewhere.
  - **Save As** asks before replacing another file.
- **Single-file executable for Windows.** **Run → Build Single-File Executable…** now works on Windows too. The `--for windows` and `--for linux` options build for the other system. A Linux game built on Windows comes as a `.tar.gz`, to keep its execute permission.
- **Games in the browser.** **Run → Open in Browser**, `lvgl-mpy-studio build --web` and `lvgl-mpy-studio web` build a folder with the page, a WebAssembly runtime of MicroPython and LVGL, and the compiled game, ready for a static host. The folder includes an `.htaccess` for Apache and LiteSpeed hosts. The runtime is built by `runtime/build_web.sh`. A publishing guide is available in Italian.
- **Italian user manual,** `docs/manual.it.md`.
- **Project schema 3** for projects with modules. Projects without modules are still written as schema 2, byte for byte.

### Changed

- **Errors in modules.**
  - A syntax error names the module and its line, and is never reported on the handler that imports the module.
  - In a runtime traceback, the line where the error happened comes first in the Errors panel. The handler that led there is marked "called from here".
  - Double-clicking a row opens the module or handler at that line and highlights it.
- **Confirmations before risky module changes.** Renaming or deleting a module that code still imports asks first, with a warning that the old imports will stop with `ImportError`. Imports are never rewritten.
- **Read-only code while running.** While the simulator runs, a bar above the code editor explains why the code is read-only and offers **Stop and Edit**.
- **Resolution sizes.**
  - The resolution menu lists the common sizes 240×240, 480×480, 1024×600 and 1024×1024, even when a board has the same size.
  - Project settings list the common sizes and those of the known boards.

### Fixed

- Runtime errors in the simulator did not appear in the Errors panel. The simulator prints tracebacks on standard output, while the IDE read only standard error. This also affected handler errors in 0.3.
- **Custom…** in the resolution menu raised an error and did nothing.
- The **Change Port**, **Manage Board Profiles**, **Use as Default** and **Remove Default** entries of the destination menu did nothing.
- Boards whose firmware starts a MicroPython shell that needs a second Ctrl+C, such as some ESP32-4848S040 builds, failed every operation with `could not enter raw repl`. The IDE now sends repeated Ctrl+C when it connects, and retries once after that error.

### Known limitations

- **Modules.**
  - Renaming or deleting a module does not update the code that imports it; the IDE warns and lists those places.
  - Modules created through MCP start empty, without the imports the editor adds.
  - The C export does not include Python modules.
  - Projects with modules (schema 3) cannot be opened by 0.3, which refuses them clearly.
- **External changes.**
  - There is no file watcher: the IDE notices a change only when it saves.
  - The revision check is not a lock: a program writing at the very moment of the save can still be overwritten. The same applies to `expected_revision` over MCP.
- **Simulator.** The code is read-only while the simulator runs.
- **Browser version.** It has been checked in Chromium only.
- **Documentation.** The user manual and the web publishing guide are available in Italian only.
