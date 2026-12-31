#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PYTHON=${PYTHON:-"$ROOT/.venv/bin/python"}
JOBS=${JOBS:-4}
# The tool that makes the AppImage, and the runtime it puts at its head, which the tool would download by
# itself, the newest every time: fixed versions, checked. Why these: docs/packaging.md.
APPIMAGETOOL=1.9.1
APPIMAGETOOL_SHA256=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
APPIMAGE_RUNTIME=20251108
APPIMAGE_RUNTIME_SHA256=2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d

fetch() {  # <address> <SHA-256> <file>: downloaded once, checked at every build
    if [ ! -f "$3" ]; then
        curl -fL --retry 3 "$1" -o "$3.part"
        mv "$3.part" "$3"
    fi
    if ! echo "$2  $3" | sha256sum --check --status; then
        echo "$3 is not the file expected from $1: its SHA-256 is not $2. Remove it to download it again." >&2
        return 1
    fi
}
test -x "$ROOT/runtime/out/lvsim-runtime"
test -x "$ROOT/runtime/out/mpy-cross"
test -x "$ROOT/runtime/out/lvsim-onefile"
test -f "$ROOT/runtime/out-win64/lvsim-onefile.exe" || { echo "The Windows launcher is missing: run runtime/build_onefile_windows.sh" >&2; exit 1; }
test -f "$ROOT/runtime/out-web/micropython.wasm" || { echo "The browser runtime is missing: run runtime/build_web.sh" >&2; exit 1; }
ONEFILE_GLIBC=$(objdump -T "$ROOT/runtime/out/lvsim-onefile" | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -1)
if [ "$(printf '%s\n' "$ONEFILE_GLIBC" GLIBC_2.34 | sort -V | tail -1)" != GLIBC_2.34 ]; then
    echo "Warning: single-file games will need $ONEFILE_GLIBC. To ship them to older systems too, run runtime/build_onefile_portable.sh." >&2
fi
mkdir -p "$ROOT/cache"
TOOL="$ROOT/cache/appimagetool-$APPIMAGETOOL-x86_64.AppImage"
RUNTIME="$ROOT/cache/appimage-runtime-$APPIMAGE_RUNTIME-x86_64"
fetch "https://github.com/AppImage/appimagetool/releases/download/$APPIMAGETOOL/appimagetool-x86_64.AppImage" "$APPIMAGETOOL_SHA256" "$TOOL"
fetch "https://github.com/AppImage/type2-runtime/releases/download/$APPIMAGE_RUNTIME/runtime-x86_64" "$APPIMAGE_RUNTIME_SHA256" "$RUNTIME"
chmod +x "$TOOL"
"$PYTHON" -m PyInstaller --noconfirm --clean --distpath "$ROOT/dist" --workpath "$ROOT/build/pyinstaller" "$ROOT/packaging/copper-and-code-studio.spec"
"$PYTHON" "$ROOT/packaging/package_files.py" check linux "$ROOT/dist/copper-and-code-studio/_internal"
"$PYTHON" "$ROOT/packaging/notices.py" linux "$ROOT/dist/copper-and-code-studio/_internal" "$ROOT/build/pyinstaller/copper-and-code-studio/PYZ-00.toc" "$RUNTIME"
APPDIR="$ROOT/build/AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/scalable/apps"
cp -a "$ROOT/dist/copper-and-code-studio" "$APPDIR/usr/bin/"
cp "$ROOT/packaging/AppRun" "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"
cp "$ROOT/packaging/copper-and-code-studio.desktop" "$APPDIR/copper-and-code-studio.desktop"
cp "$ROOT/packaging/copper-and-code-studio.desktop" "$APPDIR/usr/share/applications/"
cp "$ROOT/packaging/copper-and-code-studio.svg" "$APPDIR/copper-and-code-studio.svg"
cp "$ROOT/packaging/copper-and-code-studio.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/"
ARCH=x86_64 "$TOOL" --appimage-extract-and-run --runtime-file "$RUNTIME" "$APPDIR" "$ROOT/dist/Copper_and_Code_Studio-x86_64.AppImage"
