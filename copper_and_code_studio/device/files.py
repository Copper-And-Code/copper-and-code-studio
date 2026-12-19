# SPDX-License-Identifier: GPL-3.0-or-later
"""Files and programs on a board, outside any project: the rules that the IDE and the MCP server share."""

from pathlib import Path

from copper_and_code_studio.core.boards import is_plain

SKIPPED = {"__pycache__", ".git", ".hg", ".svn", ".venv"}


def folder_items(folder):
    """The files of a folder, with names relative to the folder's parent: the folder itself is copied."""
    folder = Path(folder)
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder.parent)
        if path.is_file() and not any(part in SKIPPED or part.startswith(".") for part in path.relative_to(folder).parts):
            yield path, relative.as_posix()


def run_line(text):
    """What to type at the board's prompt: a file of the board runs from its folder, as __main__; anything else is code.

    A line that starts with / is never Python, so it is a path even with spaces or parentheses in it.
    """
    text = text.strip()
    if text.endswith(".py") and (text.startswith("/") or ("(" not in text and " " not in text)):
        path = text if text.startswith("/") else "/" + text
        folder, name = path.rsplit("/", 1)
        return f"import os; os.chdir({folder or '/'!r}); exec(open({name!r}).read(), {{'__name__': '__main__', '__file__': {path!r}}})"
    return text


def protected_targets(items, destination):
    """The files that would replace what a board runs at power-on: boot.py anywhere, main.py at the top."""
    found = []
    for _local, name in items:
        target = ("/" + destination.strip("/") + "/" + name).replace("//", "/")
        parts = target.strip("/").split("/")
        if parts[-1] == "boot.py" or (parts[-1] == "main.py" and len(parts) <= 2):
            found.append(target)
    return found


def shadowed_modules(items, entries):
    """Names that would be both a folder and a module (.py or .mpy) in the destination, because of this upload.

    entries: the destination as list_dir gives it. MicroPython's import finds the folder first, as a
    package, so `import name` would no longer find the module.
    """
    folders = {entry["name"] for entry in entries if entry["dir"]}
    modules = {entry["name"].rsplit(".", 1)[0] for entry in entries if not entry["dir"] and entry["name"].endswith((".py", ".mpy"))}
    new = set()
    for _local, name in items:
        parts = name.strip("/").split("/")
        if len(parts) > 1:
            folders.add(parts[0])
            new.add(parts[0])
        elif parts[0].endswith((".py", ".mpy")):
            modules.add(parts[0].rsplit(".", 1)[0])
            new.add(parts[0].rsplit(".", 1)[0])
    return sorted(name for name in folders & modules if name in new)


def program_root(profile):
    """Where programs go on a board when no folder is chosen: the flash of the STM32 boards, else the root;
    on a board without LVGL, its own folder for programs."""
    root = str((profile or {}).get("config", {}).get("appRoot", ""))
    if is_plain(profile):
        return root or "/"
    return "/flash" if root.startswith("/flash") else "/"
