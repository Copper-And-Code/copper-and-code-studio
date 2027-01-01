#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
CACHE="$ROOT/cache/windows-portable"
WHEELS="$CACHE/wheels"
BUILD="$ROOT/build/windows-portable"
OUT="$BUILD/Copper_and_Code_Studio"
PYTHON_VERSION=3.12.10
PYTHON_ARCHIVE="$CACHE/python-$PYTHON_VERSION-embed-amd64.zip"
VC_REDIST="$CACHE/vc_redist.x64.exe"
VC_URL="https://aka.ms/vs/17/release/vc_redist.x64.exe"
HOST_PYTHON=${PYTHON:-"$ROOT/.venv/bin/python"}
# From $ROOT: the version of this tree, not that of the Studio installed in the Python or of the folder it is run from.
IDE_VERSION=$(cd "$ROOT" && "$HOST_PYTHON" -c 'from copper_and_code_studio import __version__; print(__version__)' | tail -n 1)

mkdir -p "$WHEELS"
if [ ! -f "$PYTHON_ARCHIVE" ]; then
    curl -fL --retry 3 "https://www.python.org/ftp/python/$PYTHON_VERSION/python-$PYTHON_VERSION-embed-amd64.zip" -o "$PYTHON_ARCHIVE"
fi
if [ ! -f "$VC_REDIST" ]; then
    curl -fL --retry 3 "$VC_URL" -o "$VC_REDIST"
fi
if ! compgen -G "$WHEELS/qtawesome-*.whl" >/dev/null; then
    # PySide6 alone would bring Qt WebEngine and Qt PDF too, which Studio does not use.
    "$HOST_PYTHON" -m pip download --dest "$WHEELS" --only-binary=:all: --platform win_amd64 \
        --python-version 3.12 --implementation cp --abi cp312 \
        PySide6_Essentials==6.12.0 PySide6_Addons==6.12.0 shiboken6==6.12.0 mpremote==1.29.0 pyserial==3.5 qtawesome==1.4.2 intelhex==2.3.0
fi
if ! compgen -G "$WHEELS/esptool-*.whl" >/dev/null; then
    # esptool is published only as source: pure Python, so a wheel built here serves Windows too.
    # --no-deps: Install Firmware needs only esptool itself, pyserial and intelhex.
    "$HOST_PYTHON" -m pip wheel --no-deps --wheel-dir "$WHEELS" esptool==4.14.0
fi
if ! command -v x86_64-w64-mingw32-gcc >/dev/null 2>&1; then
    export PATH="$ROOT/cache/w0-mingw/sysroot/usr/bin:$PATH"
fi

VC_EXTRACT="$CACHE/vcredist-extract"
VC_RUNTIME="$CACHE/vc-runtime-x64"
rm -rf "$VC_EXTRACT" "$VC_RUNTIME"
mkdir -p "$VC_EXTRACT" "$VC_RUNTIME"
cabextract -q -d "$VC_EXTRACT" "$VC_REDIST"
for archive in "$VC_EXTRACT"/*; do
    contents=$(cabextract -l "$archive" 2>/dev/null || true)
    case "$contents" in
        *msvcp140.dll_amd64*)
            cabextract -q -d "$VC_RUNTIME" "$archive"
            break
            ;;
    esac
done
if [ ! -f "$VC_RUNTIME/msvcp140.dll_amd64" ]; then
    printf 'Visual C++ x64 runtime not found in %s\n' "$VC_REDIST" >&2
    exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT/python/Lib/site-packages" "$OUT/runtime/out-win64" "$OUT/docs" "$OUT/.reference/omnipython-lvgl"
unzip -q "$PYTHON_ARCHIVE" -d "$OUT/python"
printf 'python312.zip\n.\n..\nLib\\site-packages\nimport site\n' > "$OUT/python/python312._pth"
for wheel in "$WHEELS"/*.whl; do
    case "$(basename "$wheel")" in pyside6*|shiboken6*) continue ;; esac
    unzip -q -o "$wheel" -d "$OUT/python/Lib/site-packages"
done
# Of Qt, only the files written in windows-files.txt.
"$HOST_PYTHON" "$ROOT/packaging/package_files.py" unpack "$WHEELS" "$OUT/python/Lib/site-packages"
for path in "$VC_RUNTIME"/*.dll_amd64; do
    name=$(basename "$path" _amd64)
    cp "$path" "$OUT/python/$name"
done
# Only the font the IDE uses: the others in QtAwesome have different licences.
find "$OUT/python/Lib/site-packages/qtawesome/fonts" -type f ! -name 'materialdesignicons6*' -delete
# No ICU here: Qt6Core imports the unversioned names (ucnv_open, ...) from the
# icuuc.dll of Windows. A copy next to Qt hides that one, and the redistributable
# builds only export versioned names (ucnv_open_72), so Qt would not load.

tar -C "$ROOT" --exclude=__pycache__ --exclude='*.pyc' -cf - copper_and_code_studio | tar -xf - -C "$OUT"
cp "$ROOT/packaging/launcher.py" "$OUT/"
for name in lvsim-runtime.exe lvsim-standalone.exe lvsim-onefile.exe mpy-cross.exe SDL2.dll liblvgl.a; do
    cp "$ROOT/runtime/out-win64/$name" "$OUT/runtime/out-win64/"
done
cp -a "$ROOT/runtime/out-win64/SDL2" "$OUT/runtime/out-win64/"
mkdir -p "$OUT/runtime/out"
cp "$ROOT/runtime/out/lvsim-onefile" "$OUT/runtime/out/"  # games for Linux built on Windows
mkdir -p "$OUT/runtime/out-web"
cp "$ROOT/runtime/out-web/micropython.mjs" "$ROOT/runtime/out-web/micropython.wasm" "$OUT/runtime/out-web/"
cp -r "$ROOT/runtime/web" "$OUT/runtime/"
cp "$ROOT/runtime/display_driver.py" "$OUT/runtime/"
mkdir -p "$OUT/runtime/program"  # programs without pages: Run in the Browser builds pages from it
cp "$ROOT"/runtime/program/*.py "$OUT/runtime/program/"
cp -a "$ROOT/native" "$OUT/"
# Only what is needed to build the C target.
mkdir -p "$OUT/.reference/omnipython-lvgl/lvgl"
cp -a "$ROOT/.reference/omnipython-lvgl/lvgl/src" "$ROOT/.reference/omnipython-lvgl/lvgl/include" "$OUT/.reference/omnipython-lvgl/lvgl/"
for name in lvgl.h lvgl_private.h lv_version.h LICENCE.txt COPYRIGHTS.md; do
    cp "$ROOT/.reference/omnipython-lvgl/lvgl/$name" "$OUT/.reference/omnipython-lvgl/lvgl/"
done
cp "$ROOT/.reference/omnipython-lvgl/lv_conf.h" "$OUT/.reference/omnipython-lvgl/"
cp "$ROOT/docs/target.md" "$ROOT/docs/boards.md" "$ROOT/docs/boards.it.md" "$ROOT/docs/windows-c.md" "$OUT/docs/"
cp "$ROOT/packaging/NOTICE.txt" "$ROOT/THIRD_PARTY.md" "$ROOT/README.md" "$ROOT/LICENSE" "$ROOT/LICENSE-MIT.txt" "$ROOT/LICENSING.md" "$OUT/"
# The examples of File → Open Example, without the files of the tests.
(cd "$ROOT" && "$HOST_PYTHON" -m copper_and_code_studio.core.examples "$OUT/examples")
mkdir -p "$OUT/licenses"
cp "$ROOT"/packaging/licenses/* "$ROOT"/copper_and_code_studio/gen/output/licenses{,-unix,-windows}/* "$OUT/licenses/"

# The icon of the .exe: Explorer shows the first icon resource of the file.
x86_64-w64-mingw32-windres -I "$ROOT/copper_and_code_studio" "$ROOT/packaging/windows_launcher.rc" -O coff -o "$BUILD/windows_launcher_icon.o"
x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -mwindows -municode -static-libgcc \
    "$ROOT/packaging/windows_launcher.c" "$BUILD/windows_launcher_icon.o" -o "$OUT/Copper_and_Code_Studio.exe"
printf '@echo off\r\n"%%~dp0python\\python.exe" -m copper_and_code_studio %%*\r\n' > "$OUT/Copper_and_Code_Studio_console.bat"
printf '%s\r\n' 'Copper and Code Studio - portable Windows x86-64 version' '' \
    'Start Copper_and_Code_Studio.exe. Do not move files out of this folder.' \
    'For terminal diagnostics use Copper_and_Code_Studio_console.bat.' \
    'The MicroPython Debug target needs no toolchain.' \
    'For the C target see docs/windows-c.md.' > "$OUT/README.txt"

"$HOST_PYTHON" "$ROOT/packaging/package_files.py" check windows "$OUT"
"$HOST_PYTHON" "$ROOT/packaging/notices.py" windows "$OUT" "$VC_EXTRACT"
mkdir -p "$ROOT/dist"
ARCHIVE="$ROOT/dist/Copper_and_Code_Studio-$IDE_VERSION-portable-win64"
rm -f "$ARCHIVE.zip"
"$HOST_PYTHON" -c 'import shutil, sys; shutil.make_archive(sys.argv[1], "zip", root_dir=sys.argv[2], base_dir="Copper_and_Code_Studio")' "$ARCHIVE" "$BUILD"
printf 'Portable package: %s.zip\n' "$ARCHIVE"
