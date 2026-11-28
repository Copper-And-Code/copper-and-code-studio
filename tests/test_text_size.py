"""Settings → Text Size: the size of the code and of the interface, kept and applied at once."""
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLabel

from copper_and_code_studio.ui import fonts
from copper_and_code_studio.ui.app_settings import app_settings
from copper_and_code_studio.ui.code.editor import CodeEditor
from copper_and_code_studio.ui.terminal import TerminalView
from copper_and_code_studio.ui.text_size import TextSizeDialog


def current(qtbot):
    return fonts.install(QApplication.instance())


def test_the_defaults_are_the_sizes_of_before(qtbot):
    sizes = current(qtbot)
    assert sizes.code_size() == 10 and sizes.interface_percent() == 100
    assert fonts.code_font().pointSize() == 10
    assert fonts.code_font().families() == ["Cascadia Mono", "Consolas", "Monospace"]


def test_sizes_are_kept_clamped_and_read_again(qtbot):
    sizes = current(qtbot)
    sizes.set_sizes(code=14, interface=120)
    assert int(app_settings().value(fonts.CODE_KEY)) == 14
    assert int(app_settings().value(fonts.INTERFACE_KEY)) == 120
    sizes.set_sizes(code=99, interface=10)
    assert sizes.code_size() == fonts.CODE_MAX and sizes.interface_percent() == fonts.INTERFACE_MIN
    app_settings().setValue(fonts.CODE_KEY, "not a number")
    assert fonts._clamp(app_settings().value(fonts.CODE_KEY), fonts.CODE_MIN, fonts.CODE_MAX, fonts.CODE_DEFAULT) == fonts.CODE_DEFAULT


def test_the_interface_size_is_kept_for_the_next_start(qtbot):
    sizes = current(qtbot)
    font = QApplication.instance().font().pointSizeF()
    system = sizes.interface_font(100).pointSizeF()
    assert abs(sizes.interface_font(150).pointSizeF() - system * 1.5) < 0.01
    sizes.set_sizes(interface=150)
    assert sizes.restart_needed() and int(app_settings().value(fonts.INTERFACE_KEY)) == 150
    assert QApplication.instance().font().pointSizeF() == font      # not now: at the next start
    sizes.set_sizes(interface=100)
    assert not sizes.restart_needed()


def test_at_start_the_application_takes_the_interface_size(qtbot):
    from PySide6.QtCore import QCoreApplication

    sizes = current(qtbot)
    system = sizes.interface_font(100).pointSizeF()
    app_settings().setValue(fonts.INTERFACE_KEY, 120)
    fresh = fonts.Fonts(QCoreApplication.instance())       # what install() makes at the next start
    try:
        assert fresh.interface_percent() == 120 and not fresh.restart_needed()
        assert abs(QApplication.instance().font().pointSizeF() - system * 1.2) < 0.01
    finally:
        QApplication.instance().setFont(sizes.interface_font(100))
        fresh.setParent(None)
        fresh.deleteLater()
        app_settings().setValue(fonts.INTERFACE_KEY, 100)


def test_editors_and_terminals_follow_the_code_size_at_once(qtbot):
    editor, terminal = CodeEditor(), TerminalView()
    qtbot.addWidget(editor)
    qtbot.addWidget(terminal)
    cell = terminal.cell_h
    margin = editor.line_number_width()
    current(qtbot).set_sizes(code=18)
    assert editor.font().pointSize() == 18 and terminal.font().pointSize() == 18
    assert editor.viewport().font().pointSize() == 18 and editor.line_area.font().pointSize() == 18
    assert editor.tabStopDistance() == 4 * editor.fontMetrics().horizontalAdvance(" ")
    assert editor.line_number_width() > margin
    assert terminal.cell_h > cell                    # the terminal measured its cells again


def test_ctrl_wheel_in_an_editor_changes_the_code_size(qtbot):
    editor = CodeEditor()
    qtbot.addWidget(editor)

    def wheel(steps, modifiers):
        event = QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(), QPoint(0, 120 * steps), Qt.NoButton, modifiers, Qt.NoScrollPhase, False)
        QApplication.sendEvent(editor.viewport(), event)

    wheel(2, Qt.ControlModifier)
    assert current(qtbot).code_size() == 12 and editor.font().pointSize() == 12
    wheel(-1, Qt.ControlModifier)
    assert current(qtbot).code_size() == 11
    wheel(1, Qt.NoModifier)                         # a plain wheel scrolls
    assert current(qtbot).code_size() == 11


def test_the_dialog_applies_restores_the_defaults_and_cancels(qtbot):
    current(qtbot).set_sizes(code=16, interface=110)
    dialog = TextSizeDialog()
    qtbot.addWidget(dialog)
    assert (dialog.code.value(), dialog.interface.value()) == (16, 110)
    dialog.code.setValue(20)
    dialog.reject()
    assert current(qtbot).code_size() == 16
    current(qtbot).set_sizes(interface=100)
    dialog = TextSizeDialog()
    qtbot.addWidget(dialog)
    dialog.buttons.button(QDialogButtonBox.RestoreDefaults).click()
    assert (dialog.code.value(), dialog.interface.value()) == (10, 100)
    dialog.code.setValue(13)
    dialog.show()
    assert dialog.restart.isHidden()                 # 100 % now and before: nothing waits
    dialog.interface.setValue(130)
    assert not dialog.restart.isHidden()
    dialog.interface.setValue(100)
    dialog.buttons.button(QDialogButtonBox.Ok).click()
    assert (current(qtbot).code_size(), current(qtbot).interface_percent()) == (13, 100)


def test_the_settings_menu_has_text_size(qtbot):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    settings = next(action.menu() for action in window.menuBar().actions() if action.menu().title().replace("&", "") == "Settings")
    assert window.text_size_action in settings.actions()
