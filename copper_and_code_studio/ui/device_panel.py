# SPDX-License-Identifier: GPL-3.0-or-later
import threading
import time

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.ui.terminal import TerminalView


class OutputPump(QObject):
    """What a board prints, from the thread that reads it to the window, in pieces the window can show.

    The thread read a few bytes at a time and sent each piece as a signal; a board printing without
    pause queued more pieces than the window could draw, which stopped answering, grew in memory and
    went on showing old output long after Ctrl-C. The thread now only adds to a buffer; the window
    takes at most PER_TURN characters every INTERVAL_MS. If more than KEEP characters wait, the oldest
    are left out and skipped(count) says how many."""

    INTERVAL_MS = 30
    PER_TURN = 16 * 1024                      # the terminal draws about 1 MB a second: about 15 ms
    KEEP = 64 * 1024

    def __init__(self, deliver, skipped, parent=None):
        super().__init__(parent)
        self._deliver, self._skipped = deliver, skipped
        self._lock = threading.Lock()
        self._pending = ""
        self._dropped = 0
        self._timer = QTimer(self)
        self._timer.setInterval(self.INTERVAL_MS)
        self._timer.timeout.connect(self.drain)
        self._timer.start()

    def push(self, text):
        """From any thread."""
        with self._lock:
            self._pending += text
            if len(self._pending) > self.KEEP:
                self._dropped += len(self._pending) - self.KEEP
                self._pending = self._pending[-self.KEEP:]

    def drain(self):
        with self._lock:
            text, self._pending = self._pending[:self.PER_TURN], self._pending[self.PER_TURN:]
            dropped, self._dropped = self._dropped, 0
        if dropped:
            self._skipped(dropped)
        if text:
            self._deliver(text)


class DeviceWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(object)
    progress = Signal(int, int, str, int)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            self.succeeded.emit(self.operation())
        except Exception as exc:
            self.failed.emit(exc)


def duration(seconds):
    seconds = max(0, round(seconds))
    return f"{seconds // 60}:{seconds % 60:02}" if seconds >= 60 else tr("{seconds} s", seconds=seconds)


class UploadProgress(QDialog):
    """Shows how far the upload to the board is, and lets the user cancel it.

    It appears only when the upload takes longer than DELAY_MS. Boards reached through mpremote
    report nothing while a file is written, so between two reports the bar moves at the speed
    measured so far, and stops just before the end of the file. Until something is measured the
    speed is `rate`: the one of the last upload to that board, or a cautious guess."""

    cancelRequested = Signal()
    DELAY_MS = 800
    TICK_MS = 200
    FIRST_RATE = 4000  # bytes per second: slower than the boards measured, so the bar never runs ahead
    MIN_SAMPLE = 8192  # bytes through the link before their speed is believed: fewer say how long a copy takes to start

    def __init__(self, parent=None, clock=time.monotonic, rate=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Uploading to the board"))
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setModal(True)
        self.setMinimumWidth(420)
        self._clock = clock
        self._started = clock()
        self._sent = self._total = self._size = self._file_start = 0
        self._reported = self._first = None
        self._first_sent = 0
        self.rate = float(rate or self.FIRST_RATE)  # bytes per second
        self._name = ""
        self._cancelling = False
        self.file_label = QLabel(tr("Preparing…"))
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)  # busy until the first report
        self.detail_label = QLabel()
        self.cancel_button = QPushButton(tr("Cancel"))
        self.cancel_button.clicked.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.file_label)
        layout.addWidget(self.bar)
        row = QHBoxLayout()
        row.addWidget(self.detail_label, 1)
        row.addWidget(self.cancel_button)
        layout.addLayout(row)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(self.TICK_MS)
        self._show_timer = QTimer(self)
        self._show_timer.setSingleShot(True)
        self._show_timer.timeout.connect(self.show)
        self._show_timer.start(self.DELAY_MS)

    def report(self, sent, total, name, size):
        now = self._clock()
        if self._first is None:
            # What comes before is preparation, not writing; the bytes already counted at the first
            # report were copied inside the board, not through the link, and say nothing of its speed.
            self._first, self._first_sent = now, sent
        elif sent - self._first_sent >= self.MIN_SAMPLE and now > self._first:
            self.rate = (sent - self._first_sent) / (now - self._first)
        if name != self._name:
            self._name, self._file_start = name, sent
        self._sent, self._total, self._size, self._reported = sent, total, size, now
        self._refresh()

    def shown_bytes(self):
        """The bytes the bar shows: those reported, plus the estimate for the file being written."""
        if not self._total:
            return 0
        limit = self._file_start + self._size * 0.95
        estimate = self._sent + self.rate * (self._clock() - self._reported)
        return int(max(self._sent, min(limit, estimate)))

    def _refresh(self):
        elapsed = self._clock() - self._started
        if self._cancelling:
            self.detail_label.setText(tr("Cancelling after the current command…"))
            return
        if not self._total:
            self.detail_label.setText(tr("Elapsed {time}", time=duration(elapsed)))
            return
        shown = self.shown_bytes()
        self.bar.setRange(0, 1000)
        self.bar.setValue(shown * 1000 // self._total)
        if self._name:
            self.file_label.setText(tr("Writing {name}", name=self._name))
        text = tr("{sent} of {total} kB", sent=f"{shown / 1024:.0f}", total=f"{self._total / 1024:.0f}") + " · " + tr("Elapsed {time}", time=duration(elapsed))
        left = (self._total - shown) / self.rate
        if left >= 1:
            text += " · " + tr("about {time} left", time=duration(left))
        self.detail_label.setText(text)

    def reject(self):
        """Cancel and Esc ask to stop: the window stays until the board answers."""
        if not self._cancelling:
            self._cancelling = True
            self.cancel_button.setEnabled(False)
            self._refresh()
            self.cancelRequested.emit()

    def finish(self):
        self._timer.stop()
        self._show_timer.stop()
        self.hide()
        self.deleteLater()


class DeviceConsole(QWidget):
    """The board's console: a terminal that sends each key as it is typed."""

    keysTyped = Signal(bytes)
    interruptRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.status = QLabel()
        self.status.setVisible(False)
        layout.addWidget(self.status)
        self.terminal = TerminalView()
        self.terminal.setAccessibleName(tr("Device Console"))
        self.terminal.typed.connect(self.keysTyped)
        layout.addWidget(self.terminal, 1)
        row = QHBoxLayout()
        self.ctrl_c = QPushButton("Ctrl-C")
        self.ctrl_c.setToolTip(tr("Stop the running program, as Ctrl-C in the terminal"))
        self.ctrl_c.clicked.connect(lambda: self.keysTyped.emit(b"\x03"))
        self.ctrl_d = QPushButton("Ctrl-D")
        self.ctrl_d.setToolTip(tr("Soft reset of the board from its prompt, as Ctrl-D in the terminal"))
        self.ctrl_d.clicked.connect(lambda: self.keysTyped.emit(b"\x04"))
        self.clear_button = QPushButton(tr("Clear"))
        self.clear_button.clicked.connect(self.terminal.clear)
        self.interrupt = QPushButton(tr("Cancel operation"))
        self.interrupt.setEnabled(False)
        self.interrupt.clicked.connect(self.interruptRequested)
        for button in (self.ctrl_c, self.ctrl_d, self.clear_button):
            row.addWidget(button)
        row.addStretch(1)
        row.addWidget(self.interrupt)
        layout.addLayout(row)
        self.set_ready(False)

    def set_ready(self, ready, reason=""):
        """Keys go to the board only when ready; reason says why not."""
        self.terminal.input_enabled = ready
        self.ctrl_c.setEnabled(ready)
        self.ctrl_d.setEnabled(ready)
        self.status.setText(reason)
        self.status.setVisible(bool(reason) and not ready)
        self.terminal.viewport().update()

    def set_busy(self, busy):
        self.interrupt.setEnabled(busy)

    def append(self, text):
        """What the board printed. A lone LF becomes CR LF, as on a serial terminal."""
        if text:
            self.terminal.feed_serial(str(text))

    def message(self, text):
        """A message of the IDE, on a line of its own and in grey, so it is not taken for the board's."""
        if not text:
            return
        lead = "\r\n" if self.terminal.screen.x else ""
        body = str(text).rstrip("\n").replace("\r\n", "\n").replace("\n", "\r\n")
        self.terminal.feed(lead + "\x1b[90m" + body + "\x1b[0m\r\n")
        self.terminal._carriage = False

    def text(self):
        return self.terminal.text()


class SelectDeviceDialog(QDialog):
    def __init__(self, ports, current=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Select Device"))
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("Explicitly select the port; the board profile is configured in the project.")))
        form = QFormLayout()
        self.port = QComboBox()
        self.port.setEditable(True)
        for device in ports:
            label = f"{device['port']} — {device['description']} ({device['usb']})"
            self.port.addItem(label, device["port"])
        if current:
            index = self.port.findData(current)
            if index >= 0:
                self.port.setCurrentIndex(index)
            else:
                self.port.setEditText(current)
        elif not ports:
            self.port.setEditText("")
        form.addRow(tr("Port"), self.port)
        layout.addLayout(form)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("Select"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancel"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def selected_port(self):
        return self.port.currentData() if self.port.currentIndex() >= 0 and self.port.currentText() == self.port.itemText(self.port.currentIndex()) else self.port.currentText().strip()
