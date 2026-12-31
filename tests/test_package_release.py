"""packaging/release.py: no release without the sources of what the packages hold, and none twice."""

import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tarfile
import zipfile

import pytest

ROOT = Path(__file__).parents[1]
# By its path: "packaging" is also the name of a package of PyPI.
spec = importlib.util.spec_from_file_location("package_release", ROOT / "packaging/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

VERSION = "9.8.7"
ARCHIVE = f"Copper_and_Code_Studio-{VERSION}-sources.tar"
WINDOWS = f"Copper_and_Code_Studio-{VERSION}-portable-win64.zip"
LINUX_LIST = f"The sources are in {ARCHIVE}.\n| libgmp10 | 2:6.3.0-2 | libgmp.so.10 | LGPL-3+ | line 1 |  | gmp 2:6.3.0-2, in the archive |\n| zlib1g | 1:1.3 | libz.so.1 | Zlib | line 1 |  | zlib 1:1.3 |\n"


def write_sums(folder):
    names = sorted(path.name for path in folder.iterdir() if path.name != release.SUMS)
    (folder / release.SUMS).write_text("".join(f"{hashlib.sha256((folder / name).read_bytes()).hexdigest()}  {name}\n" for name in names))


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """The files of a release that is right. The AppImage is not one: the test gives its list."""
    folder = tmp_path / "release"
    folder.mkdir()
    with tarfile.open(folder / ARCHIVE, "w") as archive:
        archive.addfile(tarfile.TarInfo("sources/ubuntu/gmp/gmp_6.3.0-2.dsc"), io.BytesIO())
    with zipfile.ZipFile(folder / WINDOWS, "w") as package:
        package.writestr(release.LIST_WINDOWS, f"The sources are in {ARCHIVE}.\n")
    (folder / release.APPIMAGE).write_text("the package for Linux")
    (folder / "kit.zip").write_text("a kit")
    write_sums(folder)
    read = release.list_of
    monkeypatch.setattr(release, "list_of", lambda package: LINUX_LIST if package.suffix == ".AppImage" else read(package))
    monkeypatch.setattr(release, "studio_version", lambda: VERSION)
    monkeypatch.setattr(release, "released", lambda: {"v9.8.6"})
    return folder


def test_a_folder_with_everything_is_ready(folder):
    assert release.problems(folder, VERSION, {"v9.8.6"}) == []


@pytest.mark.parametrize("name", [ARCHIVE, WINDOWS, release.APPIMAGE, release.SUMS])
@pytest.mark.parametrize("empty", [False, True])
def test_none_of_the_four_files_can_be_missing_or_empty(folder, name, empty):
    (folder / name).unlink()
    if empty:
        (folder / name).touch()
    assert release.problems(folder, VERSION, set()) == [f"not in {folder}: {name}"]


def test_a_version_has_one_release(folder):
    assert release.problems(folder, VERSION, {f"v{VERSION}"}) == [f"{VERSION}, the version in copper_and_code_studio/__init__.py, has a release already"]


def test_the_sums_are_those_of_the_files_of_the_folder(folder):
    (folder / "kit.zip").write_text("another kit")
    (folder / "late.zip").write_text("added after the sums")
    with (folder / release.SUMS).open("a") as sums:
        sums.write(f"{'0' * 64}  gone.zip\n")
    assert release.problems(folder, VERSION, set()) == ["not in SHA256SUMS.txt: late.zip", "in SHA256SUMS.txt and not in the folder: gone.zip", "another sum than in SHA256SUMS.txt: kit.zip"]


def test_a_package_of_another_version_is_told(folder):
    """The AppImage has no version in its name."""
    with zipfile.ZipFile(folder / WINDOWS, "w") as package:
        package.writestr(release.LIST_WINDOWS, "The sources are in Copper_and_Code_Studio-9.8.6-sources.tar.\n")
    write_sums(folder)
    assert release.problems(folder, VERSION, set()) == [f"the LIST.md in {WINDOWS} does not name {ARCHIVE}: a package of another version?"]


def test_an_archive_of_another_build_is_told(folder):
    """Ubuntu updated a library between the two builds."""
    with tarfile.open(folder / ARCHIVE, "w") as archive:
        archive.addfile(tarfile.TarInfo("sources/ubuntu/gmp/gmp_6.3.0-1.dsc"), io.BytesIO())
    write_sums(folder)
    assert release.problems(folder, VERSION, set()) == [f"{release.APPIMAGE} has a library of gmp 2:6.3.0-2, whose source is not in {ARCHIVE}: from another build?"]


@pytest.fixture
def commands(monkeypatch):
    """The commands the script runs, which here do nothing."""
    ran = []
    monkeypatch.setattr(release.subprocess, "run", lambda command, **options: ran.append(command) or subprocess.CompletedProcess(command, 0))
    return ran


def test_create_gives_every_file_to_gh(folder, commands):
    assert release.main(["create", str(folder), "notes.md"]) == 0
    (command,) = commands
    assert command[:4] == ["gh", "release", "create", f"v{VERSION}"] and "--verify-tag" in command
    assert command[command.index("--notes-file") + 1] == "notes.md"
    assert {Path(name).name for name in command[command.index("notes.md") + 1 :]} == {ARCHIVE, WINDOWS, release.APPIMAGE, release.SUMS, "kit.zip"}


def test_create_makes_nothing_when_a_file_is_missing(folder, commands, capsys):
    (folder / ARCHIVE).unlink()
    assert release.main(["create", str(folder), "notes.md"]) == 1
    assert commands == [] and "No release." in capsys.readouterr().err


def test_check_and_a_wrong_command_make_nothing(folder, commands):
    assert release.main(["check", str(folder)]) == 0
    assert [release.main(arguments) for arguments in ([], ["create", str(folder)], ["make", str(folder)])] == [2, 2, 2]
    assert commands == []


def test_without_an_answer_of_github_there_is_no_release(monkeypatch):
    monkeypatch.setattr(release.subprocess, "run", lambda command, **options: subprocess.CompletedProcess(command, 1, "", "no network"))
    with pytest.raises(SystemExit, match="no network"):
        release.released()


def test_the_documentation_gives_the_files_and_the_command():
    text = (ROOT / "docs/packaging.md").read_text(encoding="utf-8")
    section = text.partition("\n## Making a release\n")[2].partition("\n## ")[0]
    create = section.partition("gh release create")[2].partition("```")[0]
    assert "--verify-tag" in create and "-sources.tar" in create and "-portable-win64.zip" in create and release.APPIMAGE in create and release.SUMS in create
    assert "packaging/release.py check" in section and "packaging/release.py create" in section
