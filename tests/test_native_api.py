"""examples/480x480/ha-panel/native_api.py, the ESPHome native API spoken by a board, run in the MicroPython
runtime of the simulator. The client is aioesphomeapi, the library Home Assistant itself uses, and
raw sockets for what a well-behaved client never sends."""
import asyncio
import base64
import os
from pathlib import Path
import queue
import socket
import subprocess
import threading
import time

import pytest

ROOT = Path(__file__).parents[1]
RUNTIME = ROOT / "runtime/out/lvsim-runtime"
HARNESS = Path(__file__).with_name("native_api_harness.py")
MODULE = ROOT / "examples/480x480/ha-panel/native_api.py"
pytestmark = pytest.mark.skipif(not RUNTIME.exists(), reason="native runtime not built")
aioesphomeapi = pytest.importorskip("aioesphomeapi")


def key_of(object_id):
    value = 2166136261
    for byte in object_id.encode():
        value = (value * 16777619) & 0xFFFFFFFF
        value ^= byte
    return value


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Board:
    """The harness running in the MicroPython runtime; lines() reads what it printed."""

    def __init__(self, *extra):
        self.port = free_port()
        environment = {**os.environ, "MICROPYPATH": str(MODULE.parent)}
        self.process = subprocess.Popen([str(RUNTIME), str(HARNESS), str(self.port), *extra], stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, env=environment, text=True, encoding="utf-8", errors="replace")
        self.queue = queue.Queue()
        self.seen = []
        threading.Thread(target=self._pump, daemon=True).start()
        self.wait("READY")

    def _pump(self):
        for line in self.process.stdout:
            self.queue.put(line.rstrip("\n"))

    def wait(self, prefix, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for line in self.seen:
                if line.startswith(prefix):
                    self.seen.remove(line)
                    return line
            try:
                self.seen.append(self.queue.get(timeout=0.05))
            except queue.Empty:
                if self.process.poll() is not None:
                    break
        raise AssertionError(f"no line {prefix!r}; seen {self.seen}")

    def close(self):
        self.process.kill()
        self.process.wait(timeout=5)


@pytest.fixture
def board():
    running = Board()
    yield running
    running.close()


# ---- Raw frames ----

def varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


def frame(kind, payload=b""):
    return b"\x00" + varint(len(payload)) + varint(kind) + payload


def text_field(number, text):
    data = text.encode()
    return varint((number << 3) | 2) + varint(len(data)) + data


HELLO = frame(1, text_field(1, "raw test") + varint(2 << 3) + varint(1) + varint(3 << 3) + varint(10))
PING = frame(7)


def press(object_id):
    return frame(62, varint((1 << 3) | 5) + key_of(object_id).to_bytes(4, "little"))


def read_frames(sock, count, timeout=5):
    """The (type, payload) of count frames, or fewer if the board closes."""
    sock.settimeout(timeout)
    data, frames = b"", []
    while len(frames) < count:
        while True:
            if data[:1] == b"\x00" and len(data) > 1:
                try:
                    size, index = read_varint(data, 1)
                    kind, index = read_varint(data, index)
                except IndexError:
                    break
                if len(data) >= index + size:
                    frames.append((kind, data[index:index + size]))
                    data = data[index + size:]
                    if len(frames) == count:
                        return frames
                    continue
            break
        chunk = sock.recv(4096)
        if not chunk:
            return frames
        data += chunk
    return frames


def read_varint(data, index):
    value = shift = 0
    while True:
        byte = data[index]
        index += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, index
        shift += 7


def connect(board):
    sock = socket.create_connection(("127.0.0.1", board.port), timeout=5)
    return sock


def closed_by_board(sock, timeout=5):
    sock.settimeout(timeout)
    try:
        while True:
            if not sock.recv(4096):
                return True
    except ConnectionResetError:
        return True
    except socket.timeout:
        return False


def report(board):
    with connect(board) as sock:
        sock.sendall(HELLO + press("report"))
        line = board.wait("REPORT")
        sock.sendall(frame(5))
        read_frames(sock, 2)
    _label, free, slowest, clients = line.split()
    return int(free), int(slowest), int(clients)


# ---- With the client of Home Assistant ----

def with_client(board, scenario, key=None):
    async def run():
        client = aioesphomeapi.APIClient("127.0.0.1", board.port, password=None, client_info="pytest", noise_psk=key)
        await client.connect(login=False)
        try:
            return await scenario(client)
        finally:
            await client.disconnect()
    return asyncio.run(run())


def test_home_assistant_sees_the_device_and_each_kind_of_entity(board):
    async def scenario(client):
        info = await client.device_info()
        entities, _services = await client.list_entities_services()
        return info, client.api_version, entities

    info, version, entities = with_client(board, scenario)
    assert (info.name, info.friendly_name, info.mac_address, info.model) == ("harness", "Harness", "02:00:00:00:00:42", "Simulator")
    assert (info.manufacturer, info.project_name, info.esphome_version) == ("Copper and Code", "copper-and-code.tests", "")
    assert (version.major, version.minor) == (1, 10)
    found = {entity.object_id: entity for entity in entities}
    kinds = {object_id: type(entity).__name__ for object_id, entity in found.items()}
    assert kinds == {"relay": "SwitchInfo", "lamp": "LightInfo", "temperature": "SensorInfo", "door": "BinarySensorInfo", "page": "TextSensorInfo",
                     "volume": "NumberInfo", "mode": "SelectInfo", "report": "ButtonInfo", "act": "ButtonInfo", "bump": "ButtonInfo", "later": "ButtonInfo",
                     "stop": "ButtonInfo", "ask": "ButtonInfo", "answer": "ButtonInfo"}
    assert all(entity.key == key_of(object_id) for object_id, entity in found.items())
    assert (found["temperature"].unit_of_measurement, found["temperature"].accuracy_decimals, found["temperature"].device_class) == ("°C", 1, "temperature")
    assert (found["volume"].min_value, found["volume"].max_value, found["volume"].step) == (0, 100, 5)
    assert found["mode"].options == ["day", "night"] and found["door"].device_class == "door"
    assert [int(mode) for mode in found["lamp"].supported_color_modes] == [3]          # brightness


def test_states_go_out_and_commands_come_in(board):
    async def scenario(client):
        states = {}
        client.subscribe_states(lambda state: states.__setitem__(state.key, state))
        await asyncio.sleep(0.3)
        first = dict(states)
        client.switch_command(key_of("relay"), True)
        client.light_command(key_of("lamp"), state=True, brightness=0.5)
        client.number_command(key_of("volume"), 55)
        client.select_command(key_of("mode"), "night")
        client.button_command(key_of("bump"))
        await asyncio.sleep(0.5)
        return first, states

    first, states = with_client(board, scenario)
    assert first[key_of("temperature")].state == pytest.approx(21.5) and first[key_of("door")].state is True
    assert first[key_of("page")].state == "home" and first[key_of("volume")].state == 30 and first[key_of("mode")].state == "day"
    assert first[key_of("lamp")].state is False and key_of("relay") not in first          # no state yet
    assert board.wait("SWITCH") == "SWITCH True"
    assert board.wait("LIGHT") == 'LIGHT {"on": true, "brightness": 0.5}'
    assert board.wait("NUMBER") == "NUMBER 55.0" and board.wait("SELECT") == "SELECT night"
    assert states[key_of("relay")].state is True and states[key_of("lamp")].state is True
    assert states[key_of("lamp")].brightness == pytest.approx(0.5) and states[key_of("volume")].state == 55
    assert states[key_of("mode")].state == "night" and states[key_of("temperature")].state == pytest.approx(22.5)


def test_a_burst_is_spread_over_several_polls_and_all_of_it_answered():
    """With no time to spend, each poll handles one frame: 50 pings in one write, then a press,
    are all answered, in order, without dropping the client."""
    burst = Board("90000", "0")
    try:
        with socket.create_connection(("127.0.0.1", burst.port), timeout=5) as sock:
            sock.sendall(HELLO + PING * 50 + press("report"))
            frames = read_frames(sock, 51)
            assert [kind for kind, _payload in frames] == [2] + [8] * 50
            assert burst.wait("REPORT").split()[3] == "1"                    # still connected
    finally:
        burst.close()


def test_actions_of_the_board_reach_the_app_with_their_arguments(board):
    async def scenario(client):
        _entities, services = await client.list_entities_services()
        found = {service.name: service for service in services}
        await client.execute_service(found["tone"], {"frequency": -440, "label": "ding", "loud": True, "gain": 0.5})
        await client.execute_service(found["broken"], {})
        await client.execute_service(found["tone"], {"frequency": 880, "label": "", "loud": False, "gain": 0})
        await asyncio.sleep(0.3)
        return found

    found = with_client(board, scenario)
    assert set(found) == {"tone", "broken", "notify"} and found["tone"].key == key_of("service:tone")
    assert [(arg.name, int(arg.type)) for arg in found["tone"].args] == [("frequency", 1), ("label", 3), ("loud", 0), ("gain", 2)]
    assert board.wait("SERVICE") == "SERVICE -440 ding True 0.50"
    assert board.wait("NOTE action broken failed") .startswith("NOTE action broken failed: ZeroDivisionError")
    assert board.wait("SERVICE") == "SERVICE 880  False 0.00"            # the client was not dropped


def test_optional_arguments_take_their_defaults_and_events_reach_home_assistant(board):
    async def scenario(client):
        calls = []
        client.subscribe_home_assistant_states_and_services(lambda state: None, calls.append, lambda entity_id, attribute: None)
        _entities, services = await client.list_entities_services()
        notify = next(service for service in services if service.name == "notify")
        await client.execute_service(notify, {"title": "Door", "message": "Open", "level": "alarm", "timeout": 0, "popup": False})
        await asyncio.sleep(0.3)
        writer = client._connection                                        # fewer arguments than declared
        writer.send_message(aioesphomeapi.api_pb2.ExecuteServiceRequest(
            key=notify.key, args=[aioesphomeapi.api_pb2.ExecuteServiceArgument(string_="Mail"),
                                  aioesphomeapi.api_pb2.ExecuteServiceArgument(string_="In the box")]))
        await asyncio.sleep(0.3)
        client.button_command(key_of("answer"))
        await asyncio.sleep(0.3)
        return notify, calls

    notify, calls = with_client(board, scenario)
    assert notify.description == "A notice on the panel"
    assert [(arg.name, arg.optional, arg.default_value) for arg in notify.args] == [
        ("title", False, ""), ("message", False, ""), ("level", True, "info"), ("timeout", True, "30"), ("popup", True, "true")]
    assert notify.args[2].description == "info, warning or alarm" and notify.args[2].example == "warning"
    assert board.wait("NOTIFY") == "NOTIFY Door Open alarm 0 False"
    assert board.wait("NOTIFY") == "NOTIFY Mail In the box info 30 True"          # what was not sent: the defaults
    assert board.wait("EVENT") == "EVENT True"
    assert [(call.service, call.is_event, dict(call.data)) for call in calls] == [("esphome.harness_answer", True, {"id": "n1", "answer": "Seen"})]


def test_an_action_with_a_response(board):
    async def scenario(client):
        calls = []

        def on_call(call):
            calls.append(call)
            client.send_homeassistant_action_response(999, True, "", b"{}")    # nobody asked: ignored
            if len(calls) == 1:
                client.send_homeassistant_action_response(call.call_id, True, "", b'{"weather.home": {"forecast": []}}')
            else:
                client.send_homeassistant_action_response(call.call_id, False, "no weather.home")
        client.subscribe_home_assistant_states_and_services(lambda state: None, on_call, lambda entity_id, attribute: None)
        await asyncio.sleep(0.3)
        client.button_command(key_of("ask"))
        await asyncio.sleep(0.3)
        client.button_command(key_of("ask"))
        await asyncio.sleep(0.3)
        return calls

    calls = with_client(board, scenario)
    assert [(call.service, dict(call.data), call.wants_response) for call in calls] == [
        ("weather.get_forecasts", {"entity_id": "weather.home", "type": "daily"}, True)] * 2
    assert calls[0].call_id != calls[1].call_id and calls[0].call_id > 0
    assert board.wait("ASKED") == "ASKED True"
    assert board.wait("RESPONSE") == 'RESPONSE True {"weather.home": {"forecast": []}}'
    assert board.wait("RESPONSE") == "RESPONSE False no weather.home"


def test_states_of_home_assistant_its_actions_and_its_time(board):
    async def scenario(client):
        asked, calls = [], []

        def on_state_sub(entity_id, attribute):
            asked.append((entity_id, attribute or ""))
            client.send_home_assistant_state(entity_id, attribute, {"sun.sun": "above_horizon", "weather.home": "sunny"}.get(entity_id, "") if not attribute else "12.5")
        client.subscribe_home_assistant_states_and_services(lambda state: None, calls.append, on_state_sub)
        await asyncio.sleep(0.3)
        client.button_command(key_of("act"))
        client.button_command(key_of("later"))
        await asyncio.sleep(0.5)
        return asked, calls

    asked, calls = with_client(board, scenario)
    assert board.wait("LINK") == "LINK True"
    assert asked[:2] == [("sun.sun", ""), ("sun.sun", "elevation")] and asked[2] == ("weather.home", "")
    assert board.wait("HA sun.sun -") == "HA sun.sun - above_horizon"
    assert board.wait("HA sun.sun elevation") == "HA sun.sun elevation 12.5"
    assert board.wait("HA weather.home") == "HA weather.home - sunny"                    # asked for after the start
    assert board.wait("ACTION") == "ACTION True"
    assert [(call.service, dict(call.data)) for call in calls] == [("light.turn_on", {"entity_id": "light.kitchen", "brightness": "128"})]
    epoch = int(board.wait("TIME").split()[1])
    assert abs(epoch - time.time()) < 5
    assert board.wait("LINK") == "LINK False"                                              # the client left


# ---- Frames a well-behaved client never sends ----

def test_a_frame_cut_at_every_byte_and_frames_together(board):
    with connect(board) as sock:
        for byte in HELLO + PING:
            sock.sendall(bytes([byte]))
            time.sleep(0.003)
        assert [kind for kind, _payload in read_frames(sock, 2)] == [2, 8]
        sock.sendall(PING + PING + PING)
        assert [kind for kind, _payload in read_frames(sock, 3)] == [8, 8, 8]


def test_an_unknown_message_and_an_unknown_field_are_ignored(board):
    with connect(board) as sock:
        hello = frame(1, text_field(1, "raw") + text_field(99, "a field of the future"))
        sock.sendall(hello + frame(200, b"\x08\x01") + frame(3) + frame(28, b"\x08\x05") + PING)
        assert [kind for kind, _payload in read_frames(sock, 2)] == [2, 8]


@pytest.mark.parametrize("bad", [
    b"\x00" + varint(100000) + varint(1),          # larger than any message
    b"\x01" + b"\x20" * 40,                        # an encrypted frame
    frame(1, b"\x0a\x50abc"),                      # a string longer than its message
    b"\x00" + b"\xff" * 12,                        # a size that never ends
], ids=["oversized", "encrypted", "field-beyond-the-message", "endless-varint"])
def test_a_malformed_frame_closes_only_that_connection(board, bad):
    with connect(board) as sock:
        sock.sendall(bad)
        assert closed_by_board(sock)
    assert "malformed" in board.wait("NOTE client gone")
    assert report(board)[2] == 1                           # only the client asking for the report


def test_a_client_that_vanishes_mid_frame_is_forgotten(board):
    sock = connect(board)
    sock.sendall(HELLO[:4])
    time.sleep(0.1)
    sock.close()
    board.wait("NOTE client gone")
    assert report(board)[2] == 1


def test_two_clients_and_a_third_refused(board):
    with connect(board) as first, connect(board) as second:
        first.sendall(HELLO)
        second.sendall(HELLO)
        read_frames(first, 1), read_frames(second, 1)
        with connect(board) as third:
            assert closed_by_board(third)
        board.wait("NOTE refused a client")
        first.sendall(PING)
        second.sendall(PING)
        assert read_frames(first, 1)[0][0] == 8 and read_frames(second, 1)[0][0] == 8


def test_a_silent_client_is_dropped():
    board = Board("400")
    try:
        with connect(board) as sock:
            sock.sendall(HELLO)
            read_frames(sock, 1)
            assert closed_by_board(sock, timeout=5)
        assert board.wait("NOTE client gone") == "NOTE client gone: silent"
    finally:
        board.close()


def test_a_hundred_reconnections_keep_memory_and_no_step_holds_the_screen(board):
    session = HELLO + frame(9) + frame(11) + frame(20) + frame(38) + frame(34)

    def once():
        with connect(board) as sock:
            sock.sendall(session)
            frames = read_frames(sock, 13 + 7 + 3)        # hello, info, 12 entities + done, 7 states, 2 watched + time
            assert frames and frames[0][0] == 2
            sock.sendall(frame(5))
            read_frames(sock, 1)
        board.wait("NOTE client gone")

    for _ in range(5):
        once()
    before, _slowest, _clients = report(board)
    for _ in range(100):
        once()
    after, slowest, clients = report(board)
    print(f"memory free before {before} after {after}; slowest poll {slowest} ms")
    assert clients == 1
    assert before - after < 2048                           # nothing kept per connection
    assert slowest <= 16                                   # one frame at 60 Hz


def test_stopping_the_server_says_goodbye_to_its_clients(board):
    with connect(board) as watcher, connect(board) as presser:
        watcher.sendall(HELLO)
        read_frames(watcher, 1)
        presser.sendall(HELLO + press("stop"))
        board.wait("STOPPED")
        assert [kind for kind, _payload in read_frames(watcher, 2)] == [5]          # DisconnectRequest, then closed
    with pytest.raises(OSError):
        connect(board).close()


def test_the_mac_comes_from_the_interface_of_the_app_or_from_the_chip(tmp_path):
    """On the ESP32 the WiFi; on an STM32H743 an Ethernet or a network accessory, passed by the app;
    else the chip's unique id, so that Home Assistant knows the board again after a restart."""
    script = tmp_path / "mac.py"
    script.write_text(
        "import sys\n"
        "import native_api\n"
        "class Interface:\n"
        "    def __init__(self, mac): self.mac = mac\n"
        "    def config(self, name): return self.mac\n"
        "print('NONE', native_api.board_mac())\n"
        "print('NAME', native_api.Server('panel', port=0).mac)\n"
        "print('NIC', native_api.board_mac(Interface(b'\\x24\\x0a\\xc4\\x01\\x02\\x03')))\n"
        "class Machine:\n"
        "    @staticmethod\n"
        "    def unique_id(): return b'\\x31\\x00\\x2a\\x00\\x0d\\x51\\x33\\x30\\x36\\x34\\x37\\x38'\n"
        "sys.modules['machine'] = Machine\n"
        "print('CHIP', native_api.board_mac(Interface(bytes(6))), native_api.board_mac())\n")
    result = subprocess.run([str(RUNTIME), str(script)], capture_output=True, text=True, timeout=20, env={**os.environ, "MICROPYPATH": str(MODULE.parent)})
    lines = dict(line.split(" ", 1) for line in result.stdout.splitlines())
    assert lines["NONE"] == "None" and lines["NAME"].startswith("02:00:00:")
    assert lines["NIC"] == "24:0A:C4:01:02:03"
    from_chip, again = lines["CHIP"].split()
    assert from_chip == again and from_chip.startswith("02:00:") and len(from_chip) == 17     # an empty MAC falls back to the chip


# ---- Encrypted, as Home Assistant connects to a device with an encryption key ----

KEY = base64.b64encode(bytes(range(32))).decode()


@pytest.fixture
def secret_board():
    running = Board("90000", "5", KEY)
    yield running
    running.close()


def test_with_the_key_everything_goes_encrypted(secret_board):
    async def scenario(client):
        info = await client.device_info()
        entities, services = await client.list_entities_services()
        states, calls = {}, []
        client.subscribe_states(lambda state: states.__setitem__(state.key, state))
        client.subscribe_home_assistant_states_and_services(
            lambda state: None, calls.append, lambda entity_id, attribute: client.send_home_assistant_state(entity_id, attribute, "above_horizon"))
        await asyncio.sleep(0.3)
        client.switch_command(key_of("relay"), True)
        client.button_command(key_of("act"))
        await client.execute_service(next(service for service in services if service.name == "tone"),
                                     {"frequency": 440, "label": "secret", "loud": True, "gain": 1.0})
        await asyncio.sleep(0.5)
        return info, entities, states, calls

    info, entities, states, calls = with_client(secret_board, scenario, KEY)
    assert info.name == "harness" and info.api_encryption_supported is True
    assert len(entities) == 14 and states[key_of("relay")].state is True
    assert secret_board.wait("SWITCH") == "SWITCH True" and secret_board.wait("SERVICE") == "SERVICE 440 secret True 1.00"
    assert secret_board.wait("HA sun.sun -") == "HA sun.sun - above_horizon"
    assert [call.service for call in calls] == ["light.turn_on"]
    assert secret_board.wait("NOTE encrypted connection")


def test_without_the_key_or_with_another_the_board_says_so(secret_board):
    with pytest.raises(aioesphomeapi.RequiresEncryptionAPIError):
        with_client(secret_board, lambda client: asyncio.sleep(0))
    assert secret_board.wait("NOTE client gone: plaintext client")
    other = base64.b64encode(bytes(32)).decode()
    with pytest.raises(aioesphomeapi.InvalidEncryptionKeyAPIError):
        with_client(secret_board, lambda client: asyncio.sleep(0), other)
    assert secret_board.wait("NOTE client gone: wrong encryption key")
    info = with_client(secret_board, lambda client: client.device_info(), KEY)               # still fine after both
    assert info.name == "harness"


def test_encrypted_frames_that_are_wrong_drop_only_that_client(secret_board):
    with socket.create_connection(("127.0.0.1", secret_board.port), timeout=5) as sock:
        sock.sendall(b"\x01\x00\x00")                                                   # hello
        assert read_noise_frames(sock, 1)[0][:1] == b"\x01"                                # server hello
        sock.sendall(b"\x01\x00\x31\x00" + bytes(48))                                      # a first message, but not with the key
        assert read_noise_frames(sock, 1) == [b"\x01Handshake MAC failure"]
    with socket.create_connection(("127.0.0.1", secret_board.port), timeout=5) as sock:
        sock.sendall(b"\x01\xff\xff" + bytes(10))                                           # a frame too large
        assert sock.recv(10) == b""
    with socket.create_connection(("127.0.0.1", secret_board.port), timeout=5) as sock:
        sock.sendall(b"\x02\x00\x00")                                                    # not a frame of either kind
        assert sock.recv(10) == b""
    info = with_client(secret_board, lambda client: client.device_info(), KEY)
    assert info.name == "harness"


def test_encrypted_reconnections_keep_the_memory_flat(secret_board):
    async def press_report(client):
        client.button_command(key_of("report"))
        await asyncio.sleep(0.2)

    def free_after(times):
        for _ in range(times):
            with_client(secret_board, press_report, KEY)
        lines = [secret_board.wait("REPORT") for _ in range(times)]
        _label, free, slowest, _clients = lines[-1].split()
        return int(free), int(slowest)

    before, _slowest = free_after(5)
    after, slowest = free_after(20)
    assert after >= before - 2048, (before, after)
    assert slowest < 200                    # the handshake is spread over the polls


def read_noise_frames(sock, count, timeout=5):
    sock.settimeout(timeout)
    data, frames = b"", []
    while len(frames) < count:
        while len(data) >= 3 and len(data) >= 3 + ((data[1] << 8) | data[2]):
            size = (data[1] << 8) | data[2]
            frames.append(data[3:3 + size])
            data = data[3 + size:]
            if len(frames) == count:
                return frames
        chunk = sock.recv(4096)
        if not chunk:
            return frames
        data += chunk
    return frames
