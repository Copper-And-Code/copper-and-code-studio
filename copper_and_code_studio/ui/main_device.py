# SPDX-License-Identifier: GPL-3.0-or-later
import copy
import json
import threading

from PySide6.QtWidgets import QDialog, QDockWidget, QInputDialog, QMessageBox

from copper_and_code_studio.build.compiler import traceback_errors
from copper_and_code_studio.core.boards import is_plain, portable_profile
from copper_and_code_studio.core.i18n import device_error_text, tr
from copper_and_code_studio.device import firmware
from copper_and_code_studio.device.service import DeviceError
from copper_and_code_studio.gen import live
from copper_and_code_studio.ui.device_files import UploadFilesDialog, protected_targets, run_line, shadowed_modules
from copper_and_code_studio.ui.device_panel import DeviceWorker, SelectDeviceDialog, UploadProgress
from copper_and_code_studio.ui.firmware_dialog import InstallFirmwareDialog
from copper_and_code_studio.ui.run_target import board_target
from copper_and_code_studio.ui.menus import add_section


LIVE_DELAY_MS = 500


class DeviceMixin:
    """Board: connection, upload, console, live update and autostart. A part of MainWindow."""

    def _toggle_live(self, enabled):
        self.settings.setValue("device/live", enabled)
        self._schedule_live()

    def _remember_live_page(self):
        view = self._active_designer()
        if view is not None:  # from Code or Simulator the last open page stays
            self._live_page_id = view.designer_scene.page.id

    def _schedule_live(self, *_ignored):
        self._remember_live_page()
        if self.live_action.isChecked() and self.device_app_active and self._live_upload_key is not None and not self._changed_outside():
            self._live_timer.start()

    def _changed_outside(self):
        """A board does not move by itself: once a version written by others is here, only an upload sends it."""
        if self.document.outside_changes == self._live_outside:
            return False
        self._live_timer.stop()
        self.statusBar().showMessage(tr("The project changed outside the IDE: press F5 to send it to the board."), 8000)
        return True

    def _live_page(self):
        self._remember_live_page()
        pages = self.document.project.pages
        ids = [page.id for page in pages]
        page_id = self._live_page_id if self._live_page_id in ids else self.document.project.currentPageId
        return ids.index(page_id) if page_id in ids else 0

    def _send_live(self):
        if not self.live_action.isChecked() or not self.device_app_active or self._live_upload_key is None or self._changed_outside():
            return
        if self._worker is not None:
            self._live_timer.start()
            return
        project = copy.deepcopy(self.document.project)
        if live.upload_key(project) != self._live_upload_key:
            self.statusBar().showMessage(tr("The code changed: press F5 to send it to the board."), 5000)
            return
        page = self._live_page()
        key = live.design_key(project, page)
        if key == self._live_design_key:
            return
        operation = lambda: self.device.live_update(live.live_script(project, page), cancel=self._device_cancel)
        def completed(_output):
            self._live_design_key = key
            self.statusBar().showMessage(tr("Board updated."), 3000)
        self._device_task(operation, completed)

    def _console_skipped(self, count):
        self.device_console.message(tr("{count} characters not shown: the board writes faster than the console can show", count=count))

    def _device_output(self, text):
        self.device_console.append(text)
        self._device_trace = (self._device_trace + text)[-20000:]
        if not self._device_sourcemap:
            return
        for mapped in self._trace_rows(traceback_errors(self._device_trace, self._device_sourcemap, {module.name for module in self.document.project.modules})):
            key = (mapped["file"], mapped["line"])
            if key in self._device_mapped_traces:
                continue
            self._device_mapped_traces.add(key)
            self._add_error_row(mapped)

    def _board_entries(self):
        profiles = self.profile_store.display_profiles()  # a board without LVGL runs no project
        board = self.document.project.board
        if board and all(profile["id"] != board["id"] for profile in profiles):
            profiles.insert(0, board)
        return [(profile["id"], profile["name"], self._port_for(profile["id"])) for profile in profiles]

    def _port_for(self, profile_id):
        if profile_id not in self._ports:
            self._ports[profile_id] = self.settings.value(f"device/ports/{profile_id}", "")
        return self._ports[profile_id]

    @property
    def selected_port(self):
        board = self._session_profile()
        return self._port_for(board["id"]) if board else ""

    @selected_port.setter
    def selected_port(self, port):
        self._ports[self._session_profile()["id"]] = port

    def _remember_port(self, port):
        self.selected_port = port
        self.settings.setValue(f"device/ports/{self._session_profile()['id']}", port)

    def _sync_device_session(self):
        """A session is valid only for the profile it was opened with."""
        if self._worker is None and self.device.port and self.device.profile is not None and self.device.profile != self._session_profile():
            self.device.disconnect()
            self.device_app_active = False
            self._device_info = None

    def _board_profile(self):
        return portable_profile(self.document.project.board)

    def _session_profile(self):
        """The board a connection is opened with: a board without LVGL chosen with Connect to, else the project's."""
        return self._session_choice or self._board_profile()

    def _plain_session(self):
        return is_plain(self._session_choice)

    def _plain_session_label(self):
        """The board without LVGL in use, as the selector next to Start shows it; None with the project's board."""
        return f"{self._session_choice['name']} · {self.device.port or self.selected_port or tr('no port')}" if self._plain_session() else None

    def choose_run_target(self, target):
        """The selector next to Start: any choice there ends the session with a board without LVGL."""
        if self._worker is not None and self._plain_session():
            return False
        if not self.select_run_target(target):
            return False
        if self._plain_session():
            if self.device.port:
                self.connect_disconnect()
            self._session_choice = None
            self._update_device_actions()
        return True

    def connect_to_entries(self):
        """The boards Device > Connect to offers: the project's first, then the others, those without LVGL apart."""
        board = self.document.project.board
        profiles = self.profile_store.profiles()
        first = [profile for profile in profiles if board and profile["id"] == board["id"]]
        others = [profile for profile in profiles if not (board and profile["id"] == board["id"])]
        return first + [profile for profile in others if not is_plain(profile)], [profile for profile in others if is_plain(profile)]

    def _rebuild_connect_to(self):
        menu = self.connect_to_menu
        menu.clear()
        with_lvgl, without = self.connect_to_entries()
        current = self.device.profile["id"] if self.device.port and self.device.profile else None
        for title, profiles in ((tr("With LVGL"), with_lvgl), (tr("Without LVGL"), without)):
            if profiles:
                add_section(menu, title)
            for profile in profiles:
                action = menu.addAction(profile["name"], lambda profile_id=profile["id"]: self.connect_to(profile_id))
                action.setCheckable(True)
                action.setChecked(profile["id"] == current)

    def connect_to(self, profile_id):
        """Open a session with a board. One with LVGL becomes the project's board, as in the run target menu;
        one without LVGL is only the session's: it serves files and programs, the project keeps its board."""
        profile = self.profile_store.get(profile_id)
        if profile is None or self._worker is not None:
            return False
        if is_plain(profile):
            choice = portable_profile(profile)
        else:
            if (self.document.project.board or {}).get("id") != profile_id or not self.run_target.is_board:
                if not self.select_run_target(board_target(profile_id)):
                    return False
            choice = None
        if self.device.port and self.device.profile != (choice or self._board_profile()):
            self.device.disconnect()
            self.device_app_active = False
            self._device_info = None
        self._session_choice = choice
        self._update_device_actions()
        return self._with_connection(lambda: True)

    def _update_device_actions(self):
        if not hasattr(self, "run_selector"):
            return
        busy = self._worker is not None and not self._worker_background  # the Files panel reading does not lock the IDE
        connected = bool(self.device.port)
        plain = self._plain_session()  # a board without LVGL: files and programs, no project
        board = self.run_target.is_board
        files = board or plain
        no_project = tr("This board has no LVGL: it runs programs, not projects with pages. Use Upload Files and Run File on Board.") if plain else ""
        running = self.sim_panel.running
        self.run_selector.setText(self.run_selector.label())
        self.run_action.setEnabled(not busy and not running)
        self.run_action.setToolTip(tr("Run on: {target}", target=self.run_selector.label()))
        self.stop_action.setEnabled(not busy and (running or (connected and (plain or (board and self.device_app_active)))))
        self.board_stop_action.setEnabled(not busy and connected and (self.device_app_active or plain))
        self.restart_action.setEnabled(not board and not busy)
        self.run_program_action.setEnabled(not running)
        self.upload_action.setEnabled(not busy and board and not plain)
        self.upload_run_action.setEnabled(not busy and board and not plain)
        for action in (self.upload_action, self.upload_run_action, self.autostart_install_action, self.autostart_remove_action):
            action.setToolTip(no_project)  # empty: Qt shows the action's text
        self.upload_files_action.setEnabled(not busy and files)
        self.run_file_action.setEnabled(not busy and files)
        self.device_info_action.setEnabled(not busy and connected)
        self.install_firmware_action.setEnabled(not busy)
        self.device_restart_action.setEnabled(not busy and connected)
        self.autostart_install_action.setEnabled(not busy and connected and not plain)
        self.autostart_remove_action.setEnabled(not busy and connected and not plain)
        self.select_device_action.setEnabled(not busy and files)
        self.connect_to_menu.setEnabled(not busy)
        self.connect_action.setText(tr("Disconnect") if connected else tr("Connect"))
        self.connect_action.setEnabled(not busy and (connected or files))
        self.project_settings_action.setEnabled(not running and not self.device_app_active and not busy)
        current = self.document.project.board
        catalog = self.profile_store.get(current["id"]) if current else None
        self.update_profile_action.setEnabled(bool(current and catalog and not busy))
        live = connected and not busy and self.device.console_live
        reason = "" if live else tr("IDE operation in progress…") if busy else self._console_problem or tr("Console not available.") if connected else tr("Board not connected")
        self.device_console.set_ready(live, reason)
        self.device_console.set_busy(busy)
        self.files_panel.board.set_connected(connected, self.device.port or "")
        if not busy:
            self.files_panel.board.ensure_listed()
        self.disconnect_button.setVisible(connected or files)
        if connected:
            state = tr("{port} does not answer: is the board plugged in?") if self._port_lost else tr("Connected to {port}")
            self.device_status.setText(state.format(port=self.device.port) + (" · " + self._session_choice["name"] if plain else "") + (" · " + tr("app active") if self.device_app_active else ""))
        else:
            self.device_status.setText(tr("Board not connected") if board else "")

    def _device_task(self, operation, success=None, background=False, failed=None):
        """Run an operation on the board in a thread. One at a time: while a background one runs (the Files
        panel reading the board), an operation of the user waits for it instead of being refused."""
        if self._worker is not None:
            if self._worker_background and not background and self._deferred is None:
                self._deferred = (operation, success)
                return True
            return False
        self._worker_background = background
        self._device_cancel = threading.Event()
        worker = DeviceWorker(operation, self)
        self._worker = worker
        worker.succeeded.connect(lambda result: self._device_succeeded(result, success))
        worker.failed.connect(self._device_failed)
        if failed is not None:
            worker.failed.connect(failed)
        worker.progress.connect(self._upload_reported)
        worker.finished.connect(self._device_finished)
        worker.finished.connect(worker.deleteLater)
        self._update_device_actions()
        worker.start()
        return True

    def _upload_reported(self, sent, total, name, size):
        if self._upload_progress is not None:
            self._upload_progress.report(sent, total, name, size)

    def _close_upload_progress(self):
        dialog, self._upload_progress = self._upload_progress, None
        if dialog is not None:
            dialog.finish()

    def _device_succeeded(self, result, callback):
        if callback:
            callback(result)

    def _device_failed(self, error):
        self._device_next = None
        note = getattr(error, "note", "")
        text = device_error_text(error.code, error.output, note) if isinstance(error, DeviceError) else str(error)
        if getattr(error, "app_stopped", False):  # the upload had reset the board: what ran there no longer does
            self.device_app_active = False
        self.device_console.message(text)
        self._show_warnings(getattr(error, "warnings", []))
        if isinstance(error, DeviceError) and error.errors:
            for mapped in error.errors:
                self._add_error_row(mapped)
        else:
            self.append_error(tr("Device Error") + ": " + text)
        self.statusBar().showMessage(tr("Device Error") + (f": {note}" if note else ""), 0 if note else 5000)

    def _device_finished(self):
        worker = self.sender()
        if worker is not self._worker:
            return
        if not self._worker_background:  # an upload waiting behind a background task keeps its window
            self._close_upload_progress()
        self._device_cancel = None
        self._worker = None
        self._worker_background = False
        following, self._device_next = self._device_next, None
        if following is None and self._deferred is not None:
            (operation, success), self._deferred = self._deferred, None
            following = lambda: self._device_task(operation, success)
        self._sync_device_session()
        if not following:
            self._start_device_console()
        self._update_device_actions()
        if following:
            following()
            if self._worker is None and not self.device.console_live:
                # What followed used the board without a task of its own (Connect does nothing more): the console starts now.
                self._start_device_console()
                self._update_device_actions()
        else:
            self._run_board_pending()  # what the Files panel asked while the board was busy

    def cancel_device_operation(self):
        if self._device_cancel:
            self._device_cancel.set()
            self.statusBar().showMessage(tr("Cancelling after the current command…"))

    def _choose_port(self, ports, continuation=None):
        dialog = SelectDeviceDialog(ports, self.selected_port, self)
        if dialog.exec() != QDialog.Accepted or not dialog.selected_port():
            return
        port = dialog.selected_port()
        if self.device.port and self.device.port != port:
            self.device.disconnect()
            self.device_app_active = False
            self._device_info = None
        self._remember_port(port)
        self._update_device_actions()
        if continuation:
            self._device_next = continuation

    def select_device(self):
        if not self._session_profile():
            return False
        return self._device_task(self.device.list_ports, self._choose_port)

    def _with_connection(self, action):
        """Run action on the board, opening the connection first if it is missing."""
        if self.device.port:
            return action()
        if not self._session_profile():
            self.append_error(tr("Select a board profile in the project settings."))
            return False
        if self.selected_port:
            return self._connect(action)
        def found(ports):
            if len(ports) == 1:
                self._remember_port(ports[0]["port"])
                self._update_device_actions()
                self._device_next = lambda: self._connect(action)
            else:
                self._choose_port(ports, lambda: self._connect(action))
        return self._device_task(self.device.list_ports, found)

    def _connect(self, action):
        profile = self._session_profile()
        port = self.selected_port
        def connected(info):
            self.device_app_active = False
            self._device_info = info
            self._remember_board_memory(info)
            self._show_budget()
            self.device_console.message(json.dumps(info, ensure_ascii=False, indent=2))
            if info.get("compatible"):
                self._device_next = action
            elif is_plain(profile):
                self.append_error(tr("The board does not have what its profile asks: {missing}", missing=", ".join(info.get("missingRequirements", []))))
            else:
                self.append_error(tr("Firmware or resolution is incompatible with the profile."))
        return self._device_task(lambda: self.device.connect(port, profile), connected)

    def connect_disconnect(self):
        if self.device.port:
            self.device.disconnect()
            self.device_app_active = False
            self._device_info = None
            self._session_choice = None  # the next Connect is the project's board again
            self._update_device_actions()
            return True
        return self._with_connection(lambda: True)

    def show_device_info(self):
        def completed(info):
            self._device_info = info
            self._remember_board_memory(info)
            self._show_budget()
            self.device_console.message(json.dumps(info, ensure_ascii=False, indent=2))
        return self._device_task(self.device.info, completed)

    def upload_board(self, run=False):
        if self._plain_session():
            self.append_error(tr("This board has no LVGL: it runs programs, not projects with pages. Use Upload Files and Run File on Board."))
            return False
        if not self.run_target.is_board or not self.save_project():
            return False
        return self._with_connection(lambda: self._upload(run))

    def _upload(self, run):
        project = copy.deepcopy(self.document.project)
        base = self._project_dir()
        output = base / "build" / "board" / project.board["id"]
        self.errors.clear()
        self.statusBar().showMessage(tr("Uploading…"))
        outside = self.document.outside_changes  # one that comes during the upload is not on the board
        operation = lambda: self.device.upload(project, output, run=run, progress=self._worker.progress.emit, cancel=self._device_cancel)
        def completed(result):
            self._show_warnings(result.get("warnings", []))
            if self._upload_progress is not None:  # the next upload to this board starts from the speed seen now
                self.settings.setValue(self._upload_rate_key, self._upload_progress.rate)
            self._device_sourcemap = result.get("sourcemap")
            self._device_trace = ""
            self._device_mapped_traces.clear()
            self._device_output(result.get("output", ""))
            self.device_app_active = bool(run and result.get("active"))
            self._live_outside = outside
            self._live_upload_key = live.upload_key(project) if self.device_app_active else None
            self._live_design_key = live.design_key(project, next((index for index, page in enumerate(project.pages) if page.id == project.currentPageId), 0)) if self.device_app_active else None
            message = tr("Board application started; the LVGL timer remains active after bootstrap.") if run else tr("Upload completed")
            if result.get("reused"):
                message += " " + tr("{reused} of {count} files were already on the board and were not sent again.", reused=len(result["reused"]), count=len(result.get("files", [])))
            self.statusBar().showMessage(message, 5000)
            self.device_console.message(message)
        if not self._device_task(operation, completed):
            return False
        self._upload_rate_key = f"device/uploadRate/{project.board['id']}"
        self._upload_progress = UploadProgress(self, rate=self.settings.value(self._upload_rate_key, 0, type=float))
        self._upload_progress.cancelRequested.connect(self.cancel_device_operation)
        return True

    def _console_closed(self):
        """The port went away: the session stays, since a board that restarts comes back, and the status says so."""
        self._port_lost = not self.device.console_live  # a console opened meanwhile is another one
        self._update_device_actions()

    def _start_device_console(self):
        """The console follows the board whenever it is connected and the IDE is not using it."""
        if not self.device.port or self._worker is not None:
            return False
        self._console_problem = ""
        try:
            started = self.device.start_console(self._console_pump.push, interactive=True, on_closed=self.consoleClosed.emit)
            self._port_lost = False
            return started
        except DeviceError as exc:
            self._port_lost = True
            self._console_problem = tr("Console not available: {error}", error=device_error_text(exc.code, exc.output))
            return False

    def console_write(self, data):
        try:
            self.device.write(data)
        except DeviceError as exc:
            self.device_console.message(device_error_text(exc.code, exc.output))
            self._update_device_actions()

    def stop_board(self):
        def stopped(output):
            self.device_app_active = False
            self.device_console.append(output)
            self.statusBar().showMessage(tr("Board stopped") if self._plain_session() else tr("Board stopped; the last image may remain visible."), 5000)
        return self._device_task(self.device.stop, stopped)

    def restart_device(self):
        self.device_app_active = False
        return self._device_task(self.device.restart, lambda output: self.device_console.append(output))

    # ---- Files and programs outside the project ----

    def upload_files(self):
        dialog = UploadFilesDialog(self.settings, self, root=self._board_program_root() if self._plain_session() else None)
        if dialog.exec() != QDialog.Accepted:
            return False
        items, destination, compile_python = dialog.choice()
        return self._confirm_and_upload_files(items, destination, compile_python)

    def _confirm_and_upload_files(self, items, destination, compile_python=False, then=None):
        """Upload after asking about files the board runs at power-on; then runs once the board is free again."""
        protected = protected_targets(items, destination)
        if protected:
            answer = QMessageBox.question(self, tr("Upload Files"), tr("The board runs these files at power-on, and they will be replaced:\n{files}\n\nContinue?", files="\n".join(protected)))
            if answer != QMessageBox.Yes:
                return False
        return self._with_connection(lambda: self._check_names_then_upload(items, destination, compile_python, then))

    def _check_names_then_upload(self, items, destination, compile_python, then):
        """A folder that would hide a module of the same name is asked about first."""
        def listing():
            try:
                return self.device.list_dir(destination)
            except DeviceError:
                return []  # a folder that the upload creates
        def listed(entries):
            names = shadowed_modules(items, entries)
            if names:
                lines = "\n".join(f"{name}/ — {name}.py" for name in names)
                question = tr("In {folder} on the board a folder and a module would have the same name:\n{names}\n\n`import` finds the folder, not the module. Upload anyway?", folder=destination, names=lines)
                if QMessageBox.question(self, tr("Upload Files"), question) != QMessageBox.Yes:
                    return
            self._device_next = lambda: self._upload_files(items, destination, compile_python, then)
        return self._device_task(listing, listed)

    def _upload_files(self, items, destination, compile_python, then=None):
        board = self._session_profile()["id"]
        operation = lambda: self.device.upload_files(items, destination, compile_python, progress=self._worker.progress.emit, cancel=self._device_cancel)
        def completed(result):
            self._show_warnings(result["warnings"])
            if self._upload_progress is not None:
                self.settings.setValue(self._upload_rate_key, self._upload_progress.rate)
            message = tr("{count} files copied to {folder} on the board.", count=len(result["files"]), folder=result["destination"])
            self.device_console.message(message)
            self.files_panel.board.reload_folder(result["destination"])
            self.statusBar().showMessage(message, 5000)
            if then:
                self._device_next = then  # after the upload has finished and the board is free
        if not self._device_task(operation, completed):
            return False
        self._upload_rate_key = f"device/uploadRate/{board}"
        self._upload_progress = UploadProgress(self, rate=self.settings.value(self._upload_rate_key, 0, type=float))
        self._upload_progress.cancelRequested.connect(self.cancel_device_operation)
        return True

    def run_file_on_board(self, text=None):
        if text is None:
            plain = self._plain_session()
            key = "device/plainRunFile" if plain else "device/runFile"
            last = self.settings.value(key, self._board_program_root().rstrip("/") + "/main.py" if plain else "/flash/main.py")
            text, accepted = QInputDialog.getText(self, tr("Run File on Board"), tr("A file of the board, such as /flash/shell.py, or a line of Python:"), text=last)
            if not accepted or not text.strip():
                return False
        self.settings.setValue("device/plainRunFile" if self._plain_session() else "device/runFile", text.strip())
        return self._with_connection(lambda: self._run_on_board(text))

    def _run_on_board(self, text):
        """Typed at the board's prompt through the console, so that the program reads its keys from there."""
        if not self.device.console_live and not self._start_device_console():
            self.device_console.message(self._console_problem or tr("Console not available."))
            self._update_device_actions()
            return False
        self._update_device_actions()
        self.console_write(b"\x03" + run_line(text).encode("utf-8") + b"\r")  # Ctrl-C first: a program already running stops
        dock = self.findChild(QDockWidget, "deviceConsoleDock")
        if dock is not None:
            dock.raise_()
        self.device_console.terminal.setFocus()
        return True

    def install_autostart(self):
        project = copy.deepcopy(self.document.project)
        answer = QMessageBox.question(self, tr("Install Autostart…"), tr("/main.py on the board will be replaced. An existing main.py will be backed up locally; boot.py will not be changed. Continue?"))
        if answer != QMessageBox.Yes:
            return False
        return self._device_task(lambda: self.device.install_autostart(project), lambda result: self.statusBar().showMessage(tr("Autostart installed"), 5000))

    def remove_autostart(self):
        project = copy.deepcopy(self.document.project)
        answer = QMessageBox.question(self, tr("Remove Autostart…"), tr("Remove only the recognizable IDE launcher and restore any previous main.py?"))
        if answer != QMessageBox.Yes:
            return False
        return self._device_task(lambda: self.device.remove_autostart(project), lambda result: self.statusBar().showMessage(tr("Autostart removed"), 5000))

    def _release_port_for_firmware(self):
        """A firmware tool needs the port: the IDE closes its connection to the board."""
        if self.device.port:
            self.device.disconnect()
            self.device_app_active = False
            self._device_info = None
            self._update_device_actions()

    def install_firmware(self):
        if self._worker is not None:
            return False
        boards = [(profile["id"], profile["name"]) for profile in self.profile_store.profiles() if firmware.plan_for(profile["id"])]
        current = self.document.project.board["id"] if self.document.project.board else None
        ports = {profile_id: self._port_for(profile_id) for profile_id, _name in boards}
        dialog = InstallFirmwareDialog(boards, current, ports, self._release_port_for_firmware, self)
        dialog.exec()
        dialog.deleteLater()  # with the processes of its tools; closing only hides it
        return True
