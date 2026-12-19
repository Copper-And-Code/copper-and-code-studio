# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Nunzio Raciti
"""A folder of the PC as the root filesystem of a simulated board.

os.VfsPosix(folder) alone lets "/.." out of the folder. This one resolves every path itself,
so that "..", absolute paths and `rm -r /` stay inside: a program sees only its flash.
"""
import builtins
import os


def hide(*names):
    """Make built-in modules impossible to import, as on a board whose firmware does not have them.

    The runtime has LVGL compiled in, and a file or an entry of sys.modules cannot take its place.
    MicroPython calls builtins.__import__ for every import, also those inside imported files."""
    original = builtins.__import__

    def imported(name, *arguments):
        if name.split(".")[0] in names:
            raise ImportError("no module named '%s'" % name)
        return original(name, *arguments)

    builtins.__import__ = imported


def normalize(path, cwd="/"):
    """The absolute form of path inside the root: '..' stops at '/'."""
    parts = [] if path.startswith("/") else [part for part in cwd.split("/") if part]
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/" + "/".join(parts)


class SandboxVfs:
    def __init__(self, folder):
        self._fs = os.VfsPosix(folder)
        self._cwd = "/"

    def _path(self, path):
        return normalize(path, self._cwd)

    def mount(self, readonly, mkfs):
        pass

    def umount(self):
        pass

    def ilistdir(self, path):
        return self._fs.ilistdir(self._path(path))

    def chdir(self, path):
        target = self._path(path)
        if not self._fs.stat(target)[0] & 0x4000:
            raise OSError(20)  # ENOTDIR
        self._cwd = target

    def getcwd(self):
        return self._cwd

    def mkdir(self, path):
        self._fs.mkdir(self._path(path))

    def remove(self, path):
        self._fs.remove(self._path(path))

    def rename(self, old, new):
        self._fs.rename(self._path(old), self._path(new))

    def rmdir(self, path):
        target = self._path(path)
        if target == "/":
            raise OSError(16)  # EBUSY: the root of the flash stays
        self._fs.rmdir(target)

    def stat(self, path):
        return self._fs.stat(self._path(path))

    def statvfs(self, path):
        return self._fs.statvfs(self._path(path))

    def open(self, path, mode):
        return self._fs.open(self._path(path), mode)
