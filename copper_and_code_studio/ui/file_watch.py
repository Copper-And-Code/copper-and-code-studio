# SPDX-License-Identifier: GPL-3.0-or-later
"""Notices that the file of the open project changed on disk. It reads and tells: it never touches the document."""
import json

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from copper_and_code_studio.core.model import Project, file_revision
from copper_and_code_studio.platform import IS_MACOS

JOIN_MS = 50  # an agent writes the file many times in a row: one look for all
POLL_MS = 100  # on macOS, where the signal of Qt comes late


class ProjectFileWatch(QObject):
    """state: None while the file is as the document left it, otherwise "changed", "deleted" or
    "unreadable" (there is a new version, and it cannot be opened: detail says why)."""

    changed = Signal()

    def __init__(self, document, parent=None):
        super().__init__(parent)
        self.document = document
        self.state = None
        self.detail = ""
        self.revision = None  # of the version on disk that state speaks of
        self._timer = QTimer(self, singleShot=True, interval=JOIN_MS, timeout=self.check)
        self._watcher = QFileSystemWatcher(self)
        self._watcher.fileChanged.connect(self._signalled)
        self._watcher.directoryChanged.connect(self._signalled)
        self._stamp = self._poll_timer = None
        if IS_MACOS:
            self._poll_timer = QTimer(self, interval=POLL_MS, timeout=self._poll)
            self._poll_timer.start()
        document.path_changed.connect(self.check)  # opened, saved, saved elsewhere, new
        self.check()

    def _signalled(self, _path):
        if not self._timer.isActive():  # not started again: writes that never pause would put it off for ever
            self._timer.start()

    def _poll(self):
        """Look at the date and the size of the file only: its content is read when they change."""
        try:
            status = self.document.path.stat() if self.document.path is not None else None
            stamp = status and (status.st_mtime_ns, status.st_size, status.st_ino)
        except OSError:
            stamp = None
        if stamp != self._stamp:
            self._stamp = stamp
            self._signalled("")

    def _watch(self):
        """Watch the file, or its folder while there is no file: one created again gives no signal of its own."""
        path = self.document.path
        wanted = set()
        if path is not None and self.document.disk_revision is not None:
            wanted = {str(path)} if path.exists() else {str(path.parent)}
        watched = set(self._watcher.files() + self._watcher.directories())
        if watched - wanted:
            self._watcher.removePaths(list(watched - wanted))
        # A file replaced is no longer watched: every save of the IDE and of the MCP server replaces it.
        for missing in wanted - watched:
            self._watcher.addPath(missing)

    def check(self):
        """Compare the file with the document, by content. Also called when the window comes to the
        front: some folders, as those of a network, give no signal."""
        self._timer.stop()
        self._watch()  # before reading: a write between the two is then in what is read, or signalled
        state, detail, revision = self._look()
        if (state, detail, revision) != (self.state, self.detail, self.revision):
            self.state, self.detail, self.revision = state, detail, revision
            self.changed.emit()

    def _look(self):
        path = self.document.path
        try:
            state = self.document.external_change()
            if state != "changed":
                return state, "", None
            revision = file_revision(path)
            if self.state == "unreadable" and revision == self.revision:
                return self.state, self.detail, revision  # already tried
            _project, revision = Project.load_with_revision(path)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, json.JSONDecodeError) as exc:
            if not path.exists():
                return "deleted", "", None
            try:
                revision = file_revision(path)
            except OSError:
                revision = None
            return "unreadable", str(exc), revision
        return "changed", "", revision
