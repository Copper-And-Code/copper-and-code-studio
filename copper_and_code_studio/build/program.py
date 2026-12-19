# SPDX-License-Identifier: GPL-3.0-or-later
"""Programs without pages in the simulator: a folder of .py files run as on a board.

The folder of the chosen file is copied into a flash of its own, kept between runs as a board
keeps its files, and the simulator starts from a separate folder with the board-like modules of
runtime/program. Projects with pages never come here.
"""

import hashlib
import os
from pathlib import Path
import shutil

from copper_and_code_studio.platform import RUNTIME_HEAP, config_dir, root_dir

HEAP = RUNTIME_HEAP  # see platform.py
PROGRAM_ENTRY = ["-X", f"heapsize={HEAP}", "-c", "import lms_program_boot"]
RESET_EXIT_CODE = 75  # machine.reset() in the simulator: see runtime/program/machine.py
SKIPPED = {"__pycache__", ".git", ".hg", ".svn", ".venv", "node_modules"}
MAX_BYTES = 64 * 1024 * 1024  # a folder larger than this is not a program for a board
MAX_FILES = 2000  # nor one with more files: the home folder, chosen by mistake, is stopped here and not walked to the end
PROGRAM_BOARD = "stm32h7_core_v1_3_1024x600"  # a program runs as this board, whatever project is open, unless a board without LVGL is chosen


def program_board():
    """The board a program runs as: (id, width, height)."""
    from copper_and_code_studio.core.boards import builtin_profiles

    board = next(profile for profile in builtin_profiles() if profile["id"] == PROGRAM_BOARD)
    return board["id"], board["logicalWidth"], board["logicalHeight"]


def program_dir(folder):
    """Where the simulator keeps what belongs to the program of this folder."""
    key = hashlib.sha256(str(Path(folder).resolve()).encode("utf-8")).hexdigest()[:12]
    return config_dir() / "simulator" / key


def flash_dir(folder):
    return program_dir(folder) / "flash"


def program_files(folder):
    """The files of a program's folder, as (path, path relative to the folder), sorted: what a board gets.

    Hidden names, caches and version control are left out and not walked. A folder too large to be a
    program raises ValueError as soon as that is known.
    """
    folder = Path(folder)
    found, size = [], 0
    for root, folders, names in os.walk(folder):
        folders[:] = [name for name in folders if name not in SKIPPED and not name.startswith(".")]
        for name in names:
            path = Path(root) / name
            if name.startswith(".") or not path.is_file():
                continue
            found.append((path, path.relative_to(folder)))
            size += path.stat().st_size
            if size > MAX_BYTES or len(found) > MAX_FILES:
                raise ValueError(f"{folder} holds more than {MAX_FILES} files or {MAX_BYTES // (1024 * 1024)} MB: a program for a board is smaller. Choose the folder of the program alone.")
    return sorted(found, key=lambda item: item[1].parts)


def copy_program(folder, flash):
    """The files of the folder into the flash, as an upload: they replace those of the same name, the others stay."""
    files = program_files(folder)
    for path, relative in files:
        target = flash / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return [str(relative) for _path, relative in files]


def prepare_program(entry, width, height, board="simulator", runtime_dir=None, upload=True, display=True, base=None):
    """Prepare a run of entry, a .py file: returns the folder to start from and the environment.

    display False is a board without LVGL: no size, no screen, and lvgl cannot be imported.

    base is where its boot folder and flash go, instead of those kept for the folder of entry.
    upload False starts again from the flash as the program left it, as a board after machine.reset().
    """
    entry = Path(entry).resolve()
    if entry.suffix != ".py" or not entry.is_file():
        raise ValueError(f"Not a Python file: {entry}")
    folder = entry.parent
    base = Path(base) if base else program_dir(folder)
    boot, flash = base / "boot", base / "flash"
    shutil.rmtree(boot, ignore_errors=True)
    boot.mkdir(parents=True)
    flash.mkdir(parents=True, exist_ok=True)
    (base / "source.txt").write_text(str(folder) + "\n", encoding="utf-8", newline="\n")
    source = Path(runtime_dir) if runtime_dir else root_dir() / "runtime" / "program"
    for module in sorted(source.glob("*.py")):
        shutil.copyfile(module, boot / module.name)
    if upload:
        copy_program(folder, flash)
    size = {"LVSIM_WIDTH": str(width), "LVSIM_HEIGHT": str(height)} if display else {"LMS_DISPLAY": "0"}
    environment = {
        **size,
        "LMS_FLASH": str(flash),
        "LMS_ENTRY": entry.name,
        "LMS_BOARD": board or "simulator",
    }
    return {"boot": boot, "flash": flash, "environment": environment, "arguments": PROGRAM_ENTRY}


def reset_flash(folder):
    """Empty the flash of the program of this folder, as erasing a board."""
    shutil.rmtree(flash_dir(folder), ignore_errors=True)
