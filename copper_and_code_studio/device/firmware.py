# SPDX-License-Identifier: GPL-3.0-or-later
"""Device → Install Firmware: which firmware goes on a board, where it comes from and how it is written.

The firmware is MicroPython with LVGL from a release of the board repository, checked against the
SHA256SUMS of that release, or a file the user chooses. Each board has its own way in:

- esptool over the serial port, for the ESP32 boards; esptool comes with the IDE;
- dfu-util over the board's own USB, for the STM32H743 boards, from the ROM bootloader; dfu-util
  is a program of the system;
- a copy of the .uf2 file to the drive the RP2350 shows in its bootloader.

Nothing here touches a board by itself: the dialog runs the commands this module gives, after the
user has confirmed.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import urllib.request

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.platform import IS_WINDOWS

BOARDS_REPOSITORY = "https://github.com/Copper-And-Code/copper-and-code-mcu-boards"
RELEASE = "v0.1.18"          # the firmware of the board repository that this version of the IDE installs
DFU_DEVICE = "0483:df11"    # the ROM bootloader of the STM32, in DFU mode

ESPTOOL, DFU, UF2 = "esptool", "dfu", "uf2"
SUFFIXES = {ESPTOOL: ".bin", DFU: ".dfu", UF2: ".uf2"}

# Profile id → how its firmware is written and the name of the file in a release ({release} is its tag).
BOARDS = {
    "esp32_4848s040_480": {"method": ESPTOOL, "file": "ESP32_4848S040-{release}.bin", "chip": "esp32s3", "address": "0x0"},
    "jc1060p470_1024x600": {"method": ESPTOOL, "file": "JC1060P470-{release}.bin", "chip": "esp32p4", "address": "0x2000"},
    "stm32h7_core_v1_0_1024x600": {"method": DFU, "file": "STM32H7_CORE-V10-{release}.dfu"},
    "stm32h7_core_v1_3_1024x600": {"method": DFU, "file": "STM32H7_CORE-V13-{release}.dfu"},
    "dev190806042_1024x600": {"method": DFU, "file": "DEV190806042-{release}.dfu"},
    "fk743m5_xih6_1024x600": {"method": DFU, "file": "FK743M5-XIH6-{release}.dfu"},
    "waveshare_rp2350_touch_lcd_4_240": {"method": UF2, "file": "WAVESHARE_RP2350_TOUCH_LCD_4-{release}.uf2", "family": "RP2350"},
    "waveshare_rp2350_touch_lcd_4_480": {"method": UF2, "file": "WAVESHARE_RP2350_TOUCH_LCD_4-{release}.uf2", "family": "RP2350"},
}


class FirmwareError(Exception):
    pass


def plan_for(profile_id, release=RELEASE):
    """How the firmware of a board is installed, or None for a board without firmware in the releases."""
    board = BOARDS.get(profile_id)
    if board is None:
        return None
    return {**board, "profile": profile_id, "release": release, "file": board["file"].format(release=release)}


def release_url(plan, name=None):
    return f"{BOARDS_REPOSITORY}/releases/download/{plan['release']}/{name or plan['file']}"


def cache_dir():
    """Where the downloaded firmware is kept, so that a second installation does not download it again."""
    if os.environ.get("XDG_CACHE_HOME"):
        base = Path(os.environ["XDG_CACHE_HOME"])
    elif IS_WINDOWS and os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"])
    else:
        base = Path.home() / ".cache"
    return base / "copper-and-code-studio" / "firmware"


def _download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "copper-and-code-studio"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def fetch(plan, folder=None, download=_download, say=print):
    """The firmware file of the plan's release, checked against its SHA256SUMS. Returns its path.

    A file already in the cache was checked when it was written there and is used as it is."""
    folder = Path(folder or cache_dir()) / plan["release"]
    path = folder / plan["file"]
    if path.is_file():
        say(tr("{file}: already downloaded, in {folder}", file=plan["file"], folder=str(folder)))
        return path
    say(tr("Downloading {file} from the release {release} of {repository}…", file=plan["file"], release=plan["release"], repository=BOARDS_REPOSITORY))
    try:
        sums = download(release_url(plan, "SHA256SUMS")).decode("utf-8")
        wanted = next((line.split()[0] for line in sums.splitlines() if line.split()[-1:] == [plan["file"]]), None)
        if wanted is None:
            raise FirmwareError(tr("{file}: not in the SHA256SUMS of the release {release}", file=plan["file"], release=plan["release"]))
        data = download(release_url(plan))
    except OSError as error:
        raise FirmwareError(tr("The download failed: {error}", error=str(error))) from error
    if hashlib.sha256(data).hexdigest() != wanted:
        raise FirmwareError(tr("{file}: the file downloaded is not the one of the release {release}", file=plan["file"], release=plan["release"]))
    folder.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(data)
    partial.replace(path)
    say(tr("Checked against the SHA256SUMS of the release: {path}", path=str(path)))
    return path


def check_file(path, method):
    """Raise FirmwareError when the file cannot be a firmware for the method: a wrong file is caught
    before the board is erased."""
    path = Path(path)
    if not path.is_file():
        raise FirmwareError(tr("{path}: not found", path=str(path)))
    if path.suffix.lower() != SUFFIXES[method]:
        raise FirmwareError(tr("{name}: this board takes a {suffix} file", name=path.name, suffix=SUFFIXES[method]))
    with path.open("rb") as stream:
        head = stream.read(512)
    if method == ESPTOOL and head[:1] != b"\xe9":
        raise FirmwareError(tr("{name}: not an ESP32 image (it does not start with 0xE9)", name=path.name))
    if method == DFU and head[:5] != b"DfuSe":
        raise FirmwareError(tr("{name}: not a DfuSe file", name=path.name))
    if method == UF2 and head[:8] != b"UF2\nWQ]\x9e":
        raise FirmwareError(tr("{name}: not a UF2 file", name=path.name))


def esptool_command():
    """esptool as this IDE runs it: from the package, through the IDE's own executable when frozen."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "_esptool"]
    return [sys.executable, "-m", "esptool"]


def esptool_available():
    if getattr(sys, "frozen", False):
        return True
    import importlib.util

    return importlib.util.find_spec("esptool") is not None


def dfu_util():
    """The dfu-util of the system, or None."""
    return shutil.which("dfu-util")


def commands(plan, firmware, port=None, erase=False, dfu=None):
    """The commands that write the firmware, in order, each a list of arguments. UF2 has none: it is a copy."""
    firmware = str(firmware)
    if plan["method"] == ESPTOOL:
        if not port:
            raise FirmwareError(tr("Choose the serial port of the board."))
        base = [*esptool_command(), "--chip", plan["chip"], "-p", port]
        steps = [[*base, "erase_flash"]] if erase else []
        return [*steps, [*base, "-b", "460800", "write_flash", plan["address"], firmware]]
    if plan["method"] == DFU:
        program = dfu or dfu_util()
        if not program:
            raise FirmwareError(tr("dfu-util is not installed."))
        return [[program, "-a", "0", "-d", DFU_DEVICE, "-D", firmware]]
    return []


def bootloader_command(port):
    """mpremote restarting a running board of this repository in its bootloader: machine.bootloader()."""
    from copper_and_code_studio.device.service import mpremote_command

    return [*mpremote_command(), "connect", port, "bootloader"]


def _mount_points():
    if IS_WINDOWS:
        return [Path(f"{letter}:\\") for letter in "DEFGHIJKLMNOPQRSTUVWXYZ"]
    user = os.environ.get("USER") or Path.home().name
    roots = [Path("/media") / user, Path("/run/media") / user, Path("/media"), Path("/Volumes")]
    found = []
    for root in roots:
        try:
            found += [entry for entry in root.iterdir() if entry.is_dir()]
        except OSError:
            continue
    return found


def uf2_drives(family=None, mount_points=None):
    """The drives of boards in their UF2 bootloader: they hold INFO_UF2.TXT. With family, those whose
    INFO_UF2.TXT names it (an RP2040 drive does not take a firmware for the RP2350)."""
    drives = []
    for point in _mount_points() if mount_points is None else mount_points:
        info = Path(point) / "INFO_UF2.TXT"
        try:
            text = info.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if family is None or re.search(rf"\b{re.escape(family)}\b", text):
            drives.append(Path(point))
    return drives


def copy_uf2(firmware, drive):
    """Copy the firmware to the drive: the board writes it and restarts by itself, and the drive goes away."""
    target = Path(drive) / Path(firmware).name
    with open(firmware, "rb") as source, open(target, "wb") as stream:
        shutil.copyfileobj(source, stream, 64 * 1024)
        stream.flush()
        try:
            os.fsync(stream.fileno())
        except OSError:
            pass   # the board may leave as soon as the last block arrives
    return target
