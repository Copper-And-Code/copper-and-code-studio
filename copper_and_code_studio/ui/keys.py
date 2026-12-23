# SPDX-License-Identifier: GPL-3.0-or-later
"""The keys that are not the same on a Mac.

There Qt calls ControlModifier the Command key, which is right for the shortcuts of the menus, and
MetaModifier the key with "control" written on it."""
from PySide6.QtCore import Qt

from copper_and_code_studio.platform import IS_MACOS


def control():
    """The modifier of the key called Control, on every system."""
    return Qt.MetaModifier if IS_MACOS else Qt.ControlModifier


def shortcut_text(text):
    """A text that names a shortcut: on a Mac it is made with Command."""
    return text.replace("Ctrl+", "⌘+") if IS_MACOS else text


def deletes(event):
    """Does this key delete what is selected on a page? The keyboard of a MacBook has only Backspace, called delete."""
    return event.key() == Qt.Key_Delete or (IS_MACOS and event.key() == Qt.Key_Backspace)
