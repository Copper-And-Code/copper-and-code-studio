"""Boards without LVGL ("plain"), phase P1: the profile, and every reader of a profile that forks on it.

A plain profile is schemaVersion 2 with "kind": "plain" and no display fields. It never reaches code
that draws: no project takes it, no resolution or run target lists it, the generator refuses it.
"""
import json
from pathlib import Path

import pytest

from copper_and_code_studio import mcp_server
from copper_and_code_studio.cli import main
from copper_and_code_studio.core.boards import (
    DISPLAY_FIELDS, ProfileError, ProfileStore, builtin_profiles, compatible, is_plain, profile_diagnostics, profile_kind,
    read_profile_file, write_profile_file,
)
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.gen.board_gen import generate_board
from helpers import call, payload

BOARDS = Path(__file__).resolve().parents[1] / "copper_and_code_studio" / "boards"


def plain(**changes):
    profile = {
        "schemaVersion": 2,
        "kind": "plain",
        "id": "test_pico",
        "revision": 1,
        "name": "Test Pico (no LVGL)",
        "adapter": "mpremote",
        "firmware": {"microPython": "1.19.1", "modules": []},
        "config": {"appRoot": "/"},
    }
    profile.update(changes)
    return profile


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    return tmp_path


def plain_file(folder, file_name="pico.json", **changes):
    path = folder / file_name
    path.write_text(json.dumps(plain(**changes), ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def codes(profile):
    return [(item["code"], item["path"]) for item in profile_diagnostics(profile)]


# ---- The profile ----


def test_the_generic_board_is_built_in_valid_plain_and_never_first():
    profiles = builtin_profiles()
    generic = next(profile for profile in profiles if profile["id"] == "generic_micropython")
    assert codes(generic) == [] and profile_kind(generic) == "plain"
    assert generic["name"] == "Generic MicroPython board (no LVGL)" and not any(field in generic for field in DISPLAY_FIELDS)
    # The first built-in board is the default of the command line and of a new profile: it has LVGL.
    assert not is_plain(profiles[0]) and not is_plain(ProfileStore.__new__(ProfileStore).new_profile())


def test_the_version_1_profiles_are_lvgl_and_unchanged():
    for path in sorted(BOARDS.glob("*.json")):
        profile = json.loads(path.read_text(encoding="utf-8"))
        if path.stem == "generic_micropython":
            continue
        assert profile["schemaVersion"] == 1 and "kind" not in profile and profile_kind(profile) == "lvgl", path.name
        assert codes(profile) == [], path.name


def test_a_plain_profile_has_no_display_and_no_lvgl():
    assert codes(plain()) == []
    assert codes(plain(firmware={"modules": []}, config={})) == []          # microPython, appRoot and mainPath are optional
    assert codes(plain(logicalWidth=320, scale=1)) == [("profile.plain.display", "logicalWidth,scale")]
    assert codes(plain(config={"driver": "display_driver"})) == [("profile.plain.display", "config.driver")]
    assert codes(plain(firmware={"modules": ["lvgl"]})) == [("profile.plain.lvgl", "firmware.modules")]
    assert codes(plain(adapter="esp32_4848s040")) == [("profile.adapter", "adapter")]     # an adapter that drives a display
    assert codes(plain(config={"appRoot": "flash"})) == [("profile.config", "config.appRoot")]
    assert codes(plain(revision=0)) == [("profile.revision", "revision")]


def test_kind_and_version_go_together():
    assert codes(plain(schemaVersion=1)) == [("profile.schema", "schemaVersion")]     # version 1 is never plain
    without_kind = plain()
    del without_kind["kind"]
    assert codes(without_kind) == [("profile.kind", "kind")]
    assert codes(plain(kind="lvgl")) == [("profile.kind", "kind")]                     # version 2 is plain only


def test_a_plain_board_takes_no_project():
    project = Project()
    assert compatible(project, plain()) is False
    with pytest.raises(ValueError, match="has no LVGL"):
        generate_board(project, plain(), "/tmp/never-written")
    data = project.to_dict()
    data["board"] = plain()
    with pytest.raises(ValueError, match="Test Pico \\(no LVGL\\) has no LVGL: it runs programs, not projects with pages."):
        Project.from_dict(data)


# ---- Store, import and export ----


def test_export_then_import_gives_the_same_plain_board(config):
    path = write_profile_file(plain(), config / "out.json")
    assert read_profile_file(path) == plain()
    store = ProfileStore()
    assert store.import_profile(path)["id"] == "test_pico"
    loaded = ProfileStore()
    assert loaded.get("test_pico")["origin"] == "imported" and is_plain(loaded.get("test_pico"))
    ids = [profile["id"] for profile in loaded.display_profiles()]
    assert "test_pico" not in ids and "generic_micropython" not in ids and "esp32_4848s040_480" in ids


def test_a_plain_file_with_display_fields_is_refused(config):
    with pytest.raises(ProfileError) as error:
        read_profile_file(plain_file(config, logicalWidth=320))
    assert error.value.code == "profile.import.invalid" and "profile.plain.display" in str(error.value)


# ---- Command line and MCP ----


def test_the_command_line_lists_a_plain_board_without_a_size(config, capsys):
    assert main(["board", "import", str(plain_file(config))]) == 0
    capsys.readouterr()
    assert main(["board", "list"]) == 0
    out = capsys.readouterr().out
    assert "test_pico\tplain\timported\tTest Pico (no LVGL)" in out
    assert "generic_micropython\tplain\tbuiltin\t" in out and "esp32_4848s040_480\t480x480\tbuiltin\t" in out
    assert main(["board", "export", "test_pico", str(config / "back.json")]) == 0
    assert read_profile_file(config / "back.json") == plain()


def test_mcp_lists_the_kind_and_refuses_a_plain_board_for_a_project(config):
    mcp_server.set_enabled(True)
    project = config / "project.json"
    imported = payload(call("import_board", file=str(plain_file(config))))
    assert imported == {"id": "test_pico", "name": "Test Pico (no LVGL)", "kind": "plain"}
    listed = {item["id"]: item for item in payload(call("list_boards"))}
    assert listed["test_pico"] == {"id": "test_pico", "name": "Test Pico (no LVGL)", "kind": "plain", "origin": "imported"}
    assert listed["esp32_4848s040_480"]["kind"] == "lvgl" and listed["esp32_4848s040_480"]["width"] == 480
    refused = call("create_project", path=str(project), board="test_pico")
    assert refused["isError"] and "has no LVGL" in refused["content"][0]["text"] and not project.exists()
    assert not call("create_project", path=str(project), width=320, height=240).get("isError")
    refused = call("set_board", project=str(project), board="generic_micropython")
    assert refused["isError"] and "has no LVGL" in refused["content"][0]["text"]
    assert Project.load(project).board is None


# ---- The Board Profile Manager ----


def test_the_manager_shows_the_kind_and_edits_a_plain_board_with_fewer_fields(qtbot, config, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMessageBox, QPushButton

    from copper_and_code_studio.ui.profile_manager import ProfileManagerDialog

    monkeypatch.setattr(QMessageBox, "warning", lambda *arguments: pytest.fail(f"warning: {arguments[2]}"))
    dialog = ProfileManagerDialog(ProfileStore())
    qtbot.addWidget(dialog)
    dialog.show()
    rows = {dialog.tree.topLevelItem(index).text(0): dialog.tree.topLevelItem(index) for index in range(dialog.tree.topLevelItemCount())}
    generic = rows["Generic MicroPython board (no LVGL)"]
    assert [generic.text(column) for column in (2, 3, 4, 5, 7)] == ["No LVGL", "mpremote", "—", "—", "Valid"]
    assert rows["ESP32-4848S040 (480×480)"].text(2) == "LVGL"
    dialog.tree.setCurrentItem(generic)
    assert not dialog.logical_width.isVisible() and dialog.plain_note.isVisible()
    buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
    buttons["New without LVGL"].click()
    made = dialog.selected()
    assert is_plain(made) and made["origin"] == "custom" and made["name"] == "Generic MicroPython board (no LVGL) custom"
    dialog.name.setText("My Pico")
    dialog.apply_edit()
    assert dialog.selected()["name"] == "My Pico" and codes(dialog.selected()) == []
    dialog.tree.setCurrentItem(dialog.tree.findItems("ESP32-4848S040 (480×480)", Qt.MatchExactly)[0])  # refresh made new rows
    assert dialog.logical_width.isVisible() and not dialog.plain_note.isVisible()
    dialog.apply_to_store()
    assert [profile["name"] for profile in ProfileStore().profiles() if profile["origin"] == "custom"] == ["My Pico"]


def test_the_ide_lists_no_plain_board_for_resolution_settings_or_run_target(qtbot, config):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    assert all(not is_plain(profile) for profile in window.resolution_selector._profiles())
    assert "generic_micropython" not in [profile_id for profile_id, _name, _port in window._board_entries()]


# ---- A session with a board without LVGL (Device > Connect to) ----


def test_connect_to_a_board_without_lvgl_serves_files_and_programs_not_the_project(qtbot, tmp_path, monkeypatch):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    path = tmp_path / "project.json"
    Project("progetto").save(path)
    assert window.open_project(path)
    board_before = window.document.project.board
    connects = []
    def connect(port, profile):
        connects.append((port, profile["id"]))
        window.device.port, window.device.profile = port, profile
        return {"compatible": True}
    monkeypatch.setattr(window.device, "list_ports", lambda: [{"port": "/dev/pico", "id": "1", "usb": "1:1", "description": "x"}])
    monkeypatch.setattr(window.device, "connect", connect)
    monkeypatch.setattr(window.device, "start_console", lambda *args, **kwargs: False)
    window._rebuild_connect_to()
    texts = [action.text() for action in window.connect_to_menu.actions()]
    assert texts.index("Without LVGL") < texts.index("Generic MicroPython board (no LVGL)")
    assert window.connect_to("generic_micropython")
    qtbot.waitUntil(lambda: window._worker is None and bool(window.device.port), timeout=3000)
    assert connects == [("/dev/pico", "generic_micropython")]
    assert window.document.project.board == board_before          # the session's board, not the project's
    window._update_device_actions()
    assert window.upload_files_action.isEnabled() and window.run_file_action.isEnabled() and window.board_stop_action.isEnabled()
    assert not window.upload_action.isEnabled() and not window.upload_run_action.isEnabled()
    assert not window.autostart_install_action.isEnabled() and not window.autostart_remove_action.isEnabled()
    assert "has no LVGL" in window.upload_action.toolTip()
    assert "Generic MicroPython board" in window.device_status.text()
    assert window._board_program_root() == "/"
    assert not window.upload_board(True)                            # F5 on a board target says why
    window.connect_disconnect()
    assert window.device.port is None and window._session_choice is None
    window._update_device_actions()
    assert not window.upload_files_action.isEnabled()               # back to the project, which has no board
    window.document.undo_stack.setClean()


def test_install_firmware_does_not_offer_a_board_without_lvgl():
    from copper_and_code_studio.device import firmware

    assert firmware.plan_for("generic_micropython") is None


def test_the_status_says_when_the_port_of_a_session_went_away(qtbot, monkeypatch):
    from copper_and_code_studio.device.common import DeviceError
    from copper_and_code_studio.ui.main_window import MainWindow

    class Port:
        """A serial port that is there until gone is set, as a cable pulled out."""
        gone = False

        def read_some(self):
            import time
            time.sleep(0.005)
            if Port.gone:
                raise OSError("device disconnected")
            return b""

        def write(self, data):
            pass

        def close(self):
            pass

    def open_port(port):
        if Port.gone:
            raise OSError("no such port")
        return Port()

    window = MainWindow()
    qtbot.addWidget(window)
    window._session_choice = plain()
    window.device.port, window.device.profile = "/dev/pico", window._session_choice
    window.device._console_factory = open_port
    assert window._start_device_console()
    window._update_device_actions()
    assert window.device_status.text().startswith("Connected to /dev/pico")
    Port.gone = True
    qtbot.waitUntil(lambda: window.device_status.text().startswith("/dev/pico does not answer"), timeout=3000)
    assert window.device.port == "/dev/pico"             # the session stays: a board that restarts comes back
    assert not window._start_device_console()            # tried again, still away
    window._update_device_actions()
    assert "does not answer" in window.device_status.text()
    Port.gone = False
    assert window._start_device_console()                # back
    window._update_device_actions()
    assert window.device_status.text().startswith("Connected to /dev/pico")
    window.connect_disconnect()
    assert "Connected" not in window.device_status.text() and "answer" not in window.device_status.text()
