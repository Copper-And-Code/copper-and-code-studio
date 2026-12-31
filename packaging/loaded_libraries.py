#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""What the loader did not find while the AppImage ran, in the results of check_appimage.sh.

    packaging/loaded_libraries.py build/check-appimage

It fails when a library was looked for and not found, and linux-optional.txt does not name it with the reason why
Studio does without; when a self-test failed; when no sound arrived; and when the log does not have the programs and
the libraries that must be there, because then it proves nothing.
"""

from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from package_files import read_list  # noqa: E402

OPTIONAL = HERE / "linux-optional.txt"
RUNS = {"hidden": "the whole self-test", "x11": "the IDE on X11", "wayland": "the IDE on Wayland"}
# The IDE and the program of the simulator, and one library for each thing the runs are there to try.
PROGRAMS = {"copper-and-code-studio", "lvsim-runtime"}
LIBRARIES = {"libQt6Multimedia.so.6", "libpulse.so.0", "libSDL2-2.0.so.0", "libxcb-cursor.so.0", "libgtk-3.so.0", "libQt6WaylandClient.so.6"}


def read_log(text, there):
    """The program a log is about, the libraries it found and the ones it did not. there: the files that exist.

    The loader ends each search with an empty line, also when it found nothing. A search without it was cut short: the
    self-test stops a simulator that is still loading, and that says nothing of the library.
    """
    program, found, missing, name, tried = "", set(), set(), None, []
    for line in text[: text.rfind("\n") + 1].splitlines():  # without a last line that was cut too
        line = line.partition("\t")[2].strip()
        if asked := re.match(r"find library=(\S*) \[\d+\]; searching", line):
            name, tried = asked[1], []
        elif not line and name:
            (found if any(path in there for path in tried) else missing).add(name)
            name = None
        elif line.startswith("trying file="):
            tried.append(line.removeprefix("trying file="))
        elif line.startswith("initialize program: "):
            program = Path(line.partition(": ")[2]).name
    return program, found, missing - found


def read_run(folder, there):
    """The programs of a run, the libraries they found, and {library not found: the programs that asked for it}."""
    programs, found, missing = set(), set(), {}
    for log in sorted(folder.glob("log/*")):
        program, here, not_here = read_log(log.read_text(encoding="utf-8", errors="replace"), there)
        programs.add(program)
        found |= here
        for library in not_here:
            missing.setdefault(library, set()).add(program or "a program that did not start")
    return programs, found, missing


def problems(out, optional):
    """What is wrong, one line each, and the optional libraries that were not found."""
    out = Path(out)
    there = set((out / "there.txt").read_text(encoding="utf-8").splitlines()) if (out / "there.txt").is_file() else set()
    wrong, programs, found, missing = [], set(), set(), {}
    for name, what in RUNS.items():
        result = out / name / "result"
        if not result.is_file() or result.read_text(encoding="utf-8").strip() != "passed":
            wrong.append(f"{what} did not pass: see {out / name / 'output.txt'}")
        run = read_run(out / name, there)
        programs |= run[0]
        found |= run[1]
        for library, users in run[2].items():
            missing.setdefault(library, set()).update(users)
    wrong += [f"not found: {library}  asked by {', '.join(sorted(users))}" for library, users in sorted(missing.items()) if library not in optional]
    wrong += [f"never started, so the log proves nothing: {name}" for name in sorted(PROGRAMS - programs)]
    wrong += [f"never found nor missed, so the log proves nothing: {name}" for name in sorted(LIBRARIES - found - set(missing))]
    sound = out / "desk/sound.raw"
    if not sound.is_file() or not any(sound.read_bytes()):
        wrong.append("no sound of the simulator arrived at the sound card")
    return wrong, sorted(set(missing) & set(optional))


def main(arguments):
    if len(arguments) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    optional = read_list(OPTIONAL) if OPTIONAL.is_file() else {}
    wrong, without = problems(arguments[0], optional)
    for library in without:
        print(f"does without {library}: {optional[library]}")
    print("\n".join(wrong) if wrong else "The AppImage runs on a bare Ubuntu, with a sound, and every library it needs is there.", file=sys.stderr if wrong else sys.stdout)
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
