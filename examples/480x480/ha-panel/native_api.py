# native_api: speaks the ESPHome native API. Not ESPHome, not affiliated with it.
# SPDX-License-Identifier: MIT
#
# A board runs this as a small server, so that Home Assistant adds it as a device by its address
# (Settings, Devices & services, ESPHome) and keeps a connection to it. Through that connection:
#
# - the board's own entities appear in Home Assistant: switches, lights, sensors, numbers, selects,
#   buttons; Home Assistant commands them and sees their states;
# - the board follows entities of Home Assistant, watch(), and asks it for actions, action().
#   Home Assistant performs actions only for a device whose options allow it.
#
#   server = Server("living-room", friendly_name="Living room panel")
#   lamp = server.light("lamp", "Lamp", on_command=lambda entity, change: entity.set(change))
#   server.watch("sensor.outside_temperature", lambda value: label.set_text(value))
#   server.start()
#   server.poll(budget_ms=5)     # from a timer, every 20 ms: it never blocks the screen
#   server.action("light.turn_on", {"entity_id": "light.kitchen"})
#   server.action("weather.get_forecasts", {"entity_id": "weather.home", "type": "daily"},
#                 on_response=lambda ok, text: ...)          # text: the response as JSON
#   server.service("play_tone", (("frequency", "int"),), lambda frequency: ...)
#       # an action of the board: in Home Assistant, esphome.<name>_play_tone
#
# Without a key the frames are plaintext: anyone on the network can connect to the port, read the
# entities of the board and command them. With encryption_key (the base64 key of 32 bytes that Home
# Assistant asks for), every connection is encrypted with the Noise protocol of the native API,
# through native_noise, and a client without the key is turned away. Home Assistant itself is never
# reachable through the board.
# The message definitions come from the client library aioesphomeapi (MIT); nothing comes from the
# ESPHome firmware.

import struct
import time

try:
    import socket
except ImportError:     # the simulator in a browser has none: the app runs, without the server
    socket = None

__version__ = "0.3.0"

API_VERSION = (1, 10)
PORT = 6053
MAX_CLIENTS = 2            # Home Assistant keeps one; one more for a second client or a reconnection
MAX_FRAME = 8192           # a larger message closes the connection
MAX_OUTPUT = 32768         # a client that does not read this much is dropped
SILENCE_MS = 90000         # Home Assistant pings every 20 s when it has nothing to say
READ_SIZE = 1024

# Message types, as numbered in the definitions of the protocol.
HELLO_REQUEST, HELLO_RESPONSE = 1, 2
DISCONNECT_REQUEST, DISCONNECT_RESPONSE = 5, 6
PING_REQUEST, PING_RESPONSE = 7, 8
DEVICE_INFO_REQUEST, DEVICE_INFO_RESPONSE = 9, 10
LIST_ENTITIES_REQUEST, LIST_ENTITIES_DONE = 11, 19
SUBSCRIBE_STATES = 20
SUBSCRIBE_ACTIONS, ACTION_REQUEST = 34, 35
GET_TIME_REQUEST, GET_TIME_RESPONSE = 36, 37
SUBSCRIBE_HA_STATES, SUBSCRIBE_HA_STATE, HA_STATE = 38, 39, 40
LIST_SERVICE, EXECUTE_SERVICE = 41, 42
ACTION_RESPONSE = 130
ARGUMENT_TYPES = {"bool": 0, "int": 1, "float": 2, "string": 3}
MAX_PENDING = 8            # actions waiting for their response; the oldest is forgotten

COLOR_MODE_ON_OFF, COLOR_MODE_BRIGHTNESS = 1, 3


# ---- Protocol buffers, by hand: the few wire types the messages use ----

def _varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


class Incomplete(Exception):
    pass


def _read_varint(data, index):
    value = shift = 0
    while True:
        if index >= len(data):
            raise Incomplete()
        byte = data[index]
        index += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, index
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")


def _uint(field, value):
    return _varint(field << 3) + _varint(int(value)) if value else b""


def _bool(field, value):
    return _varint(field << 3) + b"\x01" if value else b""


def _bytes(field, value):
    if not value:
        return b""
    if isinstance(value, str):
        value = value.encode()
    return _varint((field << 3) | 2) + _varint(len(value)) + value


def _fixed32(field, value):
    return _varint((field << 3) | 5) + struct.pack("<I", value)


def _float(field, value):
    return _varint((field << 3) | 5) + struct.pack("<f", float(value)) if value else b""


def _packed(field, values):
    body = b"".join(_varint(value) for value in values)
    return _varint((field << 3) | 2) + _varint(len(body)) + body if body else b""


def decode(data):
    """The fields of a message: number → list of values (int, or bytes for strings and messages).
    Fields the module does not know are decoded as well, and left alone by the handlers."""
    fields = {}
    index = 0
    while index < len(data):
        key, index = _read_varint(data, index)
        number, kind = key >> 3, key & 7
        if kind == 0:
            value, index = _read_varint(data, index)
        elif kind == 2:
            size, index = _read_varint(data, index)
            if index + size > len(data):
                raise ValueError("field beyond the message")
            value = bytes(data[index:index + size])
            index += size
        elif kind == 5:
            if index + 4 > len(data):
                raise ValueError("field beyond the message")
            value = struct.unpack("<I", data[index:index + 4])[0]
            index += 4
        elif kind == 1:
            if index + 8 > len(data):
                raise ValueError("field beyond the message")
            value = struct.unpack("<Q", data[index:index + 8])[0]
            index += 8
        else:
            raise ValueError("wire type %d" % kind)
        fields.setdefault(number, []).append(value)
    return fields


def _first(fields, number, default=0):
    values = fields.get(number)
    return values[0] if values else default


def _text(fields, number):
    value = _first(fields, number, b"")
    return value.decode() if isinstance(value, bytes) else ""


def _as_float(raw):
    return struct.unpack("<f", struct.pack("<I", raw))[0]


def frame(kind, payload=b""):
    """A plaintext frame: a zero byte, the size of the message, its type, the message."""
    return b"\x00" + _varint(len(payload)) + _varint(kind) + payload


def _noise_frame(payload):
    """A frame of an encrypted connection: 0x01, the size in two bytes, the payload."""
    return bytes((1, (len(payload) >> 8) & 0xFF, len(payload) & 0xFF)) + payload


def key_of(object_id):
    """The key of an entity: FNV-1 of its id, so it stays the same from one start to the next."""
    value = 2166136261
    for byte in object_id.encode():
        value = (value * 16777619) & 0xFFFFFFFF
        value ^= byte
    return value


def board_mac(interface=None):
    """The MAC address Home Assistant knows the device by. From the network interface the app
    uses (WiFi, Ethernet, a network accessory), else from the WiFi of the board, else a locally
    administered address made from the chip's unique id, which stays the same across restarts;
    None where there is none of these."""
    try:
        if interface is None:
            import network
            interface = network.WLAN(network.STA_IF)
        mac = interface.config("mac")
        if mac and any(mac):
            return ":".join("%02X" % byte for byte in mac)
    except Exception:
        pass
    try:
        import machine
        unique = machine.unique_id()
    except Exception:
        return None
    value = key_of("".join("%02x" % byte for byte in unique))
    return "02:00:%02X:%02X:%02X:%02X" % tuple(value.to_bytes(4, "big"))


def _would_block(error):
    """EAGAIN and its kin: nothing to read or no room to write yet, not a broken connection."""
    return bool(error.args) and error.args[0] in (11, 35, 115, 119)


def _now_ms():
    return time.ticks_ms()


def _since(start):
    return time.ticks_diff(time.ticks_ms(), start)


# ---- Entities of the board ----

class Entity:
    """An entity of the board, as Home Assistant sees it. set() changes its state and tells every
    client; on_command(entity, value) receives what Home Assistant asks."""

    LIST, STATE, COMMAND = 0, 0, 0

    def __init__(self, server, object_id, name, icon="", on_command=None, **options):
        self.server = server
        self.object_id = object_id
        self.name = name
        self.icon = icon
        self.key = key_of(object_id)
        self.on_command = on_command
        self.options = options
        self.state = None

    def set(self, state):
        self.state = state
        self.server._broadcast_state(self)
        return state

    def description(self):
        return _bytes(1, self.object_id) + _fixed32(2, self.key) + _bytes(3, self.name)

    def state_message(self):
        return b""

    def command(self, fields):
        """The value of a command from Home Assistant."""
        return None

    def _received(self, fields):
        value = self.command(fields)
        if self.on_command is None:
            self.set(value)          # no handler: the state follows the command
        else:
            self.on_command(self, value)


class Switch(Entity):
    LIST, STATE, COMMAND = 17, 26, 33

    def description(self):
        return Entity.description(self) + _bytes(5, self.icon) + _bytes(9, self.options.get("device_class", ""))

    def state_message(self):
        return _fixed32(1, self.key) + _bool(2, self.state)

    def command(self, fields):
        return bool(_first(fields, 2))


class BinarySensor(Entity):
    LIST, STATE = 12, 21

    def description(self):
        return Entity.description(self) + _bytes(5, self.options.get("device_class", "")) + _bytes(8, self.icon)

    def state_message(self):
        return _fixed32(1, self.key) + _bool(2, self.state) + _bool(3, self.state is None)


class Sensor(Entity):
    LIST, STATE = 16, 25

    def description(self):
        options = self.options
        return (Entity.description(self) + _bytes(5, self.icon) + _bytes(6, options.get("unit", ""))
                + _uint(7, options.get("decimals", 1)) + _bytes(9, options.get("device_class", ""))
                + _uint(10, options.get("state_class", 1)))

    def state_message(self):
        if self.state is None:
            return _fixed32(1, self.key) + _bool(3, True)
        return _fixed32(1, self.key) + _float(2, self.state)


class TextSensor(Entity):
    LIST, STATE = 18, 27

    def description(self):
        return Entity.description(self) + _bytes(5, self.icon)

    def state_message(self):
        return _fixed32(1, self.key) + _bytes(2, self.state or "") + _bool(3, self.state is None)


class Number(Entity):
    LIST, STATE, COMMAND = 49, 50, 51

    def description(self):
        options = self.options
        return (Entity.description(self) + _bytes(5, self.icon) + _float(6, options.get("minimum", 0))
                + _float(7, options.get("maximum", 100)) + _float(8, options.get("step", 1))
                + _bytes(11, options.get("unit", "")) + _uint(12, options.get("mode", 2)))

    def state_message(self):
        if self.state is None:
            return _fixed32(1, self.key) + _bool(3, True)
        return _fixed32(1, self.key) + _float(2, self.state)

    def command(self, fields):
        return _as_float(_first(fields, 2))


class Select(Entity):
    LIST, STATE, COMMAND = 52, 53, 54

    def description(self):
        return Entity.description(self) + _bytes(5, self.icon) + b"".join(_bytes(6, option) for option in self.options.get("choices", ()))

    def state_message(self):
        return _fixed32(1, self.key) + _bytes(2, self.state or "") + _bool(3, self.state is None)

    def command(self, fields):
        return _text(fields, 2)


class Button(Entity):
    LIST, COMMAND = 61, 62

    def description(self):
        return Entity.description(self) + _bytes(5, self.icon) + _bytes(8, self.options.get("device_class", ""))

    def _received(self, fields):
        if self.on_command is not None:
            self.on_command(self, None)


class Light(Entity):
    """A light: state is a dict {"on": bool, "brightness": 0.0–1.0}. A command gives the keys
    Home Assistant changed, and the handler applies them with set()."""
    LIST, STATE, COMMAND = 15, 24, 32

    def __init__(self, *args, **options):
        Entity.__init__(self, *args, **options)
        self.state = {"on": False, "brightness": 1.0}

    def set(self, change):
        state = dict(self.state)
        state.update(change)
        return Entity.set(self, state)

    def description(self):
        mode = COLOR_MODE_BRIGHTNESS if self.options.get("dimmable", True) else COLOR_MODE_ON_OFF
        return Entity.description(self) + _packed(12, (mode,)) + _bytes(14, self.icon)

    def state_message(self):
        dimmable = self.options.get("dimmable", True)
        mode = COLOR_MODE_BRIGHTNESS if dimmable else COLOR_MODE_ON_OFF
        brightness = self.state["brightness"] if dimmable else 1.0
        return _fixed32(1, self.key) + _bool(2, self.state["on"]) + _float(3, brightness) + _uint(11, mode)

    def command(self, fields):
        change = {}
        if _first(fields, 2):
            change["on"] = bool(_first(fields, 3))
        if _first(fields, 4):
            change["brightness"] = _as_float(_first(fields, 5))
        return change


class Service:
    """An action of the board that Home Assistant can perform: esphome.<device name>_<name>,
    with typed arguments. Home Assistant calls callback(**arguments).

    An argument is (name, kind) or (name, kind, options): options may give "default" (then the
    argument is optional: Home Assistant fills it in when an automation leaves it out, and the
    board when a client sends fewer arguments), "description" and "example", shown by Home
    Assistant. A protocol buffer cannot tell 0, false or "" from nothing: they arrive as such."""

    def __init__(self, name, arguments, callback, description=""):
        self.arguments = []
        for argument in arguments:
            name_, kind = argument[0], argument[1]
            options = argument[2] if len(argument) > 2 else {}
            if kind not in ARGUMENT_TYPES:
                raise ValueError("argument type " + kind)
            self.arguments.append((name_, kind, options))
        self.name = name
        self.callback = callback
        self.text = description
        self.key = key_of("service:" + name)

    def description(self):
        arguments = b""
        for name, kind, options in self.arguments:
            argument = _bytes(1, name) + _uint(2, ARGUMENT_TYPES[kind])
            argument += _bytes(3, options.get("description", "")) + _bytes(4, str(options.get("example", "")))
            if "default" in options:
                default = options["default"]
                if kind == "bool":
                    default = "true" if default else "false"
                argument += _bool(5, True) + _bytes(6, str(default))
            arguments += _bytes(3, argument)
        return _bytes(1, self.name) + _fixed32(2, self.key) + arguments + _bytes(5, self.text)

    def run(self, raw_arguments):
        values = {}
        raw_arguments = list(raw_arguments)
        for index, (name, kind, options) in enumerate(self.arguments):
            if index >= len(raw_arguments):                     # not sent at all
                values[name] = options.get("default", {"bool": False, "int": 0, "float": 0.0}.get(kind, ""))
                continue
            fields = decode(raw_arguments[index])
            if kind == "bool":
                values[name] = bool(_first(fields, 1))
            elif kind == "int":
                if 5 in fields:                                     # sint32
                    number = _first(fields, 5)
                    values[name] = (number >> 1) ^ -(number & 1)
                else:                                               # int32, of old clients
                    number = _first(fields, 2)
                    values[name] = number - (1 << 64) if number >= 1 << 63 else number
            elif kind == "float":
                values[name] = _as_float(_first(fields, 3))
            else:
                values[name] = _text(fields, 4)
        self.callback(**values)


# ---- The connection with one client ----

class _Client:
    def __init__(self, sock, address):
        self.sock = sock
        self.address = address
        self.input = b""
        self.output = b""
        self.hello = False
        self.states = False       # subscribed to the board's states
        self.actions = False      # subscribed to actions
        self.ha_states = False    # subscribed to Home Assistant's states
        self.heard = _now_ms()
        self.closing = False
        self.noise = None         # with a key: "hello", "handshake", "answer", "ready"
        self.responder = None
        self.answering = None     # the generator of the reply of the handshake
        self.receive = None       # the Ciphers, once the handshake is done
        self.transmit = None


class Server:
    """The server of the board. Everything happens in poll(), from a timer of the GUI."""

    def __init__(self, name, friendly_name="", mac=None, interface=None, port=PORT, host="0.0.0.0", model="",
                 manufacturer="Copper and Code", project_name="copper-and-code.panel", project_version=__version__,
                 suggested_area="", note=None, on_link=None, on_time=None, max_clients=MAX_CLIENTS,
                 encryption_key=None):
        self.name = name
        self.psk = None
        if encryption_key:
            import binascii
            self.psk = binascii.a2b_base64(encryption_key) if isinstance(encryption_key, str) else bytes(encryption_key)
            if len(self.psk) != 32:
                raise ValueError("the encryption key is 32 bytes, in base64")
        self.friendly_name = friendly_name or name
        # The simulator has neither WiFi nor a chip id: there the name gives the address.
        self.mac = mac or board_mac(interface) or "02:00:00:%02X:%02X:%02X" % tuple(key_of(name).to_bytes(4, "big")[1:])
        self.port = port
        self.host = host
        self.model = model
        self.manufacturer = manufacturer
        self.project_name = project_name
        self.project_version = project_version
        self.suggested_area = suggested_area
        self.note = note or (lambda text: None)
        self.on_link = on_link
        self.on_time = on_time
        self.max_clients = max_clients
        self.entities = []
        self._by_key = {}
        self._watches = []            # (entity_id, attribute, callback)
        self.services = []
        self._pending = []            # (call id, callback) of actions waiting for a response
        self._call_id = 0
        self.ha = {}                  # (entity_id, attribute) → last state received
        self.clients = []
        self.listener = None
        self.time = None              # (epoch seconds, ticks_ms when received)
        self.timezone = ""
        self.slowest_ms = 0           # the longest poll so far

    # Entities of the board

    def _add(self, kind, object_id, name, **options):
        entity = kind(self, object_id, name, **options)
        if entity.key in self._by_key:
            raise ValueError("two entities with the id " + object_id)
        self.entities.append(entity)
        self._by_key[entity.key] = entity
        return entity

    def switch(self, object_id, name, on_command=None, icon="", device_class=""):
        return self._add(Switch, object_id, name, on_command=on_command, icon=icon, device_class=device_class)

    def light(self, object_id, name, on_command=None, icon="", dimmable=True):
        return self._add(Light, object_id, name, on_command=on_command, icon=icon, dimmable=dimmable)

    def sensor(self, object_id, name, unit="", decimals=1, icon="", device_class="", state_class=1):
        return self._add(Sensor, object_id, name, unit=unit, decimals=decimals, icon=icon, device_class=device_class, state_class=state_class)

    def binary_sensor(self, object_id, name, icon="", device_class=""):
        return self._add(BinarySensor, object_id, name, icon=icon, device_class=device_class)

    def text_sensor(self, object_id, name, icon=""):
        return self._add(TextSensor, object_id, name, icon=icon)

    def number(self, object_id, name, minimum=0, maximum=100, step=1, on_command=None, unit="", icon="", mode=2):
        return self._add(Number, object_id, name, on_command=on_command, minimum=minimum, maximum=maximum, step=step, unit=unit, icon=icon, mode=mode)

    def select(self, object_id, name, choices, on_command=None, icon=""):
        return self._add(Select, object_id, name, on_command=on_command, choices=tuple(choices), icon=icon)

    def button(self, object_id, name, on_press, icon="", device_class=""):
        return self._add(Button, object_id, name, on_command=on_press, icon=icon, device_class=device_class)

    def service(self, name, arguments, callback, description=""):
        """An action of the board for Home Assistant; arguments: ((name, "bool" | "int" | "float" |
        "string"[, options]), ...), see Service."""
        service = Service(name, arguments, callback, description)
        self.services.append(service)
        return service

    # Home Assistant from the board

    def watch(self, entity_id, callback, attribute=""):
        """Call callback(state as text) now if known and at each change of an entity of Home Assistant,
        or of one of its attributes."""
        self._watches.append((entity_id, attribute or "", callback))
        known = self.ha.get((entity_id, attribute or ""))
        if known is not None:
            callback(known)
        for client in self.clients:
            if client.ha_states:
                self._send(client, SUBSCRIBE_HA_STATE, _bytes(1, entity_id) + _bytes(2, attribute))

    def action(self, name, data=None, on_response=None):
        """Ask Home Assistant to perform an action, such as "light.turn_on" with {"entity_id": …}.
        False when no client takes actions. Home Assistant performs it only if the device's options
        allow it. With on_response, one client is asked, and on_response(success, text) receives
        the response as JSON text, or the error."""
        body = _bytes(1, name) + b"".join(_bytes(2, _bytes(1, str(key)) + _bytes(2, str(value))) for key, value in (data or {}).items())
        if on_response is not None:
            self._call_id = self._call_id % 0xFFFFFFFF + 1
            body += _uint(6, self._call_id) + _bool(7, True)
        sent = False
        for client in self.clients:
            if client.actions:
                self._send(client, ACTION_REQUEST, body)
                sent = True
                if on_response is not None:
                    self._pending.append((self._call_id, on_response))
                    del self._pending[:-MAX_PENDING]
                    break
        return sent

    def event(self, name, data=None):
        """Fire an event in Home Assistant, such as "esphome.panel_answer" with {"answer": "OK"}: an
        automation can trigger on it. Its name must start with "esphome.". False when no client
        takes actions."""
        body = _bytes(1, name) + b"".join(_bytes(2, _bytes(1, str(key)) + _bytes(2, str(value))) for key, value in (data or {}).items())
        body += _bool(5, True)
        sent = False
        for client in self.clients:
            if client.actions:
                self._send(client, ACTION_REQUEST, body)
                sent = True
                break                   # one Home Assistant fires it once
        return sent

    @property
    def linked(self):
        """True while Home Assistant (a client subscribed to its states) is connected."""
        return any(client.ha_states for client in self.clients)

    def now(self):
        """The time from Home Assistant, in seconds since 1970, or None before it said."""
        if self.time is None:
            return None
        epoch, at = self.time
        return epoch + _since(at) // 1000

    # Running

    def start(self):
        if socket is None:
            raise OSError("no sockets here")
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(socket.getaddrinfo(self.host, self.port)[0][-1])
        listener.listen(self.max_clients)
        listener.setblocking(False)
        self.listener = listener
        self.note("listening on port %d" % self.port)

    def stop(self):
        for client in list(self.clients):
            self._send(client, DISCONNECT_REQUEST)
            self._flush(client)
            self._drop(client, "stopped")
        if self.listener is not None:
            self.listener.close()
            self.listener = None

    def poll(self, budget_ms=5):
        """Accept, read, answer and write, for at most about budget_ms."""
        if self.listener is None:
            return
        start = _now_ms()
        self._accept()
        for client in list(self.clients):
            if client.noise == "answer":        # the handshake's reply: a little at each poll
                self._answer(client, start, budget_ms)
            if client.input and client.noise != "answer":   # what the last poll left: first
                self._work(client, start, budget_ms)
            if client in self.clients and (not client.input or _since(start) < budget_ms):
                self._read(client, start, budget_ms)
            if client in self.clients:
                self._flush(client)
            if client in self.clients and _since(client.heard) > SILENCE_MS:
                self._drop(client, "silent")
            if _since(start) >= budget_ms:
                break
        elapsed = _since(start)
        if elapsed > self.slowest_ms:
            self.slowest_ms = elapsed

    def _accept(self):
        try:
            sock, address = self.listener.accept()
        except OSError:
            return
        if len(self.clients) >= self.max_clients:
            sock.close()
            self.note("refused a client: %d connected" % len(self.clients))
            return
        sock.setblocking(False)
        client = _Client(sock, address)
        if self.psk is not None:
            client.noise = "hello"
        self.clients.append(client)
        self.note("client connected")

    def _read(self, client, start, budget_ms):
        try:
            data = client.sock.recv(READ_SIZE)
        except OSError as error:
            if not _would_block(error):
                self._drop(client, "connection lost")
            return              # nothing to read now
        if not data:
            self._drop(client, "closed by the client")
            return
        client.heard = _now_ms()
        client.input += data
        self._work(client, start, budget_ms)

    def _work(self, client, start, budget_ms):
        try:
            self._frames(client, start, budget_ms)
        except (ValueError, IndexError, KeyError, UnicodeError) as error:
            self._drop(client, "malformed: %s" % error)

    def _frames(self, client, start, budget_ms):
        """The complete frames of the input, until the budget of the poll is spent: the rest waits
        for the next poll, so that a burst (Home Assistant connecting) never holds the screen. One
        frame at least, so that every poll moves on."""
        if client.noise is not None:
            self._noise_frames(client, start, budget_ms)
            return
        handled = 0
        while client.input and client in self.clients and (not handled or _since(start) < budget_ms):
            data = client.input
            if data[0] != 0:
                raise ValueError("not a plaintext frame")
            try:
                size, index = _read_varint(data, 1)
                kind, index = _read_varint(data, index)
            except Incomplete:
                if len(data) > 12:
                    raise ValueError("header too long")
                return
            if size > MAX_FRAME:
                raise ValueError("frame of %d bytes" % size)
            if len(data) < index + size:
                return
            payload = data[index:index + size]
            client.input = data[index + size:]
            self._handle(client, kind, decode(payload))
            handled += 1

    def _noise_frames(self, client, start, budget_ms):
        """Frames of an encrypted connection: 0x01, the size in two bytes, then the frame. First the
        hello and the handshake of Noise, then messages: type and size in four bytes, then the
        protobuf, all encrypted."""
        handled = 0
        while client.input and client in self.clients and client.noise != "answer" and (not handled or _since(start) < budget_ms):
            data = client.input
            if data[0] == 0 and client.noise == "hello":
                # a client without the key: tell it that the board wants encryption, as ESPHome does
                client.output += _noise_frame(b"\x01")
                self._flush(client)
                self._drop(client, "plaintext client: the board wants the encryption key")
                return
            if data[0] != 1:
                raise ValueError("not an encrypted frame")
            if len(data) < 3:
                return
            size = (data[1] << 8) | data[2]
            if size > MAX_FRAME + 20:
                raise ValueError("frame of %d bytes" % size)
            if len(data) < 3 + size:
                return
            payload = bytes(data[3:3 + size])
            client.input = data[3 + size:]
            handled += 1
            if client.noise == "hello":
                # the server hello: the protocol chosen (1, NNpsk0), the name and the MAC address
                client.output += _noise_frame(b"\x01" + self.name.encode() + b"\0" + self.mac.encode() + b"\0")
                client.noise = "handshake"
            elif client.noise == "handshake":
                import native_noise
                client.responder = native_noise.Responder(self.psk, b"NoiseAPIInit\0\0")
                if not payload or payload[0] != 0 or not client.responder.read_first(payload[1:]):
                    client.output += _noise_frame(b"\x01Handshake MAC failure")
                    self._flush(client)
                    self._drop(client, "wrong encryption key")
                    return
                client.noise = "answer"
                client.answering = client.responder.answer()
            else:
                import native_noise
                try:
                    message = client.receive.decrypt(payload)
                except native_noise.AuthenticationError:
                    raise ValueError("a frame that does not decrypt")
                if len(message) < 4:
                    raise ValueError("message too short")
                self._handle(client, (message[0] << 8) | message[1], decode(message[4:]))

    def _answer(self, client, start, budget_ms):
        """Move the reply of the handshake on, within the budget; send it when it is ready."""
        try:
            while True:
                next(client.answering)
                if _since(start) >= budget_ms:
                    return
        except StopIteration:
            pass
        client.output += _noise_frame(b"\0" + client.responder.reply)
        client.receive, client.transmit = client.responder.split()
        client.responder = client.answering = None
        client.noise = "ready"
        self.note("encrypted connection")

    def _handle(self, client, kind, fields):
        if kind == HELLO_REQUEST:
            client.hello = True
            self._send(client, HELLO_RESPONSE, _uint(1, API_VERSION[0]) + _uint(2, API_VERSION[1])
                       + _bytes(3, "native_api %s" % __version__) + _bytes(4, self.name))
        elif kind == DISCONNECT_REQUEST:
            self._send(client, DISCONNECT_RESPONSE)
            self._flush(client)
            self._drop(client, "disconnected")
        elif kind == DISCONNECT_RESPONSE:
            self._drop(client, "disconnected")
        elif kind == PING_REQUEST:
            self._send(client, PING_RESPONSE)
        elif kind == DEVICE_INFO_REQUEST:
            self._send(client, DEVICE_INFO_RESPONSE, self._device_info())
        elif kind == LIST_ENTITIES_REQUEST:
            for entity in self.entities:
                self._send(client, entity.LIST, entity.description())
            for service in self.services:
                self._send(client, LIST_SERVICE, service.description())
            self._send(client, LIST_ENTITIES_DONE)
        elif kind == SUBSCRIBE_STATES:
            client.states = True
            for entity in self.entities:
                if entity.STATE and entity.state is not None:
                    self._send(client, entity.STATE, entity.state_message())
        elif kind == SUBSCRIBE_ACTIONS:
            client.actions = True
        elif kind == SUBSCRIBE_HA_STATES:
            was = self.linked
            client.ha_states = True
            for entity_id, attribute, _callback in self._watches:
                self._send(client, SUBSCRIBE_HA_STATE, _bytes(1, entity_id) + _bytes(2, attribute))
            self._send(client, GET_TIME_REQUEST)
            if not was and self.on_link:
                self.on_link(True)
        elif kind == HA_STATE:
            self._ha_state(_text(fields, 1), _text(fields, 3), _text(fields, 2))
        elif kind == GET_TIME_RESPONSE:
            self.time = (_first(fields, 1), _now_ms())
            self.timezone = _text(fields, 2)
            if self.on_time:
                self.on_time(self.time[0], self.timezone)
        elif kind == EXECUTE_SERVICE:
            key = _first(fields, 1)
            for service in self.services:
                if service.key == key:
                    try:
                        service.run(fields.get(2, []))
                    except Exception as error:      # a fault of the app must not drop the client
                        self.note("action %s failed: %r" % (service.name, error))
        elif kind == ACTION_RESPONSE:
            call_id = _first(fields, 1)
            for index, (pending_id, callback) in enumerate(self._pending):
                if pending_id == call_id:
                    del self._pending[index]
                    if _first(fields, 2):
                        callback(True, bytes(_first(fields, 4, b"")).decode())
                    else:
                        callback(False, _text(fields, 3))
                    break
        else:
            entity = None
            if 1 in fields:
                entity = self._by_key.get(_first(fields, 1))
            if entity is not None and kind == entity.COMMAND:
                entity._received(fields)
            # anything else is ignored: new requests of Home Assistant must not break the board

    def _ha_state(self, entity_id, attribute, state):
        self.ha[(entity_id, attribute)] = state
        for watched, watched_attribute, callback in self._watches:
            if watched == entity_id and watched_attribute == attribute:
                callback(state)

    def _device_info(self):
        return (_bytes(2, self.name) + _bytes(3, self.mac) + _bytes(6, self.model)
                + _bytes(8, self.project_name) + _bytes(9, self.project_version)
                + _bytes(12, self.manufacturer) + _bytes(13, self.friendly_name) + _bytes(16, self.suggested_area)
                + _bool(19, self.psk is not None))

    def _broadcast_state(self, entity):
        if not entity.STATE:
            return
        message = entity.state_message()
        for client in self.clients:
            if client.states:
                self._send(client, entity.STATE, message)

    # Sending

    def _send(self, client, kind, payload=b""):
        if client.closing:
            return
        if client.noise is None:
            client.output += frame(kind, payload)
        elif client.noise == "ready":
            message = bytes(((kind >> 8) & 0xFF, kind & 0xFF, (len(payload) >> 8) & 0xFF, len(payload) & 0xFF)) + payload
            client.output += _noise_frame(client.transmit.encrypt(message))
        else:
            return                  # nothing goes out before the handshake is done
        if len(client.output) > MAX_OUTPUT:
            client.closing = True

    def _flush(self, client):
        if client.closing:
            self._drop(client, "too slow to read")
            return
        while client.output:
            try:
                sent = client.sock.send(client.output[:READ_SIZE * 2])
            except OSError as error:
                if not _would_block(error):
                    self._drop(client, "send failed")
                return
            if not sent:
                return
            client.output = client.output[sent:]

    def _drop(self, client, why):
        if client not in self.clients:
            return
        was = self.linked
        self.clients.remove(client)
        try:
            client.sock.close()
        except OSError:
            pass
        self.note("client gone: %s" % why)
        if was and not self.linked and self.on_link:
            self.on_link(False)
