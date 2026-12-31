# Third-party components

The notices distributed with the application are in `packaging/NOTICE.txt`.

- **Qt and PySide6**: LGPL-3.0-only for the modules used; separate DLLs in the `_internal` folder. Sources: <https://code.qt.io/cgit/qt/> and <https://code.qt.io/cgit/pyside/pyside-setup.git/>. LGPL text: <https://www.gnu.org/licenses/lgpl-3.0.txt>.
- **FFmpeg**: LGPL-2.1 or later, included with Qt Multimedia for simulator sound; separate libraries in the package. Sources: <https://ffmpeg.org>.
- **SDL2**: zlib, <https://www.libsdl.org>.
- **LVGL**: MIT, <https://github.com/lvgl/lvgl>.
- **MicroPython**: MIT, <https://github.com/micropython/micropython>.
- **omnipython-lvgl** by PyDevices: MIT, <https://github.com/PyDevices/omnipython-lvgl>.
- **mpremote**: MIT, <https://github.com/micropython/micropython>.
- **pyserial**: BSD-3-Clause, <https://github.com/pyserial/pyserial>.
- **esptool**: GPL-2.0-or-later, <https://github.com/espressif/esptool>; IDE only, for Device → Install Firmware on the ESP32. Text in `packaging/licenses/GPL-2.0.txt`.
- **intelhex**: BSD-3-Clause, <https://github.com/python-intelhex/intelhex>; needed by esptool.
- **QtAwesome and QtPy**: MIT, <https://github.com/spyder-ide/qtawesome> and <https://github.com/spyder-ide/qtpy>.
- **Material Design Icons 6.9.96**: Apache-2.0, <https://pictogrammers.com/library/mdi/>; IDE only. Only this font is packaged, not the others shipped with QtAwesome.
- **Material Design Icons 6.9.96, 73 icons** (`examples/480x480/ha-panel/ha_icons.ttf`, also inside its `project.json`): Apache-2.0, a subset made by `examples/480x480/ha-panel/make_icons.py`; the notice and the licence are in `examples/480x480/ha-panel/ICONS-LICENSE.txt`. The icons of the HA Panel: its tabs, scenes and notices.
- **Terminus Font** (`examples/shell/ansifont.py`, the 8×16 font of the shell's terminal): SIL Open Font License 1.1, text in `examples/shell/OFL.txt`. The shell is one of the examples the packages carry, in their `examples` folder with that text.
- **MinGW-w64 / GCC runtime**: <https://mingw-w64.org> and GCC Runtime Library Exception, <https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html>.
- **Python**: PSF License, <https://docs.python.org/3/license.html>.
- **Microsoft Visual C++ 2015-2022 Redistributable**: app-local runtime in the portable package, <https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist>.

For the tests only, not in the packages: **aioesphomeapi**, MIT, <https://github.com/esphome/aioesphomeapi>, the client library of Home Assistant, which checks `examples/480x480/ha-panel/native_api.py`; the message definitions of that module were read from it.

For macOS and the tests only, not in the packages: `copper_and_code_studio/fontconv.py` draws the fonts of a project with them on macOS, where there is no package and pip installs them from PyPI.

- **freetype-py 2.5.1**: BSD-3-Clause, <https://github.com/rougier/freetype-py>. Its wheel contains FreeType 2.13.2 (FreeType License or GPL-2.0-or-later) and HarfBuzz 8.3.0 ("Old MIT" license).
- **uharfbuzz 0.57.0**: Apache-2.0, <https://github.com/harfbuzz/uharfbuzz>. Its wheel contains HarfBuzz 15.0.0 ("Old MIT" license).

MSYS2 and w64devkit are detected but neither included nor installed automatically. Pinned versions are in `docs/target.md` and `pyproject.toml`.

Full texts are in `packaging/licenses/` and `copper_and_code_studio/gen/output/licenses/`. The latter are also copied into executables built with the IDE, because those contain LVGL, MicroPython and SDL2. A single-file executable links SDL2 statically and carries the same texts inside, printed by `--licenses`.
