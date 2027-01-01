"""The Buzzer of the apps exported for a PC, heard through a file: no test here makes a sound.

SDL writes to a file what it would send to the card (its driver "disk"), ten times faster than it would be
heard, and opens the window in memory (its driver "dummy").
"""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time

import pytest

from copper_and_code_studio.build import release
from copper_and_code_studio.build.compiler import compile_python
from copper_and_code_studio.core.model import Project
from windows_start import VARIABLES, log_of, run_without_output

ROOT = Path(__file__).parents[1]
OUT, OUT_WIN64 = ROOT / "runtime/out", ROOT / "runtime/out-win64"
ON_WINDOWS = os.name == "nt"
RATE, SILENCE = 22050, 128
# Not SDL_DISKAUDIOFILE too: on Windows SDL reads the two in the same memory, and the file gets the name "1".
TO_A_FILE = {"SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIODELAY": "1"}
SOUND = "sdlaudio.raw"
NO_WINE = not ON_WINDOWS and shutil.which("wine") is None
KINDS = [
    pytest.param("linux-folder", marks=pytest.mark.skipif(ON_WINDOWS or not (OUT / "lvsim-runtime").exists(), reason="Linux runtime not built")),
    pytest.param("linux-single", marks=pytest.mark.skipif(ON_WINDOWS or not (OUT / "lvsim-onefile").exists(), reason="single-file launcher for Linux not built")),
    pytest.param("windows-folder", marks=pytest.mark.skipif(NO_WINE or not (OUT_WIN64 / "lvsim-standalone.exe").exists(), reason="Windows runtime or Wine not available")),
    pytest.param("windows-single", marks=pytest.mark.skipif(NO_WINE or not (OUT_WIN64 / "lvsim-onefile.exe").exists(), reason="single-file launcher for Windows or Wine not available")),
]
LINUX = KINDS[:2]

# One step every 200 ms; sounded() waits for an amount of sound instead, because the file grows at the
# speed of the computer: see measuring(). The last step ends the app.
SCRIPT = '''
import display_driver
import os

RATE = %d
asked = None

def sounded(samples):
    global asked
    if asked is None:
        asked = "wait-%%d" %% samples
        os.mkdir(asked)
        return "again"
    try:
        os.stat(asked)
        return "again"
    except OSError:
        asked = None

def end():
    display_driver.poll = lambda: False     # what it returns when the window is closed

def fall():
    display_driver.poll = lambda: 1 // 0

steps = [%s]

def step(timer):
    if steps[0]() != "again":
        steps.pop(0)
    if not steps:
        timer.delete()

lv.timer_create(step, 200, None)
'''


def export(kind, tmp_path, monkeypatch, *steps, buzzer=True):
    """An app that does the steps, one by one; `b` is its Buzzer."""
    project = Project("sound")
    if buzzer:
        project.add_widget(project.pages[0], "buzzer")
    project.code.module = SCRIPT % (RATE, ", ".join(f"lambda: {step}" for step in steps).replace("b.", "ui.buzzer1."))
    dist = tmp_path / "dist"
    if kind.endswith("single"):
        return release.build_single_file(project, dist, windows=kind.startswith("windows"))
    if kind.startswith("windows") and not ON_WINDOWS:
        monkeypatch.setattr(release, "IS_WINDOWS", True)
        monkeypatch.setattr(release, "exe_name", lambda name: name if str(name).lower().endswith(".exe") else f"{name}.exe")
        monkeypatch.setattr(release, "runtime_path", lambda: OUT_WIN64 / "lvsim-runtime.exe")
        monkeypatch.setattr(release, "default_mpy_cross", lambda: OUT_WIN64 / "mpy-cross.exe")
        monkeypatch.setattr(release, "compile_python", lambda directory: compile_python(directory, OUT / "mpy-cross"))
    return release.build_micropython_release(project, dist)


@contextmanager
def measuring(folder):
    """Take away the folder "wait-N" an app makes when N more samples are in its file, or after 8 s.

    The app cannot look by itself: on Windows its stat() gives the size the file had when SDL opened it,
    and nobody else can open the file. Wine gives the right size.
    """
    over, since = threading.Event(), {}

    def watch():
        while not over.wait(0.01):
            for asked in folder.glob("wait-*"):
                try:
                    size = (folder / SOUND).stat().st_size if (folder / SOUND).exists() else 0
                    size_then, then = since.setdefault(asked.name, (size, time.monotonic()))
                    if size - size_then >= int(asked.name[5:]) or time.monotonic() - then > 8:
                        asked.rmdir()
                        del since[asked.name]
                except OSError:                 # the app is looking at it: at the next turn
                    pass

    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        yield
    finally:
        over.set()
        watcher.join()


def run(executable, **variables):
    """The exit code of the app and what a person would read: in the terminal, or in its log."""
    variables = {"SDL_VIDEODRIVER": "dummy", **variables}
    if executable.suffix == ".exe":
        with measuring(executable.parent):
            code = run_without_output(executable, variables=variables)
        return code, log_of(executable)
    environment = {name: value for name, value in os.environ.items() if name not in VARIABLES}
    with measuring(executable.parent):
        result = subprocess.run([str(executable)], cwd=executable.parent, env={**environment, **variables}, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout + result.stderr


def heard(executable):
    """The notes in the file, one after the other: (Hz, samples), with 0 Hz for a silence between two notes."""
    data = (executable.parent / SOUND).read_bytes()
    assert set(data) <= {SILENCE - 40, SILENCE, SILENCE + 40}
    notes, start = [], 0
    for index in range(1, len(data) + 1):
        if index == len(data) or (data[index] == SILENCE) != (data[start] == SILENCE):
            notes.append(data[start:index])
            start = index
    return [note for note in notes if note[0] != SILENCE], data


def frequency(note):
    """In Hz, from the first rise of the wave to the last."""
    rises = [index for index in range(1, len(note)) if note[index] > note[index - 1]]
    return (len(rises) - 1) * RATE / (rises[-1] - rises[0])


@pytest.mark.parametrize("kind", KINDS)
def test_the_notes_of_an_exported_app(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.beep(1000, 200)", "sounded(RATE // 2)", "b.tone(440)", "sounded(RATE)", "b.off()", "sounded(RATE // 10)", "b.beep(3520.5, 50)", "sounded(RATE // 5)", "b.beep(880, 0)", "b.off()", "end()")
    code, text = run(app, **TO_A_FILE)
    assert code == 0, text
    notes, _data = heard(app)
    assert [round(frequency(note)) for note in notes[:3]] == [1000, 440, 3520], text
    assert len(notes[0]) == RATE // 5 and len(notes[2]) == RATE // 20  # as long as asked, to the sample
    assert len(notes[1]) > RATE // 2                                   # until off()
    assert len(notes) == 4 and len(notes[3]) <= RATE // 1000           # beep of 0 ms: not a note without an end


@pytest.mark.parametrize("kind", KINDS)
def test_studio_and_the_app_play_the_same_bytes(kind, tmp_path, monkeypatch):
    """One rule written twice, in C for the app and in Python for the simulator of Studio."""
    pytest.importorskip("PySide6")
    from copper_and_code_studio.ui.sim_audio import square_wave

    asked = (523, 659, 880, 1047, 3520, 30000)
    app = export(kind, tmp_path, monkeypatch, *(f"b.beep({hz}, 30)" for hz in asked), "end()")
    code, text = run(app, **TO_A_FILE)
    assert code == 0, text
    notes, _data = heard(app)
    assert notes == [square_wave(hz, RATE * 30 // 1000)[0] for hz in asked]


@pytest.mark.parametrize("kind", KINDS)
def test_a_new_note_takes_the_place_of_the_one_before(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.tone(440)", "sounded(RATE // 2)", "b.beep(880, 300)", "sounded(RATE)", "end()")
    code, text = run(app, **TO_A_FILE)
    assert code == 0, text
    (both,), _data = heard(app)                                        # no silence between the two
    last = both[-RATE * 3 // 10:]
    assert round(frequency(both[:len(both) - len(last)])) == 440 and round(frequency(last)) == 880


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("last, code", [("end()", 0), ("fall()", 1)])
def test_a_note_lasts_until_the_app_ends_and_no_longer(kind, last, code, tmp_path, monkeypatch):
    """tone() has no limit of its own: here it sounds for more than four seconds, and ends with the app."""
    app = export(kind, tmp_path, monkeypatch, "b.tone(660)", "sounded(5 * RATE)", last)
    result, text = run(app, **TO_A_FILE)
    assert result == code and ("ZeroDivisionError" in text) == (code == 1), text
    (note,), data = heard(app)
    assert len(note) > 4 * RATE and round(frequency(note)) == 660
    time.sleep(0.2)
    assert (app.parent / SOUND).stat().st_size == len(data)      # nothing goes on writing


@pytest.mark.parametrize("kind", KINDS)
def test_the_card_is_open_before_the_first_note_of_an_app_with_a_buzzer(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "sounded(RATE // 10)", "end()")
    code, text = run(app, **TO_A_FILE)
    assert code == 0, text
    notes, data = heard(app)
    assert notes == [] and len(data) >= RATE // 10


@pytest.mark.parametrize("kind", KINDS)
def test_an_app_without_a_buzzer_opens_no_card(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "None", "None", "end()", buzzer=False)
    assert run(app, **TO_A_FILE) == (0, "") and not (app.parent / SOUND).exists()


@pytest.mark.parametrize("kind", LINUX)
def test_a_killed_app_is_silent(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.tone(660)")
    environment = {name: value for name, value in os.environ.items() if name not in VARIABLES}
    process = subprocess.Popen([str(app)], cwd=app.parent, env={**environment, "SDL_VIDEODRIVER": "dummy", **TO_A_FILE}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sound = app.parent / SOUND
    deadline = time.monotonic() + 15
    while not (sound.exists() and sound.stat().st_size > RATE) and time.monotonic() < deadline:
        time.sleep(0.02)
    process.kill()
    process.wait(timeout=5)
    size = sound.stat().st_size
    assert size > RATE
    time.sleep(0.2)
    assert sound.stat().st_size == size


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("driver", ["dummy", "there-is-none"])
def test_without_a_sound_card_an_app_is_silent_and_says_nothing(kind, driver, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.beep(440, 50)", "b.tone(880)", "b.off()", "b.tone(220)", "end()")
    assert run(app, SDL_AUDIODRIVER=driver) == (0, "")


@pytest.mark.parametrize("kind", LINUX)
def test_alsa_without_a_card_writes_nothing_in_the_terminal(kind, tmp_path, monkeypatch):
    (tmp_path / "asound.conf").write_text("pcm.!default { type hw card 31 }\nctl.!default { type hw card 31 }\n", encoding="utf-8")
    app = export(kind, tmp_path, monkeypatch, "b.tone(440)", "b.tone(880)", "end()")
    assert run(app, SDL_AUDIODRIVER="alsa", ALSA_CONFIG_PATH=str(tmp_path / "asound.conf")) == (0, "")


@pytest.mark.parametrize("kind", LINUX)
def test_a_sound_server_that_never_answers_does_not_hold_the_app(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.tone(440)", "b.off()", "b.tone(880)", "end()")
    folder = Path(os.path.relpath(tmp_path, app.parent))               # the address of a socket has 108 characters at most
    with socket.socket(socket.AF_UNIX) as server:
        monkeypatch.chdir(app.parent)
        server.bind(str(folder / "pulse"))
        server.listen(4)
        started = time.monotonic()
        assert run(app, SDL_AUDIODRIVER="pulseaudio", PULSE_SERVER=f"unix:{tmp_path / 'pulse'}") == (0, "")
        assert time.monotonic() - started < 10


@pytest.mark.skipif(not (ON_WINDOWS and os.environ.get("CI")), reason="only on GitHub's Windows, which has no sound card: elsewhere it would play")
@pytest.mark.parametrize("kind", KINDS)
def test_the_driver_windows_chooses(kind, tmp_path, monkeypatch):
    app = export(kind, tmp_path, monkeypatch, "b.beep(440, 50)", "b.tone(880)", "end()")
    assert run(app) == (0, "")
