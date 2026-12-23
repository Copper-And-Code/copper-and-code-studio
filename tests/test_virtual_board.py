"""The IDE's board code against a virtual board: the real protocol, no hardware. See virtual_board.py."""
import pytest

from copper_and_code_studio.core.boards import builtin_profiles
from copper_and_code_studio.device.common import DeviceError
from copper_and_code_studio.device.service import DeviceSession

from virtual_board import VirtualBoard, available

pytestmark = pytest.mark.skipif(not available(), reason="needs pseudo-terminals and the runtime: runtime/build.sh")


@pytest.fixture
def board(tmp_path):
    with VirtualBoard(tmp_path / "board", {"/flash/main.py": "print('main of the board')\n"}) as board:
        yield board


@pytest.fixture
def session(board):
    session = DeviceSession(interrupt=lambda port: None)
    session.port = board.port
    session.profile = next(profile for profile in builtin_profiles() if profile["id"].startswith("stm32h7_core"))
    yield session
    session.disconnect()


def running_app(session):
    """Something the board is running, as an app started by Upload and Run would be: a reset loses it."""
    # A module in sys.modules stays until the interpreter restarts. (builtins would not do: MicroPython ignores what is set on it.)
    session._exec("import sys\nsys.modules['lms_test_app'] = sys", 10)


def app_alive(session):
    return "LMS_TEST_APP=True" in session._exec("import sys\nprint('LMS_TEST_APP=' + str('lms_test_app' in sys.modules))", 10)


def test_the_board_lists_reads_and_writes_files(session, board, tmp_path):
    assert [entry["name"] for entry in session.list_dir("/flash")] == ["main.py"]
    session.write_file("/flash/notes.txt", b"one\ntwo\n")
    assert board.file("/flash/notes.txt") == b"one\ntwo\n"
    assert not board.exists("/flash/notes.txt.lms-part")
    local = session.read_file("/flash/main.py", tmp_path / "main.py")
    assert local.read_text() == "print('main of the board')\n"


def test_uploading_files_does_not_restart_the_board(session, board, tmp_path):
    """mpremote fs cp without resume soft-reset the board before each file: the running app died."""
    folder = tmp_path / "game"
    folder.mkdir()
    (folder / "game.py").write_text("print('game')\n")
    (folder / "level.bin").write_bytes(bytes(range(256)) * 64)
    running_app(session)
    resets = board.resets
    result = session.upload_files([(folder / "game.py", "game/game.py"), (folder / "level.bin", "game/level.bin")], "/flash")
    assert result["files"] == ["/flash/game/game.py", "/flash/game/level.bin"]
    assert board.file("/flash/game/level.bin") == bytes(range(256)) * 64
    assert board.resets == resets and app_alive(session)


def test_saving_a_file_of_the_board_does_not_restart_it(session, board):
    running_app(session)
    resets = board.resets
    session.write_file("/flash/main.py", b"print('edited')\n")
    assert board.file("/flash/main.py") == b"print('edited')\n"
    assert board.resets == resets and app_alive(session)


def test_paths_outside_the_board_are_refused_before_anything_is_sent(session, board):
    sent = len(board.received)
    for bad in ("relative.py", "/flash/../../etc/passwd"):
        with pytest.raises(DeviceError):
            session.read_file(bad, "unused")
    assert len(board.received) == sent


# ---- A project on the board: what Upload and Run does ----

DRIVER = "runtime/program/display_driver.py"   # the simulator's display driver, as a board has its own


@pytest.fixture
def esp32(tmp_path):
    from virtual_board import ROOT

    files = {"/flash/display_driver.py": (ROOT / DRIVER).read_text(), "/flash/gt911.py": ""}  # gt911: the touch module the profile asks for
    with VirtualBoard(tmp_path / "board", files, size=(480, 480)) as board:
        yield board


def esp32_profile():
    return next(profile for profile in builtin_profiles() if profile["id"].startswith("esp32_4848"))


def test_connect_reads_what_the_board_has(esp32):
    session = DeviceSession(interrupt=lambda port: None)
    info = session.connect(esp32.port, esp32_profile())
    assert info["compatible"] is True
    assert info["modules"]["lvgl"] and info["modules"]["display_driver"]
    assert isinstance(info["mpy"], int) and info["fonts"]
    assert esp32.resets == 0          # reading the board does not restart it
    session.disconnect()


def test_a_board_without_the_touch_module_is_named(tmp_path):
    from virtual_board import ROOT

    with VirtualBoard(tmp_path / "board", {"/flash/display_driver.py": (ROOT / DRIVER).read_text()}, size=(480, 480)) as board:
        session = DeviceSession(interrupt=lambda port: None)
        info = session.connect(board.port, esp32_profile())
        assert info["compatible"] is False and "gt911" in info["errors"]
        with pytest.raises(DeviceError, match="device.prerequisites"):
            session.upload(_weather(), tmp_path / "out")
        session.disconnect()


def _weather():
    from copper_and_code_studio.core.model import Project
    from virtual_board import ROOT

    project = Project.load(ROOT / "examples" / "480x480" / "weather" / "project.json")
    project.board = esp32_profile()
    return project


def test_upload_and_run_puts_the_app_on_the_board_and_starts_it(esp32, tmp_path):
    session = DeviceSession(interrupt=lambda port: None)
    session.connect(esp32.port, esp32_profile())
    result = session.upload(_weather(), tmp_path / "out", run=True)
    assert result["active"] is True and result["appPath"].startswith("/lms_apps/")
    app = esp32.flash / result["appPath"].lstrip("/")
    assert (app / "app_main.py").is_file() and (app / "ui.mpy").is_file() and (app / "forecast.mpy").is_file()  # the module of the example too, compiled for the board
    assert not (esp32.flash / (result["appPath"].lstrip("/") + ".uploading")).exists()
    again = session.upload(_weather(), tmp_path / "out", run=True)  # a second upload keeps the first as .previous
    assert again["appPath"] == result["appPath"]
    assert (esp32.flash / (result["appPath"].lstrip("/") + ".previous")).is_dir()
    assert "LMS_STOPPED" in session.stop()
    session.disconnect()


def test_a_second_upload_sends_only_what_changed(esp32, tmp_path):
    session = DeviceSession(interrupt=lambda port: None)
    session.connect(esp32.port, esp32_profile())
    project = _weather()
    first = session.upload(project, tmp_path / "out")
    assert first["reused"] == []   # nothing on the board yet
    app = esp32.flash / first["appPath"].lstrip("/")
    (app / "forecast.mpy").write_bytes(b"changed on the board by hand")
    sent = []
    again = session.upload(project, tmp_path / "out", progress=lambda done, total, name, size: sent.append(name))
    assert "ui.mpy" in again["reused"] and "app_events.mpy" in again["reused"]
    assert "forecast.mpy" not in again["reused"] and "manifest.json" not in again["reused"]
    assert set(again["files"]) - set(again["reused"]) == {"forecast.mpy", "manifest.json"}
    assert [name for name in sent if name] == ["2 files"]   # small files travel together, with one mpremote
    for name in first["files"]:   # the app on the board is the one of the PC, file by file
        assert (app / name).read_bytes() == (tmp_path / "out" / name).read_bytes(), name
    session.disconnect()


def test_a_file_the_board_cannot_read_is_sent_again(esp32, tmp_path):
    import os

    if os.geteuid() == 0:
        pytest.skip("root reads every file")
    session = DeviceSession(interrupt=lambda port: None)
    session.connect(esp32.port, esp32_profile())
    project = _weather()
    first = session.upload(project, tmp_path / "out")
    app = esp32.flash / first["appPath"].lstrip("/")
    (app / "ui.mpy").chmod(0)   # a bad block of the flash: the file is there, reading it fails
    again = session.upload(project, tmp_path / "out")
    assert "ui.mpy" not in again["reused"] and "app_events.mpy" in again["reused"]
    assert (app / "ui.mpy").read_bytes() == (tmp_path / "out" / "ui.mpy").read_bytes()
    session.disconnect()


def test_fonts_and_images_are_files_that_travel_only_when_they_change(esp32, tmp_path):
    from copper_and_code_studio.core import assets
    from virtual_board import ROOT

    font = ROOT / ".reference" / "omnipython-lvgl" / "lvgl" / "scripts" / "generators" / "built_in_font" / "Montserrat-Medium.ttf"
    if not font.exists():
        pytest.skip("LVGL sources not available")
    project = _weather()   # three images
    name = assets.add_font(project, "Montserrat Medium.ttf", font.read_bytes())
    label = next(widget for widget in project.widgets if widget.type == "label")
    label.props["font"] = name
    session = DeviceSession(interrupt=lambda port: None)
    session.connect(esp32.port, esp32_profile())
    first = session.upload(project, tmp_path / "out", run=True)
    assert first["active"] is True, first.get("output")   # ui.py found and read its files on the board
    files = [name for name in first["files"] if name.startswith("lms_")]
    assert len([name for name in files if name.startswith("lms_font_")]) == 1 and len([name for name in files if name.startswith("lms_image_")]) == 3
    session.stop()
    label.props["text"] = "Changed"   # ui.py changes, its font and images do not
    again = session.upload(project, tmp_path / "out", run=True)
    assert again["active"] is True
    assert "ui.mpy" not in again["reused"] and set(files) <= set(again["reused"])
    session.stop()
    session.disconnect()


# ---- When things go wrong half way ----

def test_cancel_during_a_copy_leaves_the_old_file(session, board, tmp_path):
    import threading

    board_file = b"the old content\n"
    (board.flash / "flash" / "big.bin").write_bytes(board_file)
    big = tmp_path / "big.bin"
    big.write_bytes(bytes(range(256)) * 8000)      # 2 MB: seconds to copy through the terminal
    cancel = threading.Event()
    threading.Timer(0.5, cancel.set).start()
    with pytest.raises(DeviceError, match="device.cancelled"):
        session.upload_files([(big, "big.bin")], "/flash", cancel=cancel)
    assert board.file("/flash/big.bin") == board_file   # written under another name first: the old file stays


def test_a_board_unplugged_during_a_copy_gives_an_error_not_a_hang(session, board, tmp_path):
    import threading
    import time

    big = tmp_path / "big.bin"
    big.write_bytes(bytes(range(256)) * 8000)
    threading.Timer(0.5, board.unplug).start()
    started = time.monotonic()
    with pytest.raises(DeviceError):
        session.upload_files([(big, "big.bin")], "/flash")
    assert time.monotonic() - started < 20


def test_a_file_uploaded_to_the_card_replaces_its_own_and_leaves_the_rest(tmp_path):
    """The step of the HA Panel guide: Device → Upload Files…, ha_panel.json, folder /sd. The card
    already has an older file and the apps: the new file replaces the old one, nothing else changes,
    and the board is not restarted."""
    old = '{"lights": ["light.old"]}'
    with VirtualBoard(tmp_path / "board", {"/sd/ha_panel.json": old, "/sd/home.json": "{}", "/sd/apps/snake.py": "print('snake')\n"}) as board:
        session = DeviceSession(interrupt=lambda port: None)
        session.port = board.port
        session.profile = next(profile for profile in builtin_profiles() if profile["id"].startswith("esp32"))
        try:
            local = tmp_path / "ha_panel.json"
            local.write_text('{"lights": ["light.kitchen", {"entity": "light.hall", "name": "Hall"}], "weather": "weather.home"}')
            running_app(session)
            resets = board.resets
            result = session.upload_files([(local, "ha_panel.json")], "/sd")
            assert result["files"] == ["/sd/ha_panel.json"]
            assert board.file("/sd/ha_panel.json") == local.read_bytes()
            assert board.file("/sd/home.json") == b"{}" and board.file("/sd/apps/snake.py") == b"print('snake')\n"
            assert not board.exists("/sd/ha_panel.json.lms-part")
            assert board.resets == resets and app_alive(session)
        finally:
            session.disconnect()
