"""packaging/sources.py: the archive of the sources has every part under the LGPL and the GPL, in the right version."""

import hashlib
import importlib.metadata
import importlib.util
from pathlib import Path
import re
import subprocess
import tarfile

import pytest

ROOT = Path(__file__).parents[1]
# By its path: "packaging" is also the name of a package of PyPI.
spec = importlib.util.spec_from_file_location("package_sources", ROOT / "packaging/sources.py")
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)

spec = importlib.util.spec_from_file_location("notices", ROOT / "packaging/notices.py")
notices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notices)

LINUX = {origin for origin in sources.read_list(sources.LISTS["linux"]).values() if origin in sources.UBUNTU}


def test_every_package_under_the_gpl_is_in_the_archive_or_left_out_with_a_reason():
    named = {package for package in LINUX if "GPL" in sources.UBUNTU[package]["licence"]}
    assert set(sources.SOURCES["left_out"]) <= named
    assert all(sources.SOURCES["left_out"].values())
    wanted = {package for package in LINUX if sources.is_wanted(package)}
    assert wanted == named - set(sources.SOURCES["left_out"])
    assert {"libglib2.0-0t64", "libgtk-3-0t64", "libcairo2", "libsystemd0", "libgmp10", "libmp3lame0"} <= wanted
    # Left out are the licences that offer another one, or have an exception: never a plain LGPL.
    assert [package for package in sources.SOURCES["left_out"] if not re.search(r" or |exception", sources.UBUNTU[package]["licence"], re.IGNORECASE)] == []


def test_the_archive_has_the_modules_of_qt_of_both_packages():
    qt = notices.NOTICES["qt"]["sources"]
    version = notices.qt_index()["version"]
    minor = version.rpartition(".")[0]
    wanted = {notices.QT_SOURCES.format(minor=minor, version=version, module=module) for module in {*qt["linux"], *qt["windows"]}}
    assert {source["url"] for source in sources.SOURCES["source"] if source["part"] == "Qt"} == wanted
    pyside = next(part for part in notices.NOTICES["part"] if part["name"] == "PySide6 and Shiboken")
    assert [source["url"] for source in sources.SOURCES["source"] if source["part"] == pyside["name"]] == [pyside["source"]]


def test_the_archive_has_the_whole_runtime_of_the_appimage():
    runtime = {part["name"]: part["version"] for part in notices.NOTICES["part"] if part.get("only") == "appimage"}
    fetched = {source["part"]: source for source in sources.SOURCES["source"] if source["folder"] == "appimage-runtime"}
    assert set(fetched) == set(runtime)
    assert [name for name, version in runtime.items() if version not in fetched[name]["url"]] == []


def test_the_archive_has_the_esptool_of_the_packages():
    pinned = re.search(r'"esptool==([\d.]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8")).group(1)
    names = [source.get("file", source["url"].rpartition("/")[2]) for source in sources.SOURCES["source"] if source["part"] == "esptool"]
    assert names[0] == f"esptool-{pinned}.tar.gz"
    # The programs for the chips come from the release their own README names.
    readme = importlib.metadata.distribution("esptool").locate_file("esptool/targets/stub_flasher/1/README.md").read_text(encoding="utf-8")
    release = re.search(r"esptool-legacy-flasher-stub/releases/tag/v([\d.]+\d)", readme).group(1)
    assert names[1:] == [f"esptool-legacy-flasher-stub-{release}.tar.gz"]


def test_no_part_under_the_gpl_is_out_of_the_archive():
    """NOTICE.txt says the archive has all of them. An exception for who uses the part is the only way out."""
    others = [(part["name"], part["licence"], notices.is_archived(part)) for part in notices.NOTICES["part"] if part["name"] != "Copper and Code Studio"]
    others += [(name, given["licence"], notices.is_archived({"name": name})) for name, given in notices.NOTICES["python"].items()]
    named = [(name, licence, archived) for name, licence, archived in others if "GPL" in licence]
    assert {"esptool", "Qt", "libfuse"} <= {name for name, _, _ in named}
    assert [name for name, licence, archived in named if not archived and "exception" not in licence.lower()] == []


def test_every_source_has_a_sum_and_a_name_of_its_own():
    names = [source.get("file", source["url"].rpartition("/")[2]) for source in sources.SOURCES["source"]]
    assert len(set(names)) == len(names)
    assert [source["url"] for source in sources.SOURCES["source"] if not re.fullmatch(r"[0-9a-f]{64}", source["sha256"]) or not source["url"].startswith("https://")] == []


def test_the_list_says_which_components_are_in_the_archive():
    archived = {(part["name"], part.get("only")) for part in notices.NOTICES["part"] if notices.is_archived(part)}
    assert {("Qt", None), ("PySide6 and Shiboken", None), ("libfuse", "appimage"), ("zlib", "appimage")} <= archived
    assert ("zlib", None) not in archived  # the one inside Python for Windows
    assert ("ICU", None) not in archived


SHOWSRC = """Package: first
Version: 1.0-1
Checksums-Sha256:
 {old} 3 first_1.0-1.dsc

Package: first
Version: 1:1.0-1ubuntu2
Checksums-Sha1:
 aaaa 3 first_1.0-1ubuntu2.dsc
Checksums-Sha256:
 {dsc} 3 first_1.0-1ubuntu2.dsc
 {tar} 3 first_1.0.orig.tar.xz
Directory: pool/main/f/first
"""


@pytest.fixture
def ubuntu(monkeypatch):
    """A computer with two packages of one source, and what apt and dpkg answer there."""
    digest = {name: hashlib.sha256(name.encode()).hexdigest() for name in ("old", "dsc", "tar")}
    served = {"first_1.0-1ubuntu2.dsc": b"dsc", "first_1.0.orig.tar.xz": b"tar"}
    commands = []

    def run(command, cwd=None, **options):
        commands.append(command)
        if command[0] == "dpkg-query":
            return subprocess.CompletedProcess(command, 0, "1:1.0-1ubuntu2+b1 first 1:1.0-1ubuntu2")
        if command[0] == "apt-cache":
            return subprocess.CompletedProcess(command, 0, SHOWSRC.format(**digest))
        for name, content in served.items():
            (cwd / name).write_bytes(content)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(sources.subprocess, "run", run)
    monkeypatch.setattr(sources, "read_list", lambda path: {"liba.so": "liba1", "libb.so": "libb1", "libc.so": "libc1"})
    monkeypatch.setattr(sources, "UBUNTU", {"liba1": {"licence": "LGPL-2.1+"}, "libb1": {"licence": "LGPL-2+"}, "libc1": {"licence": "MIT"}})
    return served, commands


def test_the_sources_of_ubuntu_are_those_of_the_installed_version(ubuntu, tmp_path):
    files, packages = sources.ubuntu_files(tmp_path / "ubuntu")
    assert packages == {("first", "1:1.0-1ubuntu2"): ["liba1", "libb1"]}
    assert files == {f"ubuntu/first/{name}": tmp_path / "ubuntu" / name for name in ("first_1.0-1ubuntu2.dsc", "first_1.0.orig.tar.xz")}
    assert ubuntu[1][-1][-1] == "first=1:1.0-1ubuntu2"


def test_a_source_of_ubuntu_with_another_sum_stops(ubuntu, tmp_path):
    ubuntu[0]["first_1.0.orig.tar.xz"] = b"another"
    with pytest.raises(SystemExit, match="first_1.0.orig.tar.xz is not the file expected"):
        sources.ubuntu_files(tmp_path / "ubuntu")


def test_a_version_the_archive_of_ubuntu_no_longer_has_stops(ubuntu):
    with pytest.raises(SystemExit, match="first 9.9: the archive of Ubuntu no longer has this source"):
        sources.index_of("first", "9.9")


def test_a_download_is_checked_when_it_comes_and_at_every_build(tmp_path):
    (tmp_path / "from").mkdir()
    (tmp_path / "from/a-1.tar.gz").write_bytes(b"good")
    source = {"folder": "qt", "url": (tmp_path / "from/a-1.tar.gz").as_uri(), "sha256": hashlib.sha256(b"good").hexdigest()}
    assert sources.fetch(source, tmp_path) == ("qt/a-1.tar.gz", tmp_path / "a-1.tar.gz")
    (tmp_path / "a-1.tar.gz").write_bytes(b"bad")
    with pytest.raises(SystemExit, match="a-1.tar.gz is not the file expected"):
        sources.fetch(source, tmp_path)


def test_the_same_files_give_the_same_archive(tmp_path):
    (tmp_path / "a.tar").write_bytes(b"content")
    text = sources.read_me("1.2", {("first", "1.0"): ["liba1"]})
    for name in ("one", "two"):
        (tmp_path / name).mkdir()
        sources.write_archive(tmp_path / name / sources.archive_name("1.2"), {"ubuntu/first/a.tar": tmp_path / "a.tar"}, text)
        (tmp_path / "a.tar").touch()
    archives = [(tmp_path / name / "Copper_and_Code_Studio-1.2-sources.tar") for name in ("one", "two")]
    assert archives[0].read_bytes() == archives[1].read_bytes()
    with tarfile.open(archives[0]) as archive:
        top = "Copper_and_Code_Studio-1.2-sources"
        assert archive.getnames() == [f"{top}/README.txt", f"{top}/SHA256SUMS", f"{top}/ubuntu/first/a.tar"]
        assert archive.extractfile(f"{top}/SHA256SUMS").read().decode() == f"{hashlib.sha256(b'content').hexdigest()}  ubuntu/first/a.tar\n"
        assert "first 1.0: liba1" in archive.extractfile(f"{top}/README.txt").read().decode()


def test_the_container_of_the_build_makes_the_archive():
    script = (ROOT / "packaging/build_in_container.sh").read_text(encoding="utf-8")
    assert script.index("deb deb-src") < script.index("apt-get update")
    assert script.index("./packaging/build.sh\n") < script.index("./packaging/sources.py cache/sources dist")


@pytest.mark.parametrize("name", ["THIRD_PARTY.md", "packaging/NOTICE.txt"])
def test_the_notices_say_where_the_sources_are(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert sources.archive_name("<version>") in text
    assert sources.RELEASES in text
