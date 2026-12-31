#!/usr/bin/env bash
# The AppImage to give out, built in a clean Ubuntu 24.04. PyInstaller copies into the package the
# libraries of the system it runs on: here they are Ubuntu's own, up to date, whoever builds it.
# It makes the archive of the sources too, for the release: see packaging/sources.py.
# Needs Docker and the runtimes already built; with sudo the files produced still go back to the user.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
# First what builds the package, then what goes into it. PyInstaller only warns about a library that is
# not installed: build.sh compares the result with linux-files.txt, and stops.
PACKAGES=(
    binutils ca-certificates curl file git libpython3.12t64 python3 python3-venv
    libasound2t64 libcups2t64 libegl1 libgl1 libgtk-3-0t64 libpulse0 libsdl2-2.0-0
    libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0
    libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon-x11-0
)

case "${1:-}" in
"")  # on the computer
    # In a worktree git keeps its data elsewhere: the build asks git which examples are tracked.
    GIT_DATA=$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)
    MOUNTS=(-v "$ROOT:$ROOT")
    case "$GIT_DATA/" in "$ROOT"/*) ;; *) MOUNTS+=(-v "$GIT_DATA:$GIT_DATA:ro") ;; esac
    docker run --rm --init "${MOUNTS[@]}" -w "$ROOT" -e OWNER="${SUDO_UID:-$(id -u)}" -e GROUP="${SUDO_GID:-$(id -g)}" \
        "$IMAGE" ./packaging/build_in_container.sh --install
    ;;
--install)  # in the container, as root
    export DEBIAN_FRONTEND=noninteractive
    sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/ubuntu.sources  # for sources.py
    apt-get update -qq
    apt-get upgrade -yqq > /dev/null  # the libraries of the image, as they are today
    apt-get install -yqq --no-install-recommends "${PACKAGES[@]}" > /dev/null
    install -d -o "$OWNER" -g "$GROUP" /tmp/build cache cache/pip-container
    HOME=/tmp/build exec setpriv --reuid "$OWNER" --regid "$GROUP" --clear-groups ./packaging/build_in_container.sh --build
    ;;
--build)  # in the container, as the user
    export PIP_CACHE_DIR="$ROOT/cache/pip-container" PIP_DISABLE_PIP_VERSION_CHECK=1
    python3 -m venv /tmp/build/venv
    # The dependencies alone: installing the project itself would leave its build files in the sources.
    python3 -c '
import tomllib
project = tomllib.load(open("pyproject.toml", "rb"))["project"]
print(*project["dependencies"], *project["optional-dependencies"]["packaging"], sep="\n")' > /tmp/build/requirements.txt
    /tmp/build/venv/bin/pip install --quiet -r /tmp/build/requirements.txt
    PYTHON=/tmp/build/venv/bin/python ./packaging/build.sh
    # Here and not in build.sh: the sources are those of the versions this container has.
    /tmp/build/venv/bin/python ./packaging/sources.py cache/sources dist
    ;;
*)
    echo "Usage: $0" >&2
    exit 2
    ;;
esac
