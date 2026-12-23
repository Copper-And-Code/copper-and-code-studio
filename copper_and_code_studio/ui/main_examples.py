# SPDX-License-Identifier: GPL-3.0-or-later
"""File → Open Example: the examples of the package, copied to a folder of the user and opened there. A part of MainWindow."""

import os
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from copper_and_code_studio.core.examples import GROUPS, bundled_examples, copy_example, default_destination, is_copy_of, more_examples_url
from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.platform import IS_WINDOWS
from copper_and_code_studio.ui.menus import add_section


def documents_folder():
    return Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or Path.home())


class CopyExampleDialog(QDialog):
    """Where the copy of an example goes: a folder proposed in Documents, which the user may change."""

    def __init__(self, parent, example, destination):
        super().__init__(parent)
        self.setWindowTitle(tr("Open Example"))
        self.setObjectName("copyExampleDialog")
        layout = QVBoxLayout(self)
        text = tr("The example {name} is copied to a folder of yours, and the copy opens: the example of the IDE stays as it is.", name=example.name)
        message = QLabel(text)
        message.setWordWrap(True)
        layout.addWidget(message)
        row = QHBoxLayout()
        self.folder = QLineEdit(str(destination))
        self.folder.setObjectName("exampleFolder")
        self.folder.setMinimumWidth(420)
        row.addWidget(self.folder)
        browse = QPushButton(tr("Browse…"))
        browse.clicked.connect(self._browse)
        row.addWidget(browse)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Copy and Open"))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._name = Path(destination).name

    def _accept(self):
        text = self.folder.text().strip()
        if not text:
            QMessageBox.warning(self, tr("Open Example"), tr("Choose the folder for the copy of the example."))
            return  # an empty field would be the current folder
        if not Path(os.path.expanduser(text)).is_absolute():  # ~name of no user stays as it is: not a full path
            # A relative path would start from the folder the IDE was started in, which the user does not see.
            QMessageBox.warning(self, tr("Open Example"), tr("{path} is not a full path: write the folder from its root, or choose it with Browse…", path=text))
            return
        self.accept()

    def _browse(self):
        start = Path(self.folder.text()).parent
        while not start.exists() and start != start.parent:
            start = start.parent
        chosen = QFileDialog.getExistingDirectory(self, tr("Folder for the Example"), str(start))
        if chosen:
            self.folder.setText(str(Path(chosen) / self._name))

    def destination(self):
        return Path(os.path.expanduser(self.folder.text().strip()))


class ExamplesMixin:
    """The Open Example menu and what its entries do."""

    def _populate_examples(self):
        self.examples_menu.clear()
        examples = bundled_examples()
        for group in GROUPS:
            entries = [example for example in examples if example.group == group]
            if not entries:
                continue
            add_section(self.examples_menu, tr(group))
            for example in entries:
                action = self.examples_menu.addAction(f"{example.name} — {tr(example.description)}…", lambda checked=False, value=example: self.open_example(value))
                action.setData(example.folder)
        if not examples:
            self.examples_menu.addAction(tr("No examples in this installation")).setEnabled(False)
        self.examples_menu.addSeparator()
        self.examples_menu.addAction(tr("More Examples on GitHub"), self.open_more_examples)

    def open_more_examples(self):
        QDesktopServices.openUrl(QUrl(more_examples_url()))

    def open_example(self, example, destination=None):
        """Copy the example to a folder of the user, then open it; a program is run or explained. Return the copy, or None."""
        if destination is None:
            dialog = CopyExampleDialog(self, example, default_destination(documents_folder(), example))
            if dialog.exec() != QDialog.Accepted:
                return None
            destination = dialog.destination()
        destination = Path(destination)
        entry = destination / example.entry
        copied = None  # the line for the Output panel, when a copy was made
        if destination.exists():
            # Never written over: the copy there may hold the user's changes.
            if not is_copy_of(example, entry):
                QMessageBox.warning(self, tr("Open Example"), tr("The folder {path} exists and is not a copy of {name}: choose another folder.", path=destination, name=example.name))
                return None
            answer = QMessageBox.question(self, tr("Open Example"), tr("The folder {path} exists: it may hold your changes, and it is not written over. Open the copy that is there?", path=destination), QMessageBox.Open | QMessageBox.Cancel)
            if answer != QMessageBox.Open:
                return None
        else:
            # Asked here, before the copy, and not again by open_project: an answer Cancel must not leave a folder behind.
            if not example.is_program and not self._confirm_discard():
                return None
            try:
                entry = copy_example(example, destination)
            except (OSError, ValueError) as exc:
                QMessageBox.critical(self, tr("Open Example"), str(exc))
                return None
            copied = tr("Example {name} copied to {path}", name=example.name, path=destination)
        if example.is_program:
            if copied:
                self.output.appendPlainText(copied)
            return self._open_example_program(example, entry)
        if not self.open_project(entry, confirmed=copied is not None):
            return None
        if copied:
            self.output.appendPlainText(copied)  # after open_project, which clears the Output panel
        return entry

    def _open_example_program(self, example, entry):
        """A program has no pages: its folder goes in the Files panel, and it runs with Run → Run Program."""
        self.files_panel.set_folder(entry.parent)
        if IS_WINDOWS:
            QMessageBox.information(self, tr("Open Example"), tr("{name} is a program without pages: its files are in the Files panel. Programs without pages run in the simulator only on Linux for now; on Windows, run it on a board with Upload Files and Run File on Board.", name=example.name))
            return entry
        answer = QMessageBox.question(self, tr("Open Example"), tr("{name} is a program without pages: it runs with Run → Run Program. Run it now?", name=example.name), QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.run_program(entry)
        return entry
