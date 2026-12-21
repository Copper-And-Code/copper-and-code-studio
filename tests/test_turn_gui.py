"""The turn in the IDE: what is locked while an agent works, and how the person takes it back."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit, QMessageBox

from copper_and_code_studio.core import turns
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.ui.main_window import MainWindow


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: pytest.fail(f"unexpected question: {args[2]}"))
    path = tmp_path / "game.json"
    project = Project()
    project.add_widget(project.pages[0], "button", {"x": 100, "y": 100, "width": 120, "height": 60})
    project.code.module = "score = 0\n"
    project.save(path)
    window = MainWindow()
    qtbot.addWidget(window, before_close_func=lambda window: window.document.undo_stack.setClean())
    window.resize(1200, 800)
    window.show()
    assert window.open_project(path)
    return window


def agent(window, **data):
    turns.write_note(window.document.path, turns.AGENT, client="some-agent", **data)
    window.turn.refresh()


def edit(window, name="mine"):
    return window.document.execute("Edit", lambda project: setattr(project, "projectName", name))


def name_of(window):
    return window.document.project.widgets[0].name


def item(window):
    return next(iter(window.current_designer().designer_scene.widget_items.values()))


def drag(window, qtbot, during=lambda: None):
    view = window.current_designer()
    start = view.mapFromScene(item(window).sceneBoundingRect().center())
    QTest.mousePress(view.viewport(), Qt.LeftButton, pos=start)
    QTest.mouseMove(view.viewport(), start + QPoint(15, 10))
    during()
    QTest.mouseMove(view.viewport(), start + QPoint(40, 30))
    QTest.mouseRelease(view.viewport(), Qt.LeftButton, pos=start + QPoint(40, 30))


def person(window):
    note = turns.person_with_turn(window.document.path)
    return note and note["reason"]


def alert(window):
    return bool(window.turn_bar.property("alert"))


def test_the_bar_appears_by_itself_and_goes_when_the_agent_leaves(qtbot, window):
    assert not window.turn_bar.isVisible()
    turns.write_note(window.document.path, turns.AGENT, client="some-agent")
    qtbot.waitUntil(window.turn_bar.isVisible, timeout=3000)
    assert window.turn_bar.text.text() == "An agent is working on this project."
    assert window.turn_bar.toolTip() == "some-agent"
    assert window._take_button.isVisible() and not window._give_button.isVisible()
    turns.remove_note(window.document.path, turns.AGENT)
    qtbot.waitUntil(lambda: not window.turn_bar.isVisible(), timeout=3000)
    assert edit(window)


def test_an_agent_on_another_project_locks_nothing(window, tmp_path):
    turns.write_note(tmp_path / "other.json", turns.AGENT)
    window.turn.refresh()
    assert not window.document.agent_turn and not window.turn_bar.isVisible()


def test_a_widget_does_not_move_but_can_be_selected_and_copied(qtbot, window):
    agent(window)
    before = window.document.project.to_dict()
    drag(window, qtbot)
    assert item(window).geometry() == (100, 100, 120, 60)
    assert window.document.project.to_dict() == before and not window.document.modified
    assert alert(window), "the bar says why"
    qtbot.waitUntil(lambda: not alert(window), timeout=4000)
    scene = window.current_designer().designer_scene
    assert scene.selected_names() == [name_of(window)]
    scene.copy_selected()
    assert window.document.clipboard and not alert(window)
    for change in (scene.paste, scene.delete_selected, lambda: scene.move_selected(1, 0), scene.duplicate_selected):
        window.turn_bar._set_alert(False)
        change()
        assert alert(window) and window.document.project.to_dict() == before


def test_no_dialog_opens_for_a_change_that_cannot_be_made(window, monkeypatch):
    monkeypatch.setattr(QInputDialog, "getText", lambda *args, **options: pytest.fail("a dialog"))
    monkeypatch.setattr(window, "_ask_module_name", lambda *args: pytest.fail("a dialog"))
    monkeypatch.setattr(window, "_resize_mode", lambda *args, **options: pytest.fail("a dialog"))
    agent(window)
    before = window.document.project.to_dict()
    for change in (window.rename_page, window.new_module, window.add_page, window.open_project_settings, lambda: window.change_resolution(320, 240)):
        window.turn_bar._set_alert(False)
        change()
        assert alert(window) and window.document.project.to_dict() == before


def test_the_code_can_be_read_and_not_typed(qtbot, window):
    window.code_panel.populate()
    editor = window.code_panel.editor
    agent(window)
    text = editor.toPlainText()
    assert text == "score = 0\n" and editor.isReadOnly() and editor.isEnabled()
    for key in (Qt.Key_A, Qt.Key_Return, Qt.Key_Backspace):
        window.turn_bar._set_alert(False)
        QTest.keyClick(editor, key)
        assert editor.toPlainText() == text and alert(window)
    window.turn_bar._set_alert(False)
    QTest.keyClick(editor, Qt.Key_Down)
    QTest.keyClick(editor, Qt.Key_C, Qt.ControlModifier)
    assert not alert(window)
    window.turn.take()
    assert not editor.isReadOnly()


def test_the_properties_can_be_read_and_not_changed(qtbot, window):
    window.properties.set_selection([name_of(window)])
    agent(window)
    model = window.properties.model
    value = next(model.item(row).child(child, 1) for row in range(model.rowCount()) for child in range(model.item(row).rowCount()) if model.item(row).child(child, 0).text() == "X Position")
    value.setText("7")
    assert alert(window) and window.document.project.widgets[0].props["x"] == 100
    assert window.document.undo_stack.count() == 0


def test_undo_and_redo_are_off_while_the_project_is_locked(window):
    edit(window)
    edit(window, "again")
    window.undo_action.trigger()
    window.document.save()
    assert window.undo_action.isEnabled() and window.redo_action.isEnabled()
    agent(window)
    assert not window.undo_action.isEnabled() and not window.redo_action.isEnabled()
    window.turn.take()
    assert window.undo_action.isEnabled() and window.redo_action.isEnabled()
    window.document.read_only = True  # the simulator runs
    assert not window.undo_action.isEnabled() and not window.redo_action.isEnabled()
    window.document.read_only = False
    assert window.undo_action.isEnabled() and window.redo_action.isEnabled()


def test_the_simulator_ending_does_not_give_the_project_back(window):
    agent(window)
    window.document.read_only = True
    window._running_changed(True)
    window.document.read_only = False
    window._running_changed(False)
    assert window.document.locked and window.code_panel.editor.isReadOnly() and not edit(window)


def test_take_over_change_save_and_give_back(window):
    agent(window)
    assert not edit(window) and alert(window)
    QTest.mouseClick(window._take_button, Qt.LeftButton)
    assert not alert(window)
    assert person(window) == "taken" and not window.document.agent_turn
    assert window.turn_bar.text.text() == "You are working on this project: the agent waits."
    assert edit(window)
    assert person(window) == "unsaved" and not window._give_button.isEnabled()
    window.save_project()
    assert person(window) == "taken" and window._give_button.isEnabled()
    QTest.mouseClick(window._give_button, Qt.LeftButton)
    assert person(window) is None and window.document.agent_turn and window._take_button.isVisible()


def test_what_was_taken_goes_back_after_a_time_without_changes(window, monkeypatch):
    agent(window)
    window.turn.take()
    monkeypatch.setattr(turns, "TURN_SECONDS", -1)
    edit(window)
    window.turn.refresh()
    assert window.turn.taken, "not while there are unsaved changes"
    window.document.save()
    window.turn.refresh()
    assert not window.turn.taken and person(window) is None


def test_with_the_first_unsaved_change_the_turn_is_of_the_person(window):
    edit(window)
    assert person(window) == "unsaved"
    agent(window)
    assert not window.document.agent_turn and not window.turn_bar.isVisible() and edit(window, "more")
    window.document.save()
    assert person(window) is None and window.document.agent_turn


def test_a_drag_under_way_ends_first(qtbot, window):
    seen = []

    def during():
        agent(window)
        seen.append(window.turn_bar.isVisible())

    drag(window, qtbot, during)
    assert seen == [False], "the bar must not move the page under the hand"
    assert window.document.project.widgets[0].props["x"] == 140
    window.turn.refresh()
    assert person(window) == "unsaved" and not window.document.agent_turn


def test_a_value_being_typed_is_not_interrupted(qtbot, window):
    field = QLineEdit(window.properties.view)
    field.show()
    window.activateWindow()
    field.setFocus()
    qtbot.waitUntil(lambda: QApplication.focusWidget() is field)
    QTest.keyClicks(field, "12")
    agent(window)
    assert not window.document.agent_turn and not window.turn_bar.isVisible()
    field.setModified(False)
    window.turn.refresh()
    assert window.document.agent_turn


def test_a_project_opened_while_the_agent_works_opens_with_the_bar(window, tmp_path):
    other = tmp_path / "other.json"
    Project().save(other)
    turns.write_note(other, turns.AGENT)
    assert window.open_project(other)
    assert window.document.agent_turn and window.turn_bar.isVisible()
    window.new_project()
    assert not window.document.agent_turn and not window.turn_bar.isVisible()


def test_changing_project_or_closing_frees_the_turn(window, tmp_path):
    first, other = window.document.path, tmp_path / "other.json"
    Project().save(other)
    agent(window)
    window.turn.take()
    window.open_project(other)
    assert turns.person_with_turn(first) is None and not window.turn.taken
    edit(window)
    assert turns.person_with_turn(other)
    window._confirm_discard = lambda: True  # whatever the answer: the window closes
    window.close()
    assert turns.person_with_turn(other) is None


def test_the_bar_follows_the_language(window):
    agent(window)
    window.change_language("it")
    assert window.turn_bar.text.text() == "Un agente sta lavorando su questo progetto."
    assert window._take_button.text() == "Prendi il turno"
