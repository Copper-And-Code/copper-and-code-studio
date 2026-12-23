import atexit
import os
import shutil
import tempfile

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Tests do not touch the configuration of whoever runs them: custom board profiles, MCP and autostart
# backups follow XDG_CONFIG_HOME, and the settings (recent files, language, layout) go to a file in the
# same folder: the registry of Windows and the preferences of a Mac know nothing of that variable.
# It must be done before Qt reads the path, that is before any QSettings.
_config = tempfile.mkdtemp(prefix="copper-and-code-studio-tests-config-")
os.environ["XDG_CONFIG_HOME"] = _config
atexit.register(shutil.rmtree, _config, ignore_errors=True)
try:  # the tests of the core run also where Qt is not installed
    from copper_and_code_studio.selftest.runner import isolate_settings

    isolate_settings(_config)
except ImportError:
    pass

from copper_and_code_studio.core.i18n import set_language  # noqa: E402

@pytest.fixture(autouse=True)
def no_real_serial_ports(monkeypatch):
    """This PC may have real boards attached: a test DeviceSession must never open their ports."""
    try:
        from copper_and_code_studio.device import service
    except ImportError:  # without pyserial nothing can open a port
        return
    monkeypatch.setattr(service, "default_interrupt", lambda port: None)


@pytest.fixture(autouse=True)
def default_language():
    """A test that switches language leaves English, the default, for the next one."""
    try:  # the tests of the core run also where Qt is not installed
        from copper_and_code_studio.ui.app_settings import app_settings
    except ImportError:
        pass
    else:
        app_settings().remove("language")
    set_language("en")


@pytest.fixture(autouse=True)
def no_remembered_ports():
    """The port a test used for a board is not the one the next test connects to."""
    try:
        from copper_and_code_studio.ui.app_settings import app_settings
    except ImportError:
        return
    app_settings().remove("device/ports")


@pytest.fixture(autouse=True)
def default_text_sizes():
    """A test that changes the text sizes leaves the defaults for the next one."""
    yield
    try:
        from PySide6.QtWidgets import QApplication

        from copper_and_code_studio.ui import fonts
    except ImportError:
        return
    app = QApplication.instance()
    if app is not None and app.findChild(fonts.Fonts) is not None:
        fonts.install(app).set_sizes(code=fonts.CODE_DEFAULT, interface=fonts.INTERFACE_DEFAULT)


@pytest.fixture(autouse=True)
def no_blocking_question(monkeypatch):
    """A failed test can leave a window with unsaved changes: closing it must not wait for an answer."""
    try:
        from PySide6.QtWidgets import QMessageBox
    except ImportError:
        return
    monkeypatch.setattr(QMessageBox, "question", lambda *arguments, **options: QMessageBox.Discard)


# ---- Suites run by hand: tests/manual, see docs/development.md ----

def pytest_addoption(parser):
    parser.addoption("--manual", action="store_true", help="run the tests marked manual: long suites, run when someone decides to")
    parser.addoption("--board", metavar="PORT", help="run the tests marked board on the real board at PORT; only with its owner present")


def pytest_collection_modifyitems(config, items):
    manual = config.getoption("--manual")
    port = config.getoption("--board")
    for item in items:
        if item.get_closest_marker("manual") and not manual:
            item.add_marker(pytest.mark.skip(reason="manual suite: run it with --manual"))
        if item.get_closest_marker("board") and not port:
            item.add_marker(pytest.mark.skip(reason="needs a real board: run it with --board PORT"))
