# SPDX-License-Identifier: GPL-3.0-or-later
"""The turn on the open project, seen from the IDE: reads the notes of the agents and leaves that of the person."""
import time

from PySide6.QtCore import QFileSystemWatcher, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from copper_and_code_studio.core import turns


KEEP_SECONDS = 10  # an agent that goes from one project to another must not change the bar under the mouse


class ProjectTurn(QObject):
    """agent: the note of the agent that has the turn, or None while nobody has it or the hand is busy. taken: the person took it from an agent
    still connected. The document is locked while the agent has the turn, and only from when the
    hand is free: what the person had begun ends first, and is then an unsaved change."""

    changed = Signal()
    elsewhere_changed = Signal()  # elsewhere: the note of an agent at work on a project that is not open here, or None

    def __init__(self, document, hand_busy=lambda: False, parent=None):
        super().__init__(parent)
        self.document = document
        self.agent = None
        self.taken = False
        self.elsewhere = None
        self._put_off = set()  # (project, process) the person does not want to open now
        self._hand_busy = hand_busy
        self._path = None
        self._shown = None
        self._noted = None  # the reason in the note of the person, None without a note
        self._written = 0.0
        self._last_change = 0.0
        self._watcher = QFileSystemWatcher(self)
        turns.sweep()
        self._watch()
        self._timer = QTimer(self, interval=1000, timeout=self.refresh)  # turns that expire, processes that die
        for signal in (document.reset, document.code_changed, document.path_changed):
            signal.connect(self._touched)
        document.modified_changed.connect(self.refresh)
        document.path_changed.connect(self.refresh)
        self._timer.start()
        self.refresh()

    def _touched(self):
        self._last_change = time.monotonic()

    def take(self):
        self.taken = True
        self._touched()
        self.refresh()

    def give_back(self):
        self.taken = False
        self.refresh()

    def stop(self):
        """The IDE closes: its turn is free, whatever was answered about the unsaved changes."""
        self._timer.stop()
        self._note(None)

    def refresh(self, *_ignored):
        path = self.document.path
        if path != self._path:
            self._note(None)
            self._path, self.taken = path, False
        connected = turns.agents(path) if path else []
        if self.taken and (not connected or (not self.document.modified and time.monotonic() - self._last_change > turns.TURN_SECONDS)):
            self.taken = False
        self._note("unsaved" if path and self.document.modified else "taken" if self.taken else None)
        working = turns.agent_with_turn(path) if connected and self._noted is None else None
        locked = working is not None and (self.document.agent_turn or self.hand_free())
        self.agent, self.document.agent_turn = working if locked else None, locked
        shown = (locked, self.taken, self.document.modified)
        if shown != self._shown:
            self._shown = shown
            self.changed.emit()
        self._look_elsewhere(path, working)

    def put_off(self):
        """Not Now: silent about that agent on that project."""
        if self.elsewhere is not None:
            self._put_off.add(self._key(self.elsewhere))
            self._set_elsewhere(None)
            self.refresh()

    @staticmethod
    def _key(note):
        return note["project"], note["pid"]

    def _look_elsewhere(self, path, working):
        notes = [note for note in turns.agents_elsewhere(path) if self._key(note) not in self._put_off]
        kept = next((note for note in notes if self.elsewhere is not None and self._key(note) == self._key(self.elsewhere)), None)
        found = notes[0] if notes else None
        if kept is not None and (kept["age"] < KEEP_SECONDS or found["project"] == kept["project"]):
            found = kept
        elif kept is None and found is not None and working is not None and working["age"] <= found["age"]:
            found = None  # its last work is on the project open here
        # The bar moves the page: it comes and goes when the hand is free, or when its project was opened.
        if self.hand_free() or (kept is None and self.elsewhere is not None and path is not None):
            self._set_elsewhere(found)

    def _set_elsewhere(self, note):
        before, self.elsewhere = self.elsewhere, note
        if (before and before["project"]) != (note and note["project"]):
            self.elsewhere_changed.emit()

    def _watch(self):
        """The timer is enough; the watch only makes the bar appear at once."""
        self._watcher.directoryChanged.connect(self.refresh)
        try:
            turns.notes_folder().mkdir(parents=True, exist_ok=True)
            self._watcher.addPath(str(turns.notes_folder()))
        except OSError:
            pass

    def _note(self, reason):
        if reason is None:
            if self._noted is not None:
                self._noted = None
                turns.remove_note(self._path, turns.PERSON)
        elif reason != self._noted or time.monotonic() - self._written > turns.BEAT_SECONDS:
            self._noted = reason
            if turns.write_note(self._path, turns.PERSON, reason=reason):  # if not, the next second tries again
                self._written = time.monotonic()

    def hand_free(self):
        """Nothing under way that a change of the project would interrupt."""
        return (QGuiApplication.mouseButtons() == Qt.NoButton and QApplication.activeModalWidget() is None
                and QApplication.activePopupWidget() is None and not self._hand_busy())
