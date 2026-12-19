# SPDX-License-Identifier: GPL-3.0-or-later
"""Device → Upload Files…: files of the PC to a folder of the board, outside any project."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QVBoxLayout,
)

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.device.files import folder_items, protected_targets, run_line, shadowed_modules  # noqa: F401  (the last three for who imports them from here)
from copper_and_code_studio.ui.theme import fit_to_screen

DESTINATIONS = ("/flash", "/sd", "/sd/bin", "/flash/bin", "/")


class UploadFilesDialog(QDialog):
    def __init__(self, settings, parent=None, root=None):
        """root: the folder for programs of a board without LVGL, which has no /flash or /sd of the IDE's boards."""
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Upload Files"))
        fit_to_screen(self, 560, 420)
        self.items = []
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.ExtendedSelection)
        add_files = QPushButton(tr("Add Files…"))
        add_folder = QPushButton(tr("Add Folder…"))
        remove = QPushButton(tr("Remove"))
        add_files.clicked.connect(self.add_files)
        add_folder.clicked.connect(self.add_folder)
        remove.clicked.connect(self.remove_selected)
        buttons_row = QHBoxLayout()
        for button in (add_files, add_folder, remove):
            buttons_row.addWidget(button)
        buttons_row.addStretch(1)
        self.destination = QComboBox()
        self.destination.setEditable(True)
        self._key = "device/uploadFiles/destination" if root is None else "device/uploadFiles/plainDestination"
        self.destination.addItems(DESTINATIONS if root is None else list(dict.fromkeys((root, root.rstrip("/") + "/lib", "/"))))
        self.destination.setCurrentText(settings.value(self._key, "/flash" if root is None else root))
        self.compile = QCheckBox(tr("Compile Python files to bytecode (.mpy)"))
        self.compile.setToolTip(tr("Faster to start and smaller. main.py and boot.py stay as source, and so must the programs that a shell runs from /bin or that an editor opens."))
        self.compile.setChecked(settings.value("device/uploadFiles/compile", False, type=bool))
        form = QFormLayout()
        form.addRow(tr("Folder on the board"), self.destination)
        form.addRow("", self.compile)
        note = QLabel(tr("Files with the same name are replaced; nothing else on the board changes. Binary files are copied as they are."))
        note.setWordWrap(True)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Upload"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.list, 1)
        layout.addLayout(buttons_row)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addWidget(self.buttons)
        self._refresh()

    def _start(self):
        return self.settings.value("device/uploadFiles/folder", str(Path.home()))

    def add_items(self, items):
        known = {name for _local, name in self.items}
        for local, name in items:
            if name not in known:
                self.items.append((Path(local), name))
                known.add(name)
        self._refresh()

    def add_files(self):
        paths, _filter = QFileDialog.getOpenFileNames(self, tr("Add Files…"), self._start())
        if paths:
            self.settings.setValue("device/uploadFiles/folder", str(Path(paths[0]).parent))
            self.add_items((path, Path(path).name) for path in paths)

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("Add Folder…"), self._start())
        if folder:
            self.settings.setValue("device/uploadFiles/folder", str(Path(folder).parent))
            self.add_items(folder_items(folder))

    def remove_selected(self):
        names = {item.data(Qt.UserRole) for item in self.list.selectedItems()}
        self.items = [entry for entry in self.items if entry[1] not in names]
        self._refresh()

    def _refresh(self):
        self.list.clear()
        for local, name in self.items:
            item = QListWidgetItem(f"{name}    ({local.stat().st_size if local.exists() else 0} B)")
            item.setData(Qt.UserRole, name)
            item.setToolTip(str(local))
            self.list.addItem(item)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(bool(self.items))

    def accept(self):
        self.settings.setValue(self._key, self.destination.currentText().strip() or "/")
        self.settings.setValue("device/uploadFiles/compile", self.compile.isChecked())
        super().accept()

    def choice(self):
        return list(self.items), self.destination.currentText().strip() or "/", self.compile.isChecked()
