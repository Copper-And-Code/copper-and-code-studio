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
# omnipython-lvgl: the binding of LVGL, at the commit of the board repository's firmware (v9.6.3-cac.1: 9.6.3, LVGL 9.6, with the fix of a NULL from a constructor), from our fork
fetch omnipython-lvgl https://github.com/Copper-And-Code/omnipython-lvgl.git 2e14f26b860c3f8660f2924a470fd683816837a5
make -C "$DEPS/micropython/ports/unix" submodules
git -C "$DEPS/omnipython-lvgl" submodule update --init --depth=1 lvgl
make -C "$DEPS/micropython/mpy-cross" -j"$JOBS"
# os.dupterm, which the unix port leaves out: a program without pages shows its output on the display
# as on a board (ansiterm.py of copper-and-code-mcu-boards). It changes the VM state: rebuild from clean when it changes.
FLAGS="-DMICROPY_PY_OS_DUPTERM=1"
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
