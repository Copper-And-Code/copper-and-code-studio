# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings → Text Size: the size of the code and of the rest of the interface."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QSpinBox, QVBoxLayout

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.ui import fonts, keys


class TextSizeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.fonts = fonts.current()
        self.setWindowTitle(tr("Text Size"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.code = QSpinBox(minimum=fonts.CODE_MIN, maximum=fonts.CODE_MAX, value=self.fonts.code_size())
        self.code.setSuffix(" pt")
        self.code.setAccessibleName(tr("Code"))
        form.addRow(tr("Code"), self.code)
        self.interface = QSpinBox(minimum=fonts.INTERFACE_MIN, maximum=fonts.INTERFACE_MAX, value=self.fonts.interface_percent(), singleStep=10)
        self.interface.setSuffix(" %")
        self.interface.setAccessibleName(tr("Interface"))
        form.addRow(tr("Interface"), self.interface)
        layout.addLayout(form)
        note = QLabel(keys.shortcut_text(tr("Code: the code editors and the terminals, at once; Ctrl+wheel in an editor changes it too. Interface: menus, panels and dialogs, as a share of the system font, from the next start. The canvas of the designer keeps the fonts of the project.")))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.restart = QLabel(tr("The interface changes size when the IDE starts again."))
        self.restart.setWordWrap(True)
        layout.addWidget(self.restart)
        self.interface.valueChanged.connect(self._show_restart)
        self.buttons = QDialogButtonBox(QDialogButtonBox.RestoreDefaults | QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.RestoreDefaults).setText(tr("Defaults"))
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Apply"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
        self.buttons.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self.restore_defaults)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance("M") * 32)

    def _show_restart(self):
        self.restart.setVisible(self.interface.value() != self.fonts.interface_percent() or self.fonts.restart_needed())

    def showEvent(self, event):
        super().showEvent(event)
        self._show_restart()

    def restore_defaults(self):
        self.code.setValue(fonts.CODE_DEFAULT)
        self.interface.setValue(fonts.INTERFACE_DEFAULT)

    def accept(self):
        self.fonts.set_sizes(code=self.code.value(), interface=self.interface.value())
        super().accept()
