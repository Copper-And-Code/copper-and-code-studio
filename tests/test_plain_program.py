"""Programs of a board without LVGL in the simulator: no display, the terminal alone, lvgl not importable."""
import glob
import os
import sys

import pytest

from copper_and_code_studio.build import program
from copper_and_code_studio.core.boards import builtin_profiles, portable_profile
from copper_and_code_studio.platform import runtime_path

from test_program import run_runtime, write

needs_runtime = pytest.mark.skipif(sys.platform.startswith("win") or not runtime_path().exists(), reason="programs without pages do not run on Windows, or the runtime is not built")
CHROME = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    return tmp_path


def prepare(config, source, **options):
    entry = write(config / "prog" / "main.py", source)
    return program.prepare_program(entry, 0, 0, "generic_micropython", display=False, **options)


def boot(config, source, keys=(), **options):
    prepared = prepare(config, source, **options)
    code, output = run_runtime(prepared["boot"], prepared["arguments"], keys=keys, env=prepared["environment"], timeout=30)
    return code, output, prepared["flash"]


def test_the_environment_says_there_is_no_display_and_gives_no_size(config):
    prepared = prepare(config, "")
    assert prepared["environment"] == {"LMS_DISPLAY": "0", "LMS_FLASH": str(prepared["flash"]), "LMS_ENTRY": "main.py", "LMS_BOARD": "generic_micropython"}


@needs_runtime
def test_lvgl_cannot_be_imported_in_any_way_and_the_rest_can(config):
    write(config / "prog" / "helper.py", "import lvgl\n")
    write(config / "prog" / "good.py", "import json\nTEXT = json.dumps([1])\n")
    _code, output, _flash = boot(config, """
import sys
for line in ("import lvgl", "import lvgl as lv", "from lvgl import obj", "from lvgl import *", "__import__('lvgl')", "import helper",
             "import display_driver", "import lvsim", "from machine import Pin"):
    try:
        exec(line)
        print("IMPORTED", line)
    except ImportError as error:
        print("refused", line, "|", error)
from good import TEXT
print("good", TEXT, [name for name in sys.modules if name in ("lvgl", "lvsim", "display_driver")])
import os
print("uname", os.uname().machine)
""")
    assert "IMPORTED" not in output, output
    assert output.count("no module named 'lvgl'") == 6 and "no module named 'display_driver'" in output and "no module named 'lvsim'" in output
    assert "refused from machine import Pin | can't import name Pin" in output   # documented: the simulator has no hardware
    assert "good [1] []" in output and "uname generic_micropython (simulator)" in output


@needs_runtime
def test_a_loop_reads_keys_and_its_files_are_there_at_the_next_run(config):
    source = """
import os, sys, time
print("before", "notes.txt" in os.listdir("/"))
for n in range(3):
    print("count", n)
    time.sleep_ms(5)
print("key", repr(sys.stdin.read(1)))
with open("/notes.txt", "a") as file:
    file.write("x")
"""
    _code, first, flash = boot(config, source, keys=[(0.5, b"k")])
    assert "before False" in first and "count 2" in first and "key 'k'" in first and "Traceback" not in first
    _code, second, _flash = boot(config, source, keys=[(0.5, b"k")])
    assert "before True" in second and (flash / "notes.txt").read_text() == "xx"


@needs_runtime
def test_every_ctrl_c_reaches_the_program_and_kbd_intr_hands_it_over_as_a_key(config):
    _code, output, _flash = boot(config, """
import micropython, sys, time
got = 0
for i in range(30):
    try:
        if i % 3 == 0:
            sys.stdin.read(1)
        elif i % 3 == 1:
            while True:
                time.sleep_ms(10)
        else:
            while True:
                pass
    except KeyboardInterrupt:
        got += 1
print("total", got)
micropython.kbd_intr(-1)
print("key", repr(sys.stdin.read(1)))
micropython.kbd_intr(3)
try:
    sys.stdin.read(1)
except KeyboardInterrupt:
    print("again")
""", keys=[(1.0, b"")] + [(0.1, b"\x03")] * 32 + [(0.3, b"")])
    assert "total 30" in output and "key '\\x03'" in output and "again" in output, output


@needs_runtime
def test_the_repl_after_the_program_and_machine_reset(config):
    _code, output, _flash = boot(config, "print('done')\n", keys=[(0.5, b"6*7\r"), (0.2, b"import lvgl\r"), (0.2, b"")])
    assert "The program ended" in output and "42" in output and "no module named 'lvgl'" in output
    code, output, _flash = boot(config, "import machine\nprint('before')\nmachine.reset()\nprint('after')\n")
    assert code == program.RESET_EXIT_CODE and "before" in output and "after" not in output


@needs_runtime
def test_in_the_ide_the_program_has_the_terminal_alone_restarts_and_stops(qtbot, config):
    from copper_and_code_studio.ui.main_window import MainWindow

    entry = write(config / "prog" / "main.py", """
import sys, machine
try:
    import lvgl
except ImportError:
    print("ready")
while True:
    c = sys.stdin.read(1)
    if c == "r":
        machine.reset()
    print("key", c)
""")
    window = MainWindow()
    qtbot.addWidget(window)
    panel, started, problems = window.sim_panel, [], []
    panel.started.connect(lambda: started.append(1))
    panel.error.connect(problems.append)
    window._session_choice = portable_profile(next(item for item in builtin_profiles() if item["id"] == "generic_micropython"))
    assert not window.program_in_browser(entry)   # the page is a display
    assert window.run_program(entry)
    qtbot.waitUntil(lambda: "ready" in panel.terminal.text(), timeout=10000)
    assert panel.screen.isHidden() and panel.physical_pixels.isHidden() and not panel.terminal.isHidden()
    assert "without a display" in panel.status.text()
    window._session_choice = None                 # the session ends; a reset is still the same board
    panel.write_keys(b"r")
    qtbot.waitUntil(lambda: len(started) == 2 and panel.terminal.text().count("ready") >= 2, timeout=10000)
    assert panel.screen.isHidden()
    panel.write_keys(b"x")
    qtbot.waitUntil(lambda: "key x" in panel.terminal.text(), timeout=5000)
    panel.stop()
    qtbot.waitUntil(lambda: not panel.running, timeout=1000)   # at once: not after the two seconds of a program that hangs
    assert problems == []
    write(entry, "import display_driver\nprint('size', display_driver.WIDTH)\n")
    assert window.run_program(entry)              # without the session, the board with a display again
    qtbot.waitUntil(lambda: "size 1024" in panel.terminal.text(), timeout=10000)
    assert not panel.screen.isHidden() and not panel.physical_pixels.isHidden()
    panel.shutdown()
    window.document.undo_stack.setClean()


@pytest.mark.skipif(not CHROME, reason="headless Chromium not available")
def test_in_the_browser_the_boot_takes_the_same_condition(tmp_path):
    from copper_and_code_studio.build.web import RUNTIME_FILES, build_program_web, serve, web_runtime

    sync_api = pytest.importorskip("playwright.sync_api")
    if not all((web_runtime() / name).exists() for name in RUNTIME_FILES):
        pytest.skip("browser runtime not built")
    entry = write(tmp_path / "prog" / "main.py", """
import sys, time
for name in ("lvgl", "display_driver", "lvsim"):
    try:
        __import__(name)
        print("IMPORTED", name)
    except ImportError as error:
        print("refused", error)
time.sleep_ms(50)
print("key", sys.stdin.read(1))
try:
    while True:
        time.sleep_ms(10)
except KeyboardInterrupt:
    print("interrupted")
""")
    target = build_program_web(entry, tmp_path / "dist")
    page_file = target / "index.html"
    page_file.write_text(page_file.read_text(encoding="utf-8").replace("<main ", '<main data-display="0" ', 1), encoding="utf-8")
    server, url = serve(target)
    try:
        with sync_api.sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=CHROME[-1], headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            page.goto(url)
            says = lambda text: page.wait_for_function("text => window.lms.output.join('\\n').includes(text)", arg=text, timeout=20000)
            says("no module named 'lvsim'")
            page.evaluate("window.lmsType('k')")
            says("key k")
            page.evaluate("window.lmsType('\\x03')")
            says("interrupted")
            output = page.evaluate("window.lms.output.join('\\n')")
            browser.close()
    finally:
        server.shutdown()
    assert "IMPORTED" not in output and output.count("refused") == 3, output
