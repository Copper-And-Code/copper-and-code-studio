"""A board without LVGL through the real mpremote: the virtual board of virtual_board.py with
lvgl and display_driver made to fail, and the generic MicroPython profile."""
import time

import pytest

from copper_and_code_studio.core.boards import builtin_profiles
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.device.common import DeviceError
from copper_and_code_studio.device.service import DeviceSession
from copper_and_code_studio.ui.device_files import run_line

from virtual_board import VirtualBoard, available

pytestmark = pytest.mark.skipif(not available(), reason="needs pseudo-terminals and the runtime: runtime/build.sh")

USER_MAIN = b"print('the user main')\n"


def generic():
    return next(profile for profile in builtin_profiles() if profile["id"] == "generic_micropython")


@pytest.fixture
def board(tmp_path):
    with VirtualBoard(tmp_path / "board", {"/main.py": USER_MAIN}, plain=True) as board:
        yield board


@pytest.fixture
def session(board):
    session = DeviceSession(interrupt=lambda port: None)
    yield session
    session.disconnect()


def nothing_of_lvgl_sent(board):
    return b"lvgl" not in board.received and b"display_driver" not in board.received


def program(tmp_path):
    """Three files: a program that imports the other two and prints in a loop."""
    folder = tmp_path / "counter"
    folder.mkdir()
    (folder / "main_loop.py").write_text("from counter_text import say\nfrom counter_steps import STEPS\nfor n in range(STEPS):\n    print(say(n))\n")
    (folder / "counter_text.py").write_text("def say(n):\n    return 'count %d' % n\n")
    (folder / "counter_steps.py").write_text("STEPS = 3\n")
    return [(path, f"counter/{path.name}") for path in sorted(folder.iterdir())]


def loaded(session):
    return session.evaluate("import sys\nprint(sorted(sys.modules))")


def test_connect_reads_the_board_and_asks_nothing_of_lvgl(session, board):
    info = session.connect(board.port, generic())
    assert info["compatible"] is True and info["compatibilityStatus"] == "compatible" and info["missingRequirements"] == []
    assert info["implementation"] == "micropython" and isinstance(info["mpy"], int) and info["hashlib"] is True
    assert info["modules"] == {} and "width" not in info and isinstance(info["filesystemFree"], int)
    assert board.resets == 0
    assert nothing_of_lvgl_sent(board)


def test_what_the_profile_asks_and_the_board_lacks_is_named(session, board):
    profile = dict(generic(), firmware={"modules": ["json", "no_such_module"], "microPython": "99.0"})
    info = session.connect(board.port, profile)
    assert info["compatible"] is False and info["compatibilityStatus"] == "incompatible"
    assert info["missingRequirements"] == ["no_such_module", "microPython"]
    assert info["modules"] == {"json": True, "no_such_module": False}


def test_a_program_of_three_files_is_uploaded_run_and_stopped(session, board, tmp_path):
    session.connect(board.port, generic())
    result = session.upload_files(program(tmp_path), "/")
    assert result["files"] == ["/counter/counter_steps.py", "/counter/counter_text.py", "/counter/main_loop.py"]
    assert [entry["name"] for entry in session.list_dir("/counter")] == ["counter_steps.py", "counter_text.py", "main_loop.py"]
    output = session.evaluate(run_line("/counter/main_loop.py"))
    assert "count 0" in output and "count 2" in output
    assert "counter_text" in loaded(session)
    assert "LMS_STOPPED" in session.stop()
    after = loaded(session)
    assert "counter_text" not in after and "counter_steps" not in after   # the next run reads the files again
    assert board.file("/main.py") == USER_MAIN and board.resets == 0
    assert nothing_of_lvgl_sent(board)


def test_bytecode_is_made_for_the_board_and_main_stays_source(session, board, tmp_path):
    session.connect(board.port, generic())
    (tmp_path / "tool.py").write_text("VALUE = 7\n")
    (tmp_path / "main.py").write_text("print('mine')\n")
    result = session.upload_files([(tmp_path / "tool.py", "tool.py"), (tmp_path / "main.py", "main.py")], "/lib", compile_python=True)
    assert result["files"] == ["/lib/tool.mpy", "/lib/main.py"] and result["warnings"] == []
    assert "7" in session.evaluate("import tool\nprint(tool.VALUE)")


def test_project_operations_are_refused_and_power_on_files_stay(session, board):
    session.connect(board.port, generic())
    project = Project("pages")
    for operation in (
        lambda: session.upload(project),
        lambda: session.run(project),
        lambda: session.live_update("print(1)"),
        lambda: session.install_autostart(project),
        lambda: session.remove_autostart(project),
    ):
        with pytest.raises(DeviceError) as error:
            operation()
        assert error.value.code == "device.profile.plain"
    assert board.file("/main.py") == USER_MAIN
    assert sorted(path.name for path in board.flash.iterdir()) == ["main.py"]
    assert nothing_of_lvgl_sent(board)


def test_the_cable_pulled_gives_an_error_not_a_hang(session, board):
    session.connect(board.port, generic())
    board.unplug()
    started = time.monotonic()
    with pytest.raises(DeviceError):
        session.list_dir("/")
    assert time.monotonic() - started < 20


def test_the_command_line_and_mcp_reach_a_board_without_lvgl(board, capsys, monkeypatch):
    import json

    from copper_and_code_studio import mcp_server
    from copper_and_code_studio.cli import main

    assert main(["device", "info", "--port", board.port, "--board-profile", "generic_micropython"]) == 0
    assert json.loads(capsys.readouterr().out)["compatible"] is True
    monkeypatch.setattr(mcp_server, "_session", DeviceSession(interrupt=lambda port: None))
    try:
        assert mcp_server.device_connect({"port": board.port, "board": "generic_micropython"}) == {"port": board.port, "board": "generic_micropython"}
        assert "LMS_STOPPED" in mcp_server.device_stop({})["output"]
        assert "6" in mcp_server.device_exec({"code": "print(2*3)"})["output"]
    finally:
        mcp_server._session.disconnect()
    assert nothing_of_lvgl_sent(board)


def test_code_runs_from_memory_with_no_file_and_again_with_the_new_text(session, board):
    session.connect(board.port, generic())
    source = "name = 'caffè \\'x\\' \\\\'\nprint(__name__, name)\nraise ValueError('line 3')\n"
    line = session.load_code(source)
    with pytest.raises(DeviceError) as error:
        session.evaluate(line)
    assert "__main__ caffè 'x' \\" in error.value.output and "line 3, in <module>" in error.value.output
    assert "[2]" in session.evaluate(session.load_code("print([1 + 1])"))     # the new text, not the one of before
    assert sorted(path.name for path in board.flash.iterdir()) == ["main.py"] and board.resets == 0
    assert nothing_of_lvgl_sent(board)


def test_start_runs_the_code_tab_on_the_board_and_stop_ends_it(qtbot, board, tmp_path, monkeypatch):
    from copper_and_code_studio.ui.main_window import MainWindow
    from copper_and_code_studio.ui.run_target import SIMULATOR_MICROPYTHON

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    window = MainWindow()
    qtbot.addWidget(window)
    window.device._interrupt = lambda port: None
    project = Project("mine")
    project.code.module = "import time\nn = 0\nwhile True:\n    print('tick', n)\n    n += 1\n    time.sleep_ms(50)\n"
    project.save(tmp_path / "project.json")
    assert window.open_project(tmp_path / "project.json")
    monkeypatch.setattr(window.device, "list_ports", lambda: [{"port": board.port, "id": "1", "usb": "1:1", "description": "x"}])
    seen = []
    monkeypatch.setattr(window.device_console, "append", lambda text, *rest: seen.append(text))
    idle = lambda: window._worker is None and window.device.console_live
    assert window.connect_to("generic_micropython")
    qtbot.waitUntil(idle, timeout=15000)
    assert window.run_selector.text().startswith("Generic MicroPython board")
    window.tabs.setCurrentIndex(0)                       # a page: nothing starts, and the IDE says what to do
    assert not window.run_project()
    window.tabs.setCurrentWidget(window.code_panel)
    assert window.run_project()
    qtbot.waitUntil(lambda: "tick 5" in "".join(seen), timeout=15000)
    assert window.stop_action.isEnabled() and window.stop_simulation()
    qtbot.waitUntil(lambda: idle() and "LMS_STOPPED" in "".join(seen), timeout=15000)
    assert sorted(path.name for path in board.flash.iterdir()) == ["main.py"]
    window.choose_run_target(SIMULATOR_MICROPYTHON)      # the selector leads back to the project
    assert not window._plain_session() and window.device.port is None and window.run_selector.text() == "Simulator"
    window.document.undo_stack.setClean()


def test_start_runs_the_python_file_of_the_tab_and_names_what_is_not_sent(qtbot, board, tmp_path, monkeypatch):
    from copper_and_code_studio.core.model import Handler, UserModule
    from copper_and_code_studio.ui.main_window import MainWindow

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    window = MainWindow()
    qtbot.addWidget(window)
    window.device._interrupt = lambda port: None
    monkeypatch.setattr(window.device, "list_ports", lambda: [{"port": board.port, "id": "1", "usb": "1:1", "description": "x"}])
    seen = []
    monkeypatch.setattr(window.device_console, "append", lambda text, *rest: seen.append(text))
    idle = lambda: window._worker is None and window.device.console_live
    assert window.connect_to("generic_micropython")
    qtbot.waitUntil(idle, timeout=15000)

    folder = tmp_path / "hello"
    folder.mkdir()
    (folder / "hello.py").write_text("print('from', 'the computer')\n")
    window.open_file(folder / "hello.py")
    assert window.run_project()
    qtbot.waitUntil(lambda: "from the computer" in "".join(seen) and idle(), timeout=20000)

    window.open_board_file("/hello/hello.py")            # the same file, as the board has it
    qtbot.waitUntil(lambda: getattr(window.tabs.currentWidget(), "remote", None) == "/hello/hello.py" and idle(), timeout=15000)
    editor = window.tabs.currentWidget().editor
    editor.selectAll()
    editor.insertPlainText("print('changed', 'there')\n")  # as typed: the tab is modified
    assert window.run_project()                          # written on the board first, then run
    qtbot.waitUntil(lambda: "changed there" in "".join(seen) and idle(), timeout=20000)
    assert board.file("/hello/hello.py") == b"print('changed', 'there')\n"

    window.tabs.setCurrentWidget(window.code_panel)
    window.document.project.code.module = ""
    assert not window.run_project()                      # (General) is empty
    window.document.project.code.module = "print('only', 'general')\n"
    window.document.project.code.handlers["button1_clicked"] = Handler("button1", "CLICKED", "pass")
    window.document.project.modules.append(UserModule("game", "X = 1\n"))
    assert window.run_project()
    qtbot.waitUntil(lambda: "only general" in "".join(seen) and idle(), timeout=15000)
    assert "event code, game.py" in window.output.toPlainText()
    window.connect_disconnect()
    window.document.undo_stack.setClean()
