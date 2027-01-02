# SPDX-License-Identifier: GPL-3.0-or-later
import copy
import json

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence, QPainter
from PySide6.QtWidgets import QApplication, QDockWidget, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QSizePolicy, QTabBar, QTabWidget, QToolBar, QToolButton, QTreeWidget, QVBoxLayout, QWidget

from copper_and_code_studio import WEBSITE, __version__
from copper_and_code_studio.core.boards import ProfileStore, is_plain, plain_refusal, portable_profile, validate_profile
from copper_and_code_studio.core.i18n import DEFAULT_LANGUAGE, set_language, tr
from copper_and_code_studio.platform import stop_background
from copper_and_code_studio.device.service import DeviceSession
from copper_and_code_studio.ui.budget import BudgetMonitor, budget_level, budget_text
from copper_and_code_studio.ui.code.editor import CodePanel
from copper_and_code_studio import mcp_server
from copper_and_code_studio.ui.designer.preview import PreviewRenderer, frame_image
from copper_and_code_studio.ui.designer.scene import ComponentTray, DesignerView, ToolboxPanel
from copper_and_code_studio.ui.device_panel import DeviceConsole, OutputPump
from copper_and_code_studio.ui.document import ProjectDocument
from copper_and_code_studio.ui.enter_key import enter_activates
from copper_and_code_studio.ui.gc_guard import install as install_gc_guard
from copper_and_code_studio.ui.app_settings import adopt_old_settings
from copper_and_code_studio.ui.language import apply_language, install_qt_translation
from copper_and_code_studio.ui.resolution import ResolutionSelector
from copper_and_code_studio.ui.properties.panel import PropertiesPanel
from copper_and_code_studio.ui.run_target import SIMULATOR_MICROPYTHON, RunTargetSelector, board_target
from copper_and_code_studio.ui.sim_panel import SimPanel
from copper_and_code_studio.ui.main_device import LIVE_DELAY_MS, DeviceMixin
from copper_and_code_studio.ui.main_editors import EditorTabsMixin
from copper_and_code_studio.ui.main_tree import ProjectTreeMixin
from copper_and_code_studio.ui.notice_bar import NoticeBar
from copper_and_code_studio.ui.main_files import DEFAULTS_KEY, FOLLOW_KEY, FOLLOW_PAGE_KEY, FilesMixin
from copper_and_code_studio.ui.main_examples import ExamplesMixin
from copper_and_code_studio.ui.main_resolution import ResolutionMixin
from copper_and_code_studio.ui.main_run import RunMixin
from copper_and_code_studio.ui import fonts, theme









class MainWindow(DeviceMixin, ProjectTreeMixin, FilesMixin, ExamplesMixin, EditorTabsMixin, ResolutionMixin, RunMixin, QMainWindow):
    deviceOutput = Signal(str)
    consoleClosed = Signal()  # the port of the console went away
    LAYOUT_VERSION = 3    # 2: bottom panels as tabs; 3: the Files panel next to Project. Older layouts are dropped

    def __init__(self) -> None:
        super().__init__()
        install_gc_guard()
        theme.install(QApplication.instance()).changed.connect(self._theme_changed)
        fonts.install(QApplication.instance())  # the text sizes of Settings → Text Size
        self.setContentsMargins(*theme.frame_margins(QApplication.platformName()))
        self.settings = adopt_old_settings()
        install_qt_translation(set_language(self.settings.value("language", DEFAULT_LANGUAGE)))
        self.profile_store = ProfileStore.tolerant()  # a broken profile file must not stop the start
        self.document = ProjectDocument(self._default_project())
        self.device = DeviceSession()
        self._live_upload_key = None
        self._live_design_key = None
        self._live_page_id = None
        self._live_outside = 0  # the changes made outside that the board has: Live never sends one
        self._live_timer = QTimer(self, singleShot=True, interval=LIVE_DELAY_MS, timeout=self._send_live)
        self._ports = {}
        self._program_plain = None  # the board without LVGL the last program ran as, if any
        self._session_choice = None  # a board without LVGL chosen with Device > Connect to
        self.device_app_active = False
        self._worker = None
        self._device_cancel = None
        self._upload_progress = None
        self._device_next = None
        self._worker_background = False
        self._deferred = None  # an operation of the user waiting for a background one
        self._building = False
        self._drag_frame_pending = False
        self._device_sourcemap = None
        self._device_trace = ""
        self._console_problem = ""
        self._port_lost = False  # the port of an open session went away, or does not open again
        self._program_entry = None
        self._device_mapped_traces = set()
        self._sim_trace = ""
        self.deviceOutput.connect(self._device_output)
        self._console_pump = OutputPump(self._device_output, self._console_skipped, self)
        self.consoleClosed.connect(self._console_closed)
        self.setWindowTitle("Copper and Code Studio")
        theme.fit_to_screen(self, 1400, 900)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        self.offer_bar = NoticeBar()
        self.turn_bar = NoticeBar()
        self.notice_bar = NoticeBar()
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.offer_bar)
        layout.addWidget(self.turn_bar)
        layout.addWidget(self.notice_bar)
        layout.addWidget(self.tabs, 1)
        self.setCentralWidget(central)
        self.designers = {}
        self._make_actions()
        self._make_menus()
        self._make_docks()
        self._make_run_toolbar()
        self._make_device_status()
        self._make_central_tabs()
        self.statusBar().showMessage(tr("Ready"))
        self.document.reset.connect(self._document_changed)
        self.document.code_changed.connect(self._schedule_budget)
        self.document.path_changed.connect(self._update_title)
        self.document.modified_changed.connect(self._update_title)
        self._make_file_watch()
        self._make_turn()
        self._document_changed()
        self._update_title()
        self._restore_layout()
        self._update_device_actions()
        if self.profile_store.load_error:
            self.append_error(tr("Custom board profiles cannot be read, the built-in ones remain: {error}", error=self.profile_store.load_error))

    def _make_actions(self):
        self.new_action = QAction(tr("New"), self, shortcut=QKeySequence.New, triggered=self.new_project)
        self.open_action = QAction(tr("Open…"), self, shortcut=QKeySequence.Open, triggered=self.open_project_dialog)
        self.save_action = QAction(tr("Save"), self, shortcut=QKeySequence.Save, triggered=self.save_current)
        self.save_as_action = QAction(tr("Save As…"), self, shortcut=QKeySequence.SaveAs, triggered=lambda: self.save_project_as())
        self.exit_action = QAction(tr("Exit"), self, shortcut=QKeySequence.Quit, triggered=self.close)
        self.undo_action = self.document.undo_stack.createUndoAction(self, tr("Undo"))
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.redo_action = self.document.undo_stack.createRedoAction(self, tr("Redo"))
        self.redo_action.setShortcut(QKeySequence.Redo)
        self.document.reset.connect(self._update_undo_text)
        self.document.code_changed.connect(self._update_undo_text)
        self.document.lock_changed.connect(self._update_undo_enabled)
        self.cut_action = QAction(tr("Cut"), self, shortcut=QKeySequence.Cut, triggered=lambda: self._clipboard("cut"))
        self.copy_action = QAction(tr("Copy"), self, shortcut=QKeySequence.Copy, triggered=lambda: self._clipboard("copy"))
        self.paste_action = QAction(tr("Paste"), self, shortcut=QKeySequence.Paste, triggered=lambda: self._clipboard("paste"))
        self.delete_action = QAction(tr("Delete"), self, shortcut=QKeySequence.Delete, triggered=self._delete)
        self.select_all_action = QAction(tr("Select All"), self, shortcut=QKeySequence.SelectAll, triggered=self._select_all)
        self.duplicate_action = QAction(tr("Duplicate"), self, shortcut="Ctrl+D", triggered=lambda: self._on_scene("duplicate_selected"))
        self.align_actions = [
            QAction(tr(text), self, triggered=lambda checked=False, value=side: self._on_scene("align_selected", value))
            for text, side in (("Align Left", "left"), ("Align Center", "center"), ("Align Right", "right"), ("Align Top", "top"), ("Align Middle", "middle"), ("Align Bottom", "bottom"))
        ]
        self.distribute_actions = [
            QAction(tr(text), self, triggered=lambda checked=False, value=axis: self._on_scene("distribute_selected", value))
            for text, axis in (("Distribute Horizontally", "horizontal"), ("Distribute Vertically", "vertical"))
        ]
        self.front_action = QAction(tr("Bring to Front"), self, shortcut="Ctrl+]", triggered=lambda: self._on_scene("change_z", True))
        self.back_action = QAction(tr("Send to Back"), self, shortcut="Ctrl+[", triggered=lambda: self._on_scene("change_z", False))
        self.grid_action = QAction(tr("Grid"), self, checkable=True, triggered=self._toggle_grid)
        self.preview_action = QAction(tr("Real LVGL Preview"), self, checkable=True, triggered=self._toggle_preview)
        self.preview_action.setChecked(self.settings.value("designer/preview", True, bool))
        self.preview_renderer = PreviewRenderer(parent=self)
        self.preview_renderer.rendered.connect(self._preview_rendered)
        self.zoom_in_action = QAction(tr("Zoom In"), self, shortcut=QKeySequence.ZoomIn, triggered=lambda: self._zoom(1.25))
        self.zoom_out_action = QAction(tr("Zoom Out"), self, shortcut=QKeySequence.ZoomOut, triggered=lambda: self._zoom(0.8))
        self.fit_action = QAction(tr("Fit to Window"), self, shortcut="Ctrl+0", triggered=self._fit_canvas)
        self.run_action = QAction(tr("Start"), self, shortcut="F5", triggered=self.run_project)
        self.stop_action = QAction(tr("Stop"), self, shortcut="Shift+F5", triggered=self.stop_simulation)
        self.restart_action = QAction(tr("Restart"), self, triggered=self.restart_project)
        self.run_program_action = QAction(tr("Run Program…"), self, triggered=lambda: self.run_program())
        self.run_program_action.setToolTip(tr("Run a MicroPython file without pages in the simulator, as on a board"))
        self.board_program_action = QAction(tr("Run on the Board…"), self, triggered=lambda: self.ask_run_on_board())
        self.board_program_action.setToolTip(tr("Upload the folder of a MicroPython file to the board and run the file there, from its prompt"))
        self.program_flash_action = QAction(tr("Open Program Flash Folder"), self, triggered=self.open_program_flash)
        self.erase_flash_action = QAction(tr("Erase Program Flash…"), self, triggered=self.erase_program_flash)
        self.program_web_action = QAction(tr("Run in the Browser…"), self, triggered=lambda: self.program_in_browser())
        self.program_web_action.setToolTip(tr("Run a MicroPython file without pages in the browser, as a web page; the Output panel says where the folder to publish is"))
        self.build_action = QAction(tr("Build Executable…"), self, triggered=lambda: self.build_executable())
        self.single_file_action = QAction(tr("Build Single-File Executable…"), self, triggered=self.build_single_file)
        self.web_action = QAction(tr("Open in Browser"), self, triggered=self.open_in_browser)
        self._web_server = None
        self.export_c_action = QAction(tr("Export C Code…"), self, triggered=self.export_c)
        self.adapt_page_action = QAction(tr("Adapt Page to Resolution…"), self, triggered=self.adapt_current_page)
        self.export_python_action = QAction(tr("Export MicroPython Code…"), self, triggered=self.export_python)
        self.add_page_action = QAction(tr("Add Page"), self, triggered=self.add_page)
        self.rename_page_action = QAction(tr("Rename Page"), self, triggered=self.rename_page)
        self.delete_page_action = QAction(tr("Delete Page"), self, triggered=self.delete_page)
        self.initial_page_action = QAction(tr("Set Initial Page"), self, triggered=self.set_initial_page)
        self.new_module_action = QAction(tr("New Python Module…"), self, triggered=self.new_module)
        self.open_module_action = QAction(tr("Open Module"), self, triggered=lambda: self.open_module(self._selected_module_name()))
        self.rename_module_action = QAction(tr("Rename Module…"), self, triggered=self.rename_module)
        self.delete_module_action = QAction(tr("Delete Module"), self, triggered=self.delete_module)
        self.project_settings_action = QAction(tr("Project Settings…"), self, triggered=self.open_project_settings)
        self.update_profile_action = QAction(tr("Update Project Profile"), self, triggered=self.update_project_profile)
        self.select_device_action = QAction(tr("Change Port…"), self, triggered=self.select_device)
        self.profiles_action = QAction(tr("Manage Board Profiles…"), self, triggered=self.manage_profiles)
        self.install_firmware_action = QAction(tr("Install Firmware…"), self, triggered=self.install_firmware)
        self.install_firmware_action.setToolTip(tr("Write MicroPython with LVGL to a board, with esptool, dfu-util or a copy to its drive"))
        self.connect_action = QAction(tr("Connect"), self, triggered=self.connect_disconnect)
        self.connect_to_menu = QMenu(tr("Connect to"), self)
        self.connect_to_menu.aboutToShow.connect(self._rebuild_connect_to)
        self.device_info_action = QAction(tr("Device Information"), self, triggered=self.show_device_info)
        self.mcp_action = QAction(tr("MCP Server for AI Agents"), self, checkable=True, triggered=self._toggle_mcp)
        self.mcp_action.setChecked(mcp_server.is_enabled())
        self.mcp_action.setToolTip(tr("Lets an AI agent use the IDE through the copper-and-code-studio mcp command, including uploading and running code on the board. Off by default."))
        self.follow_action = QAction(tr("Follow Changes Made Outside"), self, checkable=True, triggered=self._toggle_follow)
        self.follow_action.setChecked(self.settings.value(FOLLOW_KEY, True, bool))
        self.follow_action.setToolTip(tr("When an AI agent, Git or another program changes the open project and there are no unsaved changes here, show the new version at once. Undo goes back."))
        self.follow_page_action = QAction(tr("Go to the Page Changed Outside"), self, checkable=True, triggered=lambda enabled: self.settings.setValue(FOLLOW_PAGE_KEY, enabled))
        self.follow_page_action.setChecked(self.settings.value(FOLLOW_PAGE_KEY, False, bool))
        self.follow_page_action.setToolTip(tr("When an AI agent or another program changes a page, show that page: to watch an agent at work"))
        self.live_action = QAction(tr("Live Editing"), self, checkable=True, triggered=self._toggle_live)
        self.live_action.setChecked(self.settings.value("device/live", True, bool))
        self.upload_action = QAction(tr("Upload Project"), self, triggered=lambda: self.upload_board(False))
        self.upload_run_action = QAction(tr("Upload and Run"), self, triggered=lambda: self.upload_board(True))
        self.device_restart_action = QAction(tr("Restart Interpreter"), self, triggered=self.restart_device)
        self.board_stop_action = QAction(tr("Stop"), self, triggered=self.stop_board)
        self.upload_files_action = QAction(tr("Upload Files…"), self, triggered=self.upload_files)
        self.upload_files_action.setToolTip(tr("Copy files or folders of the PC to the board, outside the project: programs, data, binaries"))
        self.run_file_action = QAction(tr("Run File on Board…"), self, triggered=lambda: self.run_file_on_board())  # triggered passes checked: it is not the text
        self.run_file_action.setToolTip(tr("Run a file of the board, or a line of Python, from its prompt: the program takes the keys of the Device Console"))
        self.autostart_install_action = QAction(tr("Install Autostart…"), self, triggered=self.install_autostart)
        self.autostart_remove_action = QAction(tr("Remove Autostart…"), self, triggered=self.remove_autostart)
        self.blocks_action = QAction(tr("Manage Blocks…"), self, triggered=self.manage_blocks)
        self.text_size_action = QAction(tr("Text Size…"), self, triggered=self.choose_text_size)
        self.print_action = QAction(tr("Print Sources…"), self, shortcut=QKeySequence.Print, triggered=self.print_sources)
        self.website_action = QAction(tr("Online Documentation"), self, shortcut=QKeySequence.HelpContents, triggered=self.open_website)
        self.about_action = QAction(tr("About Copper and Code Studio"), self, triggered=self.show_about)

    def _make_menus(self):
        file_menu = self.menuBar().addMenu(tr("File"))
        file_menu.addActions((self.new_action, self.open_action, self.save_action, self.save_as_action))
        self.recent_menu = file_menu.addMenu(tr("Recent Files"))
        self.recent_menu.aboutToShow.connect(self._populate_recent)
        self.examples_menu = file_menu.addMenu(tr("Open Example"))
        self.examples_menu.aboutToShow.connect(self._populate_examples)
        file_menu.addSeparator()
        file_menu.addAction(self.print_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)
        edit_menu = self.menuBar().addMenu(tr("Edit"))
        edit_menu.addActions((self.undo_action, self.redo_action))
        edit_menu.addSeparator()
        edit_menu.addActions((self.cut_action, self.copy_action, self.paste_action, self.duplicate_action, self.delete_action))
        edit_menu.addSeparator()
        edit_menu.addAction(self.select_all_action)
        self.view_menu = self.menuBar().addMenu(tr("View"))
        self.view_menu.addActions((self.grid_action, self.preview_action, self.zoom_in_action, self.zoom_out_action, self.fit_action))
        self.arrange_menu = self.menuBar().addMenu(tr("Arrange"))
        self.arrange_menu.addActions(self.align_actions)
        self.arrange_menu.addSeparator()
        self.arrange_menu.addActions(self.distribute_actions)
        self.arrange_menu.addSeparator()
        self.arrange_menu.addActions((self.front_action, self.back_action))
        self.arrange_menu.addSeparator()
        self.arrange_menu.addAction(self.adapt_page_action)
        self.arrange_menu.aboutToShow.connect(self._update_adapt_page_action)
        run_menu = self.menuBar().addMenu(tr("Run"))
        run_menu.addActions((self.run_action, self.stop_action, self.restart_action))
        run_menu.addSeparator()
        run_menu.addActions((self.run_program_action, self.program_web_action, self.board_program_action, self.program_flash_action, self.erase_flash_action))
        run_menu.addSeparator()
        run_menu.addActions((self.build_action, self.single_file_action, self.web_action))
        project_menu = self.menuBar().addMenu(tr("Project"))
        project_menu.addActions((self.add_page_action, self.rename_page_action, self.delete_page_action, self.initial_page_action))
        project_menu.addSeparator()
        project_menu.addActions((self.project_settings_action, self.update_profile_action, self.export_c_action, self.export_python_action))
        device_menu = self.menuBar().addMenu(tr("Device"))
        device_menu.addActions((self.select_device_action, self.connect_action))
        device_menu.addMenu(self.connect_to_menu)
        device_menu.addAction(self.device_info_action)
        device_menu.addSeparator()
        device_menu.addAction(self.live_action)
        device_menu.addActions((self.upload_action, self.upload_run_action, self.board_stop_action, self.device_restart_action))
        device_menu.addSeparator()
        device_menu.addActions((self.upload_files_action, self.run_file_action))
        device_menu.addSeparator()
        device_menu.addActions((self.autostart_install_action, self.autostart_remove_action))
        device_menu.addSeparator()
        device_menu.addAction(self.install_firmware_action)
        device_menu.addAction(self.profiles_action)
        settings_menu = self.menuBar().addMenu(tr("Settings"))
        settings_menu.addAction(self.mcp_action)
        settings_menu.addAction(self.follow_action)
        settings_menu.addAction(self.follow_page_action)
        settings_menu.addAction(self.blocks_action)
        settings_menu.addAction(self.text_size_action)
        self.language_menu = settings_menu.addMenu(tr("Language"))
        for code, label in (("it", "Italiano"), ("en", "English")):
            action = self.language_menu.addAction(label, lambda checked=False, value=code: self.change_language(value))
            action.setData(code)
        help_menu = self.menuBar().addMenu(tr("Help"))
        help_menu.addAction(self.website_action)
        help_menu.addSeparator()
        help_menu.addAction(self.about_action)
        self._apply_mnemonics()

    def _apply_mnemonics(self):
        """Letters for Alt+key, chosen from what the current language shows."""
        used = set()
        for action in self.menuBar().actions():
            menu = action.menu()
            if menu.property("_lvgl_source_title") is None:
                menu.setProperty("_lvgl_source_title", menu.title())
            title = menu.title().replace("&", "")
            position = next((index for index, letter in enumerate(title) if letter.isalpha() and letter.lower() not in used), None)
            if position is None:
                menu.setTitle(title)
                continue
            used.add(title[position].lower())
            menu.setTitle(f"{title[:position]}&{title[position:]}")

    def _make_run_toolbar(self):
        toolbar = QToolBar(tr("Run toolbar"), self)
        toolbar.setObjectName("runToolBar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(20, 20))
        toolbar.addActions((self.new_action, self.open_action, self.save_action))
        toolbar.addSeparator()
        toolbar.addActions((self.undo_action, self.redo_action))
        toolbar.addSeparator()
        toolbar.addActions((self.grid_action, self.zoom_out_action, self.zoom_in_action, self.fit_action))
        self.resolution_selector = ResolutionSelector(lambda: (self.document.project.display.width, self.document.project.display.height), self.profile_store.display_profiles, toolbar)
        self.resolution_selector.sizeSelected.connect(self.change_resolution)
        self.resolution_selector.customRequested.connect(self._custom_resolution)
        toolbar.addWidget(self.resolution_selector)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        toolbar.addWidget(spacer)
        self.run_selector = RunTargetSelector(self._board_entries, lambda: self.run_target, lambda: bool(self.settings.value(DEFAULTS_KEY, "")), toolbar, session=self._plain_session_label)
        self.run_selector.targetSelected.connect(self.choose_run_target)
        self.run_selector.changePortRequested.connect(self.select_device)
        self.run_selector.manageProfilesRequested.connect(self.manage_profiles)
        self.run_selector.saveDefaultRequested.connect(self.save_new_project_defaults)
        self.run_selector.clearDefaultRequested.connect(self.clear_new_project_defaults)
        toolbar.addWidget(self.run_selector)
        self.run_button = QToolButton()
        self.run_button.setObjectName("runButton")
        self.run_button.setDefaultAction(self.run_action)
        self.run_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        toolbar.addWidget(self.run_button)
        toolbar.addAction(self.stop_action)
        self.addToolBar(toolbar)
        self._apply_icons()

    def _apply_icons(self):
        actions = {
            self.new_action: "file-plus-outline", self.open_action: "folder-open-outline", self.save_action: "content-save-outline",
            self.undo_action: "undo", self.redo_action: "redo", self.grid_action: "grid",
            self.zoom_out_action: "magnify-minus-outline", self.zoom_in_action: "magnify-plus-outline",
            self.fit_action: "fit-to-screen-outline", self.stop_action: "stop", self.restart_action: "restart",
            self.build_action: "package-variant-closed", self.single_file_action: "file-outline", self.web_action: "web", self.export_c_action: "export", self.export_python_action: "export",
        }
        for action, name in actions.items():
            action.setIcon(theme.icon(name))
        self.run_action.setIcon(theme.icon("play", "#FFFFFF"))

    def _theme_changed(self):
        self._apply_icons()
        self.toolbox.populate()
        self.toolbox_panel.toolbox.filter(self.toolbox_panel.search.text())
        self.component_tray.rebuild()
        self.code_panel.editor.highlighter.apply_colors(theme.code_colors())
        self.code_panel.apply_error_color()
        self.properties.apply_error_color()
        for _index, view in self.designers.values():
            view.designer_scene.update()
        self.code_panel.helper.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.contentsMargins().left():
            painter = QPainter(self)
            painter.setPen(self.palette().dark().color())
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(self.rect().adjusted(0, -1, -1, -1))

    def _make_device_status(self):
        self.budget_label = QLabel()
        self._budget = None
        self.budget_monitor = BudgetMonitor(parent=self)
        self.budget_monitor.updated.connect(self._budget_updated)
        self.statusBar().addPermanentWidget(self.budget_label)
        self.device_status = QLabel()
        self.disconnect_button = QToolButton()
        self.disconnect_button.setDefaultAction(self.connect_action)
        self.disconnect_button.setAutoRaise(True)
        self.statusBar().addPermanentWidget(self.device_status)
        self.statusBar().addPermanentWidget(self.disconnect_button)

    def _dock(self, title, widget, area, object_name):
        dock = QDockWidget(title, self)
        dock.setObjectName(object_name)
        dock.setWidget(widget)
        self.addDockWidget(area, dock)
        # A dock moved or floated by hand can make a new group of tabs: see _hide_stale_tab_bars.
        dock.dockLocationChanged.connect(lambda _area: QTimer.singleShot(0, self._hide_stale_tab_bars))
        dock.topLevelChanged.connect(lambda _floating: QTimer.singleShot(0, self._hide_stale_tab_bars))
        self.view_menu.addAction(dock.toggleViewAction())
        return dock

    def _make_docks(self):
        self.toolbox_panel = ToolboxPanel()
        self.toolbox = self.toolbox_panel.toolbox
        self._dock("Toolbox", self.toolbox_panel, Qt.LeftDockWidgetArea, "toolboxDock")
        # A screen reader names a list by its accessible name, not by the title of its dock.
        self.toolbox_panel.toolbox.setAccessibleName(tr("Widgets"))
        self.project_tree = QTreeWidget()
        self.project_tree.setAccessibleName(tr("Project"))
        self.project_tree.setHeaderHidden(True)
        self.project_tree.itemSelectionChanged.connect(self._tree_selection)
        self.project_tree.itemDoubleClicked.connect(self._tree_activated)
        self.project_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.project_tree.customContextMenuRequested.connect(self._project_context_menu)
        project_dock = self._dock(tr("Project"), self.project_tree, Qt.LeftDockWidgetArea, "projectDock")
        files_dock = self._dock(tr("Files"), self._make_files_panel(), Qt.LeftDockWidgetArea, "filesDock")
        self.tabifyDockWidget(project_dock, files_dock)
        files_dock.visibilityChanged.connect(self._files_shown)
        project_dock.raise_()
        self.properties = PropertiesPanel(self.document)
        self.properties.handlerRequested.connect(self.open_handler)
        self._dock(tr("Properties"), self.properties, Qt.RightDockWidgetArea, "propertiesDock")
        self.component_tray = ComponentTray(self.document)
        self.component_tray.setAccessibleName(tr("Components"))
        self.component_tray.selectionChangedTo.connect(self.properties.set_selection)
        self.component_tray.activated_.connect(self._component_activated)
        self._dock(tr("Components"), self.component_tray, Qt.BottomDockWidgetArea, "componentsDock")
        self.output = QPlainTextEdit()
        self.output.setAccessibleName("Output")
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(5000)
        self._dock("Output", self.output, Qt.BottomDockWidgetArea, "outputDock")
        self.errors = QTreeWidget()
        self.errors.setAccessibleName(tr("Errors"))
        self.errors.setHeaderLabels((tr("File"), tr("Line"), tr("Message")))
        self.errors.itemActivated.connect(self._error_activated)
        enter_activates(self.errors)
        self._dock(tr("Errors"), self.errors, Qt.BottomDockWidgetArea, "errorsDock")
        self.device_console = DeviceConsole()
        self.device_console.keysTyped.connect(self.console_write)
        self.device_console.interruptRequested.connect(self.cancel_device_operation)
        console_dock = self._dock(tr("Device Console"), self.device_console, Qt.BottomDockWidgetArea, "deviceConsoleDock")
        docks = {dock.objectName(): dock for dock in self.findChildren(QDockWidget)}
        for name in ("errorsDock", "componentsDock"):
            self.tabifyDockWidget(docks["outputDock"], docks[name])
        self.tabifyDockWidget(docks["outputDock"], console_dock)
        docks["outputDock"].raise_()
        self.resizeDocks([docks["outputDock"]], [170], Qt.Vertical)

    def _make_central_tabs(self):
        self.sim_panel = SimPanel(self.document)
        self.sim_panel.started.connect(lambda: self._running_changed(True))
        self.sim_panel.stopped.connect(lambda: self._running_changed(False))
        self.sim_panel.frameReady.connect(self._first_frame)
        self.sim_panel.output.connect(self._sim_output)
        self.sim_panel.error.connect(self.append_error)
        self.sim_panel.resetRequested.connect(self._program_restart)
        self.code_panel = CodePanel(self.document)
        self.code_panel.stopRequested.connect(self.stop_simulation)
        self._sync_designers()
        self.code_tab_index = self.tabs.addTab(self.code_panel, tr("Code"))
        self.sim_tab_index = self.tabs.addTab(self.sim_panel, tr("Simulator"))
        self.tabs.currentChanged.connect(self._request_preview)
        self.tabs.currentChanged.connect(self._schedule_live)
        self.tabs.currentChanged.connect(self._fit_if_resized)
        self.tabs.currentChanged.connect(self._page_shown)

    def _page_shown(self, _index):
        """The Properties panel shows what is selected on the page in front, not on a page behind it.
        The Code and Simulator tabs keep it: the handler being written belongs to that widget."""
        view = self.tabs.currentWidget()
        if isinstance(view, DesignerView):
            self.properties.set_selection(view.designer_scene.selected_names())

    def _sync_designers(self):
        pages = self.document.project.pages
        ids = {page.id for page in pages}
        for page_id, (index, view) in list(self.designers.items()):
            if page_id not in ids:
                self.tabs.removeTab(self.tabs.indexOf(view))
                del self.designers[page_id]
                view.deleteLater()  # removeTab only hides it: each project opened kept the pages of the last
        for position, page in enumerate(pages):
            if page.id not in self.designers:
                view = DesignerView(self.document, page.id)
                view.fitted_size = self._display_size()  # only a later change of resolution fits it again
                view.designer_scene.selectionNamesChanged.connect(self.properties.set_selection)
                view.designer_scene.widgetActivated.connect(self.open_handler)
                view.setProperty("_lvgl_dynamic_tab", True)
                view.designer_scene.show_preview = self.preview_action.isChecked()
                view.designer_scene.widgetsReshaped.connect(self._preview_drag)
                view.designer_scene.contextMenuRequested.connect(self._canvas_menu)
                self.designers[page.id] = (position, view)
                self.tabs.insertTab(min(position, self.tabs.count()), view, page.name)
            else:
                view = self.designers[page.id][1]
                self.designers[page.id] = (position, view)
                self.tabs.setTabText(self.tabs.indexOf(view), page.name)
                view.designer_scene.set_page(page.id)

    def _board_limits(self):
        board = self.document.project.board
        saved = self.settings.value(f"device/memory/{board['id']}", "") if board else ""
        return json.loads(saved) if saved else {}

    def _remember_board_memory(self, info):
        board = self.document.project.board
        if board and info.get("memoryFree") is not None:
            self.settings.setValue(f"device/memory/{board['id']}", json.dumps({"ram": info["memoryFree"], "flash": info.get("filesystemFree"), "mpy": info.get("mpy")}))

    def _budget_updated(self, budget):
        self._budget = budget
        self._show_budget()

    def _show_budget(self):
        limits = self._board_limits()
        self.budget_label.setText(budget_text(self._budget, limits))
        level = budget_level(self._budget, limits) if self._budget else 0
        self.budget_label.setStyleSheet({0: "", 1: f"color: {theme.WARNING}", 2: f"color: {theme.error_color()}; font-weight: bold"}[level])
        tip = tr("Flash: files that would go on the board. RAM: measured in the 64-bit simulator, so an overestimate, without video buffers.")
        if limits:
            tip += "\n" + tr("Limits are the free memory read from the board at the last connection.")
        else:
            tip += "\n" + tr("Connect the board to compare these values with the available memory.")
        self.budget_label.setToolTip(tip)

    def _schedule_budget(self):
        if hasattr(self, "budget_monitor"):
            self.budget_monitor.schedule(self.document.project, self._board_limits().get("mpy"))

    def _document_changed(self):
        if hasattr(self, "resolution_selector"):
            self.resolution_selector.rebuild()
        self._sync_device_session()
        self._schedule_budget()
        self._sync_designers()
        QTimer.singleShot(0, self._fit_if_resized)  # after the scene took its new size
        self.rebuild_project_tree()
        self._update_title()
        self._update_device_actions()
        self._request_preview()
        self._schedule_live()

    def _toggle_mcp(self, enabled):
        try:
            mcp_server.set_enabled(enabled)
        except OSError as exc:
            self.mcp_action.setChecked(not enabled)
            self.append_error(str(exc))
            return
        self.statusBar().showMessage(tr("MCP server on: agents can use copper-and-code-studio mcp.") if enabled else tr("MCP server off."), 5000)

    def _on_scene(self, method, *arguments):
        view = self._active_designer()
        if view is not None:
            getattr(view.designer_scene, method)(*arguments)

    def _select_all(self):
        text = self._focused_text()
        if text is not None:
            text.selectAll()
        else:
            self._on_scene("select_all")

    def _canvas_menu(self, position):
        menu = QMenu(self)
        menu.addActions((self.cut_action, self.copy_action, self.paste_action, self.duplicate_action, self.delete_action))
        menu.addSeparator()
        menu.addAction(self.arrange_menu.menuAction())
        menu.addAction(self.select_all_action)
        menu.exec(position)

    def _active_designer(self):
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, DesignerView) else None

    @staticmethod
    def _focused_text():
        widget = QApplication.focusWidget()
        return widget if isinstance(widget, (QLineEdit, QPlainTextEdit)) else None

    def _clipboard(self, operation):
        text = self._focused_text()
        if text is not None:
            if operation != "copy" and text is self.code_panel.editor and text.isReadOnly():
                self.document.blocked()
                return
            getattr(text, operation)()
            return
        view = self._active_designer()
        if view is not None:
            scene = view.designer_scene
            scene.paste() if operation == "paste" else scene.copy_selected(cut=operation == "cut")

    def _delete(self):
        text = self._focused_text()
        if isinstance(text, QPlainTextEdit):
            if not text.isReadOnly():
                text.textCursor().removeSelectedText()
            elif text is self.code_panel.editor:
                self.document.blocked()
        elif text is not None:
            text.del_()
        elif self._active_designer() is not None:
            self._active_designer().designer_scene.delete_selected()

    def _toggle_preview(self, enabled):
        self.settings.setValue("designer/preview", enabled)
        self.preview_renderer.forget()
        for _index, view in self.designers.values():
            view.designer_scene.set_preview(enabled)
        self._request_preview()

    def _request_preview(self, *_ignored):
        view = self.tabs.currentWidget()
        if isinstance(view, DesignerView):
            self._request_page_preview(view.designer_scene.page_id)

    def _request_page_preview(self, page_id):
        """True when a new picture of the page will come."""
        if not self.preview_action.isChecked():
            return False
        pages = self.document.project.pages
        index = next((position for position, page in enumerate(pages) if page.id == page_id), None)
        return index is not None and self.preview_renderer.request(self.document.project, page_id, index)

    def _preview_drag(self):
        """While dragging the real frame follows the widget, without duplicates."""
        view = self._active_designer()
        if view is None or not self.preview_action.isChecked():
            return
        if self.preview_renderer.busy:
            self._drag_frame_pending = True
            return
        scene = view.designer_scene
        pages = self.document.project.pages
        index = next((position for position, page in enumerate(pages) if page.id == scene.page_id), None)
        pending = scene.pending_geometry()
        if index is None or not pending:
            return
        project = copy.deepcopy(self.document.project)
        for widget in project.widgets:
            if widget.id in pending:
                widget.props.update(pending[widget.id])
        self.preview_renderer.request(project, scene.page_id, index, immediate=True)

    def _preview_rendered(self, page_id, pixels, width, height):
        entry = self.designers.get(page_id)
        if entry and self.preview_action.isChecked():
            entry[1].designer_scene.set_preview(True, frame_image(pixels, width, height) if pixels else None)
        if page_id == self._reveal_page and not self.preview_renderer.waiting:
            self._reveal()
        if self._drag_frame_pending:
            self._drag_frame_pending = False
            self._preview_drag()

    def _toggle_grid(self, enabled):
        for _index, view in self.designers.values():
            view.designer_scene.show_grid = enabled
            view.designer_scene.grid_size = 8 if enabled else 1
            view.designer_scene.update()

    def _zoom(self, factor):
        view = self._active_designer()
        if view is None:
            return
        zoom = view.transform().m11() * factor
        if 0.5 <= zoom <= 4:
            view.scale(factor, factor)

    def choose_text_size(self):
        from copper_and_code_studio.ui.text_size import TextSizeDialog

        TextSizeDialog(self).exec()

    def manage_blocks(self):
        from copper_and_code_studio.ui.blocks_manager import BlocksDialog

        dialog = BlocksDialog(self.document, self)
        dialog.blocksChanged.connect(self._blocks_changed)
        dialog.exec()

    def _blocks_changed(self):
        """The set of blocks changed: the toolbox and the panels read the definitions again."""
        from copper_and_code_studio.core.components import COMPONENTS
        from copper_and_code_studio.core.model import widget_definitions

        definitions = {**widget_definitions(), **COMPONENTS}
        self.toolbox.definitions = definitions
        self.toolbox.populate()
        self.toolbox.filter(self.toolbox_panel.search.text())
        self.properties.definitions = dict(definitions)
        self.properties.rebuild()
        self.code_panel.populate()
        self.rebuild_project_tree()

    def print_sources(self):
        from copper_and_code_studio.ui.printing import PrintSourcesDialog  # Qt's print module is loaded only when asked

        PrintSourcesDialog(self.document.project, self.code_panel.current, self).exec()

    def _display_size(self):
        display = self.document.project.display
        return display.width, display.height

    def _fit_canvas(self):
        view = self._active_designer()
        if view is not None:
            width, height = view.fitted_size = self._display_size()
            # Not fitInView: the scale brings the scroll bars in or takes them away, and one that comes after covers
            # a strip of the page. The room is always the one left by both.
            room = view.maximumViewportSize()
            scale = min((room.width() - view.verticalScrollBar().sizeHint().width()) / (width + 16),
                        (room.height() - view.horizontalScrollBar().sizeHint().height()) / (height + 16))
            view.resetTransform()
            view.scale(max(scale, 0.01), max(scale, 0.01))
            view.centerOn(width / 2, height / 2)

    def _fit_if_resized(self, *_ignored):
        """A new resolution leaves the page too big or too small for the window: show it whole again.

        Each page is fitted when it is the one shown, so a hidden tab gets it when the user opens it."""
        view = self._active_designer()
        if view is not None and view.fitted_size != self._display_size():
            self._fit_canvas()

    def _update_undo_enabled(self):
        """The actions of the stack look only at the stack: here also at who may change the project."""
        stack, free = self.document.undo_stack, not self.document.locked
        self.undo_action.setEnabled(free and stack.canUndo())
        self.redo_action.setEnabled(free and stack.canRedo())

    def _update_undo_text(self):
        self._update_undo_enabled()
        stack = self.document.undo_stack
        index = stack.index()
        self.undo_action.setText(tr("Undo {command}", command=stack.command(index - 1).text()) if index else tr("Undo"))
        self.redo_action.setText(tr("Redo {command}", command=stack.command(index).text()) if index < stack.count() else tr("Redo"))

    def change_language(self, language):
        apply_language(self, language)
        self._apply_mnemonics()
        self.rebuild_project_tree()
        stack = self.document.undo_stack
        for position in range(stack.count()):
            command = stack.command(position)
            source = getattr(command, "_lvgl_source_text", command.text())
            command._lvgl_source_text = source
            command.setText(tr(source))
        self._update_undo_text()
        self._show_file_notice()
        self._show_turn()
        self.statusBar().showMessage(tr("Ready"))
        self._update_device_actions()

    @property
    def run_target(self):
        project = self.document.project
        saved = project.runTarget or {}
        if saved.get("kind") == "board" and project.board:
            return board_target(project.board["id"])
        return SIMULATOR_MICROPYTHON

    def select_run_target(self, target):
        if target == self.run_target:
            self._update_device_actions()
            return True
        if self.document.agent_turn:
            self.document.blocked()
            self._update_device_actions()
            return False
        profile = None
        if target.is_board and (self.document.project.board or {}).get("id") != target.profile_id:
            if self.sim_panel.running or self.device_app_active or self._worker is not None:
                self.statusBar().showMessage(tr("Stop the session before changing the resolution or profile."), 5000)
                self._update_device_actions()
                return False
            profile = self.profile_store.get(target.profile_id)
            try:
                validate_profile(profile)
                if is_plain(profile):
                    raise ValueError(plain_refusal(profile))
            except ValueError as exc:
                self.append_error(str(exc))
                self._update_device_actions()
                return False
            mode = self._resize_mode((profile["logicalWidth"], profile["logicalHeight"]))
            if mode is None:
                self._update_device_actions()
                return False
        def mutate(project):
            project.runTarget = None if target == SIMULATOR_MICROPYTHON else {"kind": target.kind, "language": "micropython"}
            if profile:
                project.board = portable_profile(profile)
                project.resize(profile["logicalWidth"], profile["logicalHeight"], mode)
        if not self.document.execute(tr("Change run target"), mutate):
            self.statusBar().showMessage(tr("Stop the session before changing the resolution or profile."), 5000)
            self._update_device_actions()
            return False
        if profile:
            self._report_outside(profile["logicalWidth"], profile["logicalHeight"])
        return True

    def open_website(self):
        """The pages of the project in the browser; if none opens, the address is at least shown."""
        if not QDesktopServices.openUrl(QUrl(WEBSITE)):
            self.statusBar().showMessage(WEBSITE, 15000)

    def show_about(self):
        info = getattr(self, "_device_info", None) or {}
        missing = tr("Version not detected") if self.device.port else tr("Board not connected")
        micro_version = info.get("implementationVersion")
        if isinstance(micro_version, (list, tuple)):
            micro_version = ".".join(str(part) for part in micro_version if str(part))
        micro_version = micro_version or missing
        lvgl_version = info.get("lvglVersion") or missing
        QMessageBox.about(
            self,
            tr("About Copper and Code Studio"),
            f"<h2>Copper and Code Studio</h2>"
            f"<p>{tr('A visual GUI builder for MicroPython and LVGL.')}</p>"
            f"<p><b>{tr('IDE version')}:</b> {__version__}<br>"
            f"<b>MicroPython:</b> {micro_version}<br>"
            f"<b>LVGL:</b> {lvgl_version}</p>"
            f"<p><a href='{WEBSITE}'>{WEBSITE}</a></p>"
            f"<p><b>{tr('Credits')}:</b> {tr('designed and directed by {name}, developed with AI agents', name='Nunzio Raciti')}</p>"
            f"<p>Copyright (c) 2026 Nunzio Raciti<br>{tr('License: GPL-3.0-or-later. Generated code is under the MIT license.')}<br>"
            f"{tr('This program comes with absolutely no warranty. It is free software: you may redistribute and modify it under the terms of the license.')}</p>",
        )

    def _restore_layout(self):
        state = self.settings.value("windowState")
        geometry = self.settings.value("windowGeometry")
        if state:
            self.restoreState(state, self.LAYOUT_VERSION)
        if geometry:
            self.restoreGeometry(geometry)
        self._hide_stale_tab_bars()

    def _hide_stale_tab_bars(self):
        """While the window is being made Qt throws away the tab bars of older groups of docks, and
        deletes them at the first turn of the event loop. Until then they are on the screen: at the
        start "Output | Errors" over the Output panel. A bar whose docks another bar shows all of is
        hidden. A program that never runs the loop, as a test with processEvents() alone, keeps
        them, and dragging one of their tabs crashes Qt: see wait() in tests/manual/sweep.py."""
        bars = [bar for bar in self.findChildren(QTabBar) if bar.parent() is self and not bar.isHidden()]
        docks = {bar: {bar.tabData(index) for index in range(bar.count())} for bar in bars}
        for bar in bars:
            if docks[bar] and any(other is not bar and docks[bar] < docks[other] for other in bars):
                bar.hide()

    def closeEvent(self, event):
        if self.board_writes_pending():  # not cancelled: the edits would not reach the board
            self.wait_for_board_writes()
            event.ignore()
            return
        if self._worker is not None:
            self.cancel_device_operation()
            self.statusBar().showMessage(tr("Wait for the device operation to finish."))
            event.ignore()
            return
        if self._building:
            self.statusBar().showMessage(tr("Wait for the executable build to finish."))
            event.ignore()
            return
        if not self.confirm_files() or not self._confirm_discard():
            event.ignore()
            return
        self.turn.stop()
        self.budget_monitor.stop()
        self.preview_renderer.stop()
        stop_background()  # a measurement or a preview still running would outlive the window
        self.sim_panel.shutdown()
        self.device.disconnect()
        if self._web_server is not None:
            self._web_server.shutdown()
            self._web_server = None
        self.settings.setValue("windowState", self.saveState(self.LAYOUT_VERSION))
        self.settings.setValue("windowGeometry", self.saveGeometry())
        event.accept()
