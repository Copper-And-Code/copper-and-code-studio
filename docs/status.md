# Status: what is verified, and how

Version 0.10.2 is published as a GitHub release, with an AppImage for Linux, the portable package
for Windows, the archive of the sources of their LGPL and GPL parts, and the kits of the ESP32-4848S040, of the JC1060P470C-I-W-Y, of the STM32H7_CORE and
of the RP2350-Touch-LCD-4 (the last two drafts). There is no package for macOS, which is
experimental. This page separates what has been checked from what has only been written.

## Read this first

The project was built broad on purpose: features expected to be useful were included from the
start, so that the design would not need to be reopened later. The automated tests are many.
**Human testing is scarce**: few people have used the IDE, and much of what is listed below has
never been tried by a person on a real task. Expect rough edges, and treat every "not tried"
below as an open question, not as a formality.

## How each area was checked

- **Tests**: covered by the automated suite, more than 1250 tests.
- **Self-test**: exercised in the real IDE window by `copper-and-code-studio selftest`.
  Besides, suites run by hand (`pytest tests/manual --manual`) trigger every menu entry,
  toolbar button and context menu entry of the IDE in five states, with every dialog answered
  with Cancel and with OK, look at every dialog in English and Italian, compare pictures of the
  window, and cause faults such as a full disk or a board pulled out; they check that nothing
  breaks, not that the result is right. They are not a person using the IDE. [How it is tested](testing.md) describes every check and what none of them sees.
- **Board**: tried on real hardware, with the board named.
- **Not tried**: written and tested by machine only, or not at all.

| Area | Tests | Self-test | Board or real use | Not tried |
|---|---|---|---|---|
| Designer, properties, undo | yes | yes | author's use | other users |
| Code editor, handlers, Python modules | yes | yes | ESP32-4848S040 (modules) | |
| Text size of the code and of the interface (added on 28 November 2026) | yes | | | used by a person. The suite of every dialog passed with the interface at 150%, in English and Italian, after the Project Settings dialog was made narrower; the main window at 150% was looked at in pictures only |
| Simulator on the PC | yes | yes | author's use | |
| Files, commands and the network on the PC ([page](pc-programs.md)) | | | the examples, on the Linux runtime; the modules listed from each runtime, Windows under Wine | a real Windows |
| MicroPython generation, upload as bytecode | yes: Upload and Run of an example on a virtual board, through the real `mpremote` | | ESP32-4848S040, STM32H7_CORE, Waveshare RP2350 | |
| Live editing on a board | yes | | ESP32-4848S040 | the other boards |
| Profiles of the other boards: STM32H7_CORE V1.0, DEV190806042, FK743M5-XIH6, STM32F769I-DISCO, the RP2350 with PSRAM at 480×480 (added on 27 November 2026) | yes: each is valid, and generates | | | the IDE on any of these boards: connecting over their USB, upload, run, console; the author is trying them in the lab since 28 November 2026, results to come. Their firmware has run on each board, the F769's not in a release yet |
| Pictures in a project | yes | yes | STM32H7_CORE (seen on the display) | RP2350, ESP32-S3 |
| Fonts of a project, kerning | yes, against LVGL's Montserrat | yes | STM32H7_CORE (seen), RP2350 (loaded) | ESP32-S3 |
| Font memory warning | yes | | Waveshare RP2350, when fonts were text in `ui.py`. ESP32-4848S040, 23 November 2026: a font in three sizes, 70 kB of files, takes 103 kB of the heap read from files and 196 kB as text in `ui.py`, measured with `gc.mem_alloc()` on a project of three labels. 24 November 2026: fonts of 9, 33 and 74 kB loaded from the SD card one at a time, in both orders, and the same font ten times: LVGL keeps a font in about its size, in a pool that grows by 64 or 128 kB steps; always below the warning's sum + largest + 64 kB | the peak while a font loads; the RP2350 with fonts in files |
| Upload of only the files that changed; fonts and pictures as files on the board | yes: on a virtual board through the real `mpremote`: a second upload, a file changed on the board by hand, a file the board cannot read, a project with a font and three pictures started twice | | ESP32-4848S040, 23 November 2026, driven by a script through the IDE's code: Weather uploaded twice (15.7 s, then 6.3 s with 10 files of 11 copied on the board); with a font in three sizes 49.8 s, then 12.4 s after a change to a text (6 kB of 90 kB sent); the app started each time with its pictures and fonts read from their files; Block Drop, Star Guard and Crossword uploaded and started. 24 November 2026, the small files written by one script: a project with 30 pictures, 37 files and 18 kB, in 15.1 s where one copy for each file took 34.9 s; Weather in 9.8 s where it took 18.2 s | from the IDE's window by a person; the other boards; a firmware without `hashlib`; Windows |
| C export | yes, pixel parity with MicroPython in the simulator | | | in a real C project; fonts in C on a board |
| Device Console as a terminal (keys as typed, ANSI colours and cursor) | yes: the VT100 sequences cell by cell, the keys, the port taken and given back | | STM32H7_CORE V1.3 and ESP32-4848S040, 13 November 2026, driven by a script through the IDE's code: the shell typed to and read back, the console stopped and started again three times | typed by a person; full-screen editors on a board; Windows |
| Programs without pages in the simulator (Run Program) | yes: the service while waiting for a key, Ctrl-C, the flash that cannot be left, reset, the IDE | yes: Run Program and typing in the terminal, on Linux | the shell of `copper-and-code-mcu-boards` with `edit` and `vi`, driven by the tests of this work, not yet used by a person | used by a person; Windows, not available |
| Boards without LVGL (added on 19 December 2026) | yes: the profile, the session on a virtual board without LVGL through the real `mpremote`, what is refused; Run Program without a display, 30 Ctrl-C of 30; a page in headless Chromium | yes: Run Program without a display, on Linux | Raspberry Pi Pico (RP2040) with MicroPython 1.19.1, 19 December 2026, driven by a script through the IDE's window: connect, information, files listed, edited and saved, a folder uploaded, a program run, Ctrl-C 10 times of 10, Stop, soft reset, the cable pulled and put back ([log](log/2026-12-19-plain-boards-p2.md)); Start on the Code tab, three programs one after the other, Stop, and an error with its line, with no file left on the board. The same day the author connected it from the window and ran a first program from the Code tab with Start, then a `.py` file opened from the Files panel and from File → Open; with the cable pulled the status bar said that the port does not answer | longer use by a person; any other board; Run on the Board from its own menu entry; Windows |
| MCP tools for programs on a board without LVGL (added on 19 December 2026) | yes: a program in the simulator, with its time limit and its output cut; on a virtual board without LVGL through the real `mpremote`: upload, run, read, stop, delete, code from memory, what is refused | | Raspberry Pi Pico with MicroPython 1.19.1, 19 December 2026, by a script speaking to the server: code from memory with the temperature sensor read, an error with its line, two files uploaded, run, read while running, stopped, read back and deleted; the files as before | by an agent working on a task; boards with LVGL; Windows |
| Display driver contract 1 for programs (Ctrl-C reaches the program, the screen goes on) | yes: the names, and 30 Ctrl-C of 30 in a loop, in `stdin.read()` and with an `lv.timer` busy; the shell stopping `sleep 2` 10 times of 10 | | on the boards it is the firmware's own driver, measured in copper-and-code-mcu-boards. ESP32-4848S040 with firmware v0.1.7, through the IDE by the owner, 14 November 2026: Ctrl-C in `sleep 5` several times, during long output and on an empty line, prompt back each time, screen on, no traceback; Stop back to `>>>`; a project with pages run and stopped | the browser, by a person; STM32H7_CORE V1.3 and RP2350 with v0.1.7 through the IDE |
| Upload Files, Run File on Board | yes, with a board simulated in memory and a fake serial port, also the question when a folder would hide a module; on a virtual board with the real `mpremote`: no reset, Cancel, the cable pulled | yes, with a board the self-test keeps in memory | STM32H7_CORE V1.3 (over its USB) and ESP32-4848S040, 13 November 2026: the shell of `examples/shell` copied (6 files, 110 kB, about 32 s) and started, `pwd`, `ls`, `uname -a`, `cd`, `exit`. ESP32-4848S040, 14 November 2026, by the owner: Run on the Board of the shell asked about `shell` hiding `/shell.py`, No uploaded nothing, Yes uploaded and ran it; the folder deleted from the Files panel | the editors on a board; the RP2350; used by a person |
| HA Panel example: the ESPHome native API in MicroPython, for Home Assistant (added on 30 November 2026) | yes: the protocol with aioesphomeapi, the client Home Assistant uses, against the simulator's MicroPython (malformed frames, a third client, silence, 100 reconnections with flat memory), and encrypted with a key (the test vectors of RFC 7748 and RFC 8439, the handshake with aioesphomeapi, a client without the key or with another one); the notices: the list, the window, the answers and their event, the repeated alarm, quiet hours, kept on the card, the QR code; the panel in the simulator driven by the same client: states reach the widgets, taps ask for actions, the board's own entities follow commands; the forecast asked and shown, the chart of the power, the sound driven by Home Assistant (volume, touch sounds, the actions of the board); the scenes, scripts and automations run and switched, a tab with nothing to show hidden; the demo, every control; the pictures of the seven tabs | | a spike of the protocol was added by the author to Home Assistant 2026.11.3 by address, without encryption: switch, states, actions and time worked. On 30 November 2026 the panel on the ESP32-4848S040, started from the board's menu, with the author's Home Assistant: lights, plugs with the question, rooms, the weather with its forecast, the energy of a two-channel meter, the order of the cards, and the sound (the actions play_sound and play_tone from Home Assistant and from aioesphomeapi on the PC, the speaker heard) worked, as the author saw and heard them. On 1 December 2026, 30 minutes with the entities in `ha_panel.json` on the card: the WiFi switched off and on, and Home Assistant restarted; the board and Home Assistant came back by themselves, the memory went down by 1.5 kB, the screen stopped for at most 227 ms; then encrypted with a key, the handshake in about 2 s; then notices from Home Assistant, with the answer's event received by Home Assistant ([log](log/2026-12-01-ha-panel-esp32.md)) | **on the board**: the energy of today over a whole day, the memory over days, the Scenes tab and the tab bar of icons (added on 2 December 2026, tried only in the simulator); discovery is not written |
| Install Firmware (added on 29 November 2026) | yes: the files of each board in the release v0.1.20, the download checked against its `SHA256SUMS`, the check of a chosen file, the commands, and the dialog with stand-ins for esptool, dfu-util and the RP2350 drive; esptool run by the IDE answers | | **the window was tried on the ESP32-4848S040 only**, with v0.1.18 and v0.1.20. On the author's computer: the seven files of v0.1.20 downloaded from the release and checked against its `SHA256SUMS`, on 1 January 2027; in an AppImage built with these changes, esptool answers and carries its files for the ESP32-S3. ESP32-4848S040, 23 December 2026, by the author, from the trial AppImage of 0.10.0: the window downloaded the firmware v0.1.18 and wrote it, and the board works; then a program with a moving screen, sent and started with Run on the Board, received ten Ctrl-C of ten from Device Console, and the screen never stopped. The same board, 1 January 2027, by the author, from the trial package of 0.10.2: the window installed v0.1.20, then the kit was copied on the board and an example sent with Run on the Board | the other boards: esptool on the JC1060P470C-I-W-Y from the window, dfu-util on the STM32 boards, the copy to the RP2350 drive, Restart in Bootloader; Windows, where dfu-util needs Zadig, and its package |
| Programs without pages in the browser (the shell demo) | yes: the page in headless Chromium, `help` answered; the build of the page | | | Firefox, Safari, a phone with its on-screen keyboard; used by a person |
| Files panel and file tabs | yes, with a board simulated in memory; the board's files also on a virtual board with the real `mpremote` | yes: folder, tabs, New File and Rename from the menu; the files of a board kept in memory | the board's files: the service on the STM32H7_CORE V1.3 (USB) and the ESP32-4848S040 (list, read, write, rename, folder, delete), and the panel driven through the IDE on the ESP32-4848S040 (list, open, edit, save, restore; Run on the Board with the shell: upload, start, `pwd`, `exit` in 38 s), 13 November 2026 | used by a person; the panel on the STM32H7 |
| Board definitions from a file (import, export, delete) | yes: the store, the Board Profile Manager, the command line and MCP, with a made-up board and an adapter the IDE has no code for; a project whose board was deleted | | a board that is not built in, by the owner, 17 November 2026: imported from the Board Profile Manager, connected, a project uploaded and run on it | Export and Delete used by a person; the command line and MCP on hardware |
| Upload progress window | yes | | RP2350: the figures it shows | the window itself, watched by a person |
| Buzzer | yes; in the apps exported for Linux and Windows too, folder and single file, with the sound written to a file instead of the card: the notes, no card, a sound server that does not answer (Windows under Wine) | yes, in the simulator | heard by the author in the simulator, with the example Bricks, on Windows 11 23H2 in a virtual machine, and in the exported apps, on Linux and on Windows in VirtualBox, 1 January 2027; Bricks and Repeat, each as one `.exe`, on Windows 11 23H2, not in a virtual machine, 2 January 2027 | on a board |
| Block: Digital Output | yes, with a fake `machine` | yes, in the simulator | STM32H7_CORE: the two LEDs of the board on pins `B0` and `B1`, driven from a Timer, the pin levels read back and the LEDs seen by the author | other boards |
| Block: Digital Input | yes, with a fake `machine` | yes, in the simulator | STM32H7_CORE: the two keys of the board on pins `A0` and `A1`; the author saw the LEDs follow the keys | other boards; the debounce, which was not measured |
| Block Manager, blocks from other people | yes | | | used by a person; a block written by someone else |
| Browser version (WebAssembly) | yes | | Chromium, two resolutions | Firefox, Safari, phones |
| Single-file executables | yes, on Linux, under Wine, and on Windows in continuous integration | | Linux; Windows 11 23H2 in a virtual machine, 1 January 2027: Bricks as one `.exe`, exported by the package with the launcher corrected that day, starts, and `--licenses` fills `Bricks.log`; with the same launcher an app that prints starts (see the open points) | |
| Windows | yes, under Wine, and natively in continuous integration | yes, on Windows 11 from the portable package and in continuous integration | the portable package of 0.10.2, built for the trial, started by the author on Windows 11 23H2 in a virtual machine on 1 January 2027, from the program file and from `Copper_and_Code_Studio_console.bat`: the example Bricks in the simulator, with sound, and exported to a single file, which starts. The package was built again that day with the corrected launcher and tried there by the author: Studio starts, and so does Bricks exported by it. That of 0.9.10, on 14 December 2026: an example in the simulator and on an STM32H7_CORE V1.3 | with the package of 0.10.2: the self-test and a board; the package of 0.10.1; builds on Windows |
| MCP server | yes, and a recorded session | | | the board tools, on hardware |
| The IDE and an AI agent on the same open project: turns, following changes made outside, showing what changed (added on 21 December 2026) | yes: the turn, the notes of crashed programs, each version as a step of Undo, nothing followed over unsaved changes or during a drag, what changed by id, the borders. By hand, a person and an agent at random, four sessions of ten minutes: nothing lost and no exception, before what changed was shown; one minute each after it. On a virtual board with Live Editing on, no byte sent | | by the author, 21 December 2026, on a copy of Weather, with Claude making the changes through the MCP server from a script: the bar, a refused drag, Take Over, Give Back, an old revision refused; then four changes appearing by themselves, undone, redone and saved. What changed was seen by the author in videos of the IDE with a recorded session played again | the offer to open a project an agent creates, tried only with a real server and a script; Windows, by a person; a real board with Live Editing; an agent that works alone and meets `person_editing`; an older IDE or server beside the new one; a system set to less motion; the dark theme, looked at |
| Visual tests | yes | | used on the EIM-01 example | |
| Print Sources | yes | | a PDF, read | a real printer |
| Self-test, visible mode (`--show`) | | yes, run by hand on 23 December 2026 on Linux, on the author's computer (127 steps passed) | | on Windows |
| File → Open Example and the examples in the packages (added on 14 December 2026) | yes: the set and its groups, the files left out, the copy with the MIT text, a folder never written over, the link to the tag, the Italian texts, the menu opening a copy of EIM-01 and the shell offered to Run Program; after a review on 14 December 2026: a copy with a `projectId` of its own, the other resolution not taken for the example, the links of the READMEs, one question about unsaved changes, a relative folder refused, only tracked files in a package | yes, `selftest examples`: each of the eight examples found, copied, opened and started in the simulator. Run in an AppImage built from a clean clone of the work branch, from an empty folder (17 steps passed; the whole self-test, 122 steps passed), and again with no network but the loopback (17 steps passed) | | used by a person; the menu and the copy dialog seen on a screen; the Browse button; the Windows package, built for 0.9.11 but not started on Windows; the shell on Windows, where programs without pages do not run in the simulator; the links of the READMEs go to the tag of the running version, and a README new since that tag is not there until the next release |
| AppImage for Linux | | yes, run from inside the package | the package of 0.9.4, released, built from a clean clone of the tag: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.9.3, released, built from a clean clone of the tag: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.9.2, released, built from a clean clone of the tag: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.9.1, released, built from a clean clone of the tag: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.9.0, released, built from a clean clone of the tag: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.8.0, released, built from a clean clone of the tag: the same checks. The package of 0.7.2, released: `--version`, self-test from an empty folder (105 steps passed) and a single-file game built by it, started with `--selftest`, on the author's computer. The package of 0.7.1, released: self-test from an empty folder, 82 steps passed, on the author's computer. The package of 0.7.0, released: the same self-test on the author's computer and, on 14 November 2026, on Ubuntu 24.04, Debian 13, Fedora 43 and Arch Linux in containers without a display; it needs glibc 2.38, so it does not start on Debian 12 or Ubuntu 22.04. On a Chromebook, by the author: installed in the Linux development environment on Debian 13, glibc 2.41, the self-test passed, the simulator with touch and sound, a board over USB ([Running on a Chromebook](chromebook.md)). The package of 0.6.1, released: self-test, 82 steps passed. The package of 0.6.0, on the author's computer: self-test, visual tests of EIM-01, board and C generation, single-file games for Linux (needing glibc 2.34 or later) and Windows, browser version | on Ubuntu 22.04 and Debian 12, where it does not start; the window seen on another Linux system |
| Portable Windows package | | | the package of 0.6.0: contents inspected (no bundled ICU, the icon in the program file, the blocks) and started by the author on a real Windows. The package of 0.6.1, released: contents inspected, started by the author on Windows, no console windows flashing. The package of 0.9.10, started by the author on a real Windows on 14 December 2026: an example in the simulator and on an STM32H7_CORE V1.3. The package of 0.10.2, with 109 programs and libraries from a written list and no longer all of Qt: every DLL its files ask for is in it or in a list of those of Windows; started by the author on Windows 11 23H2, in a virtual machine, on 1 January 2027 | the package of 0.10.1, the first made from that list: not started on a real Windows. The package of 0.9.11, released, built on Linux from a clean clone of its tag with the runtimes for Windows, Linux and the browser built again: contents inspected (version 0.9.11, no bundled ICU, the launcher, the runtime for Windows, the bundled examples); not started on a real Windows, nor under Wine. The package of 0.9.9, built the same way from a clean clone of its tag: contents inspected (version 0.9.9, no bundled ICU, the launcher); not started on a real Windows yet. The package of 0.9.8, added to the release on 7 December 2026, built from a clean clone of the tag with the runtimes for Windows, Linux and the browser built again on LVGL 9.6: contents inspected (version 0.9.8, no bundled ICU, the launcher, the headers of LVGL 9.6), and under Wine the runtime for Windows answers LVGL 9.6.0, which reads the version and is not a check. Not started on a real Windows yet. The package of 0.9.0, the first under the new name, added to the release on 24 November 2026, built from a clean clone of the tag with the Windows runtime built again under the new name: contents inspected (version 0.9.0, no bundled ICU, the launcher, the runtime with the new name); under Wine `--version` answers and the self-test stops at loading Qt, as Wine has no ICU of Windows, so it is not a check. Not started on a real Windows yet, nor were the packages of 0.7.0 and 0.7.1 (0.7.2 and 0.8.0 have no package of their own); the installer, never built |
| macOS, experimental: built from the sources (added on 23 December 2026) | on GitHub's Macs with Apple's chip: the commands of [On a Mac](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md#on-a-mac) as written, then a part of the suite, on macOS 15 and 27 (446 passed, none failed, 18 skipped for what is not there); the same part for each pull request, on macOS 15 | without a screen, on macOS 15 and 27 (127 steps passed); the window of the IDE opened on macOS 15, 26 and 27 | | a real Mac; a board over USB, a trackpad, a Retina screen; a package, which does not exist. On GitHub's Intel Macs with macOS 26 no window opens, not even an empty one of Qt, which waits for the icon service of the system: whether a real one does the same is not known |

"Author's use" means the author uses it while developing; it is not a test plan.

## Project website

The English documentation, fifteen browser demos and six videos are published at
<https://copper-and-code.github.io/copper-and-code-studio/> from the `gh-pages` branch, published again on 12 December 2026 for 0.9.10, with the demos on LVGL 9.6: the
site's tests passed (the layout, every demo started in headless Chromium, one interaction, the links, no
requests to other domains). On 12 November
2026, the public home, manual, gallery, and the five demos of that day were checked in Chromium. Each demo
reported a running WebAssembly application and a non-black canvas; a simulated touch changed the
Fifteen screen, and no requests went to external domains. The IDE test for **Help → Online
Documentation** also passed and opens the same public address. On 24 November the seven demos added
that day (Block Drop, Star Guard, Frog, Orbit, Sandwich Tower, Crossword, Clock) were started in
headless Chromium: no errors in the console, and a press on the screen started Block Drop, Frog and
Orbit. Examples that need WiFi, the SD card or the board (Forecast, Photo Frame, FTP Server,
Settings) are not demos.

Firefox, Safari, and a real phone with touch and sound have not been tried.

## The IDE in the browser

The whole IDE in the browser is built in [copper-and-code-studio-web](https://github.com/Copper-And-Code/copper-and-code-studio-web), a repository of its own
that holds this one as a git submodule at a tag and runs its `core/`, `gen/` and `build/` in
Pyodide. It is published at <https://copper-and-code.github.io/copper-and-code-studio-web/>. It is a work in progress: experimental, but already
usable, in the author's judgement. Its checks are recorded in that repository, not here.

## The board firmware in an emulator

A [fork of Velxio](https://github.com/Copper-And-Code/velxio), a multi-board simulator in the
browser, runs the firmware of three boards of
[copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards) on
emulated chips, with the examples of this repository copied in by a script of that fork: the
STM32H7_CORE V1.3 in Renode, the ESP32-4848S040 and the Waveshare RP2350-Touch-LCD-4 in QEMU
builds of the author's own. Unlike the simulator of the IDE, which runs LVGL and MicroPython on
the PC, this runs the board's MicroPython, memory and REPL. According to the author, on 26 November
2026 the fourteen examples ran on the ESP32-4848S040, twelve on the RP2350 (FTP Server and Photo
Frame need a radio, which that board does not have), and seven on the STM32H7_CORE. These checks
are recorded in that fork, not here.

It is the firmware's `VELXIO` variant, not the one written to the boards: a virtual screen stands
for the panel and its driver, the touch is read in another way on the ESP32-S3 and the STM32H743,
the RP2350 has no double coprocessor, the STM32H743 has no USB and no SD card, and nothing runs at
the speed of the chip. An app that runs there can still fail on a board: the README of the fork
lists what it does not show. The IDE does not start it, and nothing in this repository depends on it.

## Known defects and open points

- **Windows.** The portable package of 0.4 did not start on a real Windows: it bundled a copy
  of ICU that hid the system's. The package of 0.6.0 is built without it and starts on
  Windows 11. The self-test run there passed 76 steps of 78. The step that failed was a
  mistake of the self-test, which compared a path written with `\` with the same path written
  with `/`; the step after it was skipped. The run also showed a real defect: when the program
  ended while a measurement was running, a simulator process stayed alive and its temporary
  folder could not be removed. Both are corrected, and the author ran the corrected package on Windows 11 without that
  error. Tests under Wine had shown neither. A third defect, reported by the author, is
  corrected: started from the program file, a console window flashed four times at almost
  every operation. On 13 November 2026 the author saw no such window with the package of 0.6.1.
  With a package built on 13 November 2026 from the branch `programs-without-pages`, the author
  used a board on a COM port; the window's icon and pinning it to the taskbar did not work.
  Not looked into yet.
- **The new name, Copper and Code Studio, came with 0.8.0.** What was tried, on the author's
  computer, 20 November 2026: the whole suite, the self-test and the suites run by hand (the
  monkey in `test_save_and_reopen.py` crashes the IDE, as it already did with the code before the
  new name, and one long random sequence of `test_random_use.py` failed once, but not when it
  was replayed on its own); an
  AppImage built under the new name, `--version` and the self-test from an empty folder (105
  steps passed); the settings and a project written by the code of 0.7.2, read by the renamed IDE
  (language, layout of the panels, recent files and the configuration folder kept, the project
  saved again byte for byte the same); the three commands. Not tried: the lines the IDE reads back
  from a board, now beginning with `LMS_`, on a real board (only on the virtual board and the boards
  kept in memory by the tests); the Windows packages under the new name; the project website at
  its new address. See
  [The new name](renamed.md).
- **The IDE does not know the pins of a board.** A block takes the pin the user types, a
  number or a name such as `PA5`, and nothing warns when it is one the display or the memory
  already uses.
- **The RAM budget** shown in the status bar is measured in the 64-bit simulator and is an
  overestimate for 32-bit boards. The fonts of a project take about their size on both, but on
  the ESP32-4848S040 LVGL grows its memory in steps of 64 kB, which the budget does not count.
- **Renaming a Python module** does not rewrite the code that imports it; the IDE warns.
- **Reference images that hold a changing value** fail when the generator changes: the EIM-01
  example shows the free memory on a page, and its image had to be regenerated for 0.6.
- **Continuous integration covers tests, not packages.** Since the repository became public,
  each push runs the whole suite and the self-test on Linux, and on Windows the tests of the
  core, of the runtime and of the IDE, and the self-test. On the Linux machine 72 tests are
  skipped, because they need what is not built there: the launchers of single-file games, the
  WebAssembly runtime, Wine, a browser. Packages are built and checked by hand.
- **The smaller packages are new in 0.10.1** (31 December 2026). The AppImage, without the
  modules of Qt it does not use: the self-test from an empty folder (127 steps passed), and the window
  opened on an Ubuntu 24.04 with no desktop, on X11 and on Wayland. The first of these packages lacked
  `libQt6Concurrent`, which the sound of the simulator needs: silent, with no message, on a computer without
  Qt. Corrected, and both builds now look for such a library. The package for Windows was not
  started on a real Windows; that of 0.10.2 was, on Windows 11 23H2 in a virtual machine, on 1 January 2027. Under Wine, which lacks a library Qt needs and got a stand-in for it, the
  self-test goes as with the package of 0.10.0, step by step: 71 passed, and the same 6 failed.
- **Two tests run by hand fail on a virtual X display** (`tools/manual_on_x.sh`, Xvfb without a window manager,
  1 January 2027), with 0.10.1 as with 0.10.2. Offscreen both pass, with both versions. The cause was not looked
  for.
    - `test_big_project.py`: with about 2000 widgets, moving all those of a page with an arrow key takes 2.6 to 4.6 s with
      0.10.2, over the limit of 1.5 s in 5 runs of 5; with 0.10.1 1.9 and 2.5 s, over it in 2 runs of 3. Undo and redo,
      up to 2.1 and 1.6 s, pass it at times. Offscreen the move takes 0.9 s.
    - `test_every_action.py`, the context menus of an example: now and then one of the menus of the project tree does not open,
      in 2 runs of 6 with 0.10.2 and in 1 of 5 with 0.10.1.

  In a run of all the suites in one go six more tests fail: five of `test_person_and_agent.py` and one of
  `test_sizes_and_docks.py`, which pass alone. `test_monkey.py` presses menus at random and leaves the settings of the
  window changed for the tests after it, with 0.10.1 as with 0.10.2. Both points are work for the next version.
- **Up to 0.10.1 each `print` of an app exported for Windows stopped the function that called it**, with no message, and
  `<project>.log` stayed empty (found on 1 January 2027, when `--licenses` left no text on Windows 11). An app that
  printed while it starts did not start. The launcher opened the file, but the MicroPython in it wrote to an output that
  a program without a console does not have; the tests gave it one, so they did not see it. Corrected in 0.10.2. The
  author tried the corrected launcher on the same Windows: `--licenses` fills the log, and an app that prints while it
  starts opens and writes its log; with the earlier launcher it does not open. The tests now start the exports
  without a console, on Windows in continuous integration and under Wine. Up to 0.10.2, in an app exported
  in C `printf` reached the log and what goes to `stderr` did not. Corrected after 0.10.2, tried under Wine.
- **On a Linux computer without `libwayland-egl` and `libwayland-cursor` the simulator of the AppImage does not
  start** (found on 31 December 2026): SDL2, which is in the package, needs them, and the Output panel says which one
  is missing. The IDE does not open on Wayland either. It is so up to 0.10.0, tried in a container. GTK 3 needs the same
  two, so a desktop that has GTK has them; for the others, on Ubuntu, `sudo apt install libwayland-egl1
  libwayland-cursor0`. Corrected in 0.10.1: the package carries them. On an Ubuntu 24.04 with only the
  libraries of the screen and one font, in a container, the self-test passes its 127 steps, the IDE runs on X11 and on
  Wayland, and a note of the simulator arrives at the sound card. Not tried on a real computer of that kind.
- **An upload that sends only what changed is tried on one board**, the ESP32-4848S040. Whether
  the firmware of the other boards has the `hashlib` it needs is not checked: without it every
  file is sent, as before.
- **The page of Add photos frames each photo by hand** since 4 December 2026: drag, zoom, quarter
  turns, the whole photo. A test runs it in headless Chromium and checks the pixels the board
  gets; dragging and the mouse are tried there. On a phone with an ESP32-4848S040, by the owner
  on 4 December 2026: pinching with two fingers works.
- **The kit of the ESP32-4848S040** is checked by tests (its content, the firmware checked against
  the release, the same zip twice). Since 4 December 2026 it needs no SD card: the home, its menu
  and the apps are in the flash, and a card holds only the photos. Tried on a new board: firmware
  written by Studio with the flash erased, the kit's `flash/` copied as its README says, the home
  started. The apps one by one, the WiFi and the photos in the flash are not tried yet on that
  board; the Photo Frame with a card holding only the photos neither. On 1 January 2027 the author copied
  the kit of 0.10.2 on an ESP32-4848S040 with its firmware v0.1.20: five changes from an app to another
  without a restart of the board and with the WiFi connected, and the settings of before kept. The apps one
  by one are still not tried.
- **The licenses in the kits** (since 0.9.7): each kit has a `licenses/` folder with the texts of
  what its firmware links and of its files. Which parts the firmware holds was read from the
  linker's maps of its builds, for v0.1.10 and again for v0.1.11 (the same parts), and each text was copied from those sources;
  for v0.1.14 the parts and the texts are checked against the license files of that release,
  which added the TLSF allocator of LVGL's pools (in the firmware from the start, missing from the
  kits until then) and more notices of the maths library; for v0.1.20 the parts are the same, and the texts
  were compared with those that the release gives for each image; a test checks
  that the README of the folder names every text and the firmware it is about. Not reviewed by a
  lawyer.
- **The simulator and the boards on one binding** (since 0.9.7): the simulator is built on
  omnipython-lvgl a13f5c7, the commit of the firmware v0.1.10. On 7 December 2026 Clock and
  Forecast, uploaded by Studio to an ESP32-4848S040 with that firmware, ran as in the simulator.
  Since 0.9.8 both are on LVGL 9.6: omnipython-lvgl a3565a4, the commit of the firmware v0.1.11.
  The firmware v0.1.11 was tried on an ESP32-4848S040 (Clock and Forecast uploaded by Studio 0.9.7)
  and on an STM32H7_CORE V1.3 (Sysmon and Snake); apps uploaded by Studio 0.9.8 are not tried on a
  board yet. Since 0.9.9, 2e14f26, the commit of the firmware v0.1.12, adds the fix of `lv.obj()`
  before a display: a test of `tests/test_runtime.py` checks it in the simulator's runtime; the
  firmware v0.1.12 is not tried on a board. The firmware v0.1.14, on the same commit, with the
  sound of the STM32H7_CORE V1.0 and V1.3, passed the hardware tests of the board repository on
  the V1.3, the V1.0, the ESP32-4848S040 and the RP2350 on 11 December 2026. The author
  installed v0.1.18 on an ESP32-4848S040 with the window of Install Firmware on 23 December 2026,
  and ran a program on it from Studio. Since 0.10.1 the simulator is on 4e54885, PyDevices' release
  9.6.4; since 0.10.2 the boards are too: Install Firmware and the four kits give v0.1.20, the next point.
- **The firmware v0.1.20**, which Install Firmware and the four kits give since 0.10.2. The board
  repository tried it on 29 December 2026 ([log](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/v0.1.20/docs/log/opl-9.6.4-2026-12-29.md)):
  on the ESP32-4848S040, the JC1060P470C-I-W-Y, the RP2350-Touch-LCD-4 at 480×480 and the STM32H7_CORE V1.0,
  with images that differ from those of the release only by the build date (on the V1.0 the Ctrl-C,
  the colours and the touch without the last fix, that of the panel's stop); on the STM32H7_CORE V1.3 without
  that fix. Soft resets, Ctrl-C, 15 minutes with no error, LVGL out of memory, the colours and the touch by
  hand. **Not tried on a board: the DEV190806042 and the FK743M5-XIH6.** On the
  ESP32-4848S040, on 1 January 2027, the author installed it from the window of Install Firmware, copied
  the kit and ran an example from Studio 0.10.2. Not tried with it, on the other boards: that window, their
  three kits, an app uploaded by Studio 0.10.2. The code of Install Firmware, without its
  window, downloaded v0.1.16 and wrote it on a JC1060P470C-I-W-Y on 19 December 2026.
- **A kit for the JC1060P470C-I-W-Y** (`tools/kits/jc1060p470.json`), the ESP32-P4 board with a 7"
  1024×600 display. Put on a board from scratch on 16 December 2026. On 19 December 2026 the same
  board got the firmware v0.1.16 and the kit's 114 flash files with `tools/board_sd.py`: its 15
  programs start with no error, and the owner tried Forecast, the menu, Photo Frame, Fifteen and
  Clock by hand. Not tried: the kit as it is now, with v0.1.20; the one with v0.1.16 on an erased board; the other apps by hand.
- **A kit for the STM32H7_CORE V1.0 and V1.3** is a draft (`tools/kits/stm32h7-core.json`):
  the tests check that it builds, with the firmware of both versions. The home for these boards,
  with the Bluetooth keyboard and gamepad of a Copper and Code Link companion, is on the main
  branch of the board repository; Settings (with a Bluetooth page), Forecast, Clock, EIM-01, FTP Server, Photo Frame and HA Panel are its only apps
  of Studio at 1024×600, with the games Block Drop, Crossword and Fifteen; the firmware with the companion, V13LINK, experimental, is in the releases of the board repository since v0.1.19, and not in the kit. Tried in the simulator, with a
  stand-in for the companion. On a V1.3 with a local build of the V13LINK firmware (the board repository at its release v0.1.14
  with the companion's code), 11 and 12 December 2026:
  the card of the kit, written through the board and used by the owner: the home, the menu, and
  Photo Frame, Forecast and Clock started from it; a scan of the Wi-Fi through the companion found
  the networks. On a V1.0 with the firmware v0.1.14 of the release, 12 December 2026: its card
  formatted by the board (FAT, one partition) and the card of the kit, 114 files from the main
  of the board repository, written through its USB with `tools/board_sd.py --port`; the home
  started, and the owner used the menu and the apps. That board has no network nor Bluetooth.
  Not put on a board from scratch as its README says.
- **A kit for the Waveshare RP2350-Touch-LCD-4 with a PSRAM** is a draft
  (`tools/kits/rp2350-touch-lcd-4.json`): for a board with an 8 MB PSRAM soldered on U9, with which
  the firmware draws at 480×480; the menu of the ESP32-4848S040's kit, everything in the flash, as
  the firmware does not use the board's SD card; no Wi-Fi nor Bluetooth, so no app starts at
  power-on. The tests check that it builds. On such a board with the firmware v0.1.14 of the
  release, 12 December 2026: the home and its 147 files, from the main of the board repository,
  written through its USB with `tools/board_sd.py --port`; the home started, and the owner used the
  menu and the apps. Not put on a board from scratch as its README says.

## What is not there

- C on boards: only MicroPython is uploaded. The C export is source code for another project.
- An online catalogue of blocks, and blocks that depend on other blocks.
- Extensions that run inside the IDE: blocks are data and MicroPython code, nothing more.
- Blocks for PWM, ADC, I2C, SPI and UART: planned in [the plan](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/plugins-plan.md), not written.
- A debugger. Errors are reported with file and line; there are no breakpoints.
- A package for macOS, which is experimental and built from the sources.

## How to check for yourself

```bash
.venv/bin/python -m pytest -q        # the whole suite, about ten minutes
.venv/bin/copper-and-code-studio selftest   # the IDE uses itself, about twenty seconds
```

The self-test writes `report.txt` with one line for each step. A step that fails is a defect
worth reporting.
