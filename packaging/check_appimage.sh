#!/usr/bin/env bash
# The finished AppImage on an Ubuntu 24.04 with next to nothing installed: the self-test, a sound of the simulator,
# and the IDE on X11 and on Wayland. The loader writes down each library it looks for (LD_DEBUG=libs), also those Qt
# opens by itself, and loaded_libraries.py fails on one that is not found and is not in linux-optional.txt.
#   packaging/check_appimage.sh [the AppImage]       results in build/check-appimage. Needs Docker; about a minute.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SELF=packaging/check_appimage.sh
# What every computer with a desktop has: the screen, its graphics driver, a font. Nothing of Qt, GTK, SDL or sound.
BARE=(libgl1 libegl1 libx11-6 libxcb1 libx11-xcb1 fontconfig fonts-dejavu-core)
# In a second container, so that the first stays bare: two screens, and a sound card that records what it plays.
DESK=(xvfb weston pulseaudio pulseaudio-utils)

install_packages() {
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -yqq --no-install-recommends "$@" > /dev/null 2>&1
}
wait_for_the_desk() {
    for _ in $(seq 300); do
        [ -S /tmp/.X11-unix/X7 ] && [ -S /desk/wayland-7 ] && [ -S /desk/sound-card ] && return
        sleep 0.2
    done
    echo "The screens and the sound card did not start: see the logs in build/check-appimage/desk" >&2
    exit 1
}
as_owner() { setpriv --reuid "$OWNER" --regid "$GROUP" --clear-groups "$@"; }

case "${1:-}" in
--desk)
    install_packages "${DESK[@]}"
    chmod 1777 /tmp/.X11-unix
    install -d -o "$OWNER" -g "$GROUP" -m 700 /tmp/desk
    export HOME=/tmp/desk XDG_RUNTIME_DIR=/desk
    as_owner Xvfb :7 -ac -screen 0 1600x1000x24 > /desk/x11.log 2>&1 &
    as_owner weston --backend=headless --width=1600 --height=1000 --socket=wayland-7 --idle-time=0 > /desk/wayland.log 2>&1 &
    as_owner pulseaudio -n --exit-idle-time=-1 -L "module-null-sink sink_name=card" \
        -L "module-native-protocol-unix socket=/desk/sound-card auth-anonymous=1" > /desk/sound.log 2>&1 &
    wait_for_the_desk
    as_owner env PULSE_SERVER=unix:/desk/sound-card parec --raw --latency-msec=20 -d card.monitor > /desk/sound.raw &
    until [ -f /desk/end ]; do sleep 0.5; done
    ;;
--bare)
    install_packages "${BARE[@]}"
    wait_for_the_desk
    run() {  # <name> <variables of the screen...> -- <arguments of the self-test...>
        local name=$1 variables=() ; shift
        while [ "$1" != -- ]; do variables+=("$1"); shift; done; shift
        install -d -o "$OWNER" -g "$GROUP" "/out/$name" "/out/$name/log" "/tmp/home-$name"
        # NO_CLEANUP: the runtime leaves the extracted package, and what was tried can be looked for afterwards.
        as_owner env HOME="/tmp/home-$name" TMPDIR="/tmp/home-$name" LANG=C.UTF-8 NO_CLEANUP=1 PULSE_SERVER=unix:/desk/sound-card \
            LD_DEBUG=libs LD_DEBUG_OUTPUT="/out/$name/log/of" "${variables[@]}" \
            timeout 100 /studio.AppImage --appimage-extract-and-run selftest --output "/out/$name/report" "$@" > "/out/$name/output.txt" 2>&1 \
            && echo passed > "/out/$name/result" || echo "failed: $?" > "/out/$name/result"
    }
    # GNOME: there Qt opens its GTK theme, which brings GTK and what GTK opens.
    run hidden -- &
    run x11 DISPLAY=:7 QT_QPA_PLATFORM=xcb XDG_CURRENT_DESKTOP=GNOME -- --show components &
    run wayland WAYLAND_DISPLAY=/desk/wayland-7 XDG_RUNTIME_DIR=/desk QT_QPA_PLATFORM=wayland -- --show components &
    wait
    # Which of the files the loader tried are there: they can be asked only here.
    cat /out/*/log/* | sed -n 's/.*trying file=//p' | sort -u | while read -r file; do [ -e "$file" ] && echo "$file"; done > /out/there.txt || true
    chown "$OWNER:$GROUP" /out/there.txt
    touch /desk/end
    ;;
-*)
    echo "Usage: $0 [the AppImage]" >&2
    exit 2
    ;;
*)  # on the computer
    APPIMAGE=$(realpath "${1:-$ROOT/dist/Copper_and_Code_Studio-x86_64.AppImage}")
    IMAGE=$(sed -n 's/^IMAGE=//p' "$ROOT/packaging/build_in_container.sh")
    OUT=$ROOT/build/check-appimage
    rm -rf "$OUT"
    mkdir -p "$OUT/desk" "$OUT/x11-socket"
    WITH=(--rm --init -v "$ROOT:$ROOT:ro" -v "$OUT:/out" -v "$OUT/desk:/desk" -v "$OUT/x11-socket:/tmp/.X11-unix" -w "$ROOT" -e OWNER="$(id -u)" -e GROUP="$(id -g)")
    timeout 170 docker run "${WITH[@]}" "$IMAGE" "./$SELF" --desk > "$OUT/desk.log" 2>&1 &
    timeout 170 docker run "${WITH[@]}" -v "$APPIMAGE:/studio.AppImage:ro" "$IMAGE" "./$SELF" --bare || true
    [ -f "$OUT/desk/end" ] || touch "$OUT/desk/end"  # the other one ends by itself, unless this one stopped early
    wait
    python3 "$ROOT/packaging/loaded_libraries.py" "$OUT"
    ;;
esac
