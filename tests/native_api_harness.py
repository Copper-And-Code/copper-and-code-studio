# Run by the MicroPython runtime of the simulator for tests/test_native_api.py: a server of
# examples/480x480/ha-panel/native_api.py with one entity of each kind. Each thing that happens is printed
# on one line, for the test to read.
#
#   lvsim-runtime native_api_harness.py PORT [SILENCE_MS [BUDGET_MS [ENCRYPTION_KEY]]]
import gc
import json
import sys
import time

import native_api

port = int(sys.argv[1])
if len(sys.argv) > 2:
    native_api.SILENCE_MS = int(sys.argv[2])
BUDGET_MS = int(sys.argv[3]) if len(sys.argv) > 3 else 5
KEY = sys.argv[4] if len(sys.argv) > 4 else None


def say(*parts):
    print(" ".join(str(part) for part in parts))


server = native_api.Server("harness", friendly_name="Harness", mac="02:00:00:00:00:42", port=port, host="127.0.0.1",
                           model="Simulator", project_name="copper-and-code.tests", note=lambda text: say("NOTE", text),
                           on_link=lambda linked: say("LINK", linked), on_time=lambda epoch, zone: say("TIME", epoch, zone),
                           encryption_key=KEY)


def echo(label, encode=str):
    def command(entity, value):
        say(label, encode(value))
        entity.set(value)
    return command


relay = server.switch("relay", "Relay", on_command=echo("SWITCH"))
lamp = server.light("lamp", "Lamp", on_command=echo("LIGHT", lambda change: json.dumps(change)))
temperature = server.sensor("temperature", "Temperature", unit="°C", decimals=1, device_class="temperature")
temperature.set(21.5)
door = server.binary_sensor("door", "Door", device_class="door")
door.set(True)
page = server.text_sensor("page", "Page")
page.set("home")
volume = server.number("volume", "Volume", 0, 100, 5, on_command=echo("NUMBER"))
volume.set(30)
mode = server.select("mode", "Mode", ("day", "night"), on_command=echo("SELECT"))
mode.set("day")


def report(_entity, _value):
    gc.collect()
    say("REPORT", gc.mem_free(), server.slowest_ms, len(server.clients))


server.button("report", "Report", report)
server.button("act", "Act", lambda e, v: say("ACTION", server.action("light.turn_on", {"entity_id": "light.kitchen", "brightness": 128})))
server.button("bump", "Bump", lambda e, v: temperature.set(temperature.state + 1))
server.button("later", "Later", lambda e, v: server.watch("weather.home", lambda value: say("HA weather.home -", value)))
server.button("stop", "Stop", lambda e, v: (server.stop(), say("STOPPED")))
server.button("ask", "Ask", lambda e, v: say("ASKED", server.action("weather.get_forecasts", {"entity_id": "weather.home", "type": "daily"},
                                                                     on_response=lambda ok, text: say("RESPONSE", ok, text))))
server.service("tone", (("frequency", "int"), ("label", "string"), ("loud", "bool"), ("gain", "float")),
               lambda frequency, label, loud, gain: say("SERVICE", frequency, label, loud, "%.2f" % gain))
server.service("broken", (), lambda: 1 / 0)
server.service("notify", (("title", "string"), ("message", "string"),
                          ("level", "string", {"default": "info", "description": "info, warning or alarm", "example": "warning"}),
                          ("timeout", "int", {"default": 30}), ("popup", "bool", {"default": True})),
               lambda title, message, level, timeout, popup: say("NOTIFY", title, message, level, timeout, popup),
               description="A notice on the panel")
server.button("answer", "Answer", lambda e, v: say("EVENT", server.event("esphome.harness_answer", {"id": "n1", "answer": "Seen"})))
server.watch("sun.sun", lambda value: say("HA sun.sun -", value))
server.watch("sun.sun", lambda value: say("HA sun.sun elevation", value), attribute="elevation")

server.start()
say("READY")
while True:
    server.poll(BUDGET_MS)
    time.sleep_ms(2)
