#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The release on GitHub, from a folder with all its files. It makes none when something is missing.

    release.py check  dist/release-<version>             # only looks
    release.py create dist/release-<version> notes.md    # looks, then runs gh release create

LIST.md, in both packages, says that the archive of the sources is in the release of their version. So there is no
release without the archive, the two packages and SHA256SUMS.txt; none whose packages name another archive, or have
libraries of Ubuntu whose sources are not in it; and none for a version that has one already, because its files
would no longer be the ones people have.
"""

import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sources import archive_name, studio_version  # noqa: E402

REPOSITORY = "Copper-And-Code/copper-and-code-studio"
SUMS = "SHA256SUMS.txt"
APPIMAGE = "Copper_and_Code_Studio-x86_64.AppImage"
LIST_WINDOWS = "Copper_and_Code_Studio/licenses/third-party/LIST.md"
LIST_LINUX = "usr/bin/copper-and-code-studio/_internal/share/doc/copper-and-code-studio/licenses/third-party/LIST.md"


def windows_name(version):
    return f"Copper_and_Code_Studio-{version}-portable-win64.zip"


def released():
    """The tags that have a release, or the draft of one. Without an answer of GitHub nothing goes on."""
    command = ["gh", "release", "list", "-R", REPOSITORY, "--limit", "1000", "--json", "tagName", "--jq", ".[].tagName"]
    answer = subprocess.run(command, capture_output=True, text=True)
    if answer.returncode:
        raise SystemExit(f"GitHub did not say which versions have a release: {answer.stderr.strip()}")
    return set(answer.stdout.split())


def list_of(package):
    """The LIST.md a package carries, or nothing."""
    if package.suffix == ".zip":
        with zipfile.ZipFile(package) as archive:
            return archive.read(LIST_WINDOWS).decode() if LIST_WINDOWS in archive.namelist() else ""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([package.resolve(), "--appimage-extract", LIST_LINUX], cwd=folder, capture_output=True)
        found = Path(folder, "squashfs-root", LIST_LINUX)
        return found.read_text(encoding="utf-8") if found.is_file() else ""


def ubuntu_sources(archive):
    """{(source, version)} in the archive, by the names of the .dsc. They are without the epoch of the version."""
    with tarfile.open(archive) as members:
        return {tuple(Path(name).stem.split("_", 1)) for name in members.getnames() if name.endswith(".dsc")}


def sums_problems(folder):
    """Each file of the folder goes to the release: each one has its line in SHA256SUMS.txt, with the right sum."""
    lines = re.findall(r"^([0-9a-f]{64}) [ *](.+)$", (folder / SUMS).read_text(encoding="utf-8"), re.MULTILINE)
    written = {name: number for number, name in lines}
    there = {path.name for path in folder.iterdir()} - {SUMS}
    found = [f"not in {SUMS}: {name}" for name in sorted(there - set(written))]
    found += [f"in {SUMS} and not in the folder: {name}" for name in sorted(set(written) - there)]
    for name in sorted(there & set(written)):
        with (folder / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != written[name]:
                found.append(f"another sum than in {SUMS}: {name}")
    return found


def problems(folder, version, tags):
    """What stops the release of this version, one line each."""
    found = [f"{version}, the version in copper_and_code_studio/__init__.py, has a release already"] if f"v{version}" in tags else []
    archive, packages = archive_name(version), [APPIMAGE, windows_name(version)]
    missing = [name for name in [archive, *packages, SUMS] if not (folder / name).is_file() or not (folder / name).stat().st_size]
    if missing:
        return found + [f"not in {folder}: {name}" for name in missing]
    found += sums_problems(folder)
    there = ubuntu_sources(folder / archive)
    for package in packages:
        text = list_of(folder / package)
        if archive not in text:
            found.append(f"the LIST.md in {package} does not name {archive}: a package of another version?")
        for source, number in sorted(set(re.findall(r"\| (\S+) (\S+), in the archive \|$", text, re.MULTILINE))):
            if (source, number.partition(":")[2] or number) not in there:
                found.append(f"{package} has a library of {source} {number}, whose source is not in {archive}: from another build?")
    return found


def main(arguments):
    if len(arguments) != {"check": 2, "create": 3}.get(arguments[0] if arguments else ""):
        print(__doc__, file=sys.stderr)
        return 2
    folder, version = Path(arguments[1]), studio_version()
    found = problems(folder, version, released())
    if found:
        print("\n".join(found), "No release.", sep="\n", file=sys.stderr)
        return 1
    files = sorted(str(path) for path in folder.iterdir())
    print(f"Ready for the release {version}, with the archive of the sources: {len(files)} files.")
    if arguments[0] == "check":
        return 0
    command = ["gh", "release", "create", f"v{version}", "-R", REPOSITORY, "--verify-tag", "--title", f"Copper and Code Studio {version}"]
    return subprocess.run([*command, "--notes-file", arguments[2], *files]).returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
