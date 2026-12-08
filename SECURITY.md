# Security

## Reporting a vulnerability

Report it in private, by email to **copper.e.code@gmail.com**, not in a public issue. Say what
is affected, the version, and how to reproduce it. This is a personal project kept by one
person, and there is no bounty.

## What is in scope

- The IDE in this repository: the project files it reads, the code it generates, the upload to a
  board, the simulator and the local servers it opens on `127.0.0.1` (the simulator's connection
  and the preview of games in the browser).
- The MCP server (`copper-and-code-studio mcp`), which an agent runs on stdio: it can change
  projects, run code in the simulator and act on a connected board, by design.
- The examples, and in particular those that talk on the network: the
  [Home Assistant panel](docs/ha-panel.md), whose encryption was written for this project and
  reviewed by no one else (the guide says what it is meant to resist and what not), and the photo
  upload of the Photo Frame.
- The packages published in the releases.

## What is not

- The firmware of the boards: report it to
  [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards) or
  [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards),
  at the same address.
- The IDE in the browser:
  [copper-and-code-studio-web](https://github.com/Copper-And-Code/copper-and-code-studio-web),
  at the same address.
- MicroPython, LVGL, omnipython-lvgl, Qt and the other projects this one uses: report to them.
- The code a user writes in a project, and what an agent does through the MCP server when it is
  allowed to.

## Supported versions

Only the latest release. A fix goes into the next one.
