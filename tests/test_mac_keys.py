"""The keys of a Mac: there Qt calls ControlModifier the Command key, and MetaModifier the Control key.

The tests say they are on a Mac, or are not, and run on every system."""
import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QGuiApplication, QKeyEvent
from PySide6.QtWidgets import QApplication

from copper_and_code_studio.ui import keys
from copper_and_code_studio.ui.terminal import TerminalView, key_bytes

COMMAND, CONTROL, OPTION = Qt.ControlModifier, Qt.MetaModifier, Qt.AltModifier


@pytest.fixture
def mac(monkeypatch):
    monkeypatch.setattr(keys, "IS_MACOS", True)


@pytest.fixture
def terminal(qtbot):
    view = TerminalView()
    qtbot.addWidget(view)
    view.input_enabled = True
    view.sent = []
    view.typed.connect(view.sent.append)
    view.show()
    return view


def press(view, key, modifiers, text=""):
    """As the system does: first it asks whether the key is wanted, or belongs to a menu."""
    override = QKeyEvent(QEvent.ShortcutOverride, key, modifiers, text)
    override.ignore()
    QApplication.sendEvent(view, override)
    if override.isAccepted():
        QApplication.sendEvent(view, QKeyEvent(QEvent.KeyPress, key, modifiers, text))
    return override.isAccepted()


def test_control_c_stops_the_program_and_command_c_copies(mac, terminal):
    terminal.feed("first line")
    terminal.select_all()
    QGuiApplication.clipboard().setText("before")
    assert press(terminal, Qt.Key_C, COMMAND, "c") and terminal.sent == []
    assert QGuiApplication.clipboard().text().startswith("first line")
    assert press(terminal, Qt.Key_C, CONTROL, "\x03") and terminal.sent == [b"\x03"]


def test_command_v_pastes_and_command_a_selects(mac, terminal):
    QGuiApplication.clipboard().setText("print(1)\n")
    assert press(terminal, Qt.Key_V, COMMAND, "v") and terminal.sent == [b"print(1)\r"]
    terminal.feed("hello")
    assert press(terminal, Qt.Key_A, COMMAND, "a") and terminal.selected_text().startswith("hello")
    assert terminal.sent == [b"print(1)\r"]


@pytest.mark.parametrize("key", [Qt.Key_S, Qt.Key_Q, Qt.Key_Z, Qt.Key_BracketRight, Qt.Key_Left])
def test_the_other_command_keys_are_left_to_the_menus(mac, terminal, key):
    assert not press(terminal, key, COMMAND, "") and terminal.sent == []


def test_a_program_that_ended_still_lets_its_text_be_copied(mac, terminal):
    terminal.feed("the result")
    terminal.input_enabled = False
    terminal.select_all()
    assert press(terminal, Qt.Key_C, COMMAND, "c")
    assert QGuiApplication.clipboard().text().startswith("the result")
    assert not press(terminal, Qt.Key_C, CONTROL, "\x03") and terminal.sent == []


@pytest.mark.parametrize("char", ["[", "]", "{", "}", "@", "#", "~"])
def test_option_writes_the_characters_of_the_keyboard(mac, char):
    assert key_bytes(Qt.Key_unknown, OPTION, char) == char.encode()


def test_elsewhere_the_keys_are_as_before(monkeypatch, terminal):
    monkeypatch.setattr(keys, "IS_MACOS", False)
    assert key_bytes(Qt.Key_C, Qt.ControlModifier, "\x03") == b"\x03"
    assert key_bytes(Qt.Key_X, Qt.AltModifier, "x") == b"\x1bx"
    assert keys.shortcut_text("Ctrl+wheel") == "Ctrl+wheel"
    terminal.feed("text")
    terminal.select_all()
    QGuiApplication.clipboard().setText("before")
    press(terminal, Qt.Key_C, Qt.ControlModifier | Qt.ShiftModifier, "\x03")
    assert QGuiApplication.clipboard().text().startswith("text") and terminal.sent == []
    press(terminal, Qt.Key_C, Qt.ControlModifier, "\x03")
    assert terminal.sent == [b"\x03"]


def test_the_suggestions_come_with_control_and_space(mac, qtbot):
    from copper_and_code_studio.ui.code.editor import CodeEditor

    editor = CodeEditor()
    qtbot.addWidget(editor)
    asked = []
    editor.update_completion = lambda forced=False: asked.append(forced)
    qtbot.keyClick(editor, Qt.Key_Space, CONTROL)
    assert asked == [True] and editor.toPlainText() == ""


@pytest.mark.parametrize("on_a_mac", [True, False])
def test_backspace_deletes_a_widget_only_on_a_mac(qtbot, monkeypatch, on_a_mac):
    from copper_and_code_studio.ui.designer.scene import DesignerView
    from copper_and_code_studio.ui.document import ProjectDocument

    monkeypatch.setattr(keys, "IS_MACOS", on_a_mac)
    document = ProjectDocument()
    view = DesignerView(document)
    qtbot.addWidget(view)
    view.designer_scene.add_widget("label", QPointF(30, 40))
    view.designer_scene.select_all()
    qtbot.keyClick(view, Qt.Key_Backspace)
    assert bool(document.project.widgets) is not on_a_mac
    qtbot.keyClick(view, Qt.Key_Delete)
    assert not document.project.widgets


def test_the_text_size_names_command_on_a_mac(mac):
    assert keys.shortcut_text("Ctrl+wheel in an editor") == "⌘+wheel in an editor"
