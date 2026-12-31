# Building the packages

How to build the AppImage for Linux and the portable package for Windows, both from a Linux
computer. Packages are built by hand: the continuous integration runs the tests and builds no
package, because a package needs runtimes it does not compile.

## In short

With the runtimes already built, as on a computer where packages were made before:

```bash
./packaging/build_in_container.sh        # dist/Copper_and_Code_Studio-x86_64.AppImage
./packaging/build_windows_portable.sh    # dist/Copper_and_Code_Studio-<version>-portable-win64.zip
```

Then check them, see [Checking a package](#checking-a-package).

## What a package contains

The IDE, Python and Qt, and the **runtimes**: the programs that run a project outside the IDE.
They are compiled once and only again when their sources change (`native/`, `runtime/`, the
pinned versions of MicroPython and LVGL).

| Runtime | Built by | Used for | Output |
|---|---|---|---|
| Simulator for Linux | `runtime/build.sh` | the simulator panel, previews, visual tests | `runtime/out/lvsim-runtime`, `mpy-cross` |
| Launcher of single-file games, Linux | `runtime/build_onefile_portable.sh` | **Build Single-File Executable** | `runtime/out/lvsim-onefile` |
| Simulator for Windows | `runtime/build_windows.sh` | the same as the first, on Windows | `runtime/out-win64/*.exe`, `SDL2.dll` |
| Launcher of single-file games, Windows | `runtime/build_onefile_windows.sh` | single-file games for Windows, also built from Linux | `runtime/out-win64/lvsim-onefile.exe` |
| Runtime for the browser | `runtime/build_web.sh` | **Open in Browser** | `runtime/out-web/micropython.mjs`, `.wasm` |

Both packages carry all of them, because the IDE on one system builds games for the other.

## Prerequisites

Once for the computer:

```bash
sudo apt-get install build-essential pkg-config cmake libffi-dev libsdl2-dev xvfb \
    gcc-mingw-w64-x86-64 cabextract unzip curl
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,packaging]'
```

- **Docker**, for the AppImage, built in an Ubuntu 24.04 container, and for the Linux launcher
  of single-file games. The launcher is built in an Ubuntu 22.04 container so that the games also
  start on systems with an older C library.
- **Emscripten**, for the browser runtime. `runtime/build_web.sh` looks for `emcc` on the
  `PATH`, or for an emsdk in `cache/emsdk`; the runtime in use was built with Emscripten 7.0.0:

  ```bash
  git clone https://github.com/emscripten-core/emsdk cache/emsdk
  cache/emsdk/emsdk install 7.0.0 && cache/emsdk/emsdk activate 7.0.0
  ```

- Without MinGW installed from packages, a toolchain unpacked under `cache/w0-mingw` is used
  if present; `docs/windows-notes.md` says how it was made.

## Building the runtimes

In this order; each script fetches the pinned sources it needs under `.reference/`.

```bash
./runtime/build.sh                          # simulator for Linux, a few minutes the first time
sudo ./runtime/build_onefile_portable.sh    # Linux launcher, in Docker
./runtime/build_windows.sh                  # simulator for Windows
./runtime/build_onefile_windows.sh          # Windows launcher; after the previous one
./runtime/build_web.sh                      # runtime for the browser
```

`sudo` is needed only where Docker is not usable by your user; the files produced go back to
you. `runtime/build_onefile.sh` builds the Linux launcher without Docker: it is quicker, but
the games then need the C library of the computer that built it. `packaging/build.sh` prints
a warning when that is the case; the launcher of a package to be given out must be the one
from Docker.

**Rebuild from clean when the state of the VM changes.** The MicroPython makefiles do not
track configuration flags or new root pointers: a change to `MICROPY_*` flags or an
`MP_REGISTER_ROOT_POINTER` in `native/lvsim` leaves old objects in the build folders, and the
result fails in odd ways (on 2026-11-13: `ImportError: no module named 'sys_layer'` from the
launcher). Remove `runtime/out/build` and `runtime/out/build-onefile` (and the folders of the
other runtimes) before building again.

To see which C library the launcher needs:

```bash
objdump -T runtime/out/lvsim-onefile | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -1    # GLIBC_2.34
```

## The AppImage for Linux

```bash
./packaging/build_in_container.sh
```

A minute and a half, more the first time, when it downloads the wheels to `cache/pip-container/`.
PyInstaller copies into the package about a hundred libraries of the system it runs on, so the
package to give out is built in a clean Ubuntu 24.04: the image is pinned by its digest, updated
when the build starts, and the packages installed in it are written in the script.

Inside, it runs `packaging/build.sh`: PyInstaller with `packaging/copper-and-code-studio.spec`, the
check of [the list of the files](#the-lists-of-the-files), the AppDir and
[`appimagetool`](#appimagetool-and-its-runtime). It stops with a message if a runtime is missing.
Output: `dist/Copper_and_Code_Studio-x86_64.AppImage`, about 76 MB.

`./packaging/build.sh` alone builds the package with the libraries of this computer, in half a
minute: enough to try a change, not to give it out.

## The portable package for Windows

```bash
./packaging/build_windows_portable.sh
```

Under a minute after the first time, when it downloads to `cache/windows-portable/` the
embeddable Python 3.12.10, the Windows wheels of the pinned dependencies and Microsoft's
Visual C++ runtime. Of the wheels of Qt it takes only the files of
[the list](#the-lists-of-the-files). It compiles `Copper_and_Code_Studio.exe`, a small launcher with
the icon, with MinGW. Output: `dist/Copper_and_Code_Studio-<version>-portable-win64.zip`, about 52 MB.

The archive is extracted whole and started with `Copper_and_Code_Studio.exe`; Python need not be
installed. `Copper_and_Code_Studio_console.bat` starts the same program with a console, for the
command line and for diagnostics.

**Do not add ICU to this package.** Qt uses the `icuuc.dll` of Windows; a copy next to Qt hides
it and Qt does not load. Version 0.4 had this fault, and tests under Wine did not show it.

### appimagetool and its runtime

An AppImage is a small program, the runtime, followed by the files of the package: the runtime mounts
them and starts Studio. `appimagetool` puts the two together. `packaging/build.sh` downloads both to
`cache/` the first time, and checks their SHA-256 at every build:

| | Version | From |
|---|---|---|
| `appimagetool` | 1.9.1 | [AppImage/appimagetool](https://github.com/AppImage/appimagetool/releases/tag/1.9.1) |
| the runtime | 20251108 | [AppImage/type2-runtime](https://github.com/AppImage/type2-runtime/releases/tag/20251108) |

They are the last releases with a number, on 31 December 2026. Until 0.10.0 the build took the release
called `continuous`, whose files are replaced at every change of the project, and `appimagetool`
downloaded its own runtime, also `continuous`, at every build: the same sources could give another
package, with another program at its head, and nothing would have said so.

For a newer version, change its number and its SHA-256 at the top of `build.sh`, then start the
AppImage on a computer other than the one that built it.

## The lists of the files

`packaging/linux-files.txt` and `packaging/windows-files.txt` name every program and library of the
two packages, and what each one comes from: a package of Ubuntu, a wheel of Qt, Python, Microsoft's
runtime, SDL2, or Studio for what is built here. They cover the whole package, static libraries and the
files for other systems included. Both builds stop when the package and its list do not agree:

- `not in the list`: something new came in. If Studio needs it, add its line; if not, leave it out,
  in the `.spec` for Linux.
- `not in the package`: something is no longer there. On Linux it is most often a package missing from
  the list in `build_in_container.sh`, because PyInstaller only warns about a library it does not find.

On Windows the list also decides: a file of the wheels of Qt that is not in it stays out. Nothing here
tells that a DLL Studio needs was left out, only a run on Windows does. After a new version of
PySide6, look at what the DLLs of the list import.

Qt comes with much more than Studio uses. Left out of both packages are WebEngine, Quick and QML, PDF,
the 3D and chart modules, the virtual keyboard, FFmpeg and, on Windows, the software OpenGL
(`opengl32sw.dll`). Code that starts to use one of them works from the sources and not from a
package: put it in the list first.

## Checking a package

A package is not done until it has run.

**Linux.** From an empty folder, so that nothing comes from the sources:

```bash
dist/Copper_and_Code_Studio-x86_64.AppImage --version
dist/Copper_and_Code_Studio-x86_64.AppImage selftest          # RESULT: PASSED, 127 steps
```

**Windows.** Wine is not a check: it starts a program whose libraries lack functions, and
has hidden real faults. On a real Windows, after extracting the archive:

```
Copper_and_Code_Studio_console.bat --version
Copper_and_Code_Studio_console.bat selftest
```

then start `Copper_and_Code_Studio.exe` by double click: the IDE opens, the file and the taskbar show
the icon, and no console window flashes while working.

What to look at before giving a package out:

| Check | How |
|---|---|
| The version is the one meant | `--version` |
| The self-test passes | `selftest`, on both systems |
| The Linux launcher is the portable one | the `objdump` line above, on `runtime/out/lvsim-onefile` |
| No ICU in the Windows archive | `unzip -l dist/*.zip \| grep -ci 'icu.*dll'` gives 0 |
| The bundled examples are there and run | `selftest examples`, part of `selftest`: every example of File → Open Example is found, copied to a temporary folder, opened and started in the simulator, without the network (Forecast shows its demo data in the simulator); the shell runs only on Linux, where programs without pages run |
| Only tracked files among the examples | the build prints `left out, not tracked by git: …` for a file of an example folder that git does not track; build from a clean clone, where there is none |
| No file of the tests among the examples | in the extracted package, `find examples \( -name visual -o -name build -o -name dist -o -name demo.json -o -name 'showreel*.toml' -o -name 'mcp-*.json' \)` prints nothing |
| A game built by the package starts | `build project.json --profile release --single-file`, then the game with `--selftest` |
| The checksum is recorded | `sha256sum dist/Copper_and_Code_Studio-*` |

Record in [the status page](status.md) what was checked and on which system.

## The files for the IDE in the browser

The [IDE in the browser](https://github.com/Copper-And-Code/copper-and-code-studio-web) holds this
repository as a submodule at a tag, and downloads two files from the release of that tag instead
of building Emscripten itself:

| File | Contents | Made by |
|---|---|---|
| `lms-web-runtime-<tag>.zip` | `micropython.mjs`, `micropython.wasm` and the licence texts | `runtime/build_web.sh` here, then `node scripts/pack-runtime.mjs runtime <this repository>/runtime/out-web` in the web repository |
| `lms-mpy-cross-<tag>.zip` | `mpy-cross.mjs`, `mpy-cross.wasm` and the licence text of MicroPython | `scripts/build-mpy-cross-web.sh <micropython checkout> <emsdk> <folder>` and then `pack-runtime.mjs mpyCross <folder>`, in the web repository |

`pack-runtime.mjs` needs the web repository's submodule checked out at the new tag, writes the
zip into its `.cache/runtime/`, the same byte for byte on every run, and records its sha256 in
`runtime.lock.json`. Attach both zips to the release, with their lines in `SHA256SUMS.txt`,
**before** the web repository pushes the submodule at the new tag: its CI downloads them and
checks them against the lock. Their history and the reasons are in that repository's
`docs/upstream-requests.md`, requests 1 and 2.

## What is not done

- Binaries are not signed: Windows SmartScreen asks for **More info → Run anyway**.
- Releases are made by hand: no workflow builds or uploads the packages. The two packages, the two
  files for the browser and the checksums are attached to a GitHub release with `gh release create`.
- The AppImage is built on Ubuntu 24.04 and needs glibc 2.38 or later: it does not start on
  Ubuntu 22.04 or Debian 12. The self-test of the 0.7.0 package passed on Ubuntu 24.04, Debian 13, Fedora 43
  and Arch Linux, in containers without a display.

Licences and sources of what a package contains are in `packaging/NOTICE.txt` and
`THIRD_PARTY.md`. Pinned versions: MicroPython 1.29.0, LVGL 9.6.0, PySide6 6.12.0; see
`docs/target.md`.
