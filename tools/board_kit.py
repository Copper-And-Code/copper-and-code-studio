#!/usr/bin/env python3
"""The kit of a board: everything it needs, in one zip, for a person without the repositories.

    tools/board_kit.py --boards ~/copper-and-code-mcu-boards dist/esp32-4848s040-kit.zip
    tools/board_kit.py --plan stm32h7-core --boards ~/copper-and-code-mcu-boards dist/stm32h7-core-kit.zip

The zip holds:

    firmware/   MicroPython with LVGL for the board, from a release of copper-and-code-mcu-boards:
                one file, or one for each version of the board
    flash/      the files of the flash. On a board whose home is in the flash (the ESP32-4848S040,
                the plan's "card" is ""), all of it as tools/board_sd.py writes it: main.py,
                boot.py and cac_settings.py, the home, its programs and the apps, the menu. On a
                board whose home is on the card, main.py, boot.py, cac_settings.py and the shell
    sd/         the content of the SD card: on a board whose home is on the card, the home, its
                programs, the apps and the menu, as tools/board_sd.py writes it; and the empty
                folders the plan names (photos)
    licenses/   the license texts of the firmware and of the files: the plan's "licenses", from
                tools/kits/licenses/ (the groups it names), the board repository and this one,
                with a README.md that says which text is of which part
    the texts of the plan: how to put it on a board, and how to use the board

What goes in it is a plan of tools/kits/ (--plan, esp32-4848s040 when it is not given), with its
"kit" section. The firmware is downloaded from the release the plan names and checked against
that release's SHA256SUMS; --firmware gives a file already downloaded instead. A plan with a
"draft" note makes a kit all the same, and says the note: such a kit is for trying, not giving.
"""

import argparse
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_sd  # noqa: E402
from board_sd import BOARDS_REPOSITORY, KITS, PLAN, Problem, ROOT  # noqa: E402

DATE = (2026, 1, 1, 0, 0, 0)                     # every file of the zip: the same kit gives the same bytes


def _download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "copper-and-code-studio-kit"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def firmwares(kit):
    """The firmware files of a plan's kit: one, or a list of them."""
    firmware = kit.get("firmware")
    return [] if firmware is None else firmware if isinstance(firmware, list) else [firmware]


def fetch_firmware(firmware, folder, download=_download, say=print):
    """The firmware of the kit in folder, checked against the SHA256SUMS of its release. Returns its path."""
    release, name = firmware["release"], firmware["file"]
    base = f"{BOARDS_REPOSITORY}/releases/download/{release}"
    say(f"Downloading {name} from the release {release} of {BOARDS_REPOSITORY}...")
    sums = download(f"{base}/SHA256SUMS").decode("utf-8")
    wanted = next((line.split()[0] for line in sums.splitlines() if line.split()[-1:] == [name]), None)
    if wanted is None:
        raise Problem(f"{name}: not in the SHA256SUMS of the release {release}")
    data = download(f"{base}/{name}")
    if hashlib.sha256(data).hexdigest() != wanted:
        raise Problem(f"{name}: the file downloaded is not the one of the release {release}")
    path = Path(folder) / name
    path.write_bytes(data)
    return path


def kit_files(plan, boards, staging, firmware, bytecode, say=print):
    """{path in the zip: local file} and the empty folders of the card. firmware: a file, or a list."""
    kit = plan.get("kit") or {}
    staging, boards = Path(staging), Path(boards)
    files = {}
    card, _folders = board_sd.build_card(plan, boards, staging / "card", bytecode, say)
    home = "sd" if board_sd.card_of(plan) else "flash"   # the home and its apps: on the card, or in the flash
    files.update({f"{home}/{path}": source for path, source in card.items()})
    for target, relative in kit.get("flashBoardFiles", {}).items():
        source = boards / relative
        if not source.is_file():
            raise Problem(f"{source}: not found. --boards must be a copy of {BOARDS_REPOSITORY}")
        files[f"flash/{target}"] = source
    for target, relative in kit.get("flashStudioFiles", {}).items():
        files[f"flash/{target}"] = ROOT / relative
    for item in firmware if isinstance(firmware, (list, tuple)) else [firmware]:
        files[f"firmware/{Path(item).name}"] = Path(item)
    for text in kit.get("texts", []):        # paths in tools/kits, put at the top of the zip
        files[Path(text).name] = KITS / text
    if not kit.get("licenses"):
        raise Problem("the plan names no licenses: a kit gives the firmware with the texts of its licenses")
    files.update(license_files(kit["licenses"], boards))
    for source in files.values():
        if not Path(source).is_file():
            raise Problem(f"{source}: not found")
    return files, [f"sd/{folder}/" for folder in kit.get("cardFolders", [])]


def license_files(licenses, boards):
    """{path in the zip: local file} of the licenses/ folder of a kit."""
    found = {}

    def add(name, source):
        if f"licenses/{name}" in found:
            raise Problem(f"licenses/{name}: two texts with the same name")
        found[f"licenses/{name}"] = source
    for group in licenses.get("groups", []):
        folder = KITS / "licenses" / group
        if not folder.is_dir():
            raise Problem(f"{folder}: no such group of licenses")
        for source in sorted(folder.iterdir()):
            add(source.name, source)
    for name, relative in licenses.get("boardFiles", {}).items():
        source = Path(boards) / relative
        if not source.is_file():
            raise Problem(f"{source}: not found. --boards must be a copy of {BOARDS_REPOSITORY}")
        add(name, source)
    for name, relative in licenses.get("studioFiles", {}).items():
        add(name, ROOT / relative)
    if licenses.get("readme"):
        add("README.md", KITS / licenses["readme"])
    return found


def write_zip(path, files, folders, top):
    """The kit, every file under top/, in a fixed order and with a fixed date."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in sorted(folders):
            archive.writestr(zipfile.ZipInfo(f"{top}/{folder}", DATE), b"")
        for name in sorted(files):
            info = zipfile.ZipInfo(f"{top}/{name}", DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, Path(files[name]).read_bytes())


def main(arguments=None, say=print, download=_download):
    parser = argparse.ArgumentParser(description="Make the kit of a board: firmware, flash and SD card in one zip.")
    parser.add_argument("zip", help="the zip to write, such as dist/esp32-4848s040-kit.zip")
    parser.add_argument("--boards", default=os.environ.get("CAC_MCU_BOARDS"), help=f"a copy of {BOARDS_REPOSITORY} (or the variable CAC_MCU_BOARDS)")
    parser.add_argument("--plan", default=str(PLAN), help="the plan of the board: a name of tools/kits (esp32-4848s040, rp2350-touch-lcd-4, stm32h7-core) or a file")
    parser.add_argument("--firmware", action="append", help="a firmware file, already downloaded, instead of those of the release the plan names (once for each)")
    parser.add_argument("--source", action="store_true", help="Python sources on the card instead of bytecode")
    options = parser.parse_args(arguments)
    try:
        if not options.boards:
            raise Problem(f"--boards is needed: a copy of {BOARDS_REPOSITORY}")
        plan = board_sd.load_plan(options.plan)
        if not firmwares(plan.get("kit") or {}) and not options.firmware:
            raise Problem("the plan has no kit.firmware: give --firmware")
        if plan.get("draft"):
            say(f"A draft: {plan['draft']}")
        with tempfile.TemporaryDirectory(prefix="copper-and-code-studio-kit-") as staging:
            bytecode = None if options.source else board_sd.local_bytecode_version(staging)
            if bytecode is None and not options.source:
                say("No compiler for bytecode: the apps go as sources.")
            firmware = options.firmware or [fetch_firmware(item, staging, download, say) for item in firmwares(plan["kit"])]
            say("Building the card...")
            files, folders = kit_files(plan, options.boards, staging, firmware, bytecode, say)
            top = Path(options.zip).stem
            write_zip(options.zip, files, folders, top)
        size = Path(options.zip).stat().st_size
        say(f"{options.zip}: {len(files)} files, {size // 1024} kB.")
        return 0
    except Problem as problem:
        say(f"board_kit: {problem}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
