"""The IDE offers to open the project an agent creates or works on, and never opens it by itself."""
import os
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox, QPushButton

from copper_and_code_studio import mcp_server
from copper_and_code_studio.core import turns
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.ui import turn as turn_module
from copper_and_code_studio.ui.main_window import MainWindow


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(mcp_server, "is_enabled", lambda: True)
    monkeypatch.setattr(QMessageBox, "question", lambda *args: pytest.fail(f"unexpected question: {args[2]}"))
    window = MainWindow()
    qtbot.addWidget(window, before_close_func=lambda window: window.document.undo_stack.setClean())
    window.resize(1200, 800)
    window.show()
    yield window
    mcp_server._remove_notes()


def call(name, /, **arguments):
    return mcp_server._call_tool({"name": name, "arguments": arguments})


def saved(folder, name="project.json"):
    path = Path(folder) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    Project().save(path)
    return path


def agent(window, path, **data):
    assert turns.write_note(path, turns.AGENT, client="some-agent", **data)
    window.turn.refresh()


def press(window, text):
    button = next(button for button in window.offer_bar.findChildren(QPushButton) if button.text() == text)
    QTest.mouseClick(button, Qt.LeftButton)


def offered(window):
    return window.turn.elsewhere and Path(window.turn.elsewhere["project"])


def test_a_project_just_created_is_offered_opened_and_followed(qtbot, window, tmp_path):
    path = tmp_path / "timer" / "project.json"
    assert not window.offer_bar.isVisible()
    assert not call("create_project", path=str(path), width=480, height=320).get("isError")
    qtbot.waitUntil(window.offer_bar.isVisible, timeout=3000)
    assert window.offer_bar.text.text() == "An agent is working on timer/project.json, which is not open here."
    assert window.offer_bar.toolTip() == str(path) and window.document.path is None
    press(window, "Open")
    assert window.document.path == path and not window.offer_bar.isVisible() and window.turn_bar.isVisible()
    call("add_widget", project=str(path), page=window.document.project.pages[0].name, type="button", name="go")
    qtbot.waitUntil(lambda: window.document.project.find_widget("go") is not None, timeout=3000)
    assert not window.offer_bar.isVisible()


def test_a_refused_creation_leaves_no_note(window, tmp_path):
    path = saved(tmp_path / "mine")
    assert call("create_project", path=str(path))["isError"]
    assert turns.agents(path) == [] and window.turn.elsewhere is None


def test_not_now_is_silent_for_that_agent_and_project_only(window, tmp_path, monkeypatch):
    first, second = saved(tmp_path / "one"), saved(tmp_path / "two")
    agent(window, first)
    press(window, "Not Now")
    agent(window, first)
    assert not window.offer_bar.isVisible() and window.document.path is None
    agent(window, second)
    assert offered(window) == second
    press(window, "Not Now")
    assert not window.offer_bar.isVisible()
    monkeypatch.setattr(turns.os, "getpid", os.getppid)  # another agent, alive
    agent(window, first)
    assert offered(window) == first


def test_the_project_open_here_is_not_offered(window, tmp_path):
    path = saved(tmp_path / "game")
    assert window.open_project(path)
    agent(window, path)
    assert window.turn_bar.isVisible() and not window.offer_bar.isVisible()
    other = saved(tmp_path / "other")
    agent(window, other)  # its last work is there
    assert offered(window) == other
    agent(window, path)
    assert offered(window) == other, "it stays while the agent goes from one to the other"


def test_work_on_the_open_project_later_than_elsewhere_offers_nothing(window, tmp_path):
    other, path = saved(tmp_path / "other"), saved(tmp_path / "game")
    assert window.open_project(path)
    turns.write_note(other, turns.AGENT)
    agent(window, path)
    assert not window.offer_bar.isVisible()


def test_it_goes_when_the_agent_leaves_or_the_file_is_deleted(window, tmp_path, monkeypatch):
    path = saved(tmp_path / "game")
    agent(window, path)
    turns.remove_note(path, turns.AGENT)
    window.turn.refresh()
    assert not window.offer_bar.isVisible()
    agent(window, path)
    assert window.offer_bar.isVisible()
    path.unlink()
    window.turn.refresh()
    assert not window.offer_bar.isVisible()
    path = saved(tmp_path / "game")
    monkeypatch.setattr(turns, "TURN_SECONDS", -1)
    agent(window, path)
    assert not window.offer_bar.isVisible()


def test_a_newer_project_takes_the_place_of_one_left_behind(window, tmp_path, monkeypatch):
    first, second = saved(tmp_path / "one"), saved(tmp_path / "two")
    agent(window, first)
    agent(window, second)
    assert offered(window) == first
    monkeypatch.setattr(turn_module, "KEEP_SECONDS", 0)
    window.turn.refresh()
    assert offered(window) == second


def test_unsaved_changes_are_asked_about_and_cancel_keeps_the_offer(window, tmp_path, monkeypatch):
    path = saved(tmp_path / "game")
    window.document.execute("Edit", lambda project: setattr(project, "projectName", "mine"))
    agent(window, path)
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args[2]) or QMessageBox.Cancel)
    press(window, "Open")
    assert asked and window.document.path is None and window.document.project.projectName == "mine" and window.offer_bar.isVisible()


def test_the_bar_does_not_move_the_page_during_a_drag(window, tmp_path):
    window.document.execute("Add", lambda project: project.add_widget(project.pages[0], "button", {"x": 100, "y": 100, "width": 120, "height": 60}))
    view = window.current_designer()
    item = next(iter(view.designer_scene.widget_items.values()))
    start = view.mapFromScene(item.sceneBoundingRect().center())
    QTest.mousePress(view.viewport(), Qt.LeftButton, pos=start)
    QTest.mouseMove(view.viewport(), start + QPoint(15, 10))
    agent(window, saved(tmp_path / "game"))
    assert not window.offer_bar.isVisible()
    QTest.mouseRelease(view.viewport(), Qt.LeftButton, pos=start + QPoint(15, 10))
    window.turn.refresh()
    assert window.offer_bar.isVisible()


def test_a_relative_path_of_the_agent_is_written_whole(window, tmp_path, monkeypatch):
    path = saved(tmp_path / "game")
    monkeypatch.chdir(tmp_path)
    agent(window, Path("game/project.json"))
    monkeypatch.chdir("/")
    assert offered(window) == path
    press(window, "Open")
    assert window.document.path == path


def test_a_file_that_cannot_be_opened_leaves_the_project_here(window, tmp_path, monkeypatch):
    path = saved(tmp_path / "game")
    agent(window, path)
    path.write_text("{")
    said = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: said.append(args[2]))
    press(window, "Open")
    assert said and window.document.path is None
