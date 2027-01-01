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
- `needed and not in the package`: a file asks for a library that is neither in the package nor of the
  system. Of the system are, on Linux, the few names in `OF_THE_SYSTEM` of `package_files.py`, which every
  computer with a desktop has, and on Windows the DLLs of `packaging/windows-system.txt`. On a computer that has
  the library the package works, so running it there does not tell. See
  [what each check sees](#what-each-check-of-the-libraries-sees).

On Windows the list also decides: a file of the wheels of Qt that is not in it stays out.

Qt comes with much more than Studio uses. Left out of both packages are WebEngine, Quick and QML, PDF,
the 3D and chart modules, the virtual keyboard, FFmpeg and, on Windows, the software OpenGL
(`opengl32sw.dll`). Code that starts to use one of them works from the sources and not from a
package: put it in the list first.

## The notices

Each package carries the list of what it holds of others: every program and library of its list of
files, with the version, the licence, where the licence was read, the text and the sources. It is
`LIST.md` in `licenses/third-party/` for Windows, and in
`share/doc/copper-and-code-studio/licenses/third-party/` inside `_internal` for the AppImage.
`packaging/notices.py` writes it in both builds, right after the check of the files. `THIRD_PARTY.md`
and `packaging/NOTICE.txt` are summaries of it. It gathers facts from the files, and is not legal advice.

What it says comes from three places:

- **the computer that builds**: the versions of the Ubuntu packages, asked to `dpkg-query`, and their
  `/usr/share/doc/<package>/copyright` files, copied. `build_in_container.sh` updates Ubuntu before
  building, so these change by themselves. The versions and the texts of the Python packages come from
  their metadata, and the one of the Visual C++ runtime from its DLLs;
- **`packaging/notices.toml`**: what a person read. For an Ubuntu package, the licence of the library and
  the line of the copyright file that says it, with the text of that line. For the rest, version,
  licence, sources and files, written one by one;
- **`packaging/notices/`**: the texts that do not come with the packages, and in `qt/` what the sources
  of Qt list in their `qt_attribution.json` files, for the modules of the packages.

The build stops, and says what to do, when:

- a file of the lists has no notice: read its licence, then add it to `notices.toml`;
- the line of a copyright file no longer has the text written in `notices.toml`: Ubuntu changed the file.
  Read it again, then correct the line, and the licence if it changed;
- a file does not hold the version written in `notices.toml`: a new Python, SDL2 or AppImage runtime.
  Correct the version, and take its text again;
- a Python package has no notice, or its metadata names another licence.

Each version says how it was found, and `LIST.md` keeps the two kinds apart. In `notices.toml` a part has
`version_read` when the package says it: `dpkg-query`, the metadata of a wheel, a text in the file. It has
`version_rebuilt` when somebody worked it out from something else, such as the build script of Python for
libffi, or the analysis of a file whose build log is gone. Do not write `version_read` for what the file
does not say.

Qt calls some of its parts optional: a build can be without them, or use the library of the system.
`[qt.seen.linux]` and `[qt.seen.windows]` say what of each one is in the file of the package: a text, the
bytes of a table of its sources, or the name of the library Qt asks for instead. The build looks for it
again, and stops if it is not there. An optional part without a line there is not left out: `LIST.md` puts
it in a section of its own, “not verified whether in this build”.

After a new version of PySide6: extract the sources of the modules in `[qt.sources]` of `notices.toml`
and of pyside-setup side by side in a folder, each in a folder with the name of its module, then:

```bash
packaging/notices.py qt <that folder>
```

It writes `packaging/notices/qt/` again. Look at what changed with `git diff`: an entry that is for
Windows or Linux alone goes in `[qt.only]`, and one that is in neither package in `[qt.left_out]`, with
the reason. Then look for the optional parts in the new libraries, and correct `[qt.seen]`.

When `APPIMAGE_RUNTIME` changes, everything inside it is to be looked at again.

## The archive of the sources

`build_in_container.sh` also makes `dist/Copper_and_Code_Studio-<version>-sources.tar`, with the sources
of what the two packages hold under the LGPL and the GPL. `packaging/sources.py` makes it, after the
AppImage and in the same container: the versions of the Ubuntu packages are the ones `dpkg-query` gives
there, and a container started later could have others. It goes to the release with the packages, from
the same build as the AppImage: `NOTICE.txt` and `LIST.md` send whoever wants the sources there, and
[`packaging/release.py`](#making-a-release) makes no release without it. A package given out for a trial is in no
release: give the archive of its build with it.

It has:

- **`ubuntu/`**: the `.dsc` and the tarballs of each package of `linux-files.txt` whose licence in
  `notices.toml` names the GPL or the LGPL, as `apt-get source` downloads them. `[left_out]` of
  `packaging/sources.toml` names the ones that stay out, with the reason: their licence offers another
  one, or has an exception;
- **`qt/`**: the modules of Qt in the packages, and pyside-setup;
- **`esptool/`**: esptool, and the programs it sends to a chip, whose sources are in another repository.
  For a new esptool, look at `targets/stub_flasher/1/README.md` of its wheel: it names their release;
- **`appimage-runtime/`**: libfuse, which is LGPL and linked statically, with type2-runtime, which has its
  patch and the scripts of its build, and the sources of the other libraries linked with it;
- `README.txt`, which says what is what, and `SHA256SUMS`.

Every file is checked by its SHA-256, also the ones already downloaded: for Ubuntu with the index of its
archive, whose signature apt checks; for the others with the sum written in `sources.toml`. The build
stops at another sum, and when Ubuntu no longer has the source of a version. The downloads stay in
`cache/sources/`. A new version of Qt, of esptool or of the runtime of the AppImage needs its addresses and its sums
in `sources.toml`: the tests compare them with `notices.toml` and `pyproject.toml`.

## Checking a package

A package is not done until it has run.

**Linux.** From an empty folder, so that nothing comes from the sources:

```bash
dist/Copper_and_Code_Studio-x86_64.AppImage --version
dist/Copper_and_Code_Studio-x86_64.AppImage selftest          # RESULT: PASSED, 127 steps
```

Then on an Ubuntu that has next to nothing, in a container, with Docker:

```bash
packaging/check_appimage.sh                                   # about a minute; results in build/check-appimage
```

It runs the whole self-test, then the IDE on X11, with the GTK theme GNOME asks for, and on Wayland. The screens and
the sound card are in a second container, so that nothing is installed next to the AppImage. The simulator plays
a note, and the check fails if it does not arrive at the sound card. The loader writes down every library it looks
for: one that is not found, and is not in `packaging/linux-optional.txt` with the reason why Studio does without it,
is a failure.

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

### What each check of the libraries sees

| Check | When | Sees | Does not see |
|---|---|---|---|
| The lists of the files | in both builds | a program or a library that came in or went away | whether what is in the list is enough |
| What the files ask for, Linux: the `NEEDED` names of each program and library | in the build | a library that is missing for any file of the package, also for a part nobody tried | a library opened by the code while it runs (`dlopen`); one that is in the package, but in a folder where the loader does not look; one in a version without a function that is needed; a wrong name in `OF_THE_SYSTEM`: `libwayland-egl` was there, and not every computer has it |
| What the files ask for, Windows: the import table and the delay-load table of each `.exe`, `.dll` and `.pyd` | in the build | a DLL that is missing, or that is in a folder where Windows does not look for it: next to the file, next to `python.exe`, `PySide6`, `shiboken6` | a DLL opened by the code (`LoadLibrary`), as Qt does with its plugins and with some of Windows; one without a function that is needed; a DLL of `windows-system.txt` that an edition of Windows does not have, such as Media Foundation in the N editions; the DLLs of the programs for Linux in the package, which are not read |
| `check_appimage.sh`: the log of the loader on a bare Ubuntu | by hand, before a release | the libraries opened by the code too, by Studio, Qt, GTK, SDL2 and the programs Studio starts, and that a sound arrives | what the self-test does not do: printing, a download, the file dialogs of the system, a board on a serial port; a file opened by its full path, as Qt's plugins, when it is the plugin itself that is missing; files that are not libraries, such as the keyboard layouts of `xkb-data`; the graphics card, because the container has none; other distributions |

Nothing of the kind of `check_appimage.sh` exists for Windows: only a run on a real one tells the rest.

## Making a release

Releases are made by hand: no workflow builds or uploads the packages.

1. In a pull request: the new version in `copper_and_code_studio/__init__.py`, the changelog, and what was tried in
   [the status page](status.md). Merge it.
2. Put the tag on that commit: `git tag -a v<version> -m "Copper and Code Studio <version>"`, then
   `git push origin v<version>`.
3. From a clean clone at the tag: [the runtimes](#building-the-runtimes), `packaging/build_in_container.sh` and
   `packaging/build_windows_portable.sh`. Then [check the packages](#checking-a-package), with `packaging/check_appimage.sh` too.
4. Make the two [files for the IDE in the browser](#the-files-for-the-ide-in-the-browser), and the kits of the boards with
   [`tools/board_kit.py`](development.md).
5. Put all of them in one folder, `dist/release-<version>`, with the two packages and the archive of the sources, and
   write their sums there: `sha256sum *.AppImage *.zip *.tar > SHA256SUMS.txt`.
6. Write the notes in a file outside that folder: every file in it goes to the release. Then, with `gh` signed in:

```bash
packaging/release.py check dist/release-<version>
packaging/release.py create dist/release-<version> notes.md
```

`check` only looks. `create` looks again, and then runs:

```bash
gh release create v<version> -R Copper-And-Code/copper-and-code-studio --verify-tag \
    --title "Copper and Code Studio <version>" --notes-file notes.md \
    Copper_and_Code_Studio-x86_64.AppImage \
    Copper_and_Code_Studio-<version>-portable-win64.zip \
    Copper_and_Code_Studio-<version>-sources.tar \
    SHA256SUMS.txt   # and the other files of the folder
```

Do not run that command by hand: the packages say that the archive of the sources is in the release of their version,
and the script is what keeps it true. It makes no release when:

- the archive of the sources, one of the two packages or `SHA256SUMS.txt` is missing or empty;
- the version in `copper_and_code_studio/__init__.py` has a release already, or the draft of one. The files of a
  release are not replaced: a correction is a new version;
- a file of the folder is not in `SHA256SUMS.txt`, or the other way round, or its sum is another;
- the `LIST.md` in a package does not name this archive: the name of the AppImage does not have the version, and one
  of before looks the same;
- a package has a library of Ubuntu whose source, in that version, is not in the archive: they are of two builds;
- GitHub does not answer.

It does not compare the sources of Qt, esptool and the runtime of the AppImage with the packages, which the tests do
with the lists they are made from, and it does not start the packages.

Then build the site again, from the clone at the tag, with `tools/build_site.py`, and publish it with
`tools/publish_site.sh`: its home page names the version, and its demos are exports made by that version. The build
stops when a `.mpy` of a demo holds `/opt/`, `/home/` or the folder of the build, and when `demos/licenses/` lacks one
of the texts an export for the browser has.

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
- The AppImage is built on Ubuntu 24.04 and needs glibc 2.38 or later: it does not start on
  Ubuntu 22.04 or Debian 12. The self-test of the 0.7.0 package passed on Ubuntu 24.04, Debian 13, Fedora 43
  and Arch Linux, in containers without a display.

Licences and sources of what a package contains are in `packaging/NOTICE.txt` and
`THIRD_PARTY.md`. Pinned versions: MicroPython 1.29.0, LVGL 9.6.0, PySide6 6.12.0; see
`docs/target.md`.
