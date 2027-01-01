
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtNetwork import QHostAddress, QTcpSocket
from PySide6.QtTest import QTest

from copper_and_code_studio.build.compiler import compile_python
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.gen.project_gen import generate_project
from copper_and_code_studio.platform import runtime_path
from copper_and_code_studio.sim.protocol import encode_hello
from copper_and_code_studio.ui.document import ProjectDocument
from copper_and_code_studio.ui.sim_panel import SimPanel, SimScreen

pytestmark = pytest.mark.skipif(not runtime_path().exists(), reason="native runtime not built")


def test_start_frame_click_and_stop(qtbot, tmp_path):
    project = Project("sim_panel")
    project.add_widget(project.pages[0], "button", name="button1")
    project.add_widget(project.pages[0], "label", {"x": 30, "y": 120}, "label1")
    _name, handler = project.ensure_handler("button1")
    handler.body = 'ui.label1.set_text("Cliccato")\nprint("CLICK_OK")'
    output = tmp_path / "generated"
    generate_project(project, output)
    compile_python(output)
    document = ProjectDocument(project)
    panel = SimPanel(document)
    qtbot.addWidget(panel)
    panel.resize(800, 540)
    panel.show()
    messages = []
    errors = []
    panel.output.connect(lambda text, error: messages.append(text))
    panel.error.connect(errors.append)
    try:
        panel.start(output)
        assert document.read_only
        with qtbot.waitSignal(panel.frameReady, timeout=5000, raising=True):
            pass
        assert panel.first_frame_ms is not None, (errors, messages)
        assert panel.framebuffer.width() == 800
        assert panel.framebuffer.height() == 480
        target = panel.screen._target()
        x = target.x() + 70 * target.width() / 800
        y = target.y() + 70 * target.height() / 480
        point = QPoint(int(x), int(y))
        QTest.mousePress(panel.screen, Qt.LeftButton, Qt.NoModifier, point)
        qtbot.wait(100)
        QTest.mouseRelease(panel.screen, Qt.LeftButton, Qt.NoModifier, point)
        qtbot.waitUntil(lambda: "CLICK_OK" in "".join(messages), timeout=5000)
        panel.stop()
        with qtbot.waitSignal(panel.stopped, timeout=5000, raising=True):
            pass
        assert not panel.running
        assert not document.read_only
    finally:
        panel.shutdown()
    assert panel.process.state() == panel.process.ProcessState.NotRunning


def connect_unauthenticated(qtbot, panel):
    panel._token = bytes(range(16))
    assert panel.server.listen(QHostAddress.LocalHost, 0)
    client = QTcpSocket(panel)
    with qtbot.waitSignal(panel.server.newConnection, timeout=1000, raising=True):
        client.connectToHost(QHostAddress.LocalHost, panel.server.serverPort())
    # The server sees newConnection before the client is connected: writing now would lose the data.
    qtbot.waitUntil(lambda: client.state() == QTcpSocket.SocketState.ConnectedState, timeout=1000)
    return client


def test_rejects_wrong_hello_token(qtbot):
    panel = SimPanel()
    qtbot.addWidget(panel)
    errors = []
    panel.error.connect(errors.append)
    client = connect_unauthenticated(qtbot, panel)
    client.write(encode_hello(800, 480, bytes(16)))
    client.flush()
    qtbot.waitUntil(lambda: bool(errors), timeout=1000)
    assert "token" in errors[0]
    assert not panel._authenticated
    assert panel.socket is None


def test_rejects_missing_hello_after_timeout(qtbot):
    panel = SimPanel()
    qtbot.addWidget(panel)
    errors = []
    panel.error.connect(errors.append)
    connect_unauthenticated(qtbot, panel)
    qtbot.waitUntil(lambda: bool(errors), timeout=3000)
    assert "HELLO" in errors[0]
    assert not panel._authenticated
    assert panel.socket is None


def test_physical_pixel_scaling_uses_device_pixel_ratio(qtbot):
    class HiDpiScreen(SimScreen):
        def devicePixelRatioF(self):
            return 2.0

    screen = HiDpiScreen()
    qtbot.addWidget(screen)
    screen.resize(2000, 1200)
    screen.set_physical_pixels(True)
    target = screen._target()
    assert target.width() == 400
    assert target.height() == 240
    assert screen._coordinates(target.center()) == (400, 240)
    screen.toggle_zoom()
    target = screen._target()
    assert target.width() == 800
    assert target.height() == 480



def test_screen_grows_by_whole_multiples_and_shrinks_smoothly(qtbot):
    from copper_and_code_studio.ui.sim_panel import SimScreen

    screen = SimScreen()  # 800x480
    qtbot.addWidget(screen)
    screen.resize(1140, 690)  # 1.43 times: rows of an 8x16 font would be doubled unevenly
    assert (screen._target().width(), screen._target().height()) == (800, 480)
    screen.resize(1700, 1000)
    assert screen._target().width() == 1600
    screen.resize(600, 400)  # smaller than the screen: it shrinks to fit
    assert screen._target().width() == 600
    assert screen._coordinates(screen._target().center()) == (400, 240)

def test_unicode_project_path_start_and_stop(qtbot, tmp_path):
    project = Project("Progetto è")
    project.add_widget(project.pages[0], "button", name="button1")
    output = tmp_path / "Nunzio Raciti" / "Progetto è" / "build py"
    generate_project(project, output)
    compile_python(output)
    panel = SimPanel()
    qtbot.addWidget(panel)
    errors = []
    panel.error.connect(errors.append)
    try:
        panel.start(output)
        with qtbot.waitSignal(panel.frameReady, timeout=5000, raising=True):
            pass
        assert not errors
        panel.stop()
        with qtbot.waitSignal(panel.stopped, timeout=5000, raising=True):
            pass
    finally:
        panel.shutdown()
    assert not panel.running


def test_stop_shows_no_traceback_and_keeps_what_the_app_printed(qtbot, tmp_path):
    """Stop interrupts the app as Ctrl-C does on a board: its KeyboardInterrupt is not an error to show."""
    project = Project("stop_quietly")
    project.add_widget(project.pages[0], "label", name="label1")
    project.code.module = 'print("BEFORE_STOP")'
    output = tmp_path / "generated"
    generate_project(project, output)
    compile_python(output)
    document = ProjectDocument(project)
    panel = SimPanel(document)
    qtbot.addWidget(panel)
    messages = []
    panel.output.connect(lambda text, error: messages.append(text))
    try:
        panel.start(output)
        qtbot.waitUntil(lambda: "BEFORE_STOP" in "".join(messages), timeout=5000)
        qtbot.wait(300)                        # the app is in its loop
        panel.stop()
        with qtbot.waitSignal(panel.stopped, timeout=5000):
            pass
    finally:
        panel.shutdown()
    text = "".join(messages)
    assert "BEFORE_STOP" in text
    assert "KeyboardInterrupt" not in text and "Traceback" not in text


def test_the_general_code_can_create_a_timer_as_on_a_board(qtbot, tmp_path):
    """The general code ran before LVGL was initialised in the simulator: lv.timer_create there
    crashed the runtime, while on a board, whose driver starts LVGL on import, it works."""
    project = Project("timer_at_start")
    project.add_widget(project.pages[0], "label", name="label1")
    project.code.module = 'def _tick(timer):\n    print("TIMER_TICKS")\n\nTICKER = lv.timer_create(_tick, 20, None)\n'
    output = tmp_path / "generated"
    generate_project(project, output)
    compile_python(output)
    document = ProjectDocument(project)
    panel = SimPanel(document)
    qtbot.addWidget(panel)
    messages, errors = [], []
    panel.output.connect(lambda text, error: messages.append(text))
    panel.error.connect(errors.append)
    try:
        panel.start(output)
        qtbot.waitUntil(lambda: "TIMER_TICKS" in "".join(messages) or not panel.running, timeout=5000)
        assert "TIMER_TICKS" in "".join(messages), (errors, "".join(messages)[-300:])
        assert panel.running
        panel.stop()
        with qtbot.waitSignal(panel.stopped, timeout=5000):
            pass
    finally:
        panel.shutdown()


class SilentSink:
    """In place of the sink of Qt: says whether it would be sounding, and makes no noise."""
    def __init__(self):
        self.sounding = None

    def start(self, note):
        self.sounding = len(note.read(4 * 22050)) == 4 * 22050  # a note without an end has always more to give

    def reset(self):
        self.sounding = False

    def deleteLater(self):
        pass


@pytest.mark.parametrize("buzzer", [True, False])
def test_the_sound_is_ready_before_the_first_note_and_only_for_an_app_with_a_buzzer(qtbot, tmp_path, monkeypatch, buzzer):
    project = Project("ready")
    if buzzer:
        project.add_widget(project.pages[0], "buzzer")
    generate_project(project, tmp_path)
    compile_python(tmp_path)
    panel = SimPanel()
    qtbot.addWidget(panel)
    prepared = []
    monkeypatch.setattr(panel.tone_player, "prepare", lambda: prepared.append(True))
    try:
        with qtbot.waitSignal(panel.stopped, timeout=8000):
            panel.start(tmp_path)
            assert prepared == [True] * buzzer
            panel.stop()
    finally:
        panel.shutdown()


@pytest.mark.parametrize("end", ["by itself", "by an error", "killed", "stopped"])
def test_a_note_ends_with_the_app_however_it_ends(qtbot, tmp_path, end):
    project = Project("note")
    project.add_widget(project.pages[0], "buzzer")
    last = {"by itself": "lambda: False", "by an error": "lambda: 1 // 0"}.get(end)
    project.code.module = "import display_driver\nlv.timer_create(lambda timer: (timer.delete(), ui.buzzer1.tone(440)), 50, None)\n"
    if last:
        project.code.module += f"def end(timer):\n    display_driver.poll = {last}\nlv.timer_create(end, 600, None)\n"
    output = tmp_path / "generated"
    generate_project(project, output)
    compile_python(output)
    panel = SimPanel()
    qtbot.addWidget(panel)
    sinks = []
    panel.tone_player._prepared = True
    panel.tone_player._create_sink = lambda: sinks.append(SilentSink()) or sinks[-1]
    try:
        with qtbot.waitSignal(panel.stopped, timeout=8000) as stopped:
            panel.start(output)
            qtbot.waitUntil(lambda: bool(sinks and sinks[0].sounding), timeout=5000)
            if end == "killed":
                panel.process.kill()
            elif end == "stopped":
                panel.stop()
                assert not sinks[0].sounding  # at once, and not when the app has ended
        assert end == "stopped" or (stopped.args == [0]) == (end == "by itself")
        assert [sink.sounding for sink in sinks] == [False]
    finally:
        panel.shutdown()
