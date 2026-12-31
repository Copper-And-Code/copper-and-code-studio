#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The files of the packages, written down in linux-files.txt and windows-files.txt.

    packaging/package_files.py check linux dist/copper-and-code-studio/_internal
    packaging/package_files.py check windows build/windows-portable/Copper_and_Code_Studio
    packaging/package_files.py unpack <folder of the wheels> <site-packages>

A line of a list is a path in the package and what the file comes from: a package of Ubuntu, a wheel, Python,
Studio itself.

check stops the build when a program or a library of the package is not in the list, or when a file of the
list is not in the package. A library that comes in unseen has no licence notice, and one that is missing is
found only by whoever starts the package on a computer without it: PyInstaller warns and goes on.

unpack takes from the wheels of Qt the files of windows-files.txt and nothing else: whole, they weigh 300 MB.
"""

from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
LISTS = {"linux": HERE / "linux-files.txt", "windows": HERE / "windows-files.txt"}
# Programs and libraries of any system: each package carries the launcher of games for the other one.
NATIVE = (b"\x7fELF", b"MZ", b"!<arch>\n", b"\0asm")  # Linux, Windows, static libraries, WebAssembly
QT_WHEELS = ("PySide6_Essentials", "PySide6_Addons", "shiboken6")
SITE_PACKAGES = "python/Lib/site-packages/"


def read_list(path):
    """{path in the package: what it comes from}, in the order of the file."""
    files = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, _, origin = line.partition(" ")
        if not origin.strip():
            raise SystemExit(f"{path}:{number}: {name} does not say what it comes from")
        if name in files:
            raise SystemExit(f"{path}:{number}: {name} is there twice")
        files[name] = origin.strip()
    return files


def native_files(folder):
    """The programs and the libraries of a folder. A link is another name of a file already counted."""
    found = set()
    for path in Path(folder).rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            if stream.read(8).startswith(NATIVE):
                found.add(path.relative_to(folder).as_posix())
    return found


def ubuntu_package(name):
    """The Ubuntu package of a library, for the message: "" for a file of Qt, or where dpkg does not know it."""
    if name.startswith(("PySide6/", "shiboken6/")) or not shutil.which("dpkg-query"):
        return ""
    answer = subprocess.run(["dpkg-query", "-S", f"*/{Path(name).name}"], capture_output=True, text=True).stdout
    return answer.partition(":")[0].strip()


def check(folder, listed):
    """The differences between a package and its list, one line each: none when they agree."""
    folder = Path(folder)
    new = sorted(native_files(folder) - set(listed))
    missing = [name for name in listed if not (folder / name).is_file()]
    return [f"not in the list: {name}  {ubuntu_package(name)}".rstrip() for name in new] + [f"not in the package: {name}  {listed[name]}" for name in missing]


def unpack(wheels, destination, listed):
    """The files of the list that come from the wheels of Qt, and the metadata of those wheels."""
    for distribution in QT_WHEELS:
        found = sorted(Path(wheels).glob(f"{distribution.lower()}-*.whl"))
        if len(found) != 1:
            raise SystemExit(f"{wheels}: one wheel of {distribution} is needed, found {len(found)}")
        wanted = {name.removeprefix(SITE_PACKAGES) for name, origin in listed.items() if origin == distribution}
        with zipfile.ZipFile(found[0]) as archive:
            names = set(archive.namelist())
            if wanted - names:
                raise SystemExit(f"{found[0].name} does not have: {', '.join(sorted(wanted - names))}")
            for name in sorted(names):
                if name in wanted or name.split("/")[0].endswith(".dist-info"):
                    archive.extract(name, destination)


def main(arguments):
    match arguments:
        case ["check", ("linux" | "windows") as system, folder]:
            listed = read_list(LISTS[system])
            differences = check(folder, listed)
            if differences:
                print("\n".join(differences), file=sys.stderr)
                print(f"The package and packaging/{LISTS[system].name} do not agree: {len(differences)} differences.", file=sys.stderr)
                return 1
            print(f"The package has the {len(listed)} files of packaging/{LISTS[system].name}.")
        case ["unpack", wheels, destination]:
            unpack(wheels, destination, read_list(LISTS["windows"]))
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
