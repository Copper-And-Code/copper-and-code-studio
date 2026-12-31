"""packaging/package_files.py: a package has the files written in its list, all of them and no others."""

import importlib.util
from pathlib import Path
import re
import shutil
import struct
import sys
import zipfile

import pytest

ROOT = Path(__file__).parents[1]
# By its path: "packaging" is also the name of a package of PyPI.
spec = importlib.util.spec_from_file_location("package_files", ROOT / "packaging/package_files.py")
package_files = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_files)

ELF = b"\x7fELF"


def package(folder, **files):
    for name, content in files.items():
        path = folder / name.replace("__", "/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return folder


def test_a_package_like_its_list_has_no_differences(tmp_path):
    package(tmp_path, liba=ELF + b"a", Qt__libb=ELF + b"b", README=b"text")
    (tmp_path / "libb").symlink_to("Qt/libb")  # another name of the same file, as PyInstaller makes
    assert package_files.check(tmp_path, {"liba": "liba1", "Qt/libb": "PySide6_Essentials"}) == []


def test_a_library_out_of_the_list_is_told(tmp_path, monkeypatch):
    monkeypatch.setattr(package_files, "ubuntu_package", lambda name: "libnew1" if name == "libnew" else "")
    package(tmp_path, liba=ELF, libnew=ELF)
    assert package_files.check(tmp_path, {"liba": "liba1"}) == ["not in the list: libnew  libnew1"]


@pytest.mark.parametrize("start", [b"MZ", b"!<arch>\n", b"\0asm"])
def test_the_files_of_the_other_systems_are_counted_too(tmp_path, start):
    """The AppImage carries the launcher of games for Windows, and the package for Windows the one for Linux."""
    package(tmp_path, runtime__out__launcher=start + b"...")
    assert package_files.check(tmp_path, {}) == ["not in the list: runtime/out/launcher"]


def test_a_library_missing_from_the_package_is_told(tmp_path):
    package(tmp_path, liba=ELF)
    assert package_files.check(tmp_path, {"liba": "liba1", "libgone": "libgone1"}) == ["not in the package: libgone  libgone1"]


def test_a_library_that_nobody_gives_is_told(tmp_path, monkeypatch):
    """ldd finds it on the computer that builds, if it has it: here only the package and the system count."""
    needs = {"libsound": ["libc.so.6", "liba", "libgone"], "libother": ["libgone"], "liba": []}
    monkeypatch.setattr(package_files, "needed_by", lambda path: needs[path.name])
    package(tmp_path, Qt__libsound=ELF, libother=ELF, liba=ELF, game__exe=b"MZ")
    assert package_files.not_found(tmp_path) == ["needed and not in the package: libgone  by Qt/libsound, libother"]


@pytest.mark.skipif(sys.platform != "linux" or not shutil.which("readelf"), reason="needs Linux and readelf, of binutils")
def test_what_a_program_asks_for_is_read_from_the_program():
    assert "libc.so.6" in package_files.needed_by("/usr/bin/env")


def test_the_simulator_has_what_it_needs_on_linux():
    names = set(package_files.read_list(package_files.LISTS["linux"]))
    assert {"PySide6/Qt/lib/libQt6Multimedia.so.6", "PySide6/Qt/lib/libQt6Concurrent.so.6"} <= names  # its sound
    assert {"libSDL2-2.0.so.0", "libwayland-cursor.so.0", "libwayland-egl.so.1"} <= names  # the simulator itself
    assert "libwayland-client.so.0" not in names  # it goes with the graphics driver of the computer


def windows_file(imports=(), delayed=(), bits=64):
    """The least of a program of Windows: its headers, one section, and the tables of the DLLs it asks for."""
    section, address = bytearray(), 0x1000

    def table(names, step, name_at):
        texts = []
        for name in names:
            texts.append(address + len(section))
            section.extend(name.encode() + b"\0")
        if not names:
            return 0
        start = address + len(section)
        for text in [*texts, 0]:
            row = bytearray(step)
            struct.pack_into("<I", row, name_at, text)
            section.extend(row)
        return start

    directories = [0] * 32
    directories[2], directories[26] = table(imports, 20, 12), table(delayed, 32, 4)
    optional = struct.pack("<H", 0x20B if bits == 64 else 0x10B).ljust(112 if bits == 64 else 96, b"\0") + struct.pack("<32I", *directories)
    head = b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40) + b"PE\0\0" + struct.pack("<2H12x2H", 0x8664, 1, len(optional), 0) + optional
    head += b".rdata\0\0" + struct.pack("<4I16x", len(section), address, len(section), 0x400)
    return head.ljust(0x400, b"\0") + section


@pytest.mark.parametrize("bits", [32, 64])
def test_the_dlls_a_file_asks_for_are_read_from_its_two_tables(tmp_path, bits):
    (tmp_path / "a.dll").write_bytes(windows_file(["KERNEL32.dll", "Qt6Core.dll"], ["ole32.dll"], bits))
    assert package_files.dlls_of(tmp_path / "a.dll") == {"kernel32.dll", "qt6core.dll", "ole32.dll"}
    (tmp_path / "b.dll").write_bytes(windows_file())
    assert package_files.dlls_of(tmp_path / "b.dll") == set()


def test_a_dll_that_nobody_gives_is_told(tmp_path):
    site = package_files.SITE_PACKAGES
    for name, content in {
        "Studio.exe": windows_file(["kernel32.dll"]),
        "python/python.exe": windows_file(["python312.dll", "KERNEL32.dll"]),
        "python/python312.dll": windows_file(["kernel32.dll"]),
        site + "PySide6/Qt6Gui.dll": windows_file(["Qt6Core.dll"], ["Gone.dll"]),
        site + "PySide6/Qt6Core.dll": windows_file(["kernel32.dll"]),
        site + "PySide6/plugins/a/qa.dll": windows_file(["Qt6Gui.dll", "beside.dll"]),
        site + "PySide6/plugins/a/beside.dll": windows_file(["python312.dll"]),
        "runtime/SDL2.dll": windows_file(["kernel32.dll"]),
        "runtime/game.exe": windows_file(["SDL2.dll"]),  # next to it
        site + "PySide6/QtGui.pyd": windows_file(["SDL2.dll"]),  # there, but not where Windows looks
        "runtime/linux": ELF,
    }.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(content)
    assert package_files.dlls_not_found(tmp_path, {"Kernel32.dll": "the system"}) == [
        f"needed and not in the package: gone.dll  by {site}PySide6/Qt6Gui.dll",
        f"needed and not in the package: sdl2.dll  by {site}PySide6/QtGui.pyd",
    ]


def test_the_command_stops_a_package_for_windows_without_a_dll(tmp_path, monkeypatch, capsys):
    """Also when the line of the DLL is gone from the list with it: nothing else would tell."""
    written = tmp_path / "windows-files.txt"
    written.write_text("a.dll  Python\n", encoding="utf-8")
    monkeypatch.setitem(package_files.LISTS, "windows", written)
    (tmp_path / "package").mkdir()
    (tmp_path / "package/a.dll").write_bytes(windows_file(["b.dll", "USER32.dll"]))
    assert package_files.main(["check", "windows", str(tmp_path / "package")]) == 1
    assert "needed and not in the package: b.dll  by a.dll" in capsys.readouterr().err
    (tmp_path / "package/a.dll").write_bytes(windows_file(["USER32.dll"]))
    assert package_files.main(["check", "windows", str(tmp_path / "package")]) == 0


def test_no_dll_is_both_of_windows_and_in_the_package():
    """icuuc.dll of the package hid the one of Windows once: Studio did not start."""
    system = {name.lower() for name in package_files.read_list(package_files.WINDOWS_SYSTEM)}
    carried = {Path(name).name.lower() for name in package_files.read_list(package_files.LISTS["windows"])}
    assert system & carried == set() and "icuuc.dll" in system
    assert not [name for name in system if re.match(r"(msvcp|vcruntime|concrt|vcomp|mfc|qt6|python)\d", name)]  # installed by others


def test_many_files_that_ask_for_the_same_library_make_a_short_line():
    assert package_files.needed({"liba": list("defgh"), "libb": ["c"]}) == ["needed and not in the package: liba  by d, e, f and 2 more", "needed and not in the package: libb  by c"]


def test_the_command_stops_a_build_that_does_not_agree(tmp_path, monkeypatch, capsys):
    written = tmp_path / "linux-files.txt"
    written.write_text("# a comment\n\nliba  liba1  # the reason\n", encoding="utf-8")
    monkeypatch.setitem(package_files.LISTS, "linux", written)
    monkeypatch.setattr(package_files, "needed_by", lambda path: [])
    folder = package(tmp_path / "package", liba=ELF)
    assert package_files.main(["check", "linux", str(folder)]) == 0
    (folder / "liba").unlink()
    assert package_files.main(["check", "linux", str(folder)]) == 1
    assert "not in the package: liba  liba1" in capsys.readouterr().err


@pytest.mark.parametrize("text, problem", [("liba\n", "does not say what it comes from"), ("liba  one\nliba  two\n", "there twice")])
def test_a_list_with_a_mistake_is_refused(tmp_path, text, problem):
    written = tmp_path / "list.txt"
    written.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=problem):
        package_files.read_list(written)


def wheels(folder):
    folder.mkdir()
    for name, files in {
        "pyside6_essentials": ["PySide6/Qt6Core.dll", "PySide6/Qt6Quick.dll", "pyside6_essentials-1.dist-info/METADATA"],
        "pyside6_addons": ["PySide6/QtMultimedia.pyd", "PySide6/Qt6Charts.dll"],
        "shiboken6": ["shiboken6/Shiboken.pyd", "shiboken6/include/shiboken.h"],
        "pyside6_webengine": ["PySide6/Qt6WebEngineCore.dll"],  # left in the folder by an earlier build
    }.items():
        with zipfile.ZipFile(folder / f"{name}-1-win_amd64.whl", "w") as archive:
            for file in files:
                archive.writestr(file, file)
    return folder


def test_only_the_files_of_the_list_come_out_of_the_wheels(tmp_path):
    listed = {
        "python.exe": "Python",
        "python/Lib/site-packages/PySide6/Qt6Core.dll": "PySide6_Essentials",
        "python/Lib/site-packages/PySide6/QtMultimedia.pyd": "PySide6_Addons",
        "python/Lib/site-packages/shiboken6/Shiboken.pyd": "shiboken6",
    }
    package_files.unpack(wheels(tmp_path / "wheels"), tmp_path / "out", listed)
    found = {path.relative_to(tmp_path / "out").as_posix() for path in (tmp_path / "out").rglob("*") if path.is_file()}
    assert found == {"PySide6/Qt6Core.dll", "PySide6/QtMultimedia.pyd", "shiboken6/Shiboken.pyd", "pyside6_essentials-1.dist-info/METADATA"}


def test_a_file_a_wheel_no_longer_has_stops_the_build(tmp_path):
    with pytest.raises(SystemExit, match="does not have: PySide6/Qt6Gone.dll"):
        package_files.unpack(wheels(tmp_path / "wheels"), tmp_path / "out", {"python/Lib/site-packages/PySide6/Qt6Gone.dll": "PySide6_Essentials"})


UNUSED = re.compile(r"WebEngine|Qml|Quick|Pdf|Charts|DataVisualization|VirtualKeyboard|Designer|avcodec|avformat|ffmpeg|opengl32sw|icuuc\.dll", re.IGNORECASE)


@pytest.mark.parametrize("system", ["linux", "windows"])
def test_the_lists_have_the_modules_studio_uses_and_not_the_others(system):
    names = set(package_files.read_list(package_files.LISTS[system]))
    assert not [name for name in names if UNUSED.search(name) and not name.endswith(".py")]
    for module in ("Core", "Gui", "Widgets", "Network", "PrintSupport", "Multimedia", "Svg", "Test"):
        assert [name for name in names if re.search(rf"Qt6{module}\.(dll|so\.6)$", name)], module


def test_the_package_for_linux_keeps_the_theme_of_the_desktop_and_the_printers():
    names = package_files.read_list(package_files.LISTS["linux"])
    assert {"PySide6/Qt/plugins/platformthemes/libqgtk3.so", "PySide6/Qt/plugins/printsupport/libcupsprintersupport.so", "libgtk-3.so.0", "libcups.so.2"} <= set(names)


def test_the_package_for_windows_has_the_texts_of_qt_in_each_language():
    """Studio loads qtbase_<language>: English needs none, see install_qt_translation()."""
    names = package_files.read_list(package_files.LISTS["windows"])
    languages = {path.stem for path in (ROOT / "copper_and_code_studio/translations").glob("*.json")} - {"en"}
    assert languages and all(f"python/Lib/site-packages/PySide6/translations/qtbase_{language}.qm" in names for language in languages)


def test_the_builds_ask_for_the_check():
    assert "package_files.py\" check linux" in (ROOT / "packaging/build.sh").read_text(encoding="utf-8")
    portable = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    # The whole package, and not python/ alone: the launcher and the runtimes are in the list too.
    assert "package_files.py\" unpack" in portable and "package_files.py\" check windows \"$OUT\"\n" in portable
    assert re.search(r"^IMAGE=ubuntu:24\.04@sha256:[0-9a-f]{64}$", (ROOT / "packaging/build_in_container.sh").read_text(encoding="utf-8"), re.MULTILINE)


def test_what_makes_the_appimage_has_a_fixed_version_and_is_checked():
    """The runtime is the first program of the package that runs: appimagetool alone would download the newest."""
    build = (ROOT / "packaging/build.sh").read_text(encoding="utf-8")
    assert "/continuous/" not in build and "--runtime-file" in build
    assert len(re.findall(r"^APPIMAGE(?:TOOL|_RUNTIME)_SHA256=[0-9a-f]{64}$", build, re.MULTILINE)) == 2
