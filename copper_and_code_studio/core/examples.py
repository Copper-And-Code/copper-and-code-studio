# SPDX-License-Identifier: GPL-3.0-or-later
"""The examples that the packages carry, and File → Open Example.

The packages hold the folders of BUNDLED in examples/ next to the runtime; a clone reads the same
folders from examples/ of the repository. An example is never opened where it is: the AppImage is
read-only, and a change would be lost at the next update. copy_example() copies it to a folder of
the user, with the MIT licence of the examples. The copy is a project of its own, with its own
projectId, and its READMEs link the other examples on GitHub, since they are not next to it.

Run as a module, it copies the set for a package:

    python -m copper_and_code_studio.core.examples <destination>
"""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
from uuid import uuid4

from copper_and_code_studio import __version__
from copper_and_code_studio.platform import CREATE_NO_WINDOW, root_dir

REPOSITORY = "https://github.com/Copper-And-Code/copper-and-code-studio"
LICENSE_FILE = "LICENSE-MIT.txt"  # the licence of the examples, at the root of the repository and of examples/ in a package

# Left out of a copy and of the packages: what the tests, the site and the videos use, not a user.
# visual/ holds the reference images of the visual tests, demo.json the card of the site's gallery,
# showreel*.toml the script of a video; build/ and dist/ are outputs of the IDE, made again on demand.
LEFT_OUT_FOLDERS = {"visual", "build", "dist", "__pycache__"}
LEFT_OUT_FILES = {"demo.json", "mcp-session.json", "mcp-result.json"}
LEFT_OUT_PATTERNS = ("showreel*.toml", "*.pyc")


@dataclass(frozen=True)
class Example:
    folder: str        # relative to examples/
    name: str
    description: str   # one line, in English: the menu translates it
    group: str         # "480×480", "1024×600" or "Programs"
    entry: str = "project.json"  # a project; a program names its .py file

    @property
    def is_program(self):
        return not self.entry.endswith(".json")

    @property
    def folder_name(self):
        """The name of the copy: Forecast-480x480, Shell."""
        resolution = self.folder.split("/")[0]
        return f"{self.name}-{resolution}" if "x" in resolution and resolution[0].isdigit() else self.name


BUNDLED = (
    Example("480x480/forecast", "Forecast", "The weather now and for the next five days, for up to five places", "480×480"),
    Example("480x480/clock", "Clock", "An analog clock with the date, dimmed at night", "480×480"),
    Example("480x480/eim-01", "EIM-01", "An industrial monitor with five pages", "480×480"),
    Example("1024x600/forecast", "Forecast", "The weather now and for the next five days, for up to five places", "1024×600"),
    Example("1024x600/clock", "Clock", "An analog clock with the date, dimmed at night", "1024×600"),
    Example("1024x600/eim-01", "EIM-01", "An industrial monitor with five pages", "1024×600"),
    Example("1024x600/bricks", "Bricks", "A game: move the paddle and break the bricks", "1024×600"),
    Example("shell", "Shell", "A Linux-like shell with two text editors, a program without pages", "Programs", "shell.py"),
)
GROUPS = ("480×480", "1024×600", "Programs")


def examples_root(root=None):
    """examples/ of the repository, or of the package: both lie next to the runtime."""
    return (Path(root) if root is not None else root_dir()) / "examples"


def license_path(root=None):
    """The MIT text: in a package inside examples/, in a clone at the root of the repository."""
    base = examples_root(root)
    return base / LICENSE_FILE if (base / LICENSE_FILE).is_file() else base.parent / LICENSE_FILE


def bundled_examples(root=None):
    """The examples of BUNDLED that are there, in their order."""
    base = examples_root(root)
    return [example for example in BUNDLED if (base / example.folder / example.entry).is_file()]


def more_examples_url(version=__version__):
    """The examples folder of the tag of this version on GitHub, not of main: the same files as the package."""
    return f"{REPOSITORY}/tree/v{version}/examples"


def default_destination(documents, example):
    """Documents/Copper and Code Studio/examples/<name>: proposed, the user may choose another folder."""
    return Path(documents) / "Copper and Code Studio" / "examples" / example.folder_name


def left_out(relative):
    """True for a file of an example folder that a user does not need: see LEFT_OUT_*."""
    relative = Path(relative)
    if any(part in LEFT_OUT_FOLDERS for part in relative.parts[:-1]):
        return True
    return relative.name in LEFT_OUT_FILES or any(relative.match(pattern) for pattern in LEFT_OUT_PATTERNS)


def example_files(folder):
    """The files of an example folder that travel with it, relative to the folder, in order."""
    folder = Path(folder)
    return sorted(path.relative_to(folder) for path in folder.rglob("*") if path.is_file() and not left_out(path.relative_to(folder)))


# A link of a README that leaves the folder of its example: ](../settings/README.md#anchor)
OUTSIDE_LINK = re.compile(r"\]\((\.\./[^)\s#]*)(#[^)\s]*)?\)")


def portable_links(text, folder, version=__version__):
    """The text of a README of examples/<folder>, with the links that leave the folder as addresses on GitHub.

    In the repository an example links its neighbours with relative paths. A copy is alone in a
    folder of the user, and a package holds only some examples: there the same links lead nowhere.
    They go to the tag of this version, whose files are those of the package.
    """
    def address(match):
        target = posixpath.normpath(posixpath.join("examples", folder, match.group(1)))
        if target.startswith(".."):
            return match.group(0)  # outside the repository: nothing to point at
        kind = "blob" if posixpath.splitext(target)[1] else "tree"
        return f"]({REPOSITORY}/{kind}/v{version}/{target}{match.group(2) or ''})"

    return OUTSIDE_LINK.sub(address, text)


def _copy_file(source, target, folder):
    """One file of an example: a README with its links made portable, the others as they are."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() == ".md":
        target.write_bytes(portable_links(source.read_bytes().decode("utf-8"), folder).encode("utf-8"))
    else:
        shutil.copy2(source, target)


def _give_new_id(entry):
    """A copy of a project gets a projectId of its own, as Save As gives one.

    The IDE names the folder of an app on a board from this id: with the id of the example, two
    copies changed in different ways would be the same app there, and one would replace the other.
    Only the id changes: the rest of the file stays byte for byte.
    """
    data = entry.read_bytes()
    old = json.loads(data.decode("utf-8")).get("projectId")
    if not isinstance(old, str) or not old:
        return  # the IDE gives one at the first save
    pattern = re.compile(rb'("projectId"\s*:\s*")' + re.escape(old.encode("utf-8")) + rb'"')
    entry.write_bytes(pattern.sub(rb"\g<1>" + uuid4().hex.encode("ascii") + b'"', data, count=1))


def copy_example(example, destination, root=None):
    """Copy an example and its licence to destination, a folder that must not exist. Return the file to open or run."""
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    source = examples_root(root) / example.folder
    files = example_files(source)
    destination.mkdir(parents=True)
    try:
        for relative in files:
            _copy_file(source / relative, destination / relative, example.folder)
        licence = license_path(root)
        if licence.is_file() and not (destination / LICENSE_FILE).exists():
            shutil.copy2(licence, destination / LICENSE_FILE)
        if not example.is_program:
            _give_new_id(destination / example.entry)
    except (OSError, ValueError):
        # Half a copy would pass for the example at the next try: the folder made here goes.
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return destination / example.entry


def _identity(path):
    """What tells one example from another in a project file: its name and the size of its display.

    The name alone is not enough: Forecast and Clock have the same one at 480×480 and at 1024×600.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    display = data.get("display") or {}
    return data.get("projectName"), display.get("width"), display.get("height")


def is_copy_of(example, entry, root=None):
    """True if entry, a file of a folder that exists, is the project or program of example."""
    entry = Path(entry)
    if not entry.is_file():
        return False
    if example.is_program:
        return True  # a program has no name inside: its file name is the check
    try:
        return _identity(entry) == _identity(examples_root(root) / example.folder / example.entry)
    except (OSError, ValueError, AttributeError):
        return False


def _git(folder, *arguments):
    """The output of git in folder, or None when git is missing or fails there."""
    try:
        done = subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, timeout=30, creationflags=CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def tracked_files(folder, repository):
    """The files of folder that git tracks, relative to it, when repository is the root of a git checkout.

    None without git, or when the git around folder is another one: a source archive extracted
    inside a folder that is itself a repository, whose index knows nothing of these files.
    """
    top = _git(repository, "rev-parse", "--show-toplevel")
    if top is None or Path(os.fsdecode(top.strip())).resolve() != Path(repository).resolve():
        return None
    listed = _git(folder, "ls-files", "-z")
    if listed is None:
        return None
    return {Path(os.fsdecode(name)) for name in listed.split(b"\0") if name}


def stage(destination, root=None, skipped=None):
    """Copy the set of BUNDLED, with the MIT text, to destination: examples/ of a package. Return the files copied.

    From a git checkout of the repository only the files git tracks go in: a note or a trial left in
    an example folder must not reach a package. They are added to skipped, a list, when one is given.
    Without a checkout of its own (a source archive) every file that is not left out goes in.
    """
    destination = Path(destination)
    base = examples_root(root)
    copied = []
    for example in BUNDLED:
        source = base / example.folder
        if not (source / example.entry).is_file():
            raise FileNotFoundError(source / example.entry)
        tracked = tracked_files(source, base.parent)
        if tracked is not None and Path(example.entry) not in tracked:
            raise FileNotFoundError(f"examples/{example.folder}/{example.entry} is not tracked by git: add it, or build from a clean clone")
        for relative in example_files(source):
            if tracked is not None and relative not in tracked:
                if skipped is not None:
                    skipped.append(Path(example.folder) / relative)
                continue
            _copy_file(source / relative, destination / example.folder / relative, example.folder)
            copied.append(Path(example.folder) / relative)
    shutil.copy2(base.parent / LICENSE_FILE, destination / LICENSE_FILE)
    copied.append(Path(LICENSE_FILE))
    return copied


def main(arguments=None):
    arguments = sys.argv[1:] if arguments is None else arguments
    if len(arguments) != 1:
        print("usage: python -m copper_and_code_studio.core.examples <destination>", file=sys.stderr)
        return 2
    destination = Path(arguments[0])
    if destination.exists():
        shutil.rmtree(destination)
    skipped = []
    copied = stage(destination, skipped=skipped)
    print(f"{len(copied)} files of {len(BUNDLED)} examples in {destination}")
    for path in skipped:
        print(f"left out, not tracked by git: examples/{path.as_posix()}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
