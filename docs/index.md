# Copper and Code Studio

**Copper and Code Studio** — a visual GUI builder for MicroPython and LVGL. Formerly LVGL MPY Studio.

Copper and Code Studio is a desktop IDE for building graphical interfaces with LVGL 9.6 and MicroPython. Design pages visually, write event handlers in Python, and run the application in a simulator that uses the real LVGL library.

<div class="home-feature" markdown>
<div class="home-feature-text" markdown>

## A Home Assistant wall panel

**HA Panel** turns a 4-inch ESP32 touch screen into a device that Home Assistant adds like any
ESPHome device: lights, plugs, rooms, weather, energy, scenes and automations in tabs, notices with answers that go
back to your automations, sounds, and an encrypted connection. It is MicroPython, speaking the
ESPHome native API, and it was built by an AI agent through the MCP server of Studio.

Tried on a board with a real Home Assistant, including a WiFi outage and a restart: a working
prototype, with what is still to be tried written down.

[Read the guide](ha-panel.md){ .md-button .md-button--primary }
[Try it in your browser](demos/ha-panel/){ .md-button }

Also in [Deutsch](ha-panel-de.md)

</div>
<div class="home-feature-image" markdown>

![A notice of HA Panel over the screen, with two answers](images/ha-panel-notice.png)

</div>
</div>

The same project can be uploaded to a supported board, exported as portable C sources, built as a standalone application, or published in the browser through WebAssembly. AI agents can perform the complete workflow through the MCP server.

On the PC the same MicroPython is a program of the operating system: an application can run commands, read and write files, open sockets and call C libraries. See [Files, commands and the network on the PC](pc-programs.md).

**The whole IDE in the browser** is a work in progress, experimental but already usable: [open it](https://copper-and-code.github.io/copper-and-code-studio-web/), nothing to install. It is built in [a repository of its own](https://github.com/Copper-And-Code/copper-and-code-studio-web) that reuses the core of this one.

![The IDE with an industrial monitor running in its simulator, and the Files panel](images/ide-simulator.png)

> **Status: 0.10.0 ([download](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest)).** The automated tests are many and human testing is scarce: much has been written and checked by machine, and little has been used by people. [What is verified, and how](status.md) describes each area.

<div class="home-grid" markdown>
<div class="home-card" markdown>

## Documentation

Install the IDE, create the first project, and learn how to publish it.

[Getting started](getting-started.md){ .md-button .md-button--primary }
[User manual](manual.md){ .md-button }

</div>
<div class="home-card" markdown>

## Browser demos

Try applications and games built with Copper and Code Studio, running on a shared WebAssembly runtime.

[Open the gallery](demos.md){ .md-button .md-button--primary }
[Watch the videos](videos.md){ .md-button }

</div>
<div class="home-card" markdown>

## Project evaluation

Examine the architecture, development method, recorded decisions, and current verification limits.

[The stack](stack.md){ .md-button .md-button--primary }
[What is verified](status.md){ .md-button }

</div>
</div>
