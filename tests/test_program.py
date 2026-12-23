"""Programs without pages in the simulator: preparation, the sandbox, the runtime, the IDE."""

import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

import pytest

from copper_and_code_studio.build import program
from copper_and_code_studio.platform import root_dir, runtime_path

PROGRAM_DIR = root_dir() / "runtime" / "program"
needs_runtime = pytest.mark.skipif(not runtime_path().exists(), reason="runtime not built")


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    return tmp_path


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_prepare_copies_the_folder_like_an_upload(config):
    folder = config / "prog"
    entry = write(folder / "main.py", "print('hi')\n")
    write(folder / "lib" / "util.py", "")
    write(folder / "__pycache__" / "main.cpython.pyc", "")
    write(folder / ".git" / "HEAD", "")
    prepared = program.prepare_program(entry, 480, 320, "stm32h7_core")
    flash = prepared["flash"]
    assert sorted(str(path.relative_to(flash)) for path in flash.rglob("*") if path.is_file()) == ["lib/util.py", "main.py"]
    assert prepared["environment"] == {
        "LVSIM_WIDTH": "480", "LVSIM_HEIGHT": "320", "LMS_FLASH": str(flash), "LMS_ENTRY": "main.py", "LMS_BOARD": "stm32h7_core",
    }
    assert {path.name for path in prepared["boot"].iterdir()} >= {"lms_program_boot.py", "display_driver.py", "os.py", "machine.py", "lms_sandbox.py"}
    assert prepared["arguments"][-2:] == ["-c", "import lms_program_boot"]
    write(flash / "written-by-the-program.txt", "keep")
    write(folder / "main.py", "print('changed')\n")
    program.prepare_program(entry, 480, 320)
    assert (flash / "written-by-the-program.txt").read_text() == "keep"  # a board keeps its files
    assert (flash / "main.py").read_text() == "print('changed')\n"
    assert flash == program.flash_dir(folder)
    write(flash / "main.py", "print('rewritten by the program')\n")
    program.prepare_program(entry, 480, 320, upload=False)   # machine.reset(): the flash as the program left it
    assert (flash / "main.py").read_text() == "print('rewritten by the program')\n"
    program.reset_flash(folder)
    assert not flash.exists()


def test_every_program_runs_as_the_stm32h7_core():
    assert program.program_board() == ("stm32h7_core_v1_3_1024x600", 1024, 600)


def test_prepare_refuses_what_is_not_a_program(config, monkeypatch):
    with pytest.raises(ValueError):
        program.prepare_program(write(config / "notes.txt", ""), 480, 320)
    monkeypatch.setattr(program, "MAX_BYTES", 10)
    with pytest.raises(ValueError, match="MB"):
        program.prepare_program(write(config / "big" / "main.py", "x" * 100), 480, 320)


def test_a_program_folder_is_walked_without_what_it_skips_and_stops_when_too_large(config, monkeypatch):
    folder = config / "prog"
    write(folder / "main.py", "")
    write(folder / "lib" / "b.py", "")
    write(folder / "lib" / "a.py", "")
    write(folder / ".cache" / "huge.bin", "x" * 1000)
    write(folder / "node_modules" / "x.js", "")
    write(folder / ".hidden.py", "")
    assert [relative.as_posix() for _path, relative in program.program_files(folder)] == ["lib/a.py", "lib/b.py", "main.py"]
    monkeypatch.setattr(program, "MAX_FILES", 2)
    with pytest.raises(ValueError, match="more than 2 files"):
        program.program_files(folder)


def test_sandbox_paths_never_leave_the_root():
    spec = importlib.util.spec_from_file_location("lms_sandbox", PROGRAM_DIR / "lms_sandbox.py")
    sandbox = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sandbox)
    normalize = sandbox.normalize
    assert normalize("/") == "/"
    assert normalize("/..") == "/"
    assert normalize("/../../etc/passwd") == "/etc/passwd"
    assert normalize("a/../../b", "/x/y") == "/x/b"
    assert normalize("./c//d/.", "/x") == "/x/c/d"
    assert normalize("..", "/") == "/"


# ---- In the real runtime ----


def run_runtime(cwd, arguments, keys=(), env=None, timeout=10):
    """The runtime headless, with keys written to its standard input one group at a time."""
    environment = {**os.environ, "MICROPYPATH": ".", "LVSIM_HEADLESS": "1", **(env or {})}
    process = subprocess.Popen([str(runtime_path()), *arguments], cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=environment)
    chunks = []
    reader = threading.Thread(target=lambda: chunks.extend(iter(lambda: process.stdout.read1(4096), b"")), daemon=True)
    reader.start()
    for delay, data in keys:
        time.sleep(delay)
        process.stdin.write(data)
        process.stdin.flush()
    process.stdin.close()
    process.wait(timeout=timeout)
    reader.join(timeout=2)
    return process.returncode, b"".join(chunks).decode("utf-8", "replace")


@needs_runtime
def test_runtime_serves_lvgl_while_the_program_waits_and_ctrl_c_follows_kbd_intr(tmp_path):
    write(tmp_path / "probe.py", """
import lvsim, sys, micropython, time
count = 0
def tick(_):
    global count
    count += 1
lvsim.keys()
lvsim.service(tick, 5)
c = sys.stdin.read(1)
print("got", repr(c), "ticks", count > LEAST)
try:
    while True:
        sys.stdin.read(1)
except KeyboardInterrupt:
    print("interrupted")
micropython.kbd_intr(-1)
print("key", repr(sys.stdin.read(1)))
micropython.kbd_intr(3)
before = count
time.sleep(0.2)
print("sleep served", count - before > LEAST * 3 // 8)
""".replace("LEAST", "10" if sys.platform == "darwin" else "40"))  # the Macs of GitHub wake a thread later than asked
    code, output = run_runtime(tmp_path, ["probe.py"], keys=[(0.5, b"a"), (0.3, b"\x03"), (0.3, b"\x03")])
    assert code == 0, output
    assert "got 'a' ticks True" in output
    assert "interrupted" in output
    assert "key '\\x03'" in output
    assert "sleep served True" in output


@needs_runtime
def test_a_ctrl_c_during_the_service_waits_for_the_program(tmp_path):
    """Raised in the service it was lost; raised while LVGL flushed, it left LVGL waiting for ever."""
    write(tmp_path / "probe.py", """
import lvsim, sys, time
inside = [0, 0]
def slow(_):                      # in the service nearly all the time
    try:
        end = time.ticks_add(time.ticks_ms(), 40)
        while time.ticks_diff(end, time.ticks_ms()) > 0:
            inside[0] += 1
    except KeyboardInterrupt:
        inside[1] += 1
lvsim.keys()
lvsim.service(slow, 5)
got = 0
for i in range(12):
    try:
        if i % 2:
            sys.stdin.read(1)
        else:
            while True:
                time.sleep_ms(1)
    except KeyboardInterrupt:
        got += 1
def wrong(_):
    lvsim.service(None, 0)
    raise ValueError("of the task")
lvsim.service(wrong, 5)
time.sleep_ms(100)
print("got", got, "in the service", inside[1], "ran", inside[0] > 100)
""")
    code, output = run_runtime(tmp_path, ["probe.py"], keys=[(0.5, b"")] + [(0.2, b"\x03")] * 12 + [(0.5, b"")])
    assert code == 0 and "got 12 in the service 0 ran True" in output, output
    assert output.count("Traceback") == 1 and "ValueError: of the task" in output  # its own errors still show


@needs_runtime
def test_the_display_goes_on_while_the_program_waits_for_a_key_and_the_task_is_slow(tmp_path):
    """A task longer than its period was signalled while it ran, and never again until a key came."""
    write(tmp_path / "probe.py", """
import lvsim, sys, time
count = 0
def slow(_):
    global count
    count += 1
    end = time.ticks_add(time.ticks_ms(), 12)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        pass
lvsim.keys()
lvsim.service(slow, 5)
sys.stdin.read(1)
print("ran", count)
""")
    code, output = run_runtime(tmp_path, ["probe.py"], keys=[(1.5, b"a")])
    assert code == 0 and int(output.split("ran ")[1]) > 20, output  # 2 before; about 80 on a free computer


def boot(config, source, keys=(), board="simulator"):
    entry = write(config / "prog" / "main.py", source)
    write(config / "outside.txt", "keep")
    prepared = program.prepare_program(entry, 320, 240, board)
    code, output = run_runtime(prepared["boot"], prepared["arguments"], keys=keys, env=prepared["environment"])
    return code, output, prepared["flash"]


@needs_runtime
def test_the_garbage_collector_stops_the_threads_while_the_service_runs(tmp_path):
    """Both wake a thread with a signal: with the same one, a collection would never end."""
    write(tmp_path / "main.py", """
import _thread, gc, time
import lvsim
lvsim.service(lambda _: None, 2)
def work():
    while True:
        time.sleep_ms(1)
_thread.start_new_thread(work, ())
for _ in range(100):
    gc.collect()
    time.sleep_ms(1)
print("collected")
""")
    result = subprocess.run([str(runtime_path()), "main.py"], cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert "collected" in result.stdout, result.stderr


@needs_runtime
def test_a_program_sees_only_its_flash(config):
    code, output, flash = boot(config, """
import os
print("root", sorted(os.listdir("/")))
print("up", sorted(os.listdir("/../..")))
with open("/../../outside.txt", "w") as f:
    f.write("inside")
def remove(path):
    for name in os.listdir(path):
        full = path.rstrip("/") + "/" + name
        if os.stat(full)[0] & 0x4000:
            remove(full)
            os.rmdir(full)
        else:
            os.remove(full)
remove("/..")
print("left", os.listdir("/"))
""")
    assert "root ['main.py']" in output
    assert "up ['main.py']" in output
    assert "left []" in output, output
    assert (config / "outside.txt").read_text() == "keep"
    assert (config / "prog" / "main.py").exists()  # the folder of the program is a source: only its copy goes
    assert list(flash.iterdir()) == []


@needs_runtime
def test_the_driver_keeps_contract_1_and_every_ctrl_c_reaches_the_program(config):
    """docs/display-driver.md of copper-and-code-mcu-boards: the names, and a Ctrl-C that leaves the screen on."""
    code, output, _flash = boot(config, """
import sys, time, lvgl as lv, display_driver as d
print("names", d.CONTRACT, d.WIDTH, d.HEIGHT, d.BUFFERS, d.PERIOD_MS, d.indev is not None, d.backlight())
d.stop(); d.stop()
print("stopped", d.running())
d.start(); d.start()
print("started", d.running())
def busy(_):
    for i in range(2000):
        pass
lv.timer_create(busy, 20, None)
got = 0
for i in range(6):
    try:
        print("READY", i)
        if i % 2:
            sys.stdin.read(1)
        else:
            while True:
                time.sleep_ms(10)
    except KeyboardInterrupt:
        got += 1
print("total", got, d.running())
""", keys=[(1.5, b"")] + [(0.3, b"\x03")] * 6 + [(0.5, b"")])
    assert "names 1 320 240 1 5 True 100" in output, output
    assert "stopped False" in output and "started True" in output
    assert "total 6 True" in output, output
    assert "Traceback" not in output


@needs_runtime
def test_a_program_finds_a_board_then_the_repl(config):
    code, output, _flash = boot(config, """
import os, machine, display_driver
print("uname", os.uname().sysname, os.uname().machine)
print("display", display_driver.WIDTH, display_driver.HEIGHT, display_driver.running())
""", keys=[(1.5, b"1+1\r"), (0.3, b"x = 3; x * 2\r")], board="stm32h7_core")
    assert "uname simulator stm32h7_core (simulator)" in output
    assert "display 320 240 True" in output
    assert "The program ended" in output
    assert ">>> 1+1\r\n2" in output or "2\n" in output.split("1+1", 1)[1]
    assert "6" in output.split("x * 2", 1)[1]


@needs_runtime
def test_machine_reset_ends_with_the_restart_code(config):
    code, output, _flash = boot(config, "import machine\nprint('before')\nmachine.reset()\nprint('after')\n")
    assert code == program.RESET_EXIT_CODE, output
    assert "before" in output and "after" not in output


# ---- In the IDE ----


@needs_runtime
def test_run_program_in_the_ide_takes_keys_and_restarts_on_reset(qtbot, config):
    from copper_and_code_studio.ui.main_window import MainWindow

    entry = write(config / "prog" / "main.py", """
import sys, machine
import display_driver
import lvgl as lv
label = lv.label(lv.screen_active())
label.set_text("waiting")
print("ready")
while True:
    c = sys.stdin.read(1)
    if c == "r":
        open("state.txt", "w").write("after the reset")
        machine.reset()
    label.set_text("key " + c)
    print("key", c)
""")
    write(config / "prog" / "state.txt", "as shipped")
    window = MainWindow()
    qtbot.addWidget(window)
    started = []
    window.sim_panel.started.connect(lambda: started.append(1))
    assert window.run_program(entry)
    assert window.sim_panel.program and window.sim_panel.terminal.isVisible() or not window.isVisible()
    assert not window.document.read_only  # the open project stays editable
    terminal = window.sim_panel.terminal
    qtbot.waitUntil(lambda: "ready" in terminal.text(), timeout=10000)
    window.sim_panel.write_keys(b"x")
    qtbot.waitUntil(lambda: "key x" in terminal.text(), timeout=5000)
    assert "key x\n" in terminal.text()  # LF from the unix port shown as a new line, not a staircase
    window.sim_panel.write_keys(b"r")
    qtbot.waitUntil(lambda: len(started) == 2, timeout=10000)  # machine.reset() started it again
    qtbot.waitUntil(lambda: terminal.text().count("ready") >= 2, timeout=10000)
    assert (program.flash_dir(entry.parent) / "state.txt").read_text() == "after the reset"   # a board keeps what it wrote
    window.sim_panel.shutdown()
    assert Path(window.settings.value("simulator/program")) == entry
    window.document.undo_stack.setClean()


@needs_runtime
def test_the_shell_example_runs_with_its_editors(config):
    entry = root_dir() / "examples" / "shell" / "shell.py"
    prepared = program.prepare_program(entry, 1024, 600, "stm32h7_core_v1_3_1024x600")
    keys = [(2.0, b"mkdir /bin\r"), (0.5, b"cp edit.py /bin/edit.py\r"), (0.5, b"echo ciao > a.txt\r"),
            (0.5, b"edit a.txt\r"), (1.5, b"\x1b[F mondo"), (0.3, b"\x13"), (0.3, b"\x11"),
            (0.8, b"cat a.txt\r"), (0.5, b"exit\r"), (0.8, b"print(6*7)\r"), (0.5, b"")]
    code, output = run_runtime(prepared["boot"], prepared["arguments"], keys=keys, env=prepared["environment"], timeout=20)
    assert "MicroPython shell" in output, output
    assert "ciao mondo" in output, output
    assert "Traceback" not in output, output
    assert "42" in output.split("print(6*7)", 1)[1]
    assert (prepared["flash"] / "a.txt").read_text() == "ciao mondo\n"


def test_run_in_the_browser_asks_for_the_file_and_builds_the_page(qtbot, config, monkeypatch):
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QFileDialog

    from copper_and_code_studio.build.web import RUNTIME_FILES, web_runtime
    from copper_and_code_studio.ui.main_window import MainWindow

    if not all((web_runtime() / name).exists() for name in RUNTIME_FILES):
        pytest.skip("browser runtime not built")
    entry = write(config / "prog" / "main.py", "print('hi')\n")
    asked, opened = [], []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *arguments: (asked.append(arguments) or (str(entry), "")))
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.program_web_action.text() == "Run in the Browser…"
    assert window.program_in_browser()
    assert asked  # it asks, as Run Program does
    qtbot.waitUntil(lambda: not window._building, timeout=20000)
    assert opened and opened[0].startswith("http://127.0.0.1:")
    page = program.program_dir(entry.parent) / "web" / "prog-web" / "index.html"
    assert 'data-entry="main.py"' in page.read_text(encoding="utf-8")
    assert Path(window.settings.value("simulator/program")) == entry
    window._web_server.shutdown()
    window._web_server = None
    window.document.undo_stack.setClean()


@needs_runtime
@pytest.mark.skipif(sys.platform.startswith("win"), reason="programs without pages run only in the Linux simulator")
def test_run_stop_stops_a_program_while_the_target_is_a_board(qtbot, config, tmp_path):
    """A program runs in the simulator whatever the target: Stop used to stop only the board, and was disabled."""
    from copper_and_code_studio.ui.main_window import MainWindow
    from copper_and_code_studio.ui.run_target import board_target

    entry = tmp_path / "loop" / "main.py"
    entry.parent.mkdir()
    entry.write_text("import time\nprint('ready')\nwhile True:\n    time.sleep(0.1)\n", encoding="utf-8")
    window = MainWindow()
    qtbot.addWidget(window)
    window.new_project()
    assert window.select_run_target(board_target("stm32h7_core_v1_3_1024x600"))
    assert window.run_program(entry)
    qtbot.waitUntil(lambda: "ready" in window.sim_panel.terminal.text(), timeout=10000)
    assert window.stop_action.isEnabled()
    window.stop_action.trigger()
    qtbot.waitUntil(lambda: not window.sim_panel.running, timeout=5000)
    window.document.undo_stack.setClean()
