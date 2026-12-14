# Getting started

!!! tip "Try it without installing"
    [The IDE in the browser](https://copper-and-code.github.io/copper-and-code-studio-web/) opens with nothing to install. It is a work in progress, experimental but already usable: projects are kept in the browser, and a board is reached over Web Serial, which Chrome and Edge have and Firefox and Safari do not. The rest of this page is about the IDE on the PC.

## Start from a package

The [release page](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest) has a
package for Linux, `Copper_and_Code_Studio-x86_64.AppImage`, and a portable one for Windows,
`Copper_and_Code_Studio-<version>-portable-win64.zip`. On Linux make the AppImage executable
(`chmod +x`) and start it; on Windows extract the zip and start `Copper_and_Code_Studio.exe`.
Neither needs Python or a compiler. The AppImage needs glibc 2.38 or later (Ubuntu 24.04,
Debian 13 or newer): on an older system, such as Ubuntu 22.04 or Debian 12, it does not start,
and you install from the sources. What was checked on each system is in [the status page](status.md).

## Install from the sources

On Linux you need Python 3.12 or later (with Python 3.11 PySide6 6.12.0 crashes), a C compiler, CMake, `pkg-config`, SDL2 development headers, and `xvfb` for headless simulator windows. The first runtime build also downloads the pinned SDL2 sources.

```bash
git clone https://github.com/Copper-And-Code/copper-and-code-studio.git
cd copper-and-code-studio
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

The full requirements and the Windows and packaging instructions are in [Building and testing](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md) on GitHub.

## Open a complete project

Choose **File → Open Example → EIM-01** under 1024×600. The IDE copies the example to a folder of
yours, by default `Copper and Code Studio/examples/EIM-01-1024x600` in your documents folder, and opens the copy;
press **F5**. The simulator runs the industrial monitor with the real LVGL runtime, including touch
input and sound. The menu has Forecast, Clock, EIM-01, Bricks and the shell, and its last entry
opens the other examples on GitHub.

From a clone of the repository you can also choose **File → Open** and select
`examples/1024x600/eim-01/project.json`: that opens the file of the repository itself.

## Create your first project

1. Choose **File → New**.
2. Drag a label and a button from the toolbox onto the page.
3. Double-click the button and add its Python event handler.
4. Press **F5** to try the page in the simulator.
5. Save the project as a single `.json` file.

The [first-project walkthrough](manual.md#2-your-first-project-in-five-minutes) includes the handler for a tap counter. Continue with the [user manual](manual.md), the [board guide](boards.md), or [Publishing on the web](publish-web.md).
