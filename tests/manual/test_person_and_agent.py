"""A person at random on the window and an agent at random on the same project, by turns.

    pytest tests/manual/test_person_and_agent.py --manual
    LMS_PAIR_SECONDS=600 LMS_MONKEY_SEED=7 pytest tests/manual/test_person_and_agent.py --manual

The person is the monkey of test_monkey.py. Between its steps the agent changes the project with
the tools of the MCP server, leaves or stays, and now and then another program, as Git, writes the
file without asking. After every step the rules of the monkey hold, and these:
- unsaved changes of the person are still there after a write of the others;
- with unsaved changes the agent is refused and the file stays as it was;
- while the agent has the turn, no step of the person changes the project;
- with nothing to save here, the window ends up equal to the file.
And with the virtual board and Live on, no byte leaves for the board.
"""
import os
import random
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QMenuBar

from copper_and_code_studio import mcp_server
from copper_and_code_studio.core import turns
from copper_and_code_studio.core.model import Project, file_revision
from helpers import call
from sweep import QT_NOISE, SKIPPED, Board, Example, Sweep, settle, wait
from test_monkey import SEED, broken_rules, step

pytestmark = pytest.mark.manual
SECONDS = float(os.environ.get("LMS_PAIR_SECONDS", "60"))


@pytest.fixture(autouse=True)
def server(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(mcp_server, "is_enabled", lambda: True)
    yield
    mcp_server._remove_notes()


def agent_writes(chance, path):
    project = Project.load(path)
    names = [widget.name for widget in project.widgets]
    kind = chance.choice(["add", "update", "update", "remove", "page", "code", "rename"])
    if kind == "add" or not names:
        return call("add_widget", project=str(path), type=chance.choice(["label", "button", "slider"]), props={"x": chance.randrange(300), "y": chance.randrange(300)})
    name = chance.choice(names)
    if kind == "update":
        return call("update_widget", project=str(path), name=name, props={"x": chance.randrange(300)})
    if kind == "remove":
        return call("remove_widget", project=str(path), name=name)
    if kind == "page":
        return call("add_page", project=str(path), name=f"agent{chance.randrange(10**6)}") if len(project.pages) < 5 else call("remove_page", project=str(path), name=project.pages[-1].name)
    if kind == "code":
        return call("set_handler", project=str(path), handler="module", body=f"value = {chance.randrange(100)}\n")
    return call("update_widget", project=str(path), name=name, new_name=f"agent{chance.randrange(10**6)}")


def another_program_writes(chance, path):
    project = Project.load(path)
    project.code.module = f"other = {chance.randrange(10**6)}\n"
    project.save(path)


def hand_leaves(window):
    """The person moves the mouse away: a list left open closes, and the button is not down. A step
    that makes a panel float leaves it down for Qt, as the release went to a window of the system."""
    while QApplication.activePopupWidget() is not None:
        QApplication.activePopupWidget().close()
    if QGuiApplication.mouseButtons() != Qt.NoButton:
        QTest.mouseRelease(window.statusBar(), Qt.LeftButton)


def what_holds(window):
    return (f"follow {window.follow_action.isChecked()} modified {window.document.modified} running {window.document.read_only} buttons {QGuiApplication.mouseButtons()} "
            f"modal {QApplication.activeModalWidget()} popup {QApplication.activePopupWidget()} typing {window.properties.being_edited()} focus {QApplication.focusWidget()} timer {window._follow_timer.isActive()}")


@pytest.mark.parametrize("part", range(4))
def test_a_person_and_an_agent_at_random(qtbot, tmp_path, monkeypatch, part):
    seed = SEED + part
    chance = random.Random(seed)
    print(f"\nperson and agent: seed {seed} (LMS_MONKEY_SEED={SEED} to replay)")
    log, problems, counts = [], [], dict.fromkeys(("steps", "locked", "writes", "refused", "mistakes", "others", "kept", "followed"), 0)
    with Sweep(qtbot, monkeypatch, tmp_path, Example) as sweep:
        window, document = sweep.window, sweep.window.document
        skipped = {id(getattr(window, attribute)) for attribute in SKIPPED} | {id(window.follow_action), id(window.mcp_action)}
        end = time.monotonic() + SECONDS
        while time.monotonic() < end and len(problems) < 5:
            counts["steps"] += 1
            found = []
            sweep.watcher.answer = chance.choice(["cancel", "cancel", "ok"])
            sweep.watcher.seen, sweep.watcher.problems = [], []
            sweep.warnings.clear()
            with qtbot.capture_exceptions() as exceptions:
                before = (document.path, document.project.to_dict(), document.outside_changes)
                locked = document.agent_turn
                step(chance, window, sweep.menus, skipped, log)
                if locked and document.agent_turn and before[0] == document.path and before[2] == document.outside_changes:
                    counts["locked"] += 1
                    if document.project.to_dict() != before[1]:
                        found.append("a step changed the project in the turn of the agent")
                settle(window, 20)
                hand_leaves(window)
                view = window._active_designer()
                if view is not None and chance.random() < 0.15:  # the monkey alone seldom hits a widget
                    log.append("the person moves a widget")
                    if not view.designer_scene.selected_names():
                        view.designer_scene.select_all()
                    view.designer_scene.move_selected(chance.choice([-3, 3]), 0)
                if document.modified and not document.read_only and document.path is not None and chance.random() < 0.15:
                    log.append("the person saves")
                    window.save_project()
                path = document.path
                if path is not None and path.exists() and str(tmp_path) in str(path) and chance.random() < 0.3:
                    window.turn.refresh()
                    modified, mine, disk = document.modified, document.project.to_dict(), file_revision(path)
                    if chance.random() < 0.8:
                        log.append("AGENT writes")
                        answer = agent_writes(chance, path)
                        refused = (answer.get("structuredContent") or {}).get("error") == "person_editing"
                        counts["refused" if refused else "mistakes" if answer.get("isError") else "writes"] += 1
                        if modified and file_revision(path) != disk:
                            found.append("the agent wrote while there were unsaved changes")
                        if not modified and refused and not window.turn.taken:
                            found.append("the agent was refused for nothing")
                    else:
                        log.append("ANOTHER PROGRAM writes")
                        another_program_writes(chance, path)
                        counts["others"] += 1
                    settle(window, 200)
                    if modified:
                        counts["kept"] += 1
                        if document.path == path and document.project.to_dict() != mine:
                            found.append("unsaved changes of the person were touched")
                    elif document.path == path and not document.read_only:
                        same = lambda: document.modified or document.path != path or document.disk_revision == file_revision(path)
                        if not wait(same, 5):
                            found.append(f"the window did not follow: {window.file_watch.state} {window.file_watch.detail}; {what_holds(window)}")
                        elif not document.modified and document.path == path:
                            counts["followed"] += 1
                            if document.project.to_dict() != Project.load(path).to_dict():
                                found.append("the window is not equal to the file")
                    if chance.random() < 0.5:
                        log.append("AGENT leaves")
                        mcp_server._remove_notes()
                        window.turn.refresh()
            found += list(sweep.watcher.problems)
            found += [f"exception: {kind.__name__}: {error}" for kind, error, _trace in exceptions]
            found += [f"Qt warning: {text}" for text in sweep.warnings if not any(noise in text for noise in QT_NOISE)]
            for dialog in [widget for widget in QApplication.topLevelWidgets() if isinstance(widget, QDialog) and widget.isVisible()]:
                found.append(f"left open: {dialog.windowTitle()}")
                dialog.close()
            popup = QApplication.activePopupWidget()
            if popup is not None and not isinstance(popup, (QMenu, QMenuBar)):
                popup.close()
            found += broken_rules(window)
            if window.isHidden():
                window.show()
            if found:
                problems.append(f"step {counts['steps']}: {' | '.join(found)}\n    last steps:\n      " + "\n      ".join(log[-10:]))
            if window.sim_panel.running and chance.random() < 0.1:
                window.stop_simulation()
                wait(lambda: not window.sim_panel.running, 10)
        document.undo_stack.setClean()
        for tab in window.file_tabs:
            tab.editor.document().setModified(False)
    print(counts)
    assert not problems, f"seed {seed}:\n" + "\n".join(problems)
    assert counts["writes"] and counts["refused"] and counts["followed"] and counts["locked"], counts


def test_no_byte_leaves_for_the_board(qtbot, tmp_path, monkeypatch):
    with Sweep(qtbot, monkeypatch, tmp_path, Board) as sweep:
        window, board = sweep.window, sweep.state.board
        if board is None:
            pytest.skip("no virtual board here")
        sweep.watcher.stop()                       # it would answer Cancel to the progress of the upload
        window.live_action.setChecked(True)
        assert window.save_project() and window.upload_board(True)
        assert wait(lambda: window._worker is None and window.device_app_active, 60), window.output.toPlainText()[-500:]
        settle(window, 1500)
        sent = len(board.received)
        window.document.execute("Edit", lambda project: project.widgets[0].props.update(x=33))
        assert wait(lambda: len(board.received) > sent and window._worker is None, 20), "Live does not work: the test would prove nothing"
        assert window.save_project()
        settle(window, 1500)
        sent = len(board.received)
        for x in range(5):
            answer = call("update_widget", project=str(window.document.path), name=window.document.project.widgets[0].name, props={"x": 60 + x})
            assert not answer.get("isError"), answer
            assert wait(lambda: window.document.project.widgets[0].props["x"] == 60 + x, 5)
            settle(window, 700)
        window.turn.take()
        window.undo_action.trigger()
        settle(window, 1500)
        assert len(board.received) == sent, bytes(board.received[sent:sent + 200])
        window.document.undo_stack.setClean()
