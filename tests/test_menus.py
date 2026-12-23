from PySide6.QtWidgets import QMenu
import pytest

from copper_and_code_studio.core.examples import GROUPS
from copper_and_code_studio.ui import menus
from copper_and_code_studio.ui.main_window import MainWindow


def shown_in_a_menu_bar_of_macos(menu):
    """What a person reads there: a separator is a line, whatever its text."""
    return ["-" if action.isSeparator() else action.text() for action in menu.actions()]


def test_a_group_has_a_title_where_the_system_draws_the_menus(qapp, monkeypatch):
    monkeypatch.setattr(menus, "IS_MACOS", True)
    menu = QMenu()
    for title, entry in (("First", "one"), ("Second", "two")):
        menus.add_section(menu, title)
        menu.addAction(entry)
    assert shown_in_a_menu_bar_of_macos(menu) == ["First", "one", "-", "Second", "two"]
    assert [action.text() for action in menu.actions() if not action.isSeparator() and not action.isEnabled()] == ["First", "Second"]


def test_elsewhere_a_group_is_a_section_of_qt(qapp, monkeypatch):
    monkeypatch.setattr(menus, "IS_MACOS", False)
    menu = QMenu()
    menus.add_section(menu, "First")
    [section] = menu.actions()
    assert section.isSeparator() and section.text() == "First"


@pytest.mark.parametrize("language", ["en", "it"])
def test_the_two_sizes_of_the_examples_and_the_kinds_of_board_are_told_apart_on_a_mac(qtbot, monkeypatch, language):
    from copper_and_code_studio.core.i18n import tr

    monkeypatch.setattr(menus, "IS_MACOS", True)
    window = MainWindow()
    qtbot.addWidget(window)
    window.change_language(language)
    try:
        window.examples_menu.aboutToShow.emit()
        window.connect_to_menu.aboutToShow.emit()
        examples, boards = (shown_in_a_menu_bar_of_macos(menu) for menu in (window.examples_menu, window.connect_to_menu))
        assert [entry for entry in examples if entry in [tr(group) for group in GROUPS]] == [tr(group) for group in GROUPS]
        assert boards[0] == tr("With LVGL") and tr("Without LVGL") in boards
    finally:
        window.change_language("en")
