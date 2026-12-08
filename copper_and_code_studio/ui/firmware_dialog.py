# SPDX-License-Identifier: GPL-3.0-or-later
"""Device → Install Firmware…: MicroPython with LVGL on a board, with the tool its chip needs."""
from pathlib import Path

from PySide6.QtCore import QProcess, QThread, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QRadioButton, QVBoxLayout, QWidget,
)

from copper_and_code_studio.core.i18n import tr
from copper_and_code_studio.device import firmware
from copper_and_code_studio.ui import fonts


def serial_ports():
    """The USB serial ports of the computer, as (device, description): the boards are on USB, and the
    serial ports of the motherboard would only be noise."""
    from serial.tools import list_ports

    ports = [port for port in list_ports.comports() if port.vid is not None]
    return [(port.device, port.description if port.description not in (None, "", "n/a") else "") for port in sorted(ports, key=lambda port: port.device)]


METHODS = {
    firmware.ESPTOOL: "esptool, over the serial port of the board",
    firmware.DFU: "dfu-util, over the USB of the board, from the bootloader in the ROM of the STM32",
    firmware.UF2: "a copy of the .uf2 file to the drive of the RP2350 bootloader",
}

STEPS = {
    firmware.ESPTOOL: "Connect the board with a USB cable that carries data and choose its serial port. esptool puts the board in its bootloader by itself; if it does not answer, hold BOOT, press RESET, release BOOT and install again. On a board that had another firmware, erase the whole flash: without it the board can stop at boot with \"The filesystem appears to be corrupted\".",
    firmware.DFU: "Put the board in DFU mode: from a running firmware of the board repository, Restart in Bootloader; with the buttons, hold BOOT0, press and release RESET, release BOOT0. The screen stays dark: that is normal. When the writing ends, press RESET to start the new firmware. The files in /flash are kept. On Linux dfu-util needs permission on the USB device (the plugdev group); on Windows it needs the WinUSB driver, installed with Zadig.",
    firmware.UF2: "Put the board in its bootloader: from a running firmware of the board repository, Restart in Bootloader; with the buttons, hold BOOT and press RESET. A drive named RP2350 appears: the firmware is copied there and the board restarts by itself. Your files are kept.",
}


class _Job(QThread):
    """A slow step away from the window: the download, the copy to the drive."""
    said = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, work, parent=None):
        super().__init__(parent)
        self._work = work

    def run(self):
        try:
            self.done.emit(self._work(self.said.emit))
        except (firmware.FirmwareError, OSError) as error:
            self.failed.emit(str(error))


class InstallFirmwareDialog(QDialog):
    def __init__(self, boards, current=None, ports=None, release_port=None, parent=None):
        """boards: (profile id, name) of the boards with a firmware; ports: profile id → the port
        remembered for it; release_port: called before a tool opens a port, so that the IDE lets it go."""
        super().__init__(parent)
        self.setWindowTitle(tr("Install Firmware"))
        self._ports = ports or {}
        self._release_port = release_port or (lambda: None)
        self._steps = []
        self._process = None
        self._job = None
        self._open_line = False
        self.firmware_path = None
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.board = QComboBox()
        for profile_id, name in boards:
            self.board.addItem(name, profile_id)
        if current is not None and self.board.findData(current) >= 0:
            self.board.setCurrentIndex(self.board.findData(current))
        self.board.setAccessibleName(tr("Board"))
        form.addRow(tr("Board"), self.board)
        self.method = QLabel()
        self.method.setWordWrap(True)
        form.addRow(tr("Written with"), self.method)
        source = QWidget()
        source_layout = QVBoxLayout(source)
        source_layout.setContentsMargins(0, 0, 0, 0)
        self.from_release = QRadioButton()
        self.from_file = QRadioButton(tr("A file on this computer"))
        group = QButtonGroup(self)
        group.addButton(self.from_release)
        group.addButton(self.from_file)
        self.from_release.setChecked(True)
        row = QHBoxLayout()
        self.file = QLineEdit()
        self.file.setAccessibleName(tr("Firmware file"))
        self.browse = QPushButton(tr("Browse…"))
        self.browse.clicked.connect(self.choose_file)
        row.addWidget(self.file, 1)
        row.addWidget(self.browse)
        source_layout.addWidget(self.from_release)
        source_layout.addWidget(self.from_file)
        source_layout.addLayout(row)
        form.addRow(tr("Firmware"), source)
        port_row = QHBoxLayout()
        self.port = QComboBox()
        self.port.setEditable(True)
        self.port.setAccessibleName(tr("Serial port"))
        self.refresh_button = QPushButton(tr("Refresh"))
        self.refresh_button.clicked.connect(self.refresh)
        port_row.addWidget(self.port, 1)
        port_row.addWidget(self.refresh_button)
        self.port_label = QLabel(tr("Serial port"))
        form.addRow(self.port_label, port_row)
        self.erase = QCheckBox(tr("Erase the whole flash first: the files on the board are lost"))
        form.addRow("", self.erase)
        layout.addLayout(form)
        self.steps = QLabel()
        self.steps.setWordWrap(True)
        layout.addWidget(self.steps)
        self.state = QLabel()
        self.state.setWordWrap(True)
        layout.addWidget(self.state)
        note = QLabel(tr("The firmware of a release is downloaded once and checked against the checksums of that release. Installing from the IDE has not been tried on every board yet: the status page says on which."))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.setAccessibleName(tr("Messages of the tools"))
        self.log.setMaximumBlockCount(2000)
        fonts.follow(self.log, fonts.terminal_font)
        layout.addWidget(self.log, 1)
        self.buttons = QDialogButtonBox()
        self.bootloader_button = self.buttons.addButton(tr("Restart in Bootloader"), QDialogButtonBox.ActionRole)
        self.install_button = self.buttons.addButton(tr("Install"), QDialogButtonBox.AcceptRole)
        self.close_button = self.buttons.addButton(QDialogButtonBox.Close)
        self.close_button.setText(tr("Close"))
        self.bootloader_button.clicked.connect(self.restart_in_bootloader)
        self.install_button.clicked.connect(self.install)
        self.close_button.clicked.connect(self.reject)
        layout.addWidget(self.buttons)
        self.board.currentIndexChanged.connect(self._board_changed)
        self.from_file.toggled.connect(self._update)
        self.file.textChanged.connect(self._update)
        self.port.currentTextChanged.connect(self._update)
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance("M") * 46)
        self._board_changed()

    # The board and what it needs

    def plan(self):
        profile_id = self.board.currentData()
        return firmware.plan_for(profile_id) if profile_id else None

    def busy(self):
        return bool(self._steps) or self._process is not None or self._job is not None

    def _board_changed(self):
        plan = self.plan()
        if plan is None:
            self._update()
            return
        self.method.setText(tr(METHODS[plan["method"]]))
        self.from_release.setText(tr("{file}, release {release} of the board repository", file=plan["file"], release=plan["release"]))
        self.steps.setText(tr(STEPS[plan["method"]]))
        esptool = plan["method"] == firmware.ESPTOOL
        self.erase.setVisible(esptool)
        self.erase.setChecked(False)
        self.port_label.setText(tr("Serial port") if esptool else tr("Serial port of the running board"))
        self.refresh()

    def refresh(self):
        """Look again at the ports, the drives and the tools."""
        plan = self.plan()
        typed = self.port.currentText()
        self.port.blockSignals(True)
        self.port.clear()
        for device, description in serial_ports():
            self.port.addItem(f"{device} — {description}" if description else device, device)
        remembered = self._ports.get(plan["profile"]) if plan else None
        wanted = typed or remembered or ""
        index = self.port.findData(wanted)
        if index >= 0:
            self.port.setCurrentIndex(index)
        elif wanted:
            self.port.setEditText(wanted)
        self.port.blockSignals(False)
        self._update()

    def selected_port(self):
        text = self.port.currentText().strip()
        index = self.port.findText(text)
        return self.port.itemData(index) if index >= 0 else text

    def _tool_state(self, plan):
        """What is missing for the method, or a note on what was found; and whether installing can start."""
        if plan["method"] == firmware.ESPTOOL:
            if not firmware.esptool_available():
                return tr("esptool is not installed with this IDE: pip install esptool."), False
            return "", True
        if plan["method"] == firmware.DFU:
            program = firmware.dfu_util()
            if not program:
                return tr("dfu-util is not installed: on Debian and Ubuntu, sudo apt install dfu-util; on Windows and macOS, see the guide to boards."), False
            return tr("dfu-util: {path}", path=program), True
        drives = firmware.uf2_drives(plan.get("family"))
        if not drives:
            return tr("No {family} drive yet: put the board in its bootloader, then Refresh.", family=plan.get("family", "UF2")), True
        return tr("Drive of the bootloader: {drive}", drive=str(drives[0])), True

    def _update(self):
        plan = self.plan()
        busy = self.busy()
        self.file.setEnabled(self.from_file.isChecked() and not busy)
        self.browse.setEnabled(self.from_file.isChecked() and not busy)
        if plan is None:
            self.state.setText(tr("No firmware of the board repository for this board."))
            self.state.setVisible(True)
            self.install_button.setEnabled(False)
            self.bootloader_button.setEnabled(False)
            return
        text, ready = self._tool_state(plan)
        self.state.setText(text)
        self.state.setVisible(bool(text))
        chosen = not self.from_file.isChecked() or bool(self.file.text().strip())
        port = bool(self.selected_port())
        needs_port = plan["method"] == firmware.ESPTOOL
        self.install_button.setEnabled(not busy and ready and chosen and (port or not needs_port))
        self.bootloader_button.setVisible(not needs_port)
        self.bootloader_button.setEnabled(not busy and port)
        for widget in (self.board, self.from_release, self.from_file, self.port, self.refresh_button, self.erase):
            widget.setEnabled(not busy)
        self.close_button.setEnabled(not busy)

    def choose_file(self):
        plan = self.plan()
        suffix = firmware.SUFFIXES[plan["method"]] if plan else ""
        name, _filter = QFileDialog.getOpenFileName(self, tr("Firmware file"), self.file.text(), tr("Firmware (*{suffix})", suffix=suffix))
        if name:
            self.file.setText(name)

    # Messages

    def say(self, text):
        """Add the output of a tool. A carriage return starts the line again, as in a terminal: the
        progress of esptool stays on one line."""
        pieces = text.replace("\r\n", "\n").split("\r")
        for number, piece in enumerate(pieces):
            if number > 0:
                self._replace_last_line()
            self._append(piece)

    def _append(self, text):
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.log.setTextCursor(cursor)
        self.log.ensureCursorVisible()

    def _replace_last_line(self):
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.movePosition(QTextCursor.StartOfBlock, QTextCursor.KeepAnchor)
        cursor.removeSelectedText()

    def line(self, text):
        if self.log.toPlainText() and not self.log.toPlainText().endswith("\n"):
            self._append("\n")
        self._append(text + "\n")

    # Running

    def _confirm(self, plan, port):
        if plan["method"] == firmware.ESPTOOL:
            kept = tr("The whole flash is erased first: the files on the board are lost.") if self.erase.isChecked() else tr("The files on the board are kept.")
            question = tr("Write the firmware to the board on {port}?", port=port) + "\n\n" + kept
        elif plan["method"] == firmware.DFU:
            question = tr("Write the firmware to the STM32 in DFU mode?") + "\n\n" + tr("The files in /flash are kept.")
        else:
            question = tr("Copy the firmware to the drive of the RP2350 bootloader?") + "\n\n" + tr("The files on the board are kept.")
        return QMessageBox.question(self, tr("Install Firmware"), question) == QMessageBox.Yes

    def install(self):
        plan = self.plan()
        if plan is None or self.busy():
            return False
        port = self.selected_port()
        if self.from_file.isChecked():
            try:
                firmware.check_file(self.file.text().strip(), plan["method"])
            except firmware.FirmwareError as error:
                QMessageBox.warning(self, tr("Install Firmware"), str(error))
                return False
        if not self._confirm(plan, port):
            return False
        self._release_port()
        self.log.clear()
        erase = self.erase.isChecked()
        steps = [self._step_firmware(plan)]
        if plan["method"] == firmware.UF2:
            steps.append(self._step_copy(plan))
        else:
            steps.append(lambda: self._run_commands(plan, port, erase))
        steps.append(lambda: self._finished(plan))
        self._steps = steps
        self._next()
        return True

    def _next(self):
        self._update()
        if self._steps:
            self._steps.pop(0)()
        self._update()

    def _fail(self, text):
        self._steps = []
        self.line(tr("Not installed: {reason}", reason=text))
        self._update()

    def _start_job(self, work, done):
        job = _Job(work, self)
        self._job = job
        job.said.connect(self.line)

        def succeeded(result):
            self._job = None
            done(result)

        def failed(text):
            self._job = None
            self._fail(text)
        job.done.connect(succeeded)
        job.failed.connect(failed)
        job.finished.connect(job.deleteLater)
        job.start()

    def _step_firmware(self, plan):
        def step():
            if self.from_file.isChecked():
                self.firmware_path = Path(self.file.text().strip())
                self.line(tr("Firmware: {file}", file=str(self.firmware_path)))
                self._next()
                return

            def fetched(path):
                try:
                    firmware.check_file(path, plan["method"])
                except firmware.FirmwareError as error:
                    self._fail(str(error))
                    return
                self.firmware_path = path
                self._next()
            self._start_job(lambda say: firmware.fetch(plan, say=say), fetched)
        return step

    def _step_copy(self, plan):
        def step():
            drives = firmware.uf2_drives(plan.get("family"))
            if not drives:
                self._fail(tr("no {family} drive: put the board in its bootloader, then install again.", family=plan.get("family", "UF2")))
                return
            self.line(tr("Copying to {drive}…", drive=str(drives[0])))
            self._start_job(lambda _say: firmware.copy_uf2(self.firmware_path, drives[0]), lambda _target: self._next())
        return step

    def _run_commands(self, plan, port, erase):
        try:
            commands = firmware.commands(plan, self.firmware_path, port, erase)
        except firmware.FirmwareError as error:
            self._fail(str(error))
            return
        self._steps[:0] = [lambda command=command: self._run(command) for command in commands]
        self._next()

    def _run(self, command, then=None):
        self.line("$ " + " ".join(command))
        process = QProcess(self)
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.readyReadStandardOutput.connect(lambda: self.say(bytes(process.readAllStandardOutput()).decode("utf-8", "replace")))

        def finished(code, status):
            # No deleteLater here: the process goes with the dialog, its parent. Deleted from its own
            # finished, with these closures still holding it, it was now and then destroyed twice and
            # the IDE crashed (a bus error in QObject::~QObject) after the tool had ended.
            self._process = None
            if status != QProcess.NormalExit or code != 0:
                self._fail(tr("{program} ended with code {code}.", program=Path(command[0]).name, code=code))
                return
            (then or self._next)()

        def error(problem):
            if problem == QProcess.FailedToStart:
                self._process = None
                self._fail(tr("{program} did not start.", program=command[0]))
        process.finished.connect(finished)
        process.errorOccurred.connect(error)
        self._process = process
        process.start(command[0], command[1:])

    def _finished(self, plan):
        if plan["method"] == firmware.DFU:
            self.line(tr("Done. Press RESET on the board to start the new firmware."))
        elif plan["method"] == firmware.UF2:
            self.line(tr("Done. The board restarts with the new firmware."))
        else:
            self.line(tr("Done. The board restarts with the new firmware."))
        self._update()

    def restart_in_bootloader(self):
        port = self.selected_port()
        if not port or self.busy():
            return False
        self._release_port()
        self._steps = [lambda: self._run(firmware.bootloader_command(port), then=self._in_bootloader)]
        self._next()
        return True

    def _in_bootloader(self):
        self.line(tr("The board restarts in its bootloader; Refresh when it is there."))
        self._steps = []
        self._update()

    def reject(self):
        if self.busy():
            return
        super().reject()

    def closeEvent(self, event):
        if self.busy():
            event.ignore()
            return
        super().closeEvent(event)
