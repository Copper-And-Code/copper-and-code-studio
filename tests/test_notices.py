"""packaging/notices.py: every program and library of the packages has its notice, and the notices are true."""

import importlib.util
from pathlib import Path
import re
import tomllib

import pytest

ROOT = Path(__file__).parents[1]
# By its path: "packaging" is also the name of a package of PyPI.
spec = importlib.util.spec_from_file_location("notices", ROOT / "packaging/notices.py")
notices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notices)

LISTS = {system: notices.read_list(path) for system, path in notices.LISTS.items()}
PARTS = {f"{part['name']} {part.get('version', '')}".strip(): part for part in notices.NOTICES["part"]}


def source(name):
    return (ROOT / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("system", LISTS)
def test_every_line_of_the_lists_has_its_notice(system):
    assert notices.without_notice(LISTS[system]) == []


@pytest.mark.parametrize(
    ("name", "origin"),
    [
        ("libnew.so.1", "libnew1"),
        ("PySide6/Qt/lib/libavcodec.so.61", "PySide6_Addons"),
        ("PySide6/Qt/plugins/multimedia/libffmpegmediaplugin.so", "PySide6_Addons"),
        ("python/_new.pyd", "Python"),
        ("runtime/out/new-tool", "Studio"),
    ],
)
def test_a_new_library_without_a_notice_stops_the_build(tmp_path, monkeypatch, name, origin):
    files = tmp_path / "files.txt"
    files.write_text(notices.LISTS["linux"].read_text(encoding="utf-8") + f"\n{name}  {origin}\n", encoding="utf-8")
    monkeypatch.setitem(notices.LISTS, "linux", files)
    with pytest.raises(SystemExit, match=re.escape(f"{name}  {origin}")):
        notices.write("linux", tmp_path, [], {})
    assert not (tmp_path / "share").exists()


def test_a_new_library_of_qt_stops_until_its_module_is_known():
    with pytest.raises(SystemExit, match="Qt6Pdf"):
        notices.qt_modules([*LISTS["linux"], "PySide6/Qt/lib/libQt6Pdf.so.6"])


def test_no_notice_speaks_of_something_that_is_not_there():
    listed = {name for files in LISTS.values() for name in files}
    named = [name for part in PARTS.values() for text in part.get("files", []) for name in notices.expand(text)]
    assert [name for name in named if name not in listed] == []
    assert set(notices.NOTICES["ubuntu"]) == {origin for origin in LISTS["linux"].values() if origin in notices.NOTICES["ubuntu"]}
    assert [part["name"] for part in notices.NOTICES["part"] if ("files" in part) == ("only" in part)] == []


def test_the_texts_are_there_and_each_one_is_used():
    rows = [*PARTS.values(), *notices.NOTICES["ubuntu"].values(), *notices.NOTICES["python"].values()]
    named = {text for row in rows for text in row.get("texts", [])} - {"microsoft-visual-cpp-runtime.rtf"}  # from its installer
    assert [text for text in sorted(named) if notices.text_file(text) is None] == []
    assert {path.name for path in notices.TEXTS.glob("*.txt")} <= named
    index = notices.qt_index()
    assert {text for entry in index["entries"] for text in entry["texts"]} == {path.relative_to(notices.TEXTS / "qt").as_posix() for path in (notices.TEXTS / "qt").rglob("*.txt")}


def test_the_versions_are_those_of_the_builds():
    dependencies = " ".join(tomllib.loads(source("pyproject.toml"))["project"]["dependencies"])
    qt = re.search(r"PySide6[\w-]*==([\d.]+)", dependencies).group(1)
    assert PARTS[f"Qt {qt}"] and PARTS[f"PySide6 and Shiboken {qt}"]
    assert notices.qt_index()["version"] == qt
    assert f"type2-runtime, the runtime of the AppImage {re.search(r'^APPIMAGE_RUNTIME=(\d+)', source('packaging/build.sh'), re.MULTILINE).group(1)}" in PARTS
    assert f"Python {re.search(r'^PYTHON_VERSION=([\d.]+)', source('packaging/build_windows_portable.sh'), re.MULTILINE).group(1)}" in PARTS
    assert PARTS["SDL2 2.30.9"] and "2.30.9" in source("runtime/build_windows.sh")
    for name, part in PARTS.items():
        assert part["source"].startswith("https://"), name


def test_the_entries_of_qt_follow_the_modules_of_each_package():
    entries = notices.qt_index()["entries"]
    linux = {entry["id"] for entry in notices.qt_entries("linux", LISTS["linux"], entries)}
    windows = {entry["id"] for entry in notices.qt_entries("windows", LISTS["windows"], entries)}
    assert {"freetype", "libjpeg", "libpng", "libtiff", "libwebp", "pcre2", "zlib", "harfbuzz-ng", "xsvg", "python"} <= linux & windows
    assert {"wayland-protocol", "libdbus-1-headers", "xcb-xinput"} <= linux - windows
    assert {"wintab", "d3d12memoryallocator"} <= windows - linux
    assert {entry["id"] for entry in entries} == linux | windows
    assert not (linux | windows) & set(notices.NOTICES["qt"]["left_out"])


def test_each_version_says_if_it_was_read_or_reconstructed():
    parts = notices.NOTICES["part"]
    assert [part["name"] for part in parts if ("version_read" in part) == ("version_rebuilt" in part)] == []
    rebuilt = {part["name"] for part in parts if "version_rebuilt" in part}
    assert {"libffi", "XZ Utils (liblzma)", "Emscripten"} <= rebuilt
    inside_the_runtime = {part["name"] for part in parts if part.get("only") == "appimage" and "type2-runtime" not in part["name"]}
    assert len(inside_the_runtime) == 6 and inside_the_runtime <= rebuilt
    assert [part["name"] for part in parts if "{holds}" in part.get("version_read", part.get("version_rebuilt")) and "holds" not in part] == []


@pytest.mark.parametrize("system", LISTS)
def test_what_qt_calls_optional_is_looked_for_in_files_of_the_package(system):
    entries = notices.qt_entries(system, LISTS[system], notices.qt_index()["entries"])
    optional = {entry["id"] for entry in entries if notices.is_optional(entry)}
    seen = notices.NOTICES["qt"]["seen"][system]
    assert {"freetype", "harfbuzz-ng", "libjpeg", "libpng", "zlib", "md4c", "libtiff", "libwebp"} <= optional
    assert set(seen) <= optional
    assert {row["file"] for row in seen.values()} <= set(LISTS[system])
    assert [name for name, row in seen.items() if len({"holds", "bytes", "uses"} & set(row)) != 1 or ("bytes" in row) != ("what" in row)] == []


def test_an_optional_part_of_qt_is_here_elsewhere_or_not_verified(tmp_path, monkeypatch):
    (tmp_path / "libQt6Gui.so.6").write_bytes(b"\x7fELF libfreetype.so.6 \x01\x02\x03 HB_SHAPER_LIST")
    seen = {"text": {"holds": "HB_SHAPER_LIST"}, "table": {"bytes": "010203", "what": "its table"}, "system": {"uses": "libfreetype.so.6"}}
    monkeypatch.setitem(notices.NOTICES["qt"]["seen"], "linux", {name: {"file": "libQt6Gui.so.6", **row} for name, row in seen.items()})
    entries = [{"id": name, "name": name, "used": "Optionally used in Qt GUI."} for name in ("text", "table", "system", "nobody-looked")]
    entries.append({"id": "always", "name": "always", "used": "Used in Qt Core."})
    here, elsewhere, unknown = notices.look_for("linux", tmp_path, entries)
    assert [(entry["id"], why) for entry, why in here] == [("text", "libQt6Gui.so.6: “HB_SHAPER_LIST”"), ("table", "libQt6Gui.so.6: its table"), ("always", "")]
    assert [(entry["id"], why) for entry, why in elsewhere] == [("system", "libQt6Gui.so.6 asks for libfreetype.so.6")]
    assert [entry["id"] for entry, _ in unknown] == ["nobody-looked"]
    (tmp_path / "libQt6Gui.so.6").write_bytes(b"\x7fELF another build")
    with pytest.raises(SystemExit, match="libQt6Gui.so.6 no longer has"):
        notices.look_for("linux", tmp_path, entries)


def test_a_wheel_of_another_version_stops_the_build(tmp_path, monkeypatch):
    wheel(tmp_path / "site", "PySide6_Essentials", "LGPL-3.0-only")
    monkeypatch.setitem(notices.NOTICES, "part", [{"name": "PySide6", "version": "6.12.0", "wheel": "PySide6_Essentials", "files": ["a.dll"]}])
    with pytest.raises(SystemExit, match="PySide6 6.12.0: the wheel is 1.0"):
        notices.part_rows("windows", tmp_path, {"a.dll": "PySide6_Essentials"}, tmp_path, {"wheels": [str(tmp_path / "site")]})


@pytest.fixture
def ubuntu(tmp_path, monkeypatch):
    """A computer with one package of Ubuntu, and its row."""
    doc = tmp_path / "doc/libfirst1/copyright"
    doc.parent.mkdir(parents=True)
    doc.write_text("Files: *\nLicense: LGPL-2.1+\n The text is in /usr/share/common-licenses/LGPL-2.1.\n", encoding="utf-8")
    (tmp_path / "common").mkdir()
    (tmp_path / "common/LGPL-2.1").write_text("the long text", encoding="utf-8")
    monkeypatch.setattr(notices, "UBUNTU_DOC", tmp_path / "doc")
    monkeypatch.setattr(notices, "COMMON_LICENSES", tmp_path / "common")
    monkeypatch.setattr(notices, "ubuntu_source", lambda package: ("1:1.2-3ubuntu4", "first", "1.2-3"))
    monkeypatch.setattr(notices, "is_wanted", lambda package: package == "libfirst1")
    monkeypatch.setitem(notices.NOTICES, "ubuntu", {"libfirst1": {"licence": "LGPL-2.1+", "line": 2, "text": "License: LGPL-2.1+"}})
    return doc


def test_the_packages_of_ubuntu_have_the_version_of_the_computer_that_builds(ubuntu, tmp_path):
    rows = notices.ubuntu_rows({"libfirst.so.1": "libfirst1"}, tmp_path / "out")
    assert rows == [("libfirst1", "1:1.2-3ubuntu4", ["libfirst.so.1"], "LGPL-2.1+", "line 2: “License: LGPL-2.1+”", "", "first 1.2-3, in the archive")]
    assert (tmp_path / "out/ubuntu/libfirst1/copyright").read_text(encoding="utf-8") == ubuntu.read_text(encoding="utf-8")
    assert (tmp_path / "out/ubuntu/common-licenses/LGPL-2.1").is_file()


def test_a_copyright_file_that_changed_stops_the_build(ubuntu, tmp_path):
    ubuntu.write_text("Files: *\nCopyright: somebody\nLicense: LGPL-2.1+\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"libfirst1: line 2 .* now at \[3\]"):
        notices.ubuntu_rows({"libfirst.so.1": "libfirst1"}, tmp_path / "out")


def test_a_file_of_another_version_stops_the_build(tmp_path):
    (tmp_path / "python").mkdir()
    for name in ("libcrypto-3.dll", "libssl-3.dll"):
        (tmp_path / "python" / name).write_bytes(b"MZ OpenSSL 3.0.99 ")
    (tmp_path / "out").mkdir()
    with pytest.raises(SystemExit, match="OpenSSL 3.0.16"):
        notices.part_rows("windows", tmp_path, {f"python/lib{name}-3.dll": "Python" for name in ("crypto", "ssl")}, tmp_path / "out", {})


def wheel(folder, name, licence):
    """An installed package, as its metadata tells it."""
    info = folder / f"{name}-1.0.dist-info"
    info.mkdir(parents=True)
    (info / "METADATA").write_text(f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\nLicense-Expression: {licence}\n", encoding="utf-8")
    (info / "LICENSE").write_text("text", encoding="utf-8")
    (info / "RECORD").write_text(f"{info.name}/METADATA,,\n{info.name}/LICENSE,,\n", encoding="utf-8")
    return list(notices.importlib.metadata.distributions(path=[str(folder)]))


def test_a_python_package_needs_its_notice_and_the_same_licence(tmp_path):
    (tmp_path / "out").mkdir()
    assert notices.distribution_rows(wheel(tmp_path / "a", "platformdirs", "MIT"), tmp_path / "out") == [("platformdirs", "1.0", "MIT", ["python/platformdirs/LICENSE"], "https://pypi.org/project/platformdirs/1.0/")]
    with pytest.raises(SystemExit, match="unheard: a Python package without a notice"):
        notices.distribution_rows(wheel(tmp_path / "b", "unheard", "MIT"), tmp_path / "out")
    with pytest.raises(SystemExit, match="its metadata says GPL-3.0-only"):
        notices.distribution_rows(wheel(tmp_path / "c", "platformdirs", "GPL-3.0-only"), tmp_path / "out")


@pytest.mark.parametrize(("build", "system"), [("build.sh", "linux"), ("build_windows_portable.sh", "windows")])
def test_the_builds_write_the_notices_after_the_check_of_the_files(build, system):
    text = source(f"packaging/{build}")
    package = "make_archive" if system == "windows" else "cp -a"
    assert text.index(f'package_files.py" check {system}') < text.index(f'notices.py" {system}') < text.index(package, text.index(f'package_files.py" check {system}'))


@pytest.mark.parametrize("name", ["THIRD_PARTY.md", "packaging/NOTICE.txt"])
def test_the_summaries_name_the_list_and_the_same_versions(name):
    text = source(name)
    assert "third-party/LIST.md" in text
    assert "code.qt.io" not in text, "the sources of Qt need their version"
    assert f"{len(notices.NOTICES['ubuntu'])} packages" in text
    versions = {part["name"]: part.get("version") for part in PARTS.values()}
    for part in ("Qt", "ICU", "libfuse", "Python"):
        assert f"{versions[part]}" in text, part
    assert versions["type2-runtime, the runtime of the AppImage"] in text
