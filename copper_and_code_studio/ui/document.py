# SPDX-License-Identifier: GPL-3.0-or-later
import copy
import time
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QUndoCommand, QUndoStack

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.core.model import Project, file_revision


class ExternalChangeError(Exception):
    """The file changed on disk, or disappeared, after the last open or save."""

    def __init__(self, path, deleted=False):
        super().__init__(str(path))
        self.path = path
        self.deleted = deleted


class SnapshotCommand(QUndoCommand):
    def __init__(self, document, description, mutator, merge_id=-1):
        super().__init__(tr(description))
        self._lvgl_source_text = description
        self.document = document
        self.mutator = mutator
        self.before = copy.deepcopy(document.project.to_dict())
        self.after = None
        self.merge_id = merge_id
        self.applied = False

    def redo(self):
        if self.after is None:
            self.mutator(self.document.project)
            self.after = copy.deepcopy(self.document.project.to_dict())
        elif self.applied:
            self.document._restore(self.after)
        self.applied = True

    def undo(self):
        self.document._restore(self.before)

    def id(self):
        return self.merge_id

    def mergeWith(self, other):
        if self.merge_id < 0 or other.merge_id != self.merge_id or self.after is None:
            return False
        self.after = copy.deepcopy(other.after)
        return True


JOIN_SECONDS = 1.0  # writes of an agent closer than this are one step of Undo


class ExternalCommand(SnapshotCommand):
    """The version another program wrote on disk, as a step of Undo."""

    def __init__(self, document, project):
        super().__init__(document, "Change Outside the IDE", None)
        self.absorb(project)  # so the first redo, made by push, has nothing to do

    def absorb(self, project):
        """Take a later version as the result of this same step."""
        self.after = _shared(copy.deepcopy(project.to_dict()), self.before)
        self.written = time.monotonic()


def _shared(new, old):
    """new, with the long strings that did not change taken from old: the images are in every step of
    Undo, and those read from the file again would be copies."""
    if isinstance(new, str):
        return old if isinstance(old, str) and len(new) > 200 and new == old else new
    if isinstance(new, dict) and isinstance(old, dict):
        return {key: _shared(value, old.get(key)) for key, value in new.items()}
    if isinstance(new, list) and isinstance(old, list):
        return [_shared(value, old[index] if index < len(old) else None) for index, value in enumerate(new)]
    return new


class ProjectDocument(QObject):
    reset = Signal()
    page_changed = Signal()
    code_changed = Signal()
    path_changed = Signal()
    modified_changed = Signal(bool)
    lock_changed = Signal()
    outside_loaded = Signal(object, object)  # to_dict() before and after a version written by others
    refused = Signal()  # the person tried to change the project while an agent has the turn

    def __init__(self, project=None):
        super().__init__()
        self.project = project or Project()
        self.path = None
        self.undo_stack = QUndoStack(self)
        self.undo_stack.cleanChanged.connect(self.modified_changed)
        self._read_only = False
        self._agent_turn = False
        self.clipboard = []
        # Revision of the file as we last read or wrote it; None if there is no file.
        self.disk_revision = None
        self.outside_changes = 0  # how many times a version written by others was loaded

    @property
    def modified(self):
        return not self.undo_stack.isClean()

    @property
    def read_only(self):
        """The simulator runs the project."""
        return self._read_only

    @read_only.setter
    def read_only(self, value):
        if value != self._read_only:
            self._read_only = value
            self.lock_changed.emit()

    @property
    def agent_turn(self):
        """An agent is working on the project, through the MCP server."""
        return self._agent_turn

    @agent_turn.setter
    def agent_turn(self, value):
        if value != self._agent_turn:
            self._agent_turn = value
            self.lock_changed.emit()

    @property
    def locked(self):
        return self._read_only or self._agent_turn

    def blocked(self):
        """True if the project cannot be changed now. To ask before a dialog, or before a drag moves something."""
        if self._agent_turn:
            self.refused.emit()
        return self.locked

    def _restore(self, data):
        project_id = self.project.projectId  # the identity does not follow undo and redo
        self.project = Project.from_dict(copy.deepcopy(data))
        self.project.projectId = project_id
        self.reset.emit()
        self.page_changed.emit()
        self.code_changed.emit()

    def execute(self, description, mutator, merge_id=-1, code_only=False):
        """code_only: only code changes, so canvas and properties are not rebuilt."""
        if self.blocked():
            return False
        command = SnapshotCommand(self, description, mutator, merge_id)
        self.undo_stack.push(command)
        if code_only:
            self.code_changed.emit()
            return True
        self.reset.emit()
        self.page_changed.emit()
        self.code_changed.emit()
        return True

    def new(self, project=None):
        self.path = None
        self.disk_revision = None
        self.project = project or Project()
        self.undo_stack.setClean()
        self.undo_stack.clear()
        self.reset.emit()
        self.path_changed.emit()

    def open(self, path):
        project, revision = Project.load_with_revision(path)
        self.path = Path(path)
        self.disk_revision = revision
        self.project = project
        self.undo_stack.setClean()
        self.undo_stack.clear()
        self.reset.emit()
        self.path_changed.emit()

    def external_change(self):
        """None if the file is as we left it, otherwise "changed" or "deleted".

        A file deleted or moved from outside is a conflict too: saving would make it reappear,
        against the will of whoever removed it. The same bytes written again are not.
        """
        if self.path is None or self.disk_revision is None:
            return None
        current = file_revision(self.path)
        if current is None:
            return "deleted"
        return "changed" if current != self.disk_revision else None

    def apply_external(self):
        """Take the version on disk as a step of Undo. False if there is nothing new, or not now.

        Undo gives back what was here before, unsaved changes included; saving that is no
        conflict, because the version on disk is known. If the file is not readable raise the
        error and leave the document as it is. An agent having the turn does not stop this.
        """
        if self.read_only or self.external_change() != "changed":
            return False
        project, revision = Project.load_with_revision(self.path)
        stack, was_modified = self.undo_stack, self.modified
        last = stack.command(stack.index() - 1) if stack.index() else None
        stack.blockSignals(True)  # clean before and after: whoever listens must not see "modified" in between
        try:
            if not was_modified and stack.index() == stack.count() and isinstance(last, ExternalCommand) and time.monotonic() - last.written < JOIN_SECONDS:
                last.absorb(project)
            else:
                stack.push(ExternalCommand(self, project))
            stack.setClean()
        finally:
            stack.blockSignals(False)
        self.disk_revision = revision
        self.outside_changes += 1
        before, self.project = self.project, project
        self.reset.emit()
        self.page_changed.emit()
        self.code_changed.emit()
        if was_modified:
            self.modified_changed.emit(True)  # as cleanChanged: clean
        self.outside_loaded.emit(before.to_dict(), project.to_dict())
        return True

    def reload(self):
        """Read the open file again. If it is not readable raise the error and leave the document as it is."""
        self.outside_changes += 1
        self.open(self.path)

    def save(self, path=None, overwrite_external=False):
        """Save. On the open file refuse to erase an outside change, unless overwrite_external."""
        target = Path(path) if path else self.path
        if not target:
            raise ValueError("No path to save the project to")
        same_file = self.path is not None and target.resolve() == self.path.resolve()
        state = self.external_change() if same_file and not overwrite_external else None
        if state:
            raise ExternalChangeError(target, deleted=state == "deleted")
        previous = self.project.projectId
        if not previous or (self.path is not None and not same_file):
            self.project.projectId = uuid4().hex  # Save As creates a separate project
        try:
            revision = self.project.save(target)
        except Exception:
            self.project.projectId = previous
            raise
        self.path = target
        self.disk_revision = revision
        self.undo_stack.setClean()
        self.path_changed.emit()
        return target
