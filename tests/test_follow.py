"""The IDE follows the changes made outside: an undo step each, nothing of the person's lost, the hand not interrupted."""
import copy

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QMessageBox

from copper_and_code_studio import mcp_server
from copper_and_code_studio.core.model import Project, file_revision
from copper_and_code_studio.ui import document as document_module
from copper_and_code_studio.ui.document import ProjectDocument
from copper_and_code_studio.ui.main_window import MainWindow

CODE = "".join(f"line{number} = {number}\n" for number in range(200))


def outside(path, change):
    project = Project.load(path)
    change(project)
    project.save(path)


def named(name):
    return lambda project: setattr(project, "projectName", name)


@pytest.fixture
def path(tmp_path):
    path = tmp_path / "game.json"
    project = Project()
    project.add_widget(project.pages[0], "button", {"x": 100, "y": 100, "width": 120, "height": 60}, name="go")
    project.add_widget(project.pages[0], "label", {"x": 100, "y": 200}, name="title")
    project.ensure_handler("go", "CLICKED")
    project.code.handlers["go_clicked"].body = CODE
    project.save(path)
    return path


@pytest.fixture
def window(qtbot, path, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: pytest.fail(f"unexpected question: {args[2]}"))
    window = MainWindow()
    qtbot.addWidget(window, before_close_func=lambda window: window.document.undo_stack.setClean())
    window.resize(1200, 800)
    window.show()
    assert window.open_project(path)
    return window


def follows(qtbot, window):
    qtbot.waitUntil(lambda: window.document.disk_revision == file_revision(window.document.path), timeout=3000)
    assert window.document.project.to_dict() == Project.load(window.document.path).to_dict()


def shows(qtbot, window):
    """follows, and what changed is on the screen too."""
    follows(qtbot, window)
    qtbot.waitUntil(lambda: not window._reveal_timer.isActive(), timeout=3000)


def item(window, name="go"):
    return window._active_designer().designer_scene.widget_items[window.document.project.find_widget(name).id]


# ---- The document ----

@pytest.fixture
def document(path, monkeypatch):
    monkeypatch.setattr(document_module, "JOIN_SECONDS", -1)
    document = ProjectDocument()
    document.open(path)
    return document


def test_each_version_is_a_step_and_undo_and_redo_give_it_exactly(document, path):
    states = [document.project.to_dict()]
    for number in range(6):
        outside(path, lambda project: project.add_widget(project.pages[0], "label", {"x": number}))
        assert document.apply_external() and not document.modified
        states.append(copy.deepcopy(document.project.to_dict()))
    assert document.undo_stack.count() == 6 and not document.apply_external(), "nothing new"
    for state in reversed(states[:-1]):
        document.undo_stack.undo()
        assert document.project.to_dict() == state and document.modified
    for state in states[1:]:
        document.undo_stack.redo()
        assert document.project.to_dict() == state
    assert not document.modified


def test_undo_then_save_is_no_conflict_and_the_agent_must_read_again(document, path, monkeypatch):
    monkeypatch.setattr(mcp_server, "is_enabled", lambda: True)
    before = document.project.to_dict()
    outside(path, named("agent"))
    document.apply_external()
    revision = file_revision(path)
    document.undo_stack.undo()
    document.save()
    assert Project.load(path).to_dict() == before
    late = mcp_server._call_tool({"name": "add_page", "arguments": {"project": str(path), "name": "late", "expected_revision": revision}})
    assert late["structuredContent"]["error"] == "revision_conflict"


def test_writes_close_together_are_one_step(document, path, monkeypatch):
    monkeypatch.setattr(document_module, "JOIN_SECONDS", 60)
    for name in ("one", "two", "three"):
        outside(path, named(name))
        document.apply_external()
    assert document.undo_stack.count() == 1 and document.project.projectName == "three" and not document.modified
    document.undo_stack.undo()
    assert document.project.projectName not in ("one", "two", "three")
    document.undo_stack.redo()
    assert document.project.projectName == "three" and not document.modified
    document.execute("Edit", named("mine"))
    document.save()
    outside(path, named("four"))
    document.apply_external()
    assert document.undo_stack.count() == 3, "not joined over a change of the person"


def test_unsaved_changes_come_back_with_undo(document, path):
    document.execute("Edit", named("mine"))
    outside(path, named("agent"))
    seen = []
    document.modified_changed.connect(seen.append)
    assert document.apply_external() and document.project.projectName == "agent" and seen == [True]
    document.undo_stack.undo()
    assert document.project.projectName == "mine" and document.modified


def test_a_version_that_cannot_be_read_changes_nothing(document, path):
    before = document.project.to_dict()
    path.write_text("{broken")
    with pytest.raises(ValueError):
        document.apply_external()
    assert document.project.to_dict() == before and document.undo_stack.count() == 0 and not document.modified


def test_nobody_hears_of_unsaved_changes_that_never_were(document, path):
    seen = []
    document.modified_changed.connect(seen.append)
    outside(path, named("agent"))
    document.apply_external()
    assert seen == []


def test_the_images_are_not_copied_in_every_step(document, path):
    outside(path, lambda project: project.assets.setdefault("images", []).append({"name": "big", "data": "x" * 100000}) if isinstance(project.assets.get("images", []), list) else project.assets["images"].update(big="x" * 100000))
    document.apply_external()
    outside(path, named("agent"))
    document.apply_external()
    first, second = (document.undo_stack.command(index).after["assets"]["images"] for index in range(2))
    big = lambda images: images[-1]["data"] if isinstance(images, list) else images["big"]
    assert big(first) is big(second)


# ---- The window ----

def test_a_change_is_shown_by_itself_and_undo_goes_back(qtbot, window, path):
    before = window.document.project.to_dict()
    outside(path, lambda project: project.add_widget(project.pages[0], "slider", {"x": 5, "y": 5}, name="from_agent"))
    follows(qtbot, window)
    assert item(window, "from_agent") and not window.notice_bar.isVisible() and not window.document.modified
    assert window.undo_action.isEnabled() and window.undo_action.text() == "Undo Change Outside the IDE"
    window.undo_action.trigger()
    assert window.document.project.to_dict() == before and window.document.modified
    qtbot.wait(250)
    assert window.document.project.to_dict() == before, "not followed again"
    assert window.save_project()


def test_the_setting_turns_it_off(qtbot, window, path):
    window.follow_action.trigger()
    try:
        assert window.settings.value("files/followOutside", True, bool) is False
        outside(path, named("agent"))
        qtbot.waitUntil(window.notice_bar.isVisible, timeout=3000)
        assert window.document.project.projectName != "agent"
    finally:
        window.follow_action.trigger()
    follows(qtbot, window)
    assert not window.notice_bar.isVisible()


def test_with_unsaved_changes_the_bar_and_after_undoing_them_the_new_version(qtbot, window, path):
    window.document.execute("Edit", named("mine"))
    outside(path, named("agent"))
    qtbot.waitUntil(window.notice_bar.isVisible, timeout=3000)
    assert window.document.project.projectName == "mine"
    window.undo_action.trigger()
    follows(qtbot, window)
    assert not window.notice_bar.isVisible()


def test_a_drag_ends_first_and_is_not_lost(qtbot, window, path):
    view = window._active_designer()
    grabbed = item(window)
    start = view.mapFromScene(grabbed.sceneBoundingRect().center())
    QTest.mousePress(view.viewport(), Qt.LeftButton, pos=start)
    QTest.mouseMove(view.viewport(), start + QPoint(10, 10))
    outside(path, named("agent"))
    qtbot.wait(400)
    assert item(window) is grabbed and window.document.project.projectName != "agent"
    QTest.mouseMove(view.viewport(), start + QPoint(30, 30))
    QTest.mouseRelease(view.viewport(), Qt.LeftButton, pos=start + QPoint(30, 30))
    qtbot.waitUntil(window.notice_bar.isVisible, timeout=3000)
    assert window.document.project.find_widget("go").props["x"] > 100 and window.document.modified


def test_a_click_that_changes_nothing_only_puts_it_off(qtbot, window, path):
    view = window._active_designer()
    start = view.mapFromScene(item(window).sceneBoundingRect().center())
    QTest.mousePress(view.viewport(), Qt.LeftButton, pos=start)
    outside(path, named("one"))
    qtbot.wait(250)
    outside(path, named("two"))
    qtbot.wait(250)
    assert window.document.undo_stack.count() == 0
    QTest.mouseRelease(view.viewport(), Qt.LeftButton, pos=start)
    follows(qtbot, window)
    assert window.document.project.projectName == "two" and window.document.undo_stack.count() == 1


def test_a_value_being_typed_and_a_menu_make_it_wait(qtbot, window, path, monkeypatch):
    typing = [True]
    monkeypatch.setattr(window.turn, "_hand_busy", lambda: typing[0])
    outside(path, named("agent"))
    qtbot.wait(400)
    assert window.document.project.projectName != "agent"
    window.view_menu.popup(window.mapToGlobal(QPoint(50, 50)))
    typing[0] = False
    qtbot.wait(300)
    assert window.view_menu.isVisible() and window.document.project.projectName != "agent"
    window.view_menu.close()
    follows(qtbot, window)


def test_while_the_simulator_runs_it_waits_and_comes_after_stop(qtbot, window, path):
    window.document.read_only = True
    window._running_changed(True)
    outside(path, named("agent"))
    qtbot.waitUntil(window.notice_bar.isVisible, timeout=3000)
    assert window.document.project.projectName != "agent"
    window.document.read_only = False
    window._running_changed(False)
    follows(qtbot, window)


def test_saving_or_starting_right_after_a_write_asks_nothing(window, path, monkeypatch):
    monkeypatch.setattr(window, "_ask_external_change", lambda deleted=False: pytest.fail("asked"))
    outside(path, named("agent"))
    assert window.save_project()
    assert window.document.project.projectName == "agent" == Project.load(path).projectName


def test_a_file_that_cannot_be_read_for_an_instant_is_tried_again(qtbot, window, path, monkeypatch):
    real, failed = window.document.apply_external, []

    def apply():
        if not failed:
            failed.append(True)
            raise PermissionError("in use")
        return real()

    monkeypatch.setattr(window.document, "apply_external", apply)
    outside(path, named("agent"))
    follows(qtbot, window)
    assert failed


def test_the_selection_follows_a_rename_and_leaves_what_was_removed(qtbot, window, path):
    item(window).setSelected(True)
    qtbot.waitUntil(lambda: window.properties.names == ["go"])
    outside(path, lambda project: project.rename_widget("go", "start"))
    follows(qtbot, window)
    scene = window._active_designer().designer_scene
    assert scene.selected_names() == ["start"] == window.properties.names
    outside(path, lambda project: project.remove_widget("start"))
    follows(qtbot, window)
    assert scene.selected_names() == [] == window.properties.names


def open_code(window):
    panel = window.code_panel
    window.open_handler("go")
    editor = panel.editor
    cursor = editor.textCursor()
    cursor.setPosition(CODE.index("line120"))
    editor.setTextCursor(cursor)
    editor.verticalScrollBar().setValue(110)
    assert panel.current == ("handler", "go_clicked") and editor.verticalScrollBar().value() == 110
    return panel, editor


def test_the_code_stays_where_it_is(qtbot, window, path):
    panel, editor = open_code(window)
    outside(path, lambda project: project.add_widget(project.pages[0], "label", {"x": 1}))
    follows(qtbot, window)
    assert editor.textCursor().block().text() == "line120 = 120" and editor.verticalScrollBar().value() == 110
    outside(path, lambda project: setattr(project.code.handlers["go_clicked"], "body", "# new\n# lines\n" + CODE + "# end\n"))
    follows(qtbot, window)
    assert editor.toPlainText().startswith("# new")
    assert editor.textCursor().block().text() == "line120 = 120" and editor.verticalScrollBar().value() == 112


def test_the_code_follows_a_renamed_widget_and_a_deleted_handler(qtbot, window, path):
    panel, editor = open_code(window)
    outside(path, lambda project: project.rename_widget("go", "start"))
    follows(qtbot, window)
    assert panel.current == ("handler", "start_clicked") and editor.textCursor().block().text() == "line120 = 120"
    outside(path, lambda project: (project.find_widget("start").events.clear(), project.code.handlers.pop("start_clicked")))
    follows(qtbot, window)
    assert panel.current == ("handler", "start_clicked") and editor.toPlainText() == ""
    window.turn.take()
    editor.insertPlainText("again = 1")
    assert window.document.project.code.handlers["start_clicked"].body == "again = 1"
    outside(path, lambda project: project.remove_widget("start"))
    window.load_external()
    assert panel.current[0] != "handler" or panel.current[1] in window.document.project.code.handlers


def test_a_board_does_not_move_by_itself(qtbot, window, path, monkeypatch):
    sent = []
    monkeypatch.setattr(window, "_device_task", lambda operation, completed: sent.append(operation))
    monkeypatch.setattr("copper_and_code_studio.gen.live.upload_key", lambda project: "same")
    window._live_timer.setInterval(10)
    window.live_action.setChecked(True)
    window.device_app_active, window._live_upload_key, window._live_design_key = True, "same", "older"
    window.document.execute("Edit", lambda project: project.find_widget("go").props.update(x=1))
    qtbot.waitUntil(lambda: bool(sent), timeout=2000)  # Live works for the person
    window.save_project()
    sent.clear()
    outside(path, lambda project: project.find_widget("go").props.update(x=50))
    follows(qtbot, window)
    qtbot.wait(100)
    assert "press F5" in window.statusBar().currentMessage()
    window.tabs.setCurrentIndex(1)
    window.document.execute("Edit", lambda project: project.find_widget("go").props.update(x=2))
    window.undo_action.trigger()
    qtbot.wait(100)
    assert sent == []
    window._live_outside = window.document.outside_changes  # as after an upload
    window.document.execute("Edit", lambda project: project.find_widget("go").props.update(x=3))
    qtbot.waitUntil(lambda: bool(sent), timeout=2000)
    window.device_app_active = False


def test_a_page_added_and_the_shown_one_removed(qtbot, window, path):
    outside(path, lambda project: project.pages.append(project.new_page("second")))
    follows(qtbot, window)
    assert window.tabs.tabText(1) == "second"
    window.tabs.setCurrentIndex(1)
    outside(path, lambda project: project.remove_page(project.pages[1]))
    follows(qtbot, window)
    assert len(window.designers) == 1 and window.tabs.currentWidget() is not None


# ---- What changed ----

def pixels(window, name="go"):
    """The colours of the border of a widget as the canvas shows it."""
    view = window._active_designer()
    corner = view.mapFromScene(item(window, name).sceneBoundingRect().topLeft())
    image = view.viewport().grab().toImage()
    return {image.pixelColor(corner.x() + dx, corner.y() + dy).name() for dx in range(-7, 3) for dy in range(-7, 3)}


def test_a_border_on_what_changed_that_goes_away(qtbot, window, path):
    from copper_and_code_studio.ui.designer import scene as scene_module

    def change(project):
        project.find_widget("title").props["text"] = "new"
        project.add_widget(project.pages[0], "button", {"x": 300, "y": 300, "width": 100, "height": 50}, name="more")

    outside(path, change)
    shows(qtbot, window)
    scene = window._active_designer().designer_scene
    project = window.document.project
    assert {key: tint for key, (tint, _since) in scene._marks.items()} == {project.find_widget("title").id: scene_module.CHANGED_COLOR, project.find_widget("more").id: scene_module.ADDED_COLOR}
    assert scene_module.ADDED_COLOR.lower() in pixels(window, "more") and scene_module.CHANGED_COLOR.lower() in pixels(window, "title")
    qtbot.waitUntil(lambda: not scene._marks, timeout=4000)
    assert not scene._marks_timer.isActive()
    assert scene_module.ADDED_COLOR.lower() not in pixels(window, "more")


def test_one_border_for_a_group_and_for_many(qtbot, window, path):
    from copper_and_code_studio.ui.designer import scene as scene_module

    ids = {}

    def group(project):
        page = project.pages[0]
        box = {"x": 300, "y": 250, "width": 200, "height": 150}
        ids["panel"] = project.add_widget(page, "panel", dict(box), name="box").id
        project.add_widget(page, "panel", dict(box), name="twin")  # the same place: one border, not none
        project.add_widget(page, "label", {"x": 320, "y": 270, "width": 80, "height": 30}, name="inside")
        ids["apart"] = project.add_widget(page, "button", {"x": 10, "y": 10, "width": 60, "height": 30}, name="apart").id
        project.find_widget("go").props["x"] = 110

    outside(path, group)
    shows(qtbot, window)
    scene, project = window._active_designer().designer_scene, window.document.project
    yellow, orange = scene_module.ADDED_COLOR, scene_module.CHANGED_COLOR
    assert {key: tint for key, (tint, _since) in scene._marks.items()} == {ids["panel"]: yellow, ids["apart"]: yellow, project.find_widget("go").id: orange}
    qtbot.waitUntil(lambda: not scene._marks, timeout=4000)

    def many(project):
        for number in range(9):
            project.add_widget(project.pages[0], "button", {"x": number * 42, "y": 420, "width": 40, "height": 30}, name=f"key{number}")

    outside(path, many)
    shows(qtbot, window)
    assert {key: tint for key, (tint, _since) in scene._marks.items()} == {scene_module.WHOLE_PAGE: yellow}
    assert not window._active_designer().grab().isNull()


def test_with_less_motion_the_border_does_not_fade(qtbot, window, path, monkeypatch):
    from copper_and_code_studio.ui.designer import scene as scene_module

    assert scene_module.less_motion() in (True, False)
    monkeypatch.setattr(scene_module, "less_motion", lambda: True)
    monkeypatch.setattr(scene_module, "MARK_SECONDS", 1.2)
    outside(path, lambda project: project.find_widget("go").props.update(x=120))
    shows(qtbot, window)
    qtbot.wait(700)
    assert scene_module.CHANGED_COLOR.lower() in pixels(window)
    qtbot.waitUntil(lambda: not window._active_designer().designer_scene._marks, timeout=3000)
    assert scene_module.CHANGED_COLOR.lower() not in pixels(window)


def test_the_page_its_picture_and_the_borders_come_together(qtbot, window, path, monkeypatch):
    """Nothing flashes: no border on the old picture, no page shown before its picture."""
    from copper_and_code_studio.ui.designer import scene as scene_module

    seen, real_mark, first = [], scene_module.DesignerScene.mark, window.tabs.currentWidget()
    qtbot.waitUntil(lambda: first.designer_scene.preview_image is not None and not window.preview_renderer.waiting, timeout=5000)
    monkeypatch.setattr(scene_module.DesignerScene, "mark", lambda scene, *keys: (seen.append((scene.page.name, scene.preview_image, window.preview_renderer.waiting)), real_mark(scene, *keys)))
    old = first.designer_scene.preview_image
    outside(path, lambda project: project.find_widget("go").props.update(x=250, bgColor="#FF0000"))
    qtbot.waitUntil(lambda: bool(seen), timeout=4000)
    assert seen[0][1] is not None and seen[0][1] != old and seen[0][2] is False

    def new_page(project):
        project.pages.append(project.new_page("second"))
        project.add_widget(project.pages[1], "button", name="there")

    window.follow_page_action.trigger()
    shown = []
    window.tabs.currentChanged.connect(lambda _index: shown.append(window.tabs.currentWidget().designer_scene.preview_image))
    try:
        outside(path, new_page)
        qtbot.waitUntil(lambda: len(seen) == 2, timeout=4000)
    finally:
        window.follow_page_action.trigger()
    assert seen[1][0] == "second" and window._active_designer().designer_scene.page.name == "second"
    assert len(shown) == 1 and shown[0] is not None


def test_without_a_picture_the_change_is_shown_all_the_same(qtbot, window, path, monkeypatch):
    window._reveal_timer.setInterval(200)
    monkeypatch.setattr(window.preview_renderer, "request", lambda *args, **options: True)  # it never comes
    outside(path, lambda project: project.find_widget("go").props.update(x=130))
    follows(qtbot, window)
    scene = window._active_designer().designer_scene
    qtbot.waitUntil(lambda: bool(scene._marks), timeout=2000)
    window.preview_action.setChecked(False)
    outside(path, lambda project: project.find_widget("title").props.update(x=130))
    follows(qtbot, window)
    assert window.document.project.find_widget("title").id in scene._marks


def test_the_page_does_not_change_if_the_person_went_elsewhere(qtbot, window, path):
    outside(path, lambda project: project.pages.append(project.new_page("second")))
    shows(qtbot, window)
    window.follow_page_action.trigger()
    try:
        outside(path, lambda project: project.add_widget(project.pages[1], "label", name="there"))
        qtbot.waitUntil(lambda: window._reveal_page == window.document.project.pages[1].id, timeout=3000)
        window.tabs.setCurrentWidget(window.tabs.widget(window.tabs.count() - 1))
        chosen = window.tabs.currentWidget()
        qtbot.waitUntil(lambda: window._reveal_page is None, timeout=3000)
        assert window.tabs.currentWidget() is chosen
    finally:
        window.follow_page_action.trigger()


def test_one_line_in_the_output_and_nothing_for_the_person_s_own_changes(qtbot, window, path):
    window.document.execute("Edit", named("mine"))
    window.save_project()
    qtbot.wait(150)
    assert "Changed outside" not in window.output.toPlainText()
    outside(path, lambda project: project.find_widget("go").props.update(x=120, text="Go"))
    follows(qtbot, window)
    assert window.output.toPlainText().count("Changed outside: go (x, text) on ") == 1
    window.undo_action.trigger()
    assert window.output.toPlainText().count("Changed outside") == 1 and not [mark for mark in window._active_designer().designer_scene._marks if mark not in {window.document.project.find_widget("go").id}]


def test_the_page_changed_comes_to_the_front_only_when_asked(qtbot, window, path):
    outside(path, lambda project: project.pages.append(project.new_page("second")))
    shows(qtbot, window)
    first = window.tabs.currentWidget()
    outside(path, lambda project: project.add_widget(project.pages[1], "label", name="there"))
    shows(qtbot, window)
    assert window.tabs.currentWidget() is first and not window.follow_page_action.isChecked()
    window.follow_page_action.trigger()
    try:
        outside(path, lambda project: project.find_widget("there").props.update(x=77))
        shows(qtbot, window)
        assert window._active_designer().designer_scene.page.name == "second"
        window.tabs.setCurrentWidget(first)
        outside(path, lambda project: setattr(project.code, "module", "a = 1\n"))
        shows(qtbot, window)
        assert window.tabs.currentWidget() is first, "no page changed"
        outside(path, lambda project: project.remove_page(project.pages[1]))
        shows(qtbot, window)
    finally:
        window.follow_page_action.trigger()
