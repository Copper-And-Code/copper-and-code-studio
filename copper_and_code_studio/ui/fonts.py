# SPDX-License-Identifier: GPL-3.0-or-later
"""The sizes of text chosen in Settings → Text Size: the code, and the rest of the interface.

The code size is in points and applies at once to the code editors, the signature line under
them and the terminals. The interface size is a percentage of the system font and applies to
everything else that Qt draws: menus, panels, properties, dialogs. It applies from the next
start: with the style sheet of the theme, the widgets already made do not all follow a new font
of the application (the titles of the docked panels keep the old one). Neither touches the
canvas of the designer, which LVGL draws with the fonts of the project, nor printing, which has
its own size.
"""
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QFont, QFontDatabase

from copper_and_code_studio.platform import IS_MACOS
from copper_and_code_studio.ui.app_settings import app_settings

CODE_KEY = "fonts/codeSize"
INTERFACE_KEY = "fonts/interfacePercent"
CODE_DEFAULT, CODE_MIN, CODE_MAX = 10, 8, 24
INTERFACE_DEFAULT, INTERFACE_MIN, INTERFACE_MAX = 100, 90, 150
# on a Mac the names it does not have would cost half a second at the start, while Qt looks for them
CODE_FAMILIES = ["Menlo"] if IS_MACOS else ["Cascadia Mono", "Consolas", "Monospace"]


def _clamp(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


class Fonts(QObject):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self._system = QFont(app.font())     # the font of the system, before any scaling
        settings = app_settings()
        self._code = _clamp(settings.value(CODE_KEY, CODE_DEFAULT), CODE_MIN, CODE_MAX, CODE_DEFAULT)
        self._interface = _clamp(settings.value(INTERFACE_KEY, INTERFACE_DEFAULT), INTERFACE_MIN, INTERFACE_MAX, INTERFACE_DEFAULT)
        self._applied = self._interface         # the interface size of this run
        app.setFont(self.interface_font())

    def code_size(self):
        return self._code

    def interface_percent(self):
        """The interface size chosen, which may be waiting for the next start."""
        return self._interface

    def restart_needed(self):
        return self._interface != self._applied

    def set_sizes(self, code=None, interface=None):
        """Change one or both sizes, keep them, and tell the widgets; out of range values are clamped."""
        code = self._code if code is None else _clamp(code, CODE_MIN, CODE_MAX, self._code)
        interface = self._interface if interface is None else _clamp(interface, INTERFACE_MIN, INTERFACE_MAX, self._interface)
        if (code, interface) == (self._code, self._interface):
            return
        settings = app_settings()
        settings.setValue(CODE_KEY, code)
        settings.setValue(INTERFACE_KEY, interface)
        self._code, self._interface = code, interface
        self.changed.emit()

    def interface_font(self, percent=None):
        """The system font at an interface size, by default the chosen one."""
        percent = self._interface if percent is None else percent
        font = QFont(self._system)
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * percent / 100)
        elif font.pixelSize() > 0:
            font.setPixelSize(max(1, round(font.pixelSize() * percent / 100)))
        return font


def install(app):
    existing = app.findChild(Fonts)
    return existing or Fonts(app)


def current():
    """The fonts of the running application, or None outside one (tests of plain widgets)."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    return install(app) if app is not None else None


def code_size():
    fonts = current()
    return fonts.code_size() if fonts else CODE_DEFAULT


def code_font(size=None):
    """The monospace font of the code editors, at the size chosen in Settings unless one is given."""
    font = QFont()
    font.setFamilies(CODE_FAMILIES)
    font.setStyleHint(QFont.Monospace)
    font.setPointSize(size or code_size())
    return font


def terminal_font():
    """The monospace font of the system, at the code size: terminals have always used it."""
    font = QFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
    font.setPointSize(code_size())
    return font


class _Follower(QObject):
    """Gives its widget a font again when the sizes change; it goes with the widget, and so does
    its connection."""

    def __init__(self, widget, make_font):
        super().__init__(widget)
        self._make_font = make_font

    def refresh(self):
        self.parent().setFont(self._make_font())


def follow(widget, make_font):
    """Give widget its font now and again whenever the sizes change."""
    widget.setFont(make_font())
    fonts = current()
    if fonts is not None:
        fonts.changed.connect(_Follower(widget, make_font).refresh)
