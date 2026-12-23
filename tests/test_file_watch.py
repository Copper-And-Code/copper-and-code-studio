"""The project changed on disk while it is open, and the IDE was told not to follow: it notices, tells, and
loads nothing by itself. With following on see test_follow.py; the bar is the same when there are unsaved changes."""
import json
import os

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox, QTabWidget, QVBoxLayout, QWidget

from copper_and_code_studio.core.model import Project
from copper_and_code_studio.ui.main_window import MainWindow
from copper_and_code_studio.ui.notice_bar import NoticeBar


def outside(path, name):
    project = Project.load(path)
    project.projectName = name
    project.save(path)


def edit(window, name="mine"):
    window.document.execute("Edit", lambda project: setattr(project, "projectName", name))


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *args: pytest.fail(f"unexpected question: {args[2]}"))
    path = tmp_path / "game.json"
    Project().save(path)
    window = MainWindow()
    window.follow_action.setChecked(False)  # not triggered: the setting of the other tests stays
    qtbot.addWidget(window, before_close_func=lambda window: window.document.undo_stack.setClean())  # closing the test must not ask
    window.resize(1200, 800)
    window.show()
    assert window.open_project(path)
    return window


def shown(window):
    return window.notice_bar.isVisible()


def buttons(window):
    row = window.notice_bar._row
    return {row.itemAt(index).widget().text(): row.itemAt(index).widget() for index in range(row.count()) if row.itemAt(index).widget() and row.itemAt(index).widget().isVisible()}


def click(window, text):
    QTest.mouseClick(buttons(window)[text], Qt.LeftButton)


def test_a_change_is_told_and_loaded_only_when_asked(qtbot, window):
    path = window.document.path
    assert not shown(window)
    outside(path, "from the agent")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    assert window.notice_bar.text.text() == "game.json changed on disk."
    assert set(buttons(window)) == {"Load It", "Later"}
    assert window.document.project.projectName != "from the agent"
    click(window, "Load It")
    assert window.document.project.projectName == "from the agent" and not shown(window)
    outside(path, "again")  # the file was replaced: it must still be watched
    qtbot.waitUntil(lambda: shown(window), timeout=3000)


def test_many_writes_in_a_row_are_one_notice_and_do_not_put_it_off(qtbot, window):
    told = []
    window.file_watch.changed.connect(lambda: told.append(window.file_watch.state))
    for number in range(12):
        outside(window.document.path, f"n{number}")
        qtbot.wait(30)
        if number == 9:
            assert told  # while the writes go on, not only after the last
    qtbot.wait(300)
    assert len(told) < 12 and set(told) == {"changed"}
    click(window, "Load It")
    assert window.document.project.projectName == "n11"


def test_on_a_mac_a_change_is_noticed_without_the_signal_of_qt(qtbot, tmp_path, monkeypatch):
    from copper_and_code_studio.ui import file_watch
    from copper_and_code_studio.ui.document import ProjectDocument

    monkeypatch.setattr(file_watch, "IS_MACOS", True)
    monkeypatch.setattr(file_watch.ProjectFileWatch, "_watch", lambda self: None)
    path = tmp_path / "game.json"
    Project().save(path)
    document = ProjectDocument()
    document.open(path)
    watch = file_watch.ProjectFileWatch(document)
    outside(path, "from the agent")
    qtbot.waitUntil(lambda: watch.state == "changed", timeout=2000)
    path.unlink()
    qtbot.waitUntil(lambda: watch.state == "deleted", timeout=2000)


def test_unsaved_changes_are_never_lost(qtbot, window, monkeypatch, tmp_path):
    outside(window.document.path, "from the agent")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    edit(window)
    assert "unsaved changes" in window.notice_bar.text.text()
    assert set(buttons(window)) == {"Load It", "Save a copy…", "Later"}
    click(window, "Load It")
    assert window.document.project.projectName == "from the agent" and not window.document.modified and not shown(window)
    window.undo_action.trigger()  # nothing was asked, because nothing was lost
    assert window.document.project.projectName == "mine" and window.document.modified
    outside(window.document.path, "from the agent, again")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    copy = tmp_path / "game-copy.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(copy), ""))
    click(window, "Save a copy…")
    assert Project.load(copy).projectName == "mine" and window.document.path == copy and not shown(window)
    assert Project.load(tmp_path / "game.json").projectName == "from the agent, again"


def test_a_field_being_edited_when_load_is_clicked_is_not_lost(qtbot, window):
    """The bar says there is nothing unsaved; the click itself stores the text of the field."""
    window.document.execute("Add", lambda project: project.add_widget(project.pages[0], "label", name="title"))
    assert window.save_project()
    window.designers[window.document.project.pages[0].id][1].designer_scene.widget_items[window.document.project.find_widget("title").id].setSelected(True)
    qtbot.wait(50)
    outside(window.document.path, "from the agent")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    view, model = window.properties.view, window.properties.model
    texts = [index for index in model.match(model.index(0, 0), Qt.DisplayRole, "Text", -1, Qt.MatchExactly | Qt.MatchRecursive)]
    view.edit(texts[0].siblingAtColumn(1))
    field = next(child for child in view.viewport().findChildren(QLineEdit) if child.isVisible())
    field.setText("typed by hand")
    field.setFocus()
    click(window, "Load It")
    assert window.document.project.projectName == "from the agent"
    window.undo_action.trigger()
    assert window.document.project.find_widget("title").props["text"] == "typed by hand"


def test_later_is_silent_until_the_next_change_and_save_still_asks(qtbot, window, monkeypatch):
    outside(window.document.path, "one")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    click(window, "Later")
    window.file_watch.check()
    edit(window)
    assert not shown(window)
    asked = []
    monkeypatch.setattr(window, "_ask_external_change", lambda deleted=False: asked.append(deleted))
    assert not window.save_project() and asked == [False]
    outside(window.document.path, "two")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)


def test_deleted_and_created_again(qtbot, window):
    path = window.document.path
    saved = path.read_bytes()
    path.unlink()
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    assert "deleted or moved" in window.notice_bar.text.text() and set(buttons(window)) == {"Later"}
    path.write_bytes(saved)  # as it was: nothing more to say
    qtbot.waitUntil(lambda: not shown(window), timeout=3000)
    outside(path, "after")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    assert set(buttons(window)) == {"Load It", "Later"}


@pytest.mark.parametrize("content", ["{broken", "[]", '{"schemaVersion": 999}', '{"schemaVersion": 2, "pages": 3}', "\udcff"])
def test_a_file_that_cannot_be_opened_leaves_the_document_alone(qtbot, window, content):
    path, before = window.document.path, window.document.project.to_dict()
    path.write_bytes(content.encode("utf-8", "surrogateescape"))
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    assert "cannot be opened" in window.notice_bar.text.text() and set(buttons(window)) == {"Later"}
    assert window.document.project.to_dict() == before
    edit(window)
    assert set(buttons(window)) == {"Save a copy…", "Later"}


def test_the_ide_does_not_tell_its_own_writes(qtbot, window, monkeypatch, tmp_path):
    told = []
    window.file_watch.changed.connect(lambda: told.append(window.file_watch.state))
    edit(window)
    assert window.save_project()
    qtbot.wait(250)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(tmp_path / "other.json"), ""))
    assert window.save_project_as()
    qtbot.wait(250)
    outside(tmp_path / "game.json", "the old file")  # no longer the open one
    path = window.document.path
    path.write_bytes(path.read_bytes())  # the same content
    qtbot.wait(250)
    assert told == []
    window.document.new()
    path.unlink()
    qtbot.wait(250)
    assert told == [] and not shown(window)


def test_the_window_looks_when_it_comes_to_the_front(qtbot, window):
    """Folders that send no signal: here the watcher is made deaf."""
    window.file_watch._watcher.blockSignals(True)
    if window.file_watch._poll_timer:
        window.file_watch._poll_timer.stop()
    outside(window.document.path, "from the network")
    qtbot.wait(250)
    assert not shown(window)
    QApplication.instance().focusWindowChanged.emit(None)
    assert not shown(window)
    QApplication.instance().focusWindowChanged.emit(window.windowHandle())
    assert shown(window)


def test_while_the_simulator_runs_the_version_on_disk_waits(qtbot, window):
    outside(window.document.path, "from the agent")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    window.document.read_only = True
    window._running_changed(True)
    assert not buttons(window)["Load It"].isEnabled()
    window.document.read_only = False
    window._running_changed(False)
    assert buttons(window)["Load It"].isEnabled()


@pytest.mark.parametrize("language", ["en", "it"])
def test_the_bar_fits_a_small_window_in_both_languages(qtbot, window, language):
    window.change_language(language)
    try:
        window.resize(800, 600)
        qtbot.wait(50)
        size, bare = window.size(), window.tabs.width()
        outside(window.document.path, "from the agent")
        qtbot.waitUntil(lambda: shown(window), timeout=3000)
        edit(window)
        label = window.notice_bar.text
        assert ("modifiche non salvate" if language == "it" else "unsaved changes") in label.text()
        qtbot.wait(50)
        qtbot.waitUntil(lambda: label.height() >= label.heightForWidth(label.width()), timeout=3000)  # a slow computer needs longer
        assert window.size() == size and window.tabs.width() == bare
        for button in buttons(window).values():
            assert button.width() >= button.sizeHint().width()
            assert window.notice_bar.rect().contains(button.mapTo(window.notice_bar, QPoint(button.width() - 1, button.height() - 1)))
        window.change_language("en" if language == "it" else "it")  # told again in the new language
        assert ("unsaved changes" if language == "it" else "modifiche non salvate") in window.notice_bar.text.text()
    finally:
        window.change_language("en")


def test_a_notice_is_read_whole_at_every_width(qtbot):
    """The bar grows with the lines of its text, and by no more than that."""
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    bar = NoticeBar()
    bar.add_button("Load It", lambda: None)
    layout.addWidget(bar)
    layout.addWidget(QTabWidget(), 1)
    host.show()
    cut, tall = [], []
    for width in range(200, 1200, 20):
        bar.show_text("")
        host.resize(width, 500)
        bar.show_text("game.json changed on disk and the new version cannot be opened: " + "a reason of many words, " * 6)
        QApplication.processEvents()
        lines = bar.text.heightForWidth(bar.text.width())
        cut += [width] * (bar.text.height() < lines)
        tall += [width] * (bar.height() > lines + 2 * bar._buttons.sizeHint().height())
    assert not cut and not tall


def test_a_project_file_read_while_it_is_written_by_hand(qtbot, window):
    """An editor that writes in place: half a file, then the whole."""
    path = window.document.path
    data = json.loads(path.read_text(encoding="utf-8"))
    data["projectName"] = "by hand"
    text = json.dumps(data)
    with path.open("w", encoding="utf-8") as stream:
        stream.write(text[:50])
        stream.flush()
        os.fsync(stream.fileno())
        qtbot.wait(250)
        assert "cannot be opened" in window.notice_bar.text.text()
        stream.write(text[50:])
    qtbot.waitUntil(lambda: "Load It" in buttons(window), timeout=3000)


# ---- What the person is doing when the file changes is not disturbed ----

@pytest.fixture
def with_label(qtbot, window):
    window.document.execute("Add", lambda project: project.add_widget(project.pages[0], "label", {"x": 100, "y": 100, "width": 160, "height": 60}, name="title"))
    assert window.save_project()
    qtbot.wait(150)
    return window


def label_item(window):
    return window._active_designer().designer_scene.widget_items[window.document.project.find_widget("title").id]


def test_a_drag_goes_on_and_the_bar_comes_after_it(qtbot, with_label):
    window = with_label
    view, item = window._active_designer(), label_item(window)
    port, start, scale = view.viewport(), view.mapFromScene(item.sceneBoundingRect().center()), view.transform().m11()
    QTest.mousePress(port, Qt.LeftButton, pos=start)
    QTest.mouseMove(port, start + QPoint(20, 20))
    qtbot.wait(20)
    outside(window.document.path, "from the agent")
    qtbot.wait(400)
    assert window.file_watch.state == "changed" and not shown(window)  # the bar would move the page under the mouse
    assert label_item(window) is item
    QTest.mouseMove(port, start + QPoint(40, 40))
    QTest.mouseRelease(port, Qt.LeftButton, pos=start + QPoint(40, 40))
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    props = window.document.project.find_widget("title").props
    assert abs(props["x"] - 100 - 40 / scale) <= 2 and abs(props["y"] - 100 - 40 / scale) <= 2
    assert "unsaved changes" in window.notice_bar.text.text()


def test_an_open_field_the_code_and_the_selection_stay_as_they_are(qtbot, with_label):
    window = with_label
    label_item(window).setSelected(True)
    qtbot.wait(50)
    view, model = window.properties.view, window.properties.model
    text = model.match(model.index(0, 0), Qt.DisplayRole, "Text", 1, Qt.MatchExactly | Qt.MatchRecursive)[0]
    view.edit(text.siblingAtColumn(1))
    field = next(child for child in view.viewport().findChildren(QLineEdit) if child.isVisible())
    field.setText("half a wo")
    editor = window.code_panel.editor
    editor.setPlainText("first = 1\nsecond = 2\n")
    cursor = editor.textCursor()
    cursor.setPosition(12)
    editor.setTextCursor(cursor)
    outside(window.document.path, "from the agent")
    qtbot.waitUntil(lambda: shown(window), timeout=3000)
    assert field.isVisible() and field.text() == "half a wo"
    assert window._active_designer().designer_scene.selected_names() == ["title"] and window.properties.names == ["title"]
    assert editor.textCursor().position() == 12


def test_a_dialog_and_a_menu_stay_open(qtbot, with_label, monkeypatch):
    window = with_label
    seen = []

    def ask(*args, **options):
        outside(window.document.path, "from the agent")
        qtbot.waitUntil(lambda: shown(window), timeout=3000)
        seen.append(window.document.project.projectName)
        return "renamed", True

    monkeypatch.setattr("copper_and_code_studio.ui.main_tree.QInputDialog.getText", ask)
    window.rename_page()
    assert seen and seen[0] != "from the agent"
    assert window._active_designer().designer_scene.page.name == "renamed"
    assert "unsaved changes" in window.notice_bar.text.text()
    menu = window.view_menu
    menu.popup(window.mapToGlobal(QPoint(50, 50)))
    outside(window.document.path, "again")
    qtbot.wait(300)
    assert menu.isVisible() and window.file_watch.state == "changed"
    menu.close()
