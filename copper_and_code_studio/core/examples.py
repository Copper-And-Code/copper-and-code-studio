# SPDX-License-Identifier: GPL-3.0-or-later
"""The examples that the packages carry, and File → Open Example.

The packages hold the folders of BUNDLED in examples/ next to the runtime; a clone reads the same
folders from examples/ of the repository. An example is never opened where it is: the AppImage is
read-only, and a change would be lost at the next update. copy_example() copies it to a folder of
the user, with the MIT licence of the examples.

Run as a module, it copies the set for a package:

    python -m copper_and_code_studio.core.examples <destination>
"""

from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys

from copper_and_code_studio import __version__
from copper_and_code_studio.platform import root_dir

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
            (destination / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, destination / relative)
        licence = license_path(root)
        if licence.is_file() and not (destination / LICENSE_FILE).exists():
            shutil.copy2(licence, destination / LICENSE_FILE)
    except OSError:
        # Half a copy would pass for the example at the next try: the folder made here goes.
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return destination / example.entry


def is_copy_of(example, entry, root=None):
    """True if entry, a file of a folder that exists, is the project or program of example."""
    entry = Path(entry)
    if not entry.is_file():
        return False
    if example.is_program:
        return True  # a program has no name inside: its file name is the check
    try:
        found = json.loads(entry.read_text(encoding="utf-8")).get("projectName")
        expected = json.loads((examples_root(root) / example.folder / example.entry).read_text(encoding="utf-8")).get("projectName")
    except (OSError, ValueError, AttributeError):
        return False
    return found == expected


def stage(destination, root=None):
    """Copy the set of BUNDLED, with the MIT text, to destination: examples/ of a package. Return the files copied."""
    destination = Path(destination)
    base = examples_root(root)
    copied = []
    for example in BUNDLED:
        source = base / example.folder
        if not (source / example.entry).is_file():
            raise FileNotFoundError(source / example.entry)
        for relative in example_files(source):
            target = destination / example.folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, target)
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
    copied = stage(destination)
    print(f"{len(copied)} files of {len(BUNDLED)} examples in {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
