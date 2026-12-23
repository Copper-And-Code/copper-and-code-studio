# SPDX-License-Identifier: GPL-3.0-or-later
import copy
import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from copper_and_code_studio.core.changes import compare
from copper_and_code_studio.core.boards import compatible, is_plain, portable_profile
from copper_and_code_studio.core.i18n import device_error_text, tr
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.device.service import DeviceError
from copper_and_code_studio.platform import IS_MACOS
from copper_and_code_studio.gen.board_gen import BoardSyntaxError, changed_exports, export_board
from copper_and_code_studio.ui.background import run_in_background
from copper_and_code_studio.ui.document import ExternalChangeError
from copper_and_code_studio.ui.file_watch import ProjectFileWatch
from copper_and_code_studio.ui.turn import ProjectTurn


DEFAULTS_KEY = "defaults/newProject"
FOLLOW_KEY = "files/followOutside"
FOLLOW_PAGE_KEY = "files/followPage"
REVEAL_MS = 1500  # the longest wait for a picture of the page before showing what changed without it
NEW_PROJECT_BOARD = "stm32h7_core_v1_3_1024x600"  # without saved defaults, a new project is for this board


class FilesMixin:
    """Project files: new, open, save, changes made by other programs, defaults, export and build. A part of MainWindow."""

    def new_project(self):
        if not self._confirm_discard():
            return
        self.document.new(self._default_project())
        self.properties.set_selection([])  # another project: nothing is selected in it, even where a name is the same
        self.tabs.setCurrentIndex(0)
        self.output.clear()
        self.errors.clear()

    def open_project_dialog(self):
        """File > Open: a project, or a Python file, which opens in a tab and leaves the project as it is."""
        filters = ";;".join((tr("Projects and Python files (*.json *.py)"), tr("LVGL Projects (*.json)"), tr("Python files (*.py)")))
        path, _filter = QFileDialog.getOpenFileName(self, tr("Open"), str(Path.home()), filters)
        if not path:
            return
        if Path(path).suffix.lower() != ".py":
            self.open_project(path)
        elif self.open_file(path) is not None:
            self.files_panel.set_folder(Path(path).parent)

    def open_project(self, path, confirmed=False):
        """Open the project file path. confirmed says that the question about unsaved changes was already asked."""
        if not confirmed and not self._confirm_discard():
            return False
        try:
            self.document.open(path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            QMessageBox.critical(self, tr("Open Error"), str(exc))
            return False
        self.properties.set_selection([])
        self._add_recent(path)
        self.tabs.setCurrentIndex(0)
        self.output.clear()
        self.errors.clear()
        self._warn_board_not_in_catalog()
        return True

    def _warn_board_not_in_catalog(self):
        """A project keeps a copy of its board: it opens and works when the board was deleted, or imported elsewhere."""
        board = self.document.project.board
        if board and self.profile_store.get(board.get("id")) is None:
            self.output.appendPlainText(tr("The board {name} of this project is not among the boards of the IDE: it was deleted, or imported on another computer. The project keeps its own copy of the board and works with it; import the board again to update it.", name=board.get("name") or board.get("id")))

    def save_project(self, overwrite_external=False):
        if not self.document.path:
            return self.save_project_as()
        try:
            self.document.save(overwrite_external=overwrite_external)
        except ExternalChangeError as exc:
            self.file_watch.check()
            if self._follow():  # written a moment ago, and here there was nothing to save
                return True
            return self._resolve_external_change(exc.deleted)
        except OSError as exc:
            QMessageBox.critical(self, tr("Save Error"), str(exc))
            return False
        self.statusBar().showMessage(tr("Saved: {path}", path=self.document.path), 3000)
        return True

    def _resolve_external_change(self, deleted=False):
        """The file was changed or removed from outside, for example by MCP: nothing is written without a choice."""
        choice = self._ask_external_change(deleted)
        if choice == "reload" and not deleted:
            return self.reload_project()
        if choice == "copy":
            return self.save_project_as(self._copy_name())
        if choice == "overwrite":
            return self.save_project(overwrite_external=True)
        return False

    # ---- The bar over the pages: the file changed while the project is open ----

    def _make_file_watch(self):
        self._load_button = self.notice_bar.add_button(tr("Load It"), self.load_external)
        self._copy_button = self.notice_bar.add_button(tr("Save a copy…"), lambda: self.save_project_as(self._copy_name()))
        self.notice_bar.add_button(tr("Later"), self._put_off_notice)
        self.document.outside_loaded.connect(self._show_what_changed)
        self._reveal_page, self._reveal_from, self._reveal_marks = None, None, []
        self._reveal_timer = QTimer(self, singleShot=True, interval=REVEAL_MS, timeout=self._reveal)
        self._notice_put_off = None
        self._notice_timer = QTimer(self, singleShot=True, interval=100, timeout=self._show_file_notice)
        self._follow_timer = QTimer(self, singleShot=True, interval=100, timeout=self._follow)
        self.file_watch = ProjectFileWatch(self.document, self)
        self.file_watch.changed.connect(self._show_file_notice)
        self.document.modified_changed.connect(self._show_file_notice)
        QGuiApplication.instance().focusWindowChanged.connect(self._look_at_file)

    def _look_at_file(self, focused):
        if focused is not None and focused is self.windowHandle():
            self.file_watch.check()

    def _notice_key(self):
        return self.document.path, self.file_watch.state, self.file_watch.revision

    def _put_off_notice(self):
        """Silent until the file changes again. Saving asks in any case."""
        self._notice_put_off = self._notice_key()
        self._show_file_notice()

    def _toggle_follow(self, enabled):
        self.settings.setValue(FOLLOW_KEY, enabled)
        self._show_file_notice()

    def _show_what_changed(self, before, after):
        """After a version written by others: a line in the Output, a border on the canvas, the page if asked."""
        changes = compare(before, after)
        if not changes:
            return
        self.output.appendPlainText(tr("Changed outside: {changes}", changes=changes.text()))
        self._reveal_marks += [(page.id, [key for key, _name in page.added], [key for key, _name, _what in page.changed]) for page in changes.pages]
        front = self.tabs.currentWidget()
        page_id = next((key for key, (_position, view) in self.designers.items() if view is front), None)
        if self.follow_page_action.isChecked() and changes.page_to_show in self.designers:
            page_id = changes.page_to_show
        self._reveal_page, self._reveal_from = page_id, front
        if page_id is not None and self._request_page_preview(page_id):
            self._reveal_timer.start()
        else:
            self._reveal()

    def _reveal(self):
        """The page to show and the borders, together with the picture of LVGL: before it they would lie on the old one."""
        self._reveal_timer.stop()
        page_id, marks = self._reveal_page, self._reveal_marks
        self._reveal_page, self._reveal_marks = None, []
        if page_id in self.designers and self.tabs.currentWidget() is self._reveal_from:  # unless the person went elsewhere
            self.tabs.setCurrentWidget(self.designers[page_id][1])
        self._reveal_from = None
        for key, added, changed in marks:
            if key in self.designers:
                self.designers[key][1].designer_scene.mark(added, changed)

    def _can_follow(self):
        """Only with nothing to lose here. While the simulator runs the project the change waits."""
        return self.follow_action.isChecked() and self.file_watch.state == "changed" and not self.document.modified and not self.document.read_only

    def _follow(self):
        """Show the version on disk, when the hand is free: the last one, whatever came before it."""
        if not self._can_follow():
            return False
        if not self.turn.hand_free():
            self._follow_timer.start(100)
            return False
        try:
            followed = self.document.apply_external()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):  # being written again
            followed = False
            self._follow_timer.start(200)  # once more, unless the watch finds that it cannot be opened
        self.file_watch.check()
        if followed:
            self._say_loaded()
        return followed

    def _show_file_notice(self, *_ignored):
        if self._can_follow():
            self.notice_bar.show_text("")
            self._follow_timer.start(0)  # not here: the stack of Undo may be in the middle of a step
            return
        if QGuiApplication.mouseButtons() != Qt.NoButton:  # the bar moves the page: not under a widget being dragged
            self._notice_timer.start()
            return
        state, modified, name = self.file_watch.state, self.document.modified, self.document.path.name if self.document.path else ""
        if state is None or self._notice_put_off == self._notice_key():
            self.notice_bar.show_text("")
            return
        if state == "deleted":
            text = tr("{name} was deleted or moved. The project is still open here: Save asks where to write it.", name=name)
        elif state == "unreadable":
            text = tr("{name} changed on disk and the new version cannot be opened: {error}", name=name, error=self.file_watch.detail.splitlines()[0][:160] if self.file_watch.detail else "")
        elif modified:
            text = tr("{name} changed on disk, and here it has unsaved changes.", name=name)
        else:
            text = tr("{name} changed on disk.", name=name)
        self._load_button.setVisible(state == "changed")
        self._load_button.setEnabled(not self.document.read_only)
        self._load_button.setToolTip(tr("Stop the simulator first.") if self.document.read_only else "")
        self._copy_button.setVisible(state != "deleted" and modified)
        self.notice_bar.show_text(text)

    # ---- The bar over the pages: an agent has the turn ----

    def _make_turn(self):
        self._take_button = self.turn_bar.add_button(tr("Take Over"), lambda: self.turn.take())
        self._take_button.setToolTip(tr("You can change the project at once; the agent is told to stop and to ask you."))
        self._give_button = self.turn_bar.add_button(tr("Give Back"), lambda: self.turn.give_back())
        self.turn = ProjectTurn(self.document, self.properties.being_edited, self)
        self.turn.changed.connect(self._show_turn)
        self.offer_bar.add_button(tr("Open"), self._open_offered)
        self.offer_bar.add_button(tr("Not Now"), self.turn.put_off)
        self.turn.elsewhere_changed.connect(self._show_offer)
        self._show_offer()
        self.document.refused.connect(self.turn_bar.stand_out)
        self._show_turn()

    def _show_turn(self):
        if self.turn.taken:
            text = tr("You are working on this project: the agent waits.")
        elif self.turn.agent is not None:
            text = tr("An agent is working on this project.")
        else:
            text = ""
        self._take_button.setVisible(not self.turn.taken)
        self._give_button.setVisible(self.turn.taken)
        self._give_button.setEnabled(not self.document.modified)
        self._give_button.setToolTip(tr("Save the project first: the agent works on the saved file.") if self.document.modified else "")
        self.turn_bar.setToolTip((self.turn.agent or {}).get("client") or "")
        self.turn_bar.show_text(text)

    def _show_offer(self):
        """An agent creates a project, or works on one that is not open here. The IDE never opens it by itself."""
        note = self.turn.elsewhere
        path = Path(note["project"]) if note else None
        self.offer_bar.setToolTip(str(path) if path else "")
        self.offer_bar.show_text(tr("An agent is working on {name}, which is not open here.", name=f"{path.parent.name}/{path.name}") if path else "")

    def _open_offered(self):
        if self.turn.elsewhere is not None and self.open_project(self.turn.elsewhere["project"]):
            self.turn.refresh()

    def load_external(self):
        """Load It in the bar. Nothing is asked: Undo brings back what was here, unsaved changes included."""
        modified = self.document.modified
        try:
            loaded = self.document.apply_external()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            QMessageBox.critical(self, tr("Open Error"), tr("The version on disk cannot be opened; your changes stay in the IDE: {error}", error=exc))
            return False
        self.file_watch.check()
        if loaded:
            self._say_loaded(tr("Undo brings back your unsaved changes.") if modified else "")
        return loaded

    def _say_loaded(self, more=""):
        text = more or tr("{name} changed on disk: this is the new version.", name=self.document.path.name)
        if self.device_app_active:  # the board still has the version before
            text = (more + " " if more else "") + tr("The project changed outside the IDE: press F5 to send it to the board.")
        self.statusBar().showMessage(text, 8000)

    def _copy_name(self):
        """A free name next to the file: the copy must not land on another project."""
        path = self.document.path
        candidate = path.with_name(f"{path.stem}-{tr('copy')}{path.suffix}")
        number = 2
        while candidate.exists():
            candidate = path.with_name(f"{path.stem}-{tr('copy')}-{number}{path.suffix}")
            number += 1
        return candidate

    def _ask_external_change(self, deleted=False):
        """reload, copy, overwrite or None to cancel. A removed file cannot be reloaded."""
        if deleted:
            box = QMessageBox(QMessageBox.Warning, tr("File deleted by another program"), tr("{name} was deleted or moved outside the IDE after it was opened.", name=self.document.path.name), parent=self)
            box.setInformativeText(tr("Recreate the file: saves it again where it was. Save a copy: saves the project in another file."))
            buttons = {
                box.addButton(tr("Recreate the file"), QMessageBox.AcceptRole): "overwrite",
                box.addButton(tr("Save a copy…"), QMessageBox.ActionRole): "copy",
            }
            box.addButton(QMessageBox.Cancel)
            box.setDefaultButton(box.button(QMessageBox.Cancel))
            box.exec()
            return buttons.get(box.clickedButton())
        box = QMessageBox(QMessageBox.Warning, tr("File changed by another program"), tr("{name} was changed outside the IDE after it was opened, for example by an MCP agent or from the command line. Saving now would lose those changes.", name=self.document.path.name), parent=self)
        if self.document.modified:
            box.setInformativeText(tr("Reload: opens the version on disk; the unsaved changes made here and the undo history are lost. Save a copy: keeps your changes in another file and leaves this one untouched. Overwrite: replaces the version on disk with yours."))
        else:
            box.setInformativeText(tr("Reload: opens the version on disk. Save a copy: keeps the IDE's version in another file. Overwrite: replaces the version on disk with the IDE's."))
        buttons = {
            box.addButton(tr("Reload"), QMessageBox.DestructiveRole if self.document.modified else QMessageBox.AcceptRole): "reload",
            box.addButton(tr("Save a copy…"), QMessageBox.ActionRole): "copy",
            box.addButton(tr("Overwrite"), QMessageBox.DestructiveRole): "overwrite",
        }
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(box.button(QMessageBox.Cancel))
        box.exec()
        return buttons.get(box.clickedButton())

    def reload_project(self):
        try:
            self.document.reload()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            # A broken outside file must not cost the changes made here.
            QMessageBox.critical(self, tr("Open Error"), tr("The version on disk cannot be opened; your changes stay in the IDE: {error}", error=exc))
            return False
        self.output.clear()
        self.errors.clear()
        self.statusBar().showMessage(tr("Reloaded: {path}", path=self.document.path), 3000)
        return True

    def save_project_as(self, suggested=None):
        # The IDE asks to confirm an existing file, the same on every system: a native dialog may not.
        path, _filter = QFileDialog.getSaveFileName(self, tr("Save Project"), str(suggested or self.document.path or Path.home() / "project.json"), tr("LVGL Projects (*.json)"), "", QFileDialog.DontConfirmOverwrite)
        if not path:
            return False
        target = Path(path)
        own_file = self.document.path is not None and target.resolve() == self.document.path.resolve()
        if target.exists() and not own_file:
            answer = QMessageBox.question(self, tr("Save Project"), tr("{name} already exists. Replace it with this project?", name=target.name), QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return False
        try:
            self.document.save(path)
        except ExternalChangeError as exc:
            return self._resolve_external_change(exc.deleted)  # the same file was chosen, changed from outside
        except OSError as exc:
            QMessageBox.critical(self, tr("Save Error"), str(exc))
            return False
        self._add_recent(path)
        return True

    def _confirm_discard(self):
        if not self.document.modified:
            return True
        answer = QMessageBox.question(self, tr("Unsaved Changes"), tr("Save changes?"), QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if answer == QMessageBox.Cancel:
            return False
        return self.save_project() if answer == QMessageBox.Save else True

    def _add_recent(self, path):
        recent = self.settings.value("recentFiles", [], list)
        path = str(Path(path).resolve())
        self.settings.setValue("recentFiles", [path] + [item for item in recent if item != path][:9])

    def _populate_recent(self):
        self.recent_menu.clear()
        for path in self.settings.value("recentFiles", [], list):
            self.recent_menu.addAction(path, lambda checked=False, value=path: self.open_project(value))

    def _update_title(self):
        marker = "*" if self.document.modified else ""
        name = self.document.path.name if self.document.path else self.document.project.projectName
        self.setWindowTitle(f"{marker}{name} — Copper and Code Studio")

    def build_executable(self, single_file=False):
        if self._building or not self.save_project():
            return False
        from copper_and_code_studio.build.release import build_release
        base = self._project_dir()
        project = copy.deepcopy(self.document.project)
        self._building = True
        self.build_action.setEnabled(False)
        self.single_file_action.setEnabled(False)
        self.statusBar().showMessage(tr("Building the executable…"))
        def finished(succeeded, result):
            self._building = False
            self.build_action.setEnabled(True)
            self.single_file_action.setEnabled(True)
            if succeeded:
                self.output.appendPlainText(tr("Standalone executable created: {runner}", runner=result))
                self.statusBar().showMessage(tr("Build completed: {path}", path=result.parent), 5000)
            else:
                self.append_error(str(result))
                self.statusBar().showMessage(tr("Build failed"), 5000)
        if single_file:
            run_in_background(self, lambda: build_release(project, "micropython", base / "dist", "release", single_file=True), finished)
        else:
            run_in_background(self, lambda: build_release(project, "micropython", base / "dist"), finished)
        return True

    def build_single_file(self):
        if IS_MACOS:
            self.append_error(tr("A single-file executable cannot be made for a Mac: Apple's signature does not accept a launcher with the game added at its end. Build Executable makes a folder"))
            return False
        return self.build_executable(single_file=True)

    def program_in_browser(self, entry=None):
        """A program without pages as a web page, kept with its simulator data, opened in the browser."""
        if self._building:
            return False
        if self._plain_session():  # the page is the display: it has no terminal for a board without one
            self.append_error(tr("Run in the Browser shows the display of a program: disconnect from the board without LVGL first."))
            return False
        if entry is None:
            last = self.current_python_file() or self._last_program()
            path, _filter = QFileDialog.getOpenFileName(self, tr("Run in the Browser"), str(last or ""), tr("MicroPython program (*.py)"))
            if not path:
                return False
            entry = path
        entry = Path(entry)
        if not self.save_files_in(entry.parent):
            return False
        self.files_panel.set_folder(entry.parent)
        self.settings.setValue("simulator/program", str(entry))
        from copper_and_code_studio.build.program import program_board, program_dir
        from copper_and_code_studio.build.web import build_program_web, serve
        board, width, height = program_board()
        self._building = True
        self.program_web_action.setEnabled(False)
        self.statusBar().showMessage(tr("Building the web version…"))
        def finished(succeeded, result):
            self._building = False
            self.program_web_action.setEnabled(True)
            if not succeeded:
                self.append_error(str(result))
                self.statusBar().showMessage(tr("Web version failed"), 5000)
                return
            if self._web_server is not None:
                self._web_server.shutdown()
            self._web_server, url = serve(result)
            self.output.appendPlainText(tr("Web version in {path}: to publish it, copy the folder to a static host.", path=result))
            self.statusBar().showMessage(tr("Open at {url}", url=url), 5000)
            QDesktopServices.openUrl(QUrl(url))
        run_in_background(self, lambda: build_program_web(entry, program_dir(entry.parent) / "web", width, height, board), finished)
        return True

    def open_in_browser(self):
        """Create the web version in dist/<project>-web/ and open it: the folder can then be published as it is."""
        if self._building or not self.save_project():
            return False
        from copper_and_code_studio.build.web import build_web, serve
        base = self._project_dir()
        project = copy.deepcopy(self.document.project)
        self._building = True
        self.web_action.setEnabled(False)
        self.statusBar().showMessage(tr("Building the web version…"))
        def finished(succeeded, result):
            self._building = False
            self.web_action.setEnabled(True)
            if not succeeded:
                self.append_error(str(result))
                self.statusBar().showMessage(tr("Web version failed"), 5000)
                return
            if self._web_server is not None:
                self._web_server.shutdown()
            self._web_server, url = serve(result)
            self.output.appendPlainText(tr("Web version in {path}: to publish it, copy the folder to a static host.", path=result))
            self.statusBar().showMessage(tr("Open at {url}", url=url), 5000)
            QDesktopServices.openUrl(QUrl(url))
        run_in_background(self, lambda: build_web(project, base / "dist"), finished)
        return True

    def _default_project(self):
        """A new project: the defaults saved by the user, or else the STM32H7_CORE V1.3 at 1024x600, run in the simulator."""
        project = Project()
        try:
            defaults = json.loads(self.settings.value(DEFAULTS_KEY, "") or "{}") or {"board": NEW_PROJECT_BOARD}
            profile = self.profile_store.get(defaults.get("board"))
            if profile and not is_plain(profile):
                project.board = portable_profile(profile)
                project.set_display_size(profile["logicalWidth"], profile["logicalHeight"])
            elif defaults.get("width"):
                project.set_display_size(defaults["width"], defaults["height"])
            project.runTarget = defaults.get("runTarget")
        except (AttributeError, KeyError, TypeError, ValueError):
            return Project()
        return project

    def save_new_project_defaults(self):
        project = self.document.project
        self.settings.setValue(DEFAULTS_KEY, json.dumps({"board": project.board["id"] if project.board else None, "runTarget": project.runTarget, "width": project.display.width, "height": project.display.height}))
        self.statusBar().showMessage(tr("Default for new projects: {target}", target=self.run_selector.label()), 5000)

    def clear_new_project_defaults(self):
        self.settings.remove(DEFAULTS_KEY)
        self.statusBar().showMessage(tr("Default removed"), 5000)

    def _export_directory(self, name, title):
        if self.document.path:
            return self.document.path.parent / name
        chosen = QFileDialog.getExistingDirectory(self, title, str(Path.home()))
        return Path(chosen) if chosen else None

    def _show_export(self, title, message, detail, directory):
        self.output.appendPlainText(message)
        self.statusBar().showMessage(message, 5000)
        box = QMessageBox(QMessageBox.Information, title, message, QMessageBox.Close, self)
        box.setInformativeText(detail)
        open_folder = box.addButton(tr("Open Folder"), QMessageBox.ActionRole)
        box.exec()
        if box.clickedButton() is open_folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))

    def _export_profile(self):
        """The board of the project, or a choice among those with the same resolution."""
        profile = self._board_profile()
        if profile:
            return profile
        project = self.document.project
        boards = [item for item in self.profile_store.profiles() if compatible(project, item)]
        if not boards:
            self.append_error(tr("No board at {width}×{height}: change the project resolution.", width=project.display.width, height=project.display.height))
            return None
        names = [f"{item['name']} — {item['id']}" for item in boards]  # two profiles can have the same name
        name, accepted = QInputDialog.getItem(self, tr("Export MicroPython Code"), tr("The code depends on the board. Which board?"), names, 0, False)
        if not accepted:
            return None
        profile = portable_profile(boards[names.index(name)])
        return profile

    def export_python(self):
        profile = self._export_profile()
        if profile is None:
            return False
        directory = self._export_directory("export_py", tr("Choose the folder for the MicroPython code"))
        if directory is None:
            return False
        changed = changed_exports(directory)
        if changed:
            answer = QMessageBox.warning(self, tr("Export MicroPython Code"), tr("These files changed after the last export and will be overwritten:\n{files}", files="\n".join(changed)), QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
            if answer != QMessageBox.Yes:
                return False
        try:
            generated = export_board(self.document.project, profile, directory)
        except BoardSyntaxError as exc:
            self._device_failed(DeviceError(exc.code, json.dumps(exc.errors, ensure_ascii=False), exc.errors))
            return False
        except ValueError as exc:
            code, _separator, detail = str(exc).partition(":")
            self.append_error(device_error_text(code, detail))
            return False
        except OSError as exc:
            self.append_error(str(exc))
            return False
        self._show_warnings(generated["warnings"])
        message = tr("MicroPython code for {board} exported to {path}", board=profile["name"], path=directory)
        self._show_export(tr("Export MicroPython Code"), message, tr("Copy the files to a folder on the board and run app_main.py. The board needs the LVGL firmware with display_driver."), directory)
        return True

    def export_c(self):
        directory = self._export_directory("export_c", tr("Choose the folder for the C code"))
        if directory is None:
            return False
        from copper_and_code_studio.gen.gen_c import generate_c
        try:
            generated = generate_c(self.document.project, directory, portable=True)
        except (OSError, ValueError) as exc:
            self.append_error(str(exc))
            return False
        self._show_warnings(generated["warnings"])
        self._show_export(tr("Export C Code"), tr("C code exported to {path}", path=directory), tr("Write the handlers in ui_events.c: the Python code is there as a comment, and your code is kept on future exports."), directory)
        return True
