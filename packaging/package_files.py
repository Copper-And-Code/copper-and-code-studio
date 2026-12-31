#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The files of the packages, written down in linux-files.txt and windows-files.txt.

    packaging/package_files.py check linux dist/copper-and-code-studio/_internal
    packaging/package_files.py check windows build/windows-portable/Copper_and_Code_Studio
    packaging/package_files.py unpack <folder of the wheels> <site-packages>

A line of a list is a path in the package and what the file comes from: a package of Ubuntu, a wheel, Python,
Studio itself.

check stops the build when a program or a library of the package is not in the list, when a file of the
list is not in the package, and when a file asks for a library that is neither in the package nor of the system:
OF_THE_SYSTEM below for Linux, windows-system.txt for Windows. A library that comes in unseen has no licence notice, and one that is
missing is found only by whoever starts the package on a computer without it: PyInstaller warns and goes on.

unpack takes from the wheels of Qt the files of windows-files.txt and nothing else: whole, they weigh 300 MB.
"""

from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
LISTS = {"linux": HERE / "linux-files.txt", "windows": HERE / "windows-files.txt"}
# Programs and libraries of any system: each package carries the launcher of games for the other one.
NATIVE = (b"\x7fELF", b"MZ", b"!<arch>\n", b"\0asm")  # Linux, Windows, static libraries, WebAssembly
QT_WHEELS = ("PySide6_Essentials", "PySide6_Addons", "shiboken6")
SITE_PACKAGES = "python/Lib/site-packages/"
# What the AppImage leaves to the computer: the C library, and what goes with its screen and its graphics driver.
WINDOWS_SYSTEM = HERE / "windows-system.txt"
# Where a file of the package for Windows finds a DLL, besides its own folder: next to python.exe, and in the two
# folders PySide6 and shiboken6 add when they are imported.
DLL_FOLDERS = ("python", SITE_PACKAGES + "PySide6", SITE_PACKAGES + "shiboken6")
OF_THE_SYSTEM = {
    "ld-linux-x86-64.so.2", "libc.so.6", "libdl.so.2", "libm.so.6", "libpthread.so.0", "libresolv.so.2", "librt.so.1",
    "libEGL.so.1", "libGL.so.1", "libdrm.so.2", "libwayland-client.so.0", "libxcb.so.1",
}  # fmt: skip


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


def needed(missing):
    """One line for each library of {library: the files that ask for it}."""
    others = {library: f" and {len(users) - 3} more" if len(users) > 3 else "" for library, users in missing.items()}
    return [f"needed and not in the package: {library}  by {', '.join(users[:3])}{others[library]}" for library, users in sorted(missing.items())]


def needed_by(path):
    """The libraries a program or a library of Linux asks for by name."""
    answer = subprocess.run(["readelf", "--dynamic", "--wide", path], capture_output=True, text=True, check=True).stdout
    return re.findall(r"\(NEEDED\).*\[(.+)\]", answer)


def not_found(folder):
    """The libraries that the files of a package for Linux ask for and that nobody gives, one line each.

    ldd would find them on a computer that has them, as the one of whoever builds: a package without
    libQt6Concurrent had its sound there, and none on a computer without Qt.
    """
    names = native_files(folder)
    given = {path.name for path in Path(folder).rglob("*")} | OF_THE_SYSTEM
    missing = {}
    for name in sorted(names):
        with (Path(folder) / name).open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                continue
        for library in needed_by(Path(folder) / name):
            if library not in given:
                missing.setdefault(library, []).append(name)
    return needed(missing)


def dlls_of(path):
    """The DLLs a program or a library of Windows asks for by name, also those it loads only when it uses them.

    From the two tables of the file: objdump does not show the second, and pefile reads a part of the first.
    """
    data = Path(path).read_bytes()

    def number(place, form="<I"):
        return struct.unpack_from(form, data, place)[0]

    head = number(0x3C)
    sections, optional = number(head + 6, "<H"), head + 24
    tables = optional + {0x10B: 96, 0x20B: 112}[number(optional, "<H")]  # 32 and 64 bits
    places = [struct.unpack_from("<4I", data, optional + number(head + 20, "<H") + 40 * index + 8) for index in range(sections)]

    def place(address):
        """Where in the file is what Windows loads at an address."""
        return next(address - start + raw for size, start, stored, raw in places if start <= address < start + max(size, stored))

    names = set()
    for table, step, name in ((1, 20, 12), (13, 32, 4)):  # imports and delay-load imports: size of a row, where it has the name
        if address := number(tables + 8 * table):
            row = place(address)
            while address := number(row + name):
                start = place(address)
                names.add(data[start : data.index(b"\0", start)].decode("ascii").lower())
                row += step
    return names


def dlls_not_found(folder, of_windows):
    """The DLLs that the files of the package for Windows ask for and would not find, one line each."""
    folder, there, missing = Path(folder), {}, {}
    for path in folder.rglob("*"):
        there.setdefault(path.parent.relative_to(folder).as_posix(), set()).add(path.name.lower())
    everywhere = {name.lower() for name in of_windows}.union(*(there.get(name, ()) for name in DLL_FOLDERS))
    for name in sorted(native_files(folder)):
        with (folder / name).open("rb") as stream:
            if stream.read(2) != b"MZ":
                continue
        for dll in dlls_of(folder / name) - everywhere - there[(folder / name).parent.relative_to(folder).as_posix()]:
            missing.setdefault(dll, []).append(name)
    return needed(missing)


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
            differences = check(folder, listed) + (not_found(folder) if system == "linux" else dlls_not_found(folder, read_list(WINDOWS_SYSTEM)))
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
