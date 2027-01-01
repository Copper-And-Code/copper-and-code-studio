#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEPS="$ROOT/.reference"
SRC="$ROOT/runtime/src"
OUT="$ROOT/runtime/out"
JOBS=${JOBS:-4}
mkdir -p "$DEPS" "$SRC" "$OUT"

fetch() {
    local name=$1 url=$2 revision=$3
    if [ ! -d "$DEPS/$name/.git" ]; then
        git init -q "$DEPS/$name"
        git -C "$DEPS/$name" remote add origin "$url"
    fi
    git -C "$DEPS/$name" remote set-url origin "$url"  # a checkout made before a move of the repository follows it
    if ! git -C "$DEPS/$name" cat-file -e "$revision^{commit}" 2>/dev/null; then
        git -C "$DEPS/$name" fetch origin
    fi
    git -C "$DEPS/$name" checkout -q "$revision"
}

fetch micropython https://github.com/micropython/micropython.git v1.29.0
# omnipython-lvgl: the binding of LVGL, PyDevices' release v9.6.4 (LVGL 9.6.0), the one the board repository builds its firmware on
fetch omnipython-lvgl https://github.com/PyDevices/omnipython-lvgl.git 4e54885ecf36e2f57c8dfd17ad0c477841842aff
make -C "$DEPS/micropython/ports/unix" submodules
git -C "$DEPS/omnipython-lvgl" submodule update --init --depth=1 lvgl
make -C "$DEPS/micropython/mpy-cross" -j"$JOBS"
# os.dupterm, which the unix port leaves out: a program without pages shows its output on the display
# as on a board (ansiterm.py of copper-and-code-mcu-boards). It changes the VM state: rebuild from clean when it changes.
# The folder of this computer is not written in the program, here and in the other builds: rebuild from clean for this too.
FLAGS="-DMICROPY_PY_OS_DUPTERM=1 -ffile-prefix-map=$ROOT=."
if [ "$(uname)" = Darwin ]; then
    FLAGS="$FLAGS -include $ROOT/native/lvsim/macos_select.h"  # time.sleep() with the signals of lvsim.service
fi
make -C "$DEPS/micropython/ports/unix" -j"$JOBS" \
    USER_C_MODULES="$DEPS/omnipython-lvgl/ports/micropython $ROOT/native/lvsim" \
    CFLAGS_EXTRA="$FLAGS" \
    BUILD="$OUT/build"
cp "$OUT/build/micropython" "$OUT/lvsim-runtime"
cp "$DEPS/micropython/mpy-cross/build/mpy-cross" "$OUT/mpy-cross" 2>/dev/null || make -C "$DEPS/micropython/mpy-cross" -j"$JOBS" && cp "$DEPS/micropython/mpy-cross/build/mpy-cross" "$OUT/mpy-cross"
"$OUT/lvsim-runtime" -c 'import lvgl, lvsim; print("lvgl", lvgl.version_major(), lvgl.version_minor(), lvgl.version_patch())'
if [ "$(uname)" = Darwin ]; then
    echo "The launcher of single-file executables is not built on macOS."  # a game is added at its end, and Apple's signature forbids it
else
    JOBS="$JOBS" "$ROOT/runtime/build_onefile.sh"
fi
