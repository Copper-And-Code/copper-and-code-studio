"""The time allowed to a copy follows what travels on the serial link, and a copy that fails says what it left."""
import json
from pathlib import Path

import pytest

from copper_and_code_studio.core.boards import builtin_profiles
from copper_and_code_studio.device.common import DeviceError
from copper_and_code_studio.device.service import DeviceSession
from test_device import FakeRunner, connected, project
from test_device_gui import board_window, wait_worker

# Measured on an ESP32-4848S040 (USB serial adapter 1a86:7523, 115200 baud): mpremote wrote a font of
# 99656 bytes, 68305 of them zero, in 54.7 s.
MEASURED = 54.7


def timeouts(size_or_data, tmp_path, name="font.bin"):
    data = bytes(size_or_data) if isinstance(size_or_data, int) else size_or_data
    seen = []
    board = DeviceSession(runner=lambda command, timeout, *rest: seen.append(timeout) or "")
    board.port = "/dev/fake"
    source = tmp_path / name
    source.write_bytes(data)
    board._put(source, "/lms_apps/app/" + name)
    return seen[-1]


def test_a_large_file_of_zeros_has_time_to_spare(tmp_path):
    assert timeouts(100_000, tmp_path) > 2 * MEASURED


def test_the_time_follows_what_mpremote_sends_not_only_the_size(tmp_path):
    """mpremote sends repr(bytes): a zero is four characters, a letter is one."""
    letters, zeros = timeouts(b"a" * 100_000, tmp_path), timeouts(100_000, tmp_path)
    assert zeros - letters > 50
    assert timeouts(b"", tmp_path) >= 30


def test_several_small_files_are_timed_by_their_script(tmp_path):
    seen = []
    board = DeviceSession(runner=lambda command, timeout, *rest: seen.append((command[-1], timeout)) or "LMS_WROTE=2\n")
    board.port = "/dev/fake"
    for name in ("a.bin", "b.bin"):
        (tmp_path / name).write_bytes(bytes(8192))
    board._put_together([tmp_path / "a.bin", tmp_path / "b.bin"], "/lms_apps/app")
    script, timeout = seen[-1]
    assert timeout >= 30 + len(script) / 4096


class StuckRunner(FakeRunner):
    """A board that stops answering at the copy of one file."""

    def __init__(self, stuck):
        super().__init__()
        self.stuck = stuck

    def __call__(self, command, timeout):
        if self.stuck in command[-1] and ("cp" in command or "LMS_WROTE=" in command[-1]):
            raise DeviceError("device.timeout", "")
        return super().__call__(command, timeout)


@pytest.mark.parametrize("alone", [True, False])
def test_an_upload_that_times_out_names_the_file_and_says_the_app_was_not_activated(tmp_path, monkeypatch, alone):
    from copper_and_code_studio.device import service

    if alone:
        monkeypatch.setattr(service, "TOGETHER_FILE", 0)
    runner = StuckRunner("ui.")
    session = connected(runner)
    with pytest.raises(DeviceError) as caught:
        session.upload(project(), tmp_path, run=True)
    error = caught.value
    assert error.code == "device.timeout" and error.app_stopped
    assert "ui." in error.note and "not activated" in error.note
    assert runner.activations == 0


def test_a_cancelled_upload_has_no_such_note_but_the_old_app_is_stopped(tmp_path, monkeypatch):
    session = connected(FakeRunner())

    def cancelled(*_args, **_options):
        raise DeviceError("device.cancelled")

    monkeypatch.setattr(session, "_put_together", cancelled)
    with pytest.raises(DeviceError) as caught:
        session.upload(project(), tmp_path)
    assert caught.value.note == "" and caught.value.app_stopped


def test_an_upload_refused_before_the_reset_leaves_the_app_running(tmp_path):
    runner = FakeRunner()
    session = connected(runner)
    runner.info["width"] = 999
    with pytest.raises(DeviceError) as caught:
        session.upload(project(), tmp_path)
    assert caught.value.code == "device.prerequisites" and not caught.value.app_stopped


def test_upload_files_says_which_file_did_not_pass(tmp_path, monkeypatch):
    session = connected(FakeRunner())
    items = []
    for name in ("first.txt", "second.txt"):
        (tmp_path / name).write_text(name, encoding="utf-8")
        items.append((tmp_path / name, name))

    def put(source, destination, *_rest):
        if "second" in destination:
            raise DeviceError("device.timeout", "")

    monkeypatch.setattr(session, "_info", lambda profile=None: {})
    monkeypatch.setattr(session, "_put", put)
    monkeypatch.setattr(session, "_exec", lambda source, *rest, **options: "LMS_FREE=100000\n" if "LMS_FREE" in source else "LMS_DONE=1\n")
    with pytest.raises(DeviceError) as caught:
        session.upload_files(items, "/flash")
    assert "second.txt" in caught.value.note and "1 of 2" in caught.value.note


def test_the_ide_says_that_the_app_was_not_activated(qtbot, tmp_path, monkeypatch):
    window = board_window(qtbot, tmp_path)
    runner = StuckRunner("ui.")
    window.device = session = DeviceSession(runner)
    monkeypatch.setattr(session, "start_console", lambda *_args, **_options: False)
    session.connect("/dev/fake", window._session_profile())
    window.device_app_active = True  # an app started before: the upload resets the board
    assert window.upload_board(run=True)
    wait_worker(qtbot, window)
    assert not window.device_app_active and "app active" not in window.device_status.text()
    for shown in (window.output.toPlainText(), window.device_console.text(), window.errors.topLevelItem(0).text(2)):
        shown = " ".join(shown.split())
        assert "ui." in shown and "not activated" in shown
    assert "not activated" in window.statusBar().currentMessage()


def test_the_mcp_server_says_it_too(tmp_path, monkeypatch):
    from copper_and_code_studio import mcp_server

    current = project()
    current.board = builtin_profiles()[0]
    path = tmp_path / "demo.json"
    current.save(path)
    monkeypatch.setattr(mcp_server, "is_enabled", lambda: True)
    monkeypatch.setattr(mcp_server, "_device", lambda: connected(StuckRunner("ui.")))
    result = mcp_server._call_tool({"name": "device_upload", "arguments": {"project": str(path), "run": True}})
    assert result["isError"] and "not activated" in json.dumps(result["content"])
