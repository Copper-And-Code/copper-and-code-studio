#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The archive of the sources to attach to a release: what the packages hold under the LGPL and the GPL.

    packaging/sources.py cache/sources dist

build_in_container.sh runs it after the build, in the same container: the sources of the Ubuntu packages are
those of the versions dpkg-query gives there, and another container could have others. Which packages: those
of linux-files.txt whose licence in notices.toml names the GPL or the LGPL, without those that sources.toml
leaves out with a reason. Qt, PySide6, esptool and the runtime of the AppImage are in sources.toml, with their
address.

Every file is checked by its SHA-256: for Ubuntu the one in the index of the archive, which apt checks by its
signature; for the others the one in sources.toml. The first folder keeps the downloads for the next build.
"""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tomllib
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from package_files import LISTS, read_list  # noqa: E402

UBUNTU = tomllib.loads((HERE / "notices.toml").read_text(encoding="utf-8"))["ubuntu"]
SOURCES = tomllib.loads((HERE / "sources.toml").read_text(encoding="utf-8"))
RELEASES = "https://github.com/Copper-And-Code/copper-and-code-studio/releases"


def studio_version():
    return re.search(r'__version__ = "([^"]+)"', (ROOT / "copper_and_code_studio/__init__.py").read_text(encoding="utf-8")).group(1)


def archive_name(version):
    return f"Copper_and_Code_Studio-{version}-sources.tar"


def is_wanted(package):
    """If the source of a package of Ubuntu goes in the archive."""
    return "GPL" in UBUNTU[package]["licence"] and package not in SOURCES["left_out"]


def ubuntu_source(package):
    """Version of an installed package of Ubuntu, name and version of its source."""
    answer = subprocess.run(["dpkg-query", "-W", "-f", "${Version} ${source:Package} ${source:Version}", package], capture_output=True, text=True)
    if answer.returncode:
        raise SystemExit(f"{package}: this computer does not have the package")
    return tuple(answer.stdout.split())


def sum_of(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(path, expected):
    if sum_of(path) != expected:
        raise SystemExit(f"{path} is not the file expected: its SHA-256 is not {expected}. Remove it to download it again")


def index_of(source, version):
    """{file: SHA-256} of a source of Ubuntu, from the index of the archive."""
    answer = subprocess.run(["apt-cache", "showsrc", "--only-source", source], capture_output=True, text=True, check=True).stdout
    for entry in answer.split("\n\n"):
        if re.search(rf"^Version: {re.escape(version)}$", entry, re.MULTILINE):
            sums = re.search(r"^Checksums-Sha256:((?:\n .+)+)", entry, re.MULTILINE).group(1)
            return {name: digest for digest, _, name in (line.split() for line in sums.strip().splitlines())}
    raise SystemExit(f"{source} {version}: the archive of Ubuntu no longer has this source. Is the container up to date?")


def ubuntu_files(folder):
    """{path in the archive: file} for the sources of Ubuntu, and {(source, version): packages}."""
    packages = {}
    for package in sorted({origin for origin in read_list(LISTS["linux"]).values() if origin in UBUNTU and is_wanted(origin)}):
        packages.setdefault(ubuntu_source(package)[1:], []).append(package)
    folder.mkdir(parents=True, exist_ok=True)
    wanted = {source: index_of(*source) for source in packages}
    # apt leaves alone what it has already downloaded, when it is whole.
    subprocess.run(["apt-get", "source", "-qq", "--download-only", "--only-source", *(f"{name}={version}" for name, version in packages)], cwd=folder, check=True, stdout=subprocess.DEVNULL)
    files = {}
    for (source, _), sums in wanted.items():
        for name, digest in sums.items():
            check(folder / name, digest)
            files[f"ubuntu/{source}/{name}"] = folder / name
    return files, packages


def fetch(source, folder):
    """A file of sources.toml, downloaded once and checked every time."""
    path = folder / source.get("file", source["url"].rpartition("/")[2])
    if not path.is_file():
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(source["url"], timeout=60) as answer, part.open("wb") as stream:
            while block := answer.read(1 << 20):
                stream.write(block)
        part.replace(path)
    check(path, source["sha256"])
    return f"{source['folder']}/{path.name}", path


def read_me(version, packages):
    lines = [
        f"The sources of what the packages of Copper and Code Studio {version} hold under the LGPL and the GPL.",
        f"The release of a version has this archive next to the packages: {RELEASES}/tag/v{version}",
        "The sources of Copper and Code Studio itself are the ones of that tag. The licence of each part is in",
        "third-party/LIST.md, in the licenses folder of the packages.",
        "",
        "qt/                Qt and PySide6, in both packages",
        "esptool/           esptool, in both packages, and the programs it sends to a chip",
        "appimage-runtime/  the program at the head of the AppImage. To link it again with a changed libfuse:",
        "                   type2-runtime has the patch to libfuse and the scripts that build it, in an Alpine",
        "                   Linux 3.21; there zstd, zlib, mimalloc and musl are packages of Alpine, with its patches.",
        "ubuntu/            the libraries of Ubuntu 24.04 in the AppImage, one folder for each source package:",
        "",
        *(f"  {source} {number}: {', '.join(names)}" for (source, number), names in sorted(packages.items())),
        "",
        "To check the files: sha256sum -c SHA256SUMS",
    ]
    return "\n".join(lines) + "\n"


def write_archive(path, files, text):
    """The tar, not compressed because its files already are. The same files give the same archive."""
    texts = {"README.txt": text, "SHA256SUMS": "".join(f"{sum_of(file)}  {name}\n" for name, file in sorted(files.items()))}
    part = path.with_name(path.name + ".part")
    with tarfile.open(part, "w", format=tarfile.PAX_FORMAT) as archive:
        for name in [*texts, *sorted(files)]:
            entry = tarfile.TarInfo(f"{path.stem}/{name}")
            entry.mode = 0o644
            if name in texts:
                data = texts[name].encode()
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
            else:
                entry.size = files[name].stat().st_size
                with files[name].open("rb") as stream:
                    archive.addfile(entry, stream)
    part.replace(path)


def main(arguments):
    if len(arguments) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    downloads, output = map(Path, arguments)
    version = studio_version()
    files, packages = ubuntu_files(downloads / "ubuntu")
    with ThreadPoolExecutor(4) as pool:
        files.update(pool.map(lambda source: fetch(source, downloads), SOURCES["source"]))
    archive = output / archive_name(version)
    write_archive(archive, files, read_me(version, packages))
    print(f"Sources: {len(packages)} of Ubuntu and {len(SOURCES['source'])} others, {len(files)} files, {archive.stat().st_size:,} bytes in {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
