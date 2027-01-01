# Copper and Code Studio

**Copper and Code Studio** — a visual GUI builder for MicroPython and LVGL.

Formerly LVGL MPY Studio.

[![CI](https://github.com/Copper-And-Code/copper-and-code-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Copper-And-Code/copper-and-code-studio/actions/workflows/ci.yml)

[Italiano](README.it.md)

### [Project website](https://copper-and-code.github.io/copper-and-code-studio/) · [Try the demos in your browser](https://copper-and-code.github.io/copper-and-code-studio/demos/) · [Open the IDE in your browser](https://copper-and-code.github.io/copper-and-code-studio-web/)

The website has the documentation; the demos are games and a shell made with Copper and Code Studio, running in WebAssembly, with nothing to install. The IDE in the browser is experimental: see below.

A desktop IDE for designing [LVGL](https://lvgl.io) 9.6 interfaces for MicroPython boards: you draw the pages, write the handlers in Python, run the application in a simulator that uses the real LVGL, and upload it to a board. An AI agent can do the same through an MCP server.

[![The IDE building an industrial monitor: widgets dragged onto the page, a property changed, a handler typed, then the app touched in the simulator](https://copper-and-code.github.io/copper-and-code-studio/media/showreel/eim-01-short.gif)](https://copper-and-code.github.io/copper-and-code-studio/videos/)

A scripted replay of the real IDE, sped up: [more videos](https://copper-and-code.github.io/copper-and-code-studio/videos/).

> **Highlight: [a Home Assistant wall panel](docs/ha-panel.md).**
> <img src="docs/images/ha-panel-notice.png" width="200" align="right" alt="A notice of HA Panel over the screen, with two answers">
> A 4-inch ESP32 touch screen that Home Assistant adds like any ESPHome device: lights, plugs,
> rooms, weather, energy, scenes and automations in tabs, notices with answers that go back to your automations, sounds,
> and an encrypted connection. MicroPython speaking the ESPHome native API, built by an AI agent
> through the MCP server, tried on a board with a real Home Assistant: a working prototype.
>
> [Guide](https://copper-and-code.github.io/copper-and-code-studio/ha-panel/) · [Watch the video](https://copper-and-code.github.io/copper-and-code-studio/videos/#ha-panel) · [Try it in your browser](https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/) · [Italiano](https://copper-and-code.github.io/copper-and-code-studio/it/ha-panel/) · [Deutsch](https://copper-and-code.github.io/copper-and-code-studio/ha-panel-de/)

> **Status: 0.10.2 ([download](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest)).** The automated tests are many and human testing is scarce: much has been written and checked by machine, and little has been used by people. [What is verified, and how](docs/status.md) says it area by area.

## If you are evaluating this project

| | |
|---|---|
| [The stack](docs/stack.md) | From the registers of the display controller to the tool an agent calls: seven layers, the repositories that hold them, and where to read first. |
| [How it was built](docs/how-it-was-built.md) | One engineer directing AI agents: who did what, the method, and why the history starts at 0.5.0. |
| [What is verified](docs/status.md) | Each area against tests, self-test and real boards; known defects; what is missing. |
| [Case study](docs/case-study-eim-01.md) | An industrial monitor of 5 pages and 256 widgets, built by an AI agent from a prompt through the MCP server, with its limits stated. |
| [Home Assistant panel](docs/ha-panel.md) | A wall panel that Home Assistant adds as a device: MicroPython speaking the ESPHome native API, built by an AI agent through the MCP server, tried on a board. In [Italian](docs/ha-panel.it.md) and [German](docs/ha-panel-de.md). |
| [Decisions](docs/decisions.md) | The dated record of what was chosen and why. |

## What it does

- **One engine everywhere.** The board, the simulator, the Linux and Windows executables and the browser version run the same MicroPython and the same LVGL, compiled from the same sources, not an emulation, so every upstream fix and improvement reaches all of them at once ([why](docs/stack.md#one-engine-four-places-it-runs)).
- **Design.** A drag and drop designer that shows the page as LVGL draws it, at the resolution of the board, with undo, alignment, and a resolution change that adapts the layout.
- **Code.** Handlers and modules in Python, with completion, plain-language actions that insert the exact LVGL call, and errors that lead to the handler and line, also when they happen on the board.
- **Run.** A simulator with touch, keyboard and sound; upload to a board as bytecode; changes to the design shown on the running board shortly after an edit.
- **Boards.** ESP32-S3, RP2350 and STM32H743 boards with RGB panels, and an ESP32-P4 board with a MIPI-DSI panel, through firmware built in [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards); Linux boards have theirs in [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards). [Boards without LVGL](docs/boards.md#boards-without-lvgl) run programs, not pages: tried on a Raspberry Pi Pico.
- **Hardware blocks.** Components such as Digital Output and Digital Input, described by a folder of data and MicroPython code that [anyone can write](docs/blocks.md).
- **Assets.** Pictures and TrueType fonts stored in the project and converted for LVGL by the IDE, kerning included, with no external tool.
- **Distribute.** Single-file executables for Linux and Windows, a version that runs in the browser as WebAssembly, and portable C sources.
- **Agents.** An [MCP server](docs/mcp.md) with 57 tools: an agent designs, renders, simulates and uploads, and writes programs for boards without LVGL. [From a prompt to an app](docs/mcp-demo.md) is a recorded session.
- **The whole IDE in the browser** (work in progress, experimental but already usable): [open it](https://copper-and-code.github.io/copper-and-code-studio-web/), nothing to install. It is built in [a repository of its own](https://github.com/Copper-And-Code/copper-and-code-studio-web) that reuses the core of this one through Pyodide.
- **More than a preview on the PC.** In the simulator and in the executables MicroPython is a program of the operating system: an LVGL application can run commands, read and write any file, open sockets, start threads and call C libraries through `ffi`. A kiosk, a test bench or a dashboard on a Linux PC, in the same MicroPython as the board ([how](docs/pc-programs.md)).
- **Testing.** Visual tests of a project on a simulated clock, and a [self-test](docs/manual.md#self-test) in which the IDE drives itself with mouse and keyboard.

![The IDE with an industrial monitor running in its simulator, and the Files panel](docs/images/ide-simulator.png)

## Try it

The AppImage of the [release](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest) needs glibc 2.38 or later: Ubuntu 24.04, Debian 13, Fedora 39, Linux Mint 22 or newer.

Linux, from the sources, with Python 3.12 or later:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

Then **File → Open** and `examples/1024x600/eim-01/project.json`, and F5. Requirements, Windows, packages and the test suite are in [Building, testing and packaging](docs/development.md).

To see the IDE use itself, with a report of each step:

```bash
.venv/bin/copper-and-code-studio selftest --show
```

Without a board, the board firmware itself, with these examples, also runs on emulated chips in a [fork of Velxio](https://github.com/Copper-And-Code/velxio); [what that does and does not show](docs/status.md#the-board-firmware-in-an-emulator).

## Documentation

- [User manual](docs/manual.md), [boards](docs/boards.md), [publishing a game on the web](docs/publish-web.md)
- [MCP server](docs/mcp.md), [writing a block](docs/blocks.md)
- [Building and testing](docs/development.md), [building the packages](docs/packaging.md), [changelog](CHANGELOG.md)

## Copper and Code

This IDE is one of the projects of Copper and Code: [the landing page](https://copper-and-code.github.io/copper-and-code/) tells the whole of it.

| Repository | What it is |
|---|---|
| [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards) | MicroPython + LVGL firmware for ESP32-S3, ESP32-P4, RP2350 and STM32 boards |
| [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards) | The same for Linux boards |
| [copper-and-code-studio](https://github.com/Copper-And-Code/copper-and-code-studio) | This repository: the visual GUI builder, with simulator and MCP server |
| [copper-and-code-studio-web](https://github.com/Copper-And-Code/copper-and-code-studio-web) | The GUI builder in the browser |
| [velxio](https://github.com/Copper-And-Code/velxio) | A fork of [Velxio](https://github.com/davidmonterocrespo24/velxio) that runs the board firmware on emulated chips |

## Limits

Linux and Windows x86-64, and macOS as an experiment. User code is Python: C is exported as sources, not uploaded. On Windows the author started the package of 0.10.2 on Windows 11, in a virtual machine: an example in the simulator, with sound, and exported to a single file. The last one used there with a board is that of 0.9.10, and little else has been tried. The two hardware blocks have run on one board only. The full list is in [the status page](docs/status.md).

macOS is experimental: there is no package, Studio is built from its sources ([how](docs/development.md#on-a-mac)). It passes its tests on GitHub's Macs with Apple's chip, macOS 15 and 27, and nobody has tried it on a real Mac yet. If you do, [tell us how it went](https://github.com/Copper-And-Code/copper-and-code-studio/issues), good or bad.

## License

The IDE is licensed under GPL-3.0-or-later. Code generated for your projects and the components the IDE embeds in them are under MIT, so your products do not become GPL. See [LICENSING.md](LICENSING.md).

Built on [omnipython-lvgl](https://github.com/PyDevices/omnipython-lvgl) by PyDevices (contributor: [#6](https://github.com/PyDevices/omnipython-lvgl/pull/6), [#58](https://github.com/PyDevices/omnipython-lvgl/pull/58), [#60](https://github.com/PyDevices/omnipython-lvgl/pull/60)).

Copper and Code Studio is a personal project. Its author works at STMicroelectronics, which makes the chips of some of the boards it supports; the project is not part of that work and uses public documentation only. It is not sponsored or endorsed by ST or by any other manufacturer of the boards and chips named here; their names only identify the hardware.

It is not affiliated with or endorsed by MicroPython, LVGL or PyDevices, whose names belong to their owners.
