# SPDX-License-Identifier: GPL-3.0-or-later
"""Enter activates the current item of a list or tree on macOS too, where Qt keeps it for editing the item."""
from PySide6.QtCore import QEvent, QObject, Qt

from copper_and_code_studio.platform import IS_MACOS


class _EnterActivates(QObject):
    def eventFilter(self, tree, event):
        if event.type() != QEvent.KeyPress or event.key() not in (Qt.Key_Return, Qt.Key_Enter) or event.modifiers() & ~Qt.KeypadModifier:
            return False
        item = tree.currentItem()
        if item is not None:
            tree.itemActivated.emit(item, tree.currentColumn())
        return True


def enter_activates(tree):
    """For a QTreeWidget whose items cannot be edited. Elsewhere Qt does it by itself."""
    if IS_MACOS:
        tree.installEventFilter(_EnterActivates(tree))
