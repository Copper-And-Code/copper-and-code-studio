# Third-party components

This page is a summary. Each package has the whole list, written by its build: every program and library with its version, its licence, the text and the sources, in `licenses/third-party/LIST.md` of the Windows package and in `share/doc/copper-and-code-studio/licenses/third-party/LIST.md` of the AppImage. The build stops if a library has no notice there: see “The notices” in `docs/packaging.md`. The notices distributed with the application are in `packaging/NOTICE.txt`.

The sources of the parts under the LGPL and the GPL are in one archive, `Copper_and_Code_Studio-<version>-sources.tar`, attached to the [release](https://github.com/Copper-And-Code/copper-and-code-studio/releases) of the same version, from 0.10.1 on: Qt, PySide6, esptool, the libraries of Ubuntu and the runtime of the AppImage. The build of the AppImage makes it: see “The archive of the sources” in `docs/packaging.md`.

- **Qt 6.12.0 and PySide6 6.12.0**: LGPL-3.0-only for the modules used; separate libraries, which can be replaced. Sources: <https://download.qt.io/official_releases/qt/6.12/6.12.0/submodules/> (qtbase, qtimageformats, qtmultimedia, qtsvg, qttranslations and, for Linux, qtwayland) and <https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.0-src/pyside-setup-everywhere-src-6.12.0.tar.xz>. What they hold of others (FreeType, HarfBuzz, libjpeg, libpng, PCRE2, zlib and more) is in the list. LGPL text: <https://www.gnu.org/licenses/lgpl-3.0.txt>.
- **ICU 73.2**: Unicode licence, <https://github.com/unicode-org/icu/tree/release-73-2>; in the AppImage only, from the wheel of PySide6. On Windows Qt uses the one of the system.
- **The libraries of Ubuntu 24.04**: in the AppImage only, 108 packages under their own licences, many of them LGPL; the list has the version, the licence and the copyright file of each.
- **The runtime of the AppImage 20251108** (type2-runtime): MIT, <https://github.com/AppImage/type2-runtime/tree/20251108>. It has inside, linked statically, libfuse 3.15.0 (LGPL-2.1), squashfuse 0.5.2, Zstandard 1.5.6, zlib 1.3.1, mimalloc 2.1.7 and musl 1.2.5.
- **PyInstaller**: GPL-2.0-or-later with the Bootloader Exception, <https://github.com/pyinstaller/pyinstaller>; the program that starts the AppImage.
- **SDL2**: zlib, <https://www.libsdl.org>. The one inside the single-file launcher for Linux also holds `imKStoUCS.c` and `edid-parse.c` (MIT) and code from the headers of PipeWire (MIT) and from the Wayland protocols (MIT and HPND); `SDL2.dll` also holds the mathematical functions of Sun Microsystems.
- **LVGL**: MIT, <https://github.com/lvgl/lvgl>.
- **MicroPython**: MIT, <https://github.com/micropython/micropython>.
- **omnipython-lvgl** by PyDevices: MIT, <https://github.com/PyDevices/omnipython-lvgl>.
- **mpremote**: MIT, <https://github.com/micropython/micropython>.
- **pyserial**: BSD-3-Clause, <https://github.com/pyserial/pyserial>.
- **esptool**: GPL-2.0-or-later, <https://github.com/espressif/esptool>; IDE only, for Device → Install Firmware on the ESP32. Text in `packaging/licenses/GPL-2.0.txt`.
- **intelhex**: BSD-3-Clause, <https://github.com/python-intelhex/intelhex>; needed by esptool.
- **argcomplete**: Apache-2.0, <https://github.com/kislyuk/argcomplete>; in the AppImage only, for esptool.
- **packaging and platformdirs**: Apache-2.0 or BSD-2-Clause, <https://github.com/pypa/packaging>, and MIT, <https://github.com/tox-dev/platformdirs>.
- **QtAwesome and QtPy**: MIT, <https://github.com/spyder-ide/qtawesome> and <https://github.com/spyder-ide/qtpy>.
- **Material Design Icons 6.9.96**: Apache-2.0, <https://pictogrammers.com/library/mdi/>; IDE only. Only this font is packaged, not the others shipped with QtAwesome.
- **Material Design Icons 6.9.96, 73 icons** (`examples/480x480/ha-panel/ha_icons.ttf`, also inside its `project.json`): Apache-2.0, a subset made by `examples/480x480/ha-panel/make_icons.py`; the notice and the licence are in `examples/480x480/ha-panel/ICONS-LICENSE.txt`. The icons of the HA Panel: its tabs, scenes and notices.
- **Terminus Font** (`examples/shell/ansifont.py`, the 8×16 font of the shell's terminal): SIL Open Font License 1.1, text in `examples/shell/OFL.txt`. The shell is one of the examples the packages carry, in their `examples` folder with that text.
- **MinGW-w64 11.0.1 and GCC 13.2.0 runtimes**: linked inside the programs for Windows; <https://mingw-w64.org> and GCC Runtime Library Exception, <https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html>. winpthreads is not in them.
- **Emscripten 7.0.0**: MIT, <https://emscripten.org>; its C library, which is musl, and its SDL2 are inside the runtime for the browser.
- **Python**: PSF License, <https://docs.python.org/3/license.html>. The one of the Windows package is 3.12.10, with OpenSSL 3.0.16, SQLite 3.49.1, libffi 3.4.4, zlib 1.3.1, xz 5.2.5, bzip2 1.0.8, Expat 2.7.1 and mpdecimal 2.5.1.
- **Microsoft Visual C++ 2015-2022 Redistributable**: app-local runtime in the portable package, <https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist>.

For the tests only, not in the packages: **aioesphomeapi**, MIT, <https://github.com/esphome/aioesphomeapi>, the client library of Home Assistant, which checks `examples/480x480/ha-panel/native_api.py`; the message definitions of that module were read from it.

For macOS and the tests only, not in the packages: `copper_and_code_studio/fontconv.py` draws the fonts of a project with them on macOS, where there is no package and pip installs them from PyPI.

- **freetype-py 2.5.1**: BSD-3-Clause, <https://github.com/rougier/freetype-py>. Its wheel contains FreeType 2.13.2 (FreeType License or GPL-2.0-or-later) and HarfBuzz 8.3.0 ("Old MIT" license).
- **uharfbuzz 0.57.0**: Apache-2.0, <https://github.com/harfbuzz/uharfbuzz>. Its wheel contains HarfBuzz 15.0.0 ("Old MIT" license).

MSYS2 and w64devkit are detected but neither included nor installed automatically. Pinned versions are in `docs/target.md` and `pyproject.toml`.

Full texts are in `packaging/licenses/` and `copper_and_code_studio/gen/output/licenses/`. The latter are also copied into the apps exported by the IDE, because those contain LVGL, MicroPython and SDL2, with the parts of others inside them: AnimatedGIF, code128, LodePNG, printf, qrcodegen, the fonts Montserrat and Font Awesome 5, re1.5, uzlib and yuv2rgb. `Emscripten.txt` and `musl.txt` are copied into the version for the browser only. The MicroPython of the runtime for Linux has other parts too, Berkeley DB, littlefs, Mbed TLS and oofatfs, and the SDL2 of the single-file launcher has `imKStoUCS.c`, `edid-parse.c` and those of PipeWire and Wayland: their texts are in `licenses-unix/`. The runtime of MinGW-w64, in the programs for Windows, and the mathematical functions of `SDL2.dll` have theirs in `licenses-windows/`. Each export carries the texts of what it holds. A single-file executable links SDL2 statically and carries the same texts inside, printed by `--licenses`.
