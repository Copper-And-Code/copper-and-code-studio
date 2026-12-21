# SPDX-License-Identifier: GPL-3.0-or-later
"""Who has the turn on a project: an agent, through the MCP server, or the person in the IDE.

Each process leaves a small note in the configuration folder, never beside the project: the server
at every call that names the project, the IDE while it has unsaved changes or the person took over.
The turn is a courtesy, which avoids collisions: what protects the data is the comparison of
revisions, also when a note is missing or wrong. So nothing here ever raises, and a note counts only
while its process lives: nothing stays locked after a crash.
"""
import hashlib
import json
import os
from pathlib import Path
import time

from copper_and_code_studio.platform import config_dir, process_alive

AGENT, PERSON = "agent", "person"
TURN_SECONDS = 300  # without calls an agent has finished, or thinks for long; the person can take over before
BEAT_SECONDS = 15  # how often the IDE writes its note again
BUSY_SECONDS = 1800  # a call can last long, as a build does, but a note is not believed forever
STALE_SECONDS = 60  # an IDE that has not written for so long is gone, whatever has its process number now
FORGET_SECONDS = 86400


def notes_folder():
    """One folder for the notes of every project: the IDE watches it."""
    return config_dir() / "turns"


def _prefix(path, role):
    name = os.path.normcase(str(Path(path).expanduser().resolve()))  # the same file reached by another way is one project
    return f"{hashlib.sha256(name.encode('utf-8', 'surrogatepass')).hexdigest()[:24]}-{role}-"


def _note_path(path, role):
    return notes_folder() / f"{_prefix(path, role)}{os.getpid()}.json"


def _patient(action):
    """On Windows a file being read or replaced by the other program refuses for an instant."""
    for _attempt in range(4):
        try:
            return action()
        except PermissionError:
            time.sleep(0.01)
    return action()


def write_note(path, role, **data):
    """Leave or renew the note of this process. False if it could not be written."""
    temporary = None
    try:
        target = _note_path(path, role)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps({"project": str(Path(path).expanduser().absolute()), "pid": os.getpid(), "time": time.time(), **data}), encoding="utf-8")
        _patient(lambda: os.replace(temporary, target))
        return True
    except (OSError, ValueError):
        if temporary is not None:
            _remove(temporary)
        return False


def _remove(target):
    try:
        _patient(target.unlink)
    except OSError:
        pass


def remove_note(path, role):
    try:
        _remove(_note_path(path, role))
    except (OSError, ValueError):
        pass


def sweep():
    """Remove the notes of programs that ended without doing it, on whatever project."""
    _read("*.json")


def _notes(path, role):
    return _read(f"{_prefix(path, role)}*.json")


def _read(pattern):
    """The notes that count; the others are removed."""
    try:
        files = sorted(notes_folder().glob(pattern))
    except (OSError, ValueError):
        return []
    notes = []
    for file in files:
        try:
            note = json.loads(_patient(lambda: file.read_text(encoding="utf-8")))
            pid, written = int(note["pid"]), float(note["time"])
        except (OSError, ValueError, KeyError, TypeError):
            continue  # being replaced, or not ours
        age = abs(time.time() - written)  # abs: a clock put back must not make a note last
        if age > FORGET_SECONDS or not process_alive(pid):
            _remove(file)
            continue
        notes.append({**note, "age": age})
    return notes


def agents(path):
    """Notes of the agents that are connected and have worked on the project, the latest first."""
    return sorted(_notes(path, AGENT), key=lambda note: note["age"])


def agent_with_turn(path):
    """The note of the agent at work: in the middle of a call, or with one not long ago."""
    return next((note for note in agents(path) if note["age"] < (BUSY_SECONDS if note.get("busy") else TURN_SECONDS)), None)


def agents_elsewhere(path):
    """Notes of the agents at work on projects other than path, which may be None, the latest first."""
    own = _prefix(path, AGENT) if path else None
    found = []
    for note in _read(f"*-{AGENT}-*.json"):
        try:
            project = Path(note["project"])
            if note["age"] < (BUSY_SECONDS if note.get("busy") else TURN_SECONDS) and project.is_absolute() and project.is_file() and _prefix(project, AGENT) != own:
                found.append(note)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            continue
    return sorted(found, key=lambda note: note["age"])


def person_with_turn(path):
    """The note of an IDE with unsaved changes ("unsaved") or where the person took over ("taken")."""
    return next((note for note in _notes(path, PERSON) if note["age"] < STALE_SECONDS), None)
