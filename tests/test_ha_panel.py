"""examples/480x480/ha-panel: the Home Assistant panel. Its data (which widget shows which entity), its demo
mode, and the whole panel in the simulator with aioesphomeapi, the client Home Assistant uses, in
the place of Home Assistant: the states it sends reach the widgets, a tap asks it for an action,
and it commands the board's own entities."""
import ast
import asyncio
import base64
import json
from pathlib import Path
import socket
import threading
import time

import pytest

from copper_and_code_studio.core.model import Project
from copper_and_code_studio.platform import runtime_path
from copper_and_code_studio.sim.script import _widget_center, play
from copper_and_code_studio.sim.session import Session

ROOT = Path(__file__).parents[1]
EXAMPLE = ROOT / "examples" / "480x480" / "ha-panel"
PROJECT = EXAMPLE / "project.json"
needs_runtime = pytest.mark.skipif(not runtime_path().exists(), reason="native runtime not built")


def modules():
    return {module["name"]: module["source"] for module in json.loads(PROJECT.read_text())["modules"]}


def entities():
    namespace = {}
    exec(compile(modules()["ha_entities"], "ha_entities.py", "exec"), namespace)
    return namespace


def widget_names():
    return {widget.name for page in Project.load(PROJECT).pages for widget in page.widgets}


def test_the_project_carries_the_same_native_api_and_native_noise_as_the_files():
    assert modules()["native_api"] == (EXAMPLE / "native_api.py").read_text()
    assert modules()["native_noise"] == (EXAMPLE / "native_noise.py").read_text()


def test_every_entity_has_its_widgets_and_demo_values():
    data, names = entities(), widget_names()
    ids = [entity_id for entity_id, _kind, _prefix, _options in data["ENTITIES"]]
    assert len(ids) == len(set(ids)) and set(data["DEMO"]) == set(ids)
    for entity_id, kind, prefix, options in data["ENTITIES"]:
        if kind in ("light", "switch", "temperature", "humidity", "scene", "automation"):       # cards made by the app
            assert {"lights_tab", "plugs_tab", "climate_tab", "scenes_tab"} <= names and not any(name.startswith(prefix) for name in names)
            continue
        wanted = {"weather": ["temp", "condition", "details"], "energy": [],
                  "power": ["chart", "chart_top"] if options.get("history") else []}[kind]
        assert prefix in names or kind == "weather", entity_id
        for part in wanted:
            assert f"{prefix}_{part}" in names, (entity_id, part)
    days = next(options["days"] for _id, kind, _prefix, options in data["ENTITIES"] if kind == "weather")
    for day in range(1, days + 1):
        for part in ("name", "condition", "high", "low", "rain"):
            assert f"day{day}_{part}" in names


def test_states_as_text_become_what_the_widgets_show():
    data = entities()
    assert [data["is_on"](state) for state in ("on", "off", "unavailable", None)] == [True, False, None, None]
    assert data["number"]("21.5") == 21.5 and data["number"]("unknown") is None
    assert [data["percent"](value) for value in ("255", "128", "0", None, "x")] == [100, 50, 0, None, None]
    assert [data["watts"](state, unit) for state, unit in (("640", "W"), ("1.25", "kW"), ("x", "W"))] == [640, 1250, None]
    dimmable = data["dimmable"]
    assert dimmable("['brightness']") and dimmable("[<ColorMode.COLOR_TEMP: 'color_temp'>, <ColorMode.HS: 'hs'>]")
    assert not dimmable("[<ColorMode.ONOFF: 'onoff'>]") and not dimmable(None) and dimmable("unknown", True)


def test_a_board_can_have_its_own_lights_and_plugs():
    merged = entities()["merged"]
    examples = entities()["ENTITIES"]
    assert merged(None) == examples and merged([["x"], "bad", 3]) == examples
    mine = [["light.a", "light"], ["light.b", "light", "", {"name": "B"}], ["switch.c", "switch"], ["scene.d", "scene"], ["automation.e", "automation"]]
    own = merged(mine)
    kinds = [(entity_id, kind, prefix) for entity_id, kind, prefix, _options in own]
    assert kinds == [("light.a", "light", "light1"), ("light.b", "light", "light2"), ("switch.c", "switch", "plug1"),
                     ("scene.d", "scene", "scene1"), ("automation.e", "automation", "automation1")]     # nothing invented: the other tabs hide
    assert dict((entity_id, options) for entity_id, _kind, _prefix, options in own)["light.b"] == {"name": "B"}
    # A list of the first boards, in cac_settings: the examples of the kinds it does not name, but no invented routines.
    legacy = merged(mine[:3], legacy=True)
    assert [entry for entry in legacy if entry[1] == "weather"] == [entry for entry in examples if entry[1] == "weather"]
    assert not [entry for entry in legacy if entry[1] in ("scene", "automation")]


def test_the_forecast_and_its_days():
    data = entities()
    assert len(data["forecast"](json.loads(data["DEMO_FORECAST"]))) == 5
    assert data["forecast"]({"response": {"weather.home": {"forecast": [1]}}}) == [1] and data["forecast"]({"x": 1}) == []
    offsets = [data["utc_offset"](zone) for zone in ("CET-1CEST,M3.5.0,M10.5.0/3", "EST5EDT,M3.2.0,M11.1.0", "<+0530>-5:30", "UTC0", "", "<-03>3")]
    assert offsets == [3600, -18000, 19800, 0, 0, -10800]
    weekday = data["weekday"]
    assert weekday("2026-12-01T11:00:00+00:00") == 1                          # a Tuesday
    assert weekday("2026-11-30T23:00:00+00:00", 3600) == 1                    # local midnight in Rome, in UTC
    assert weekday("2026-12-01T00:00:00+01:00", 3600) == 1
    assert weekday("2026-12-01T05:00:00+00:00", -18000) == 1                  # local midnight in New York
    assert weekday("2026-12-01T17:00:00+00:00", -18000) == 1                  # and local noon
    assert weekday("1970-01-01") == 3 and weekday(None) is None and weekday("soon") is None


def test_every_text_of_the_panel_has_an_italian_translation():
    project = json.loads(PROJECT.read_text())
    tree = ast.parse(project["code"]["module"])
    italian = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and node.targets[0].id == "IT")
    used = {node.args[0].value for node in ast.walk(ast.parse(modules()["ha_app"]))
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "t" and isinstance(node.args[0], ast.Constant)}
    designed = {widget["props"]["text"] for widget in project["pages"][0]["widgets"]
                if widget["props"].get("text") and widget["props"].get("font") != "ha_icons.ttf"}           # icons are not words
    assert used - set(italian) == set()
    assert designed - set(italian) == {"--"}
    words = set(entities()["CONDITIONS"].values()) | {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}
    assert words - set(italian) == set()


# ---- In the simulator, without Home Assistant: the demo ----

# The cards of the lights and of the plugs are made by the app: their switches, by position.
CARD_SWITCH = {"light1_switch": (420, 147), "light2_switch": (420, 267), "light3_switch": (420, 387),
               "plug1_switch": (420, 155), "plug2_switch": (420, 245), "plug3_switch": (420, 335), "plug4_switch": (420, 425)}


def tap(name):
    if name in CARD_SWITCH:
        return {"action": "tap", "x": CARD_SWITCH[name][0], "y": CARD_SWITCH[name][1]}
    return {"action": "tap", "widget": name}


def center(project, name):
    return CARD_SWITCH[name] if name in CARD_SWITCH else _widget_center(project, name)


def text_is(widget, text):
    return {"action": "assert", "expr": f"ha_app.ui.{widget}.get_text() == {text!r}"}


@needs_runtime
def test_demo_every_control_answers():
    steps = [
        {"action": "wait", "ms": 200},
        text_is("status", "Demo values"), text_is("light1_state", "On  80%"), text_is("light2_state", "Off"),
        tap("light2_switch"), {"action": "wait", "ms": 100}, text_is("light2_state", "On  50%"),
        tap("light1_switch"), {"action": "wait", "ms": 100}, text_is("light1_state", "Off"),
        tap("light3_switch"), {"action": "wait", "ms": 100}, text_is("light3_state", "Off"),
        {"action": "drag", "x": 40, "y": 319, "x_to": 470, "y_to": 319, "ms": 300}, {"action": "wait", "ms": 100},
        text_is("light2_state", "On  100%"),
        tap("tab_plugs"), {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.tab == 1 and not ha_app.ui.plugs_tab.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "assert", "expr": "ha_app.ui.lights_tab.has_flag(lv.obj.FLAG.HIDDEN)"},
        # A plug asks first: Cancel leaves it, the answer switches it, no answer in 10 s leaves it.
        tap("plug2_switch"), {"action": "wait", "ms": 100}, text_is("plug2_state", "Off"),
        text_is("confirm_text", "Turn on Washing machine?"), {"action": "tap", "x": 155, "y": 285}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app._confirm is None and ha_app.ui.confirm_yes is None"}, text_is("plug2_state", "Off"),
        tap("plug2_switch"), {"action": "wait", "ms": 100}, text_is("confirm_text", "Turn on Washing machine?"),
        {"action": "tap", "x": 325, "y": 285}, {"action": "wait", "ms": 100}, text_is("plug2_state", "On"),
        tap("plug1_switch"), {"action": "wait", "ms": 100}, text_is("confirm_text", "Turn off Desk lamp?"),
        {"action": "tap", "x": 325, "y": 285}, {"action": "wait", "ms": 100}, text_is("plug1_state", "Off"),
        tap("plug3_switch"), {"action": "wait", "ms": 10500}, {"action": "assert", "expr": "ha_app._confirm is None"}, text_is("plug3_state", "Off"),
        text_is("plug4_state", "Unavailable"), tap("plug4_switch"), {"action": "wait", "ms": 100}, text_is("plug4_state", "Unavailable"),
        tap("tab_climate"), {"action": "wait", "ms": 100},
        text_is("room1_temp", "21.4 °C"), text_is("room4_hum", "Humidity 81%"),
        {"action": "assert", "expr": "ha_app.ui.room4_hum_bar.get_value() == 81"},
        tap("tab_weather"), {"action": "wait", "ms": 100},
        text_is("weather_temp", "9.1 °C"), text_is("weather_condition", "Partly cloudy"), text_is("weather_details", "Humidity 76%    Wind 14 km/h"),
        text_is("day1_name", "Tue"), text_is("day1_condition", "Rain"), text_is("day1_high", "11°"), text_is("day1_low", "6°"), text_is("day1_rain", "80%"),
        text_is("day5_name", "Sat"), text_is("day5_low", "-2°"),
        tap("tab_energy"), {"action": "wait", "ms": 100},
        text_is("power_now", "640 W"), text_is("solar_now", "1.25 kW"), text_is("used_today", "7.4 kWh"), text_is("power_now_chart_top", "2 kW"),
        {"action": "assert", "expr": "ha_app.ui.power_now_chart.get_series_next(None) is not None and len(ha_app.history) == 60"},
        tap("tab_lights"), {"action": "wait", "ms": 100}, {"action": "assert", "expr": "ha_app.tab == 0"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


# ---- In the simulator, with the client of Home Assistant ----

def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


HOME = {
    ("light.living_room", ""): "on", ("light.living_room", "brightness"): "128",
    ("light.kitchen", ""): "off", ("light.kitchen", "brightness"): "None",
    ("light.hall", ""): "on",
    ("switch.desk_lamp", ""): "off", ("switch.washing_machine", ""): "on", ("switch.fan", ""): "unavailable", ("switch.heater", ""): "off",
    ("sensor.living_room_temperature", ""): "20.96", ("sensor.living_room_humidity", ""): "40.4",
    ("sensor.bedroom_temperature", ""): "18", ("sensor.bedroom_humidity", ""): "55",
    ("sensor.kitchen_temperature", ""): "unknown", ("sensor.kitchen_humidity", ""): "60",
    ("sensor.outside_temperature", ""): "-2.5", ("sensor.outside_humidity", ""): "90",
    ("weather.home", ""): "rainy", ("weather.home", "temperature"): "7.4", ("weather.home", "humidity"): "93",
    ("weather.home", "wind_speed"): "22.2", ("weather.home", "temperature_unit"): "°C", ("weather.home", "wind_speed_unit"): "km/h",
    ("sensor.house_power", ""): "2350", ("sensor.house_power", "unit_of_measurement"): "W",
    ("sensor.solar_power", ""): "0", ("sensor.solar_power", "unit_of_measurement"): "W",
    ("sensor.house_energy_today", ""): "11.26", ("sensor.house_energy_today", "unit_of_measurement"): "kWh",
    ("sensor.solar_energy_today", ""): "unavailable",
}
FORECAST = json.dumps({"weather.home": {"forecast": [
    {"datetime": "2026-11-30T23:00:00+00:00", "condition": "pouring", "temperature": 9.6, "templow": 4.4, "precipitation_probability": 95},
    {"datetime": "2026-12-01T23:00:00+00:00", "condition": "fog", "temperature": 8.0, "templow": 2.0},
    {"datetime": "2026-12-02T23:00:00+00:00", "condition": "rainy", "temperature": 7.0, "templow": 1.0, "precipitation": 13.3}]}}).encode()


class HomeAssistant:
    """aioesphomeapi in a thread of its own, while the test steps the simulator."""

    def __init__(self, session, port, key=None):
        self.session = session
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        self.client = self.run(self._make(port, key))
        self.asked, self.calls, self.states, self.forecasts = [], [], {}, []

    async def _make(self, port, key=None):
        return __import__("aioesphomeapi").APIClient("127.0.0.1", port, password=None, client_info="pytest", noise_psk=key)

    def run(self, coroutine, timeout=10):
        """Run a coroutine of the client while the panel keeps polling."""
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)
        deadline = time.monotonic() + timeout
        while not future.done() and time.monotonic() < deadline:
            self.session.wait(0.02)
        return future.result(timeout=0.1)

    def call(self, function, *args, **options):
        self.loop.call_soon_threadsafe(lambda: function(*args, **options))

    def subscribe(self):
        def on_state_sub(entity_id, attribute):
            self.asked.append((entity_id, attribute or ""))
            self.client.send_home_assistant_state(entity_id, attribute, HOME.get((entity_id, attribute or ""), "unknown"))
        self.call(self.client.subscribe_states, lambda state: self.states.__setitem__(state.key, state))
        def on_call(call):
            if call.service == "weather.get_forecasts":         # answered as Home Assistant does
                self.forecasts.append(call)
                self.client.send_homeassistant_action_response(call.call_id, True, "", FORECAST)
            else:
                self.calls.append(call)
        self.call(self.client.subscribe_home_assistant_states_and_services, lambda state: None, on_call, on_state_sub)

    def close(self):
        try:
            self.run(self.client.disconnect())
        finally:
            self.loop.call_soon_threadsafe(self.loop.stop)


def until(session, expression, seconds=5):
    """Step the panel until the expression is true, for at most seconds."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        succeeded, value = session.probe("eval", expression)
        assert succeeded, value
        if value:
            return
        session.wait(0.02)
    raise AssertionError(f"{expression} still false; console: {session._read_console()}")


def value(session, expression):
    succeeded, result = session.probe("eval", expression)
    assert succeeded, result
    return result


def texts(session, *names):
    return [value(session, f"ha_app.ui.{name}.get_text()") for name in names]


def ha_offset():
    """The offset the panel reads from the time zone that aioesphomeapi sends: that of this PC."""
    return -time.timezone


def key_of(object_id):
    number = 2166136261
    for byte in object_id.encode():
        number = ((number * 16777619) & 0xFFFFFFFF) ^ byte
    return number


@needs_runtime
def test_the_panel_follows_home_assistant_and_asks_it_for_actions():
    pytest.importorskip("aioesphomeapi")
    project = Project.load(PROJECT)
    port = free_port()
    with Session(project, 0, clock="real") as session:      # the client and the silence check run in real time
        session.wait(0.2)
        assert value(session, f"ha_app.listen({port})") is True
        home = HomeAssistant(session, port)
        try:
            home.run(home.client.connect(login=False))
            info = home.run(home.client.device_info())
            assert (info.name, info.friendly_name, info.model, info.project_name) == ("copper-panel", "Copper and Code panel", "Simulator", "copper-and-code.ha-panel")
            found, services = home.run(home.client.list_entities_services())
            assert {entity.object_id: type(entity).__name__ for entity in found} == {
                "backlight": "LightInfo", "page": "SelectInfo", "next_page": "ButtonInfo", "volume": "NumberInfo", "touch_sounds": "SwitchInfo",
                "chime": "ButtonInfo", "unread_notices": "SensorInfo", "last_notice": "TextSensorInfo"}
            assert next(entity for entity in found if entity.object_id == "page").options == ["Lights", "Plugs", "Climate", "Weather", "Energy", "Scenes", "Alerts"]
            services = {service.name: service for service in services}
            assert {name: [arg.name for arg in service.args] for name, service in services.items()} == {
                "play_sound": ["name"], "play_tone": ["frequency", "duration_ms"], "stop_sound": [],
                "notify": ["title", "message"],
                "notify_full": ["title", "message", "icon", "level", "sound", "popup", "timeout", "buttons", "id"],
                "dismiss": ["id"], "show_page": ["page"], "show_qr": ["text", "title", "timeout"]}

            home.subscribe()
            until(session, "ha_app.ui.status.get_text() == 'Home Assistant'")
            until(session, "ha_app.ui.room4_temp.get_text() == '-2.5 °C'")
            assert ("light.living_room", "brightness") in home.asked and ("switch.heater", "") in home.asked
            assert texts(session, "light1_state", "light2_state", "light3_state") == ["On  50%", "Off", "On"]
            assert texts(session, "plug1_state", "plug2_state", "plug3_state", "plug4_state") == ["Off", "On", "Unavailable", "Off"]
            assert texts(session, "room1_temp", "room1_hum", "room3_temp", "room3_hum") == ["21.0 °C", "Humidity 40%", "--", "Humidity 60%"]
            assert value(session, "ha_app.demo") is False and value(session, "ha_app.ui.lights_tab.get_style_opa(0)") == 255
            assert texts(session, "weather_temp", "weather_condition", "weather_details") == ["7.4 °C", "Rain", "Humidity 93%    Wind 22 km/h"]
            assert texts(session, "power_now", "solar_now", "used_today", "made_today") == ["2.35 kW", "0 W", "11.3 kWh", "--"]

            # The forecast: asked as soon as Home Assistant is linked, in the time zone it gives.
            until(session, "ha_app.ui.day1_condition.get_text() == 'Heavy rain'")
            assert [dict(call.data) for call in home.forecasts] == [{"entity_id": "weather.home", "type": "daily"}]
            assert texts(session, "day1_name", "day1_high", "day1_low", "day1_rain") == ["Tue", "10°", "4°", "95%"]
            assert texts(session, "day2_name", "day2_condition", "day2_rain", "day3_name", "day3_rain") == ["Wed", "Fog", "", "Thu", "13.3 mm"]
            assert texts(session, "day4_name", "day4_high") == ["--", "--"]
            assert value(session, "ha_app._utc_offset") == ha_offset()

            # A point of the chart a minute, from the power Home Assistant sends.
            session.probe("exec", "ha_app._sample_power()")
            assert value(session, "ha_app.history[-1]") == 2350 and texts(session, "power_now_chart_top") == ["3 kW"]

            # The sound, driven by Home Assistant.
            home.call(lambda: asyncio.ensure_future(home.client.execute_service(services["play_sound"], {"name": "doorbell"})))
            until(session, "ha_app.ha_sound.playing()")
            home.call(lambda: asyncio.ensure_future(home.client.execute_service(services["stop_sound"], {})))
            until(session, "not ha_app.ha_sound.playing()")
            home.call(lambda: asyncio.ensure_future(home.client.execute_service(services["play_tone"], {"frequency": 440, "duration_ms": 900})))
            until(session, "True", 0.5)
            deadline = time.monotonic() + 5
            while "LVSIM_TONE 440 900" not in session._read_console() and time.monotonic() < deadline:
                session.wait(0.02)
            assert session._read_console().count("LVSIM_TONE 440 900") == 1            # the speaker of the simulator
            home.call(home.client.number_command, key_of("volume"), 0)
            home.call(home.client.switch_command, key_of("touch_sounds"), False)
            until(session, "ha_app.ha_sound.volume == 0 and not ha_app.ha_sound.touch_sounds")
            assert value(session, "ha_app.ha_sound.play_sound('chime')") is False                  # silence
            assert value(session, "ha_app.cac_settings.section('ha_panel')") == {"volume": 0, "touch_sounds": False}
            home.call(home.client.number_command, key_of("volume"), 75)
            until(session, "ha_app.ha_sound.volume == 75")
            home.call(home.client.button_command, key_of("chime"))
            until(session, "ha_app.ha_sound.playing()")

            # A tap asks Home Assistant; the widget shows the last state Home Assistant sent.
            session.tap(*center(project, "light1_switch"))
            session.tap(*center(project, "light2_switch"))
            session.drag(40, 199, 300, 199, 0.3)
            home.run(asyncio.sleep(0.3))
            assert [(call.service, dict(call.data)) for call in home.calls[:2]] == [
                ("light.turn_off", {"entity_id": "light.living_room"}), ("light.turn_on", {"entity_id": "light.kitchen"})]
            assert home.calls[2].service == "light.turn_on" and dict(home.calls[2].data)["entity_id"] == "light.living_room"
            assert 55 <= int(dict(home.calls[2].data)["brightness_pct"]) <= 75
            assert texts(session, "light1_state", "light2_state") == ["On  50%", "Off"]

            # Home Assistant changes a state: the widget follows.
            home.call(home.client.send_home_assistant_state, "light.kitchen", "", "on")
            home.call(home.client.send_home_assistant_state, "light.kitchen", "brightness", "255")
            until(session, "ha_app.ui.light2_state.get_text() == 'On  100%'")
            assert value(session, "ha_app.ui.light2_slider.get_value()") == 100

            session.tap(*center(project, "tab_plugs"))
            session.tap(*center(project, "plug1_switch"))
            until(session, "ha_app._confirm is not None")
            assert len(home.calls) == 3                                      # nothing asked before the answer
            session.tap(325, 285)
            home.run(asyncio.sleep(0.3))
            assert (home.calls[-1].service, dict(home.calls[-1].data)) == ("switch.turn_on", {"entity_id": "switch.desk_lamp"})
            assert home.states[key_of("page")].state == "Plugs"

            # The board's own entities, commanded by Home Assistant.
            home.call(home.client.select_command, key_of("page"), "Climate")
            until(session, "ha_app.tab == 2")
            home.call(home.client.select_command, key_of("page"), "Energy")
            until(session, "ha_app.tab == 4")
            home.call(home.client.button_command, key_of("next_page"))
            until(session, "ha_app.tab == 5")                                   # Energy, then Scenes
            home.call(home.client.button_command, key_of("next_page"))
            until(session, "ha_app.tab == 6")                                   # Alerts
            home.call(home.client.button_command, key_of("next_page"))
            until(session, "ha_app.tab == 0")
            home.call(home.client.light_command, key_of("backlight"), state=True, brightness=0.4)
            until(session, "ha_app._backlight.state['on'] and abs(ha_app._backlight.state['brightness'] - 0.4) < 0.001")    # a float32
            home.run(asyncio.sleep(0.3))
            assert home.states[key_of("page")].state == "Lights"
            assert home.states[key_of("backlight")].brightness == pytest.approx(0.4)
        finally:
            home.close()

        # Home Assistant gone: the last values stay, dimmed, and a tap cannot ask anything.
        until(session, "ha_app.ui.status.get_text() == 'Waiting for Home Assistant'")
        assert value(session, "ha_app.ui.lights_tab.get_style_opa(0)") < 255
        assert texts(session, "light2_state") == ["On  100%"]
        calls = len(home.calls)
        session.tap(*center(project, "light3_switch"))
        until(session, "ha_app.ui.status.get_text() == 'Not linked to Home Assistant'")
        assert texts(session, "light3_state") == ["On"] and len(home.calls) == calls
        assert "Traceback" not in session._read_console()


@needs_runtime
def test_the_pages_and_the_tabs_scenario_match_their_baselines():
    from copper_and_code_studio.build.visual import PASSED, run_visual_tests

    from copper_and_code_studio.build.visual import baseline_dir

    project = Project.load(PROJECT)
    results = run_visual_tests(project, baseline_dir(PROJECT, project))
    assert [(result.page, result.status) for result in results if result.status != PASSED] == []
    assert len(results) == 12


def obj_center(session, name):
    """Where a widget the app made is on the screen."""
    return tuple(value(session, f"(lambda a: (ha_app.ui.{name}.get_coords(a), ((a.x1 + a.x2) // 2, (a.y1 + a.y2) // 2))[1])(lv.area_t())"))


@needs_runtime
def test_scenes_and_automations_ask_home_assistant(monkeypatch):
    pytest.importorskip("aioesphomeapi")
    ran = time.time() - 3600                                 # an hour ago: today, or yesterday just after midnight
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(ran))
    local = int(ran) + ha_offset()
    day = "today" if local // 86400 == (int(time.time()) + ha_offset()) // 86400 else "yesterday"
    monkeypatch.setitem(HOME, ("scene.good_night", "friendly_name"), "Good night")
    monkeypatch.setitem(HOME, ("script.leaving_home", ""), "on")                      # a script that is running
    monkeypatch.setitem(HOME, ("script.leaving_home", "friendly_name"), "Leaving home")
    monkeypatch.setitem(HOME, ("automation.garden_lights_at_sunset", ""), "on")
    monkeypatch.setitem(HOME, ("automation.garden_lights_at_sunset", "friendly_name"), "Garden lights")
    monkeypatch.setitem(HOME, ("automation.garden_lights_at_sunset", "last_triggered"), stamp)
    monkeypatch.setitem(HOME, ("automation.watering", ""), "off")
    monkeypatch.setitem(HOME, ("automation.watering", "last_triggered"), "None")
    project = Project.load(PROJECT)
    port = free_port()
    with Session(project, 0, clock="real") as session:
        session.wait(0.2)
        assert value(session, f"ha_app.listen({port})") is True
        home = HomeAssistant(session, port)
        try:
            home.run(home.client.connect(login=False))
            home.subscribe()
            until(session, "ha_app.ui.automation1_name.get_text() == 'Garden lights'")
            assert ("scene.good_night", "icon") in home.asked and ("automation.watering", "last_triggered") in home.asked
            session.tap(*center(project, "tab_scenes"))
            until(session, "ha_app.tab == 5")
            assert value(session, "ha_app.ui.scene3_card.get_style_bg_color(0).red") == 0xE0          # the accent: running
            assert value(session, "ha_app.ui.scene1_card.get_style_bg_color(0).red") == 0x1E
            hours = time.strftime("%H:%M", time.gmtime(local))
            assert texts(session, "automation1_state", "automation3_state") == [f"Last run {day} {hours}", "Off  Never run"]

            # A scene runs at once; an automation asks first, then runs, or is turned off.
            session.tap(*obj_center(session, "scene1_card"))
            until(session, "ha_app.ui.status.get_text() == 'Started: Good night'")
            session.tap(*obj_center(session, "automation1_run"))
            until(session, "ha_app._confirm is not None")
            assert texts(session, "confirm_text") == ["Run Garden lights?"]
            session.tap(325, 285)
            session.tap(*obj_center(session, "automation1_switch"))
            until(session, "ha_app._confirm is not None")
            assert texts(session, "confirm_text") == ["Turn off Garden lights?"]
            session.tap(325, 285)
            home.run(asyncio.sleep(0.3))
            assert [(call.service, dict(call.data)) for call in home.calls] == [
                ("scene.turn_on", {"entity_id": "scene.good_night"}),
                ("automation.trigger", {"entity_id": "automation.garden_lights_at_sunset"}),
                ("automation.turn_off", {"entity_id": "automation.garden_lights_at_sunset"})]

            # Home Assistant runs it: when it ran moves on.
            home.call(home.client.send_home_assistant_state, "automation.watering", "last_triggered", stamp)
            until(session, f"ha_app.ui.automation3_state.get_text() == 'Off  Last run {day} {hours}'")
        finally:
            home.close()
        assert "Traceback" not in session._read_console()


def test_a_tab_with_nothing_to_show_is_hidden(tmp_path):
    """A file with lights and scenes only: the other tabs go, the five left share the bar, with
    their names; Home Assistant cannot show a hidden one, and Next page skips them."""
    (tmp_path / "ha_panel.json").write_text(json.dumps({"lights": ["light.a"], "scenes": ["scene.b", "script.c"]}))
    steps = [
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.visible == [0, 5, 6]"},
        {"action": "assert", "expr": "[ha_app.ui.tab_plugs.has_flag(lv.obj.FLAG.HIDDEN), ha_app.ui.tab_scenes.has_flag(lv.obj.FLAG.HIDDEN)] == [True, False]"},
        {"action": "assert", "expr": "ha_app.ui.tab_scenes.get_x() == 165 and ha_app.ui.tab_scenes.get_width() == 149"},
        {"action": "assert", "expr": "not ha_app.ui.tab_alerts.get_child(0).has_flag(lv.obj.FLAG.HIDDEN)"},     # every name shows
        {"action": "exec", "code": "ha_app._show_page('Weather')"},
        {"action": "assert", "expr": "ha_app.tab == 0"},
        {"action": "exec", "code": "ha_app.show_tab(ha_app.tab + 1)"},
        {"action": "assert", "expr": "ha_app.tab == 5 and not ha_app.ui.scenes_tab.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "assert", "expr": "ha_app.ui.scene2_name.get_text() == 'script.c' and ha_app.ui.automations_caption is None"},
        {"action": "exec", "code": "ha_app.show_tab(ha_app.tab + 1)\nha_app.show_tab(ha_app.tab + 1)"},
        {"action": "assert", "expr": "ha_app.tab == 0"},
    ]
    report = play(Project.load(PROJECT), 0, steps, project_dir=tmp_path)
    assert report["passed"], (report["failure"], report["console"])


@needs_runtime
def test_cards_are_put_in_order_and_the_order_is_kept():
    lights = "[entry[0] for entry in ha_app.entities if entry[1] == 'light']"
    steps = [
        {"action": "wait", "ms": 200},
        {"action": "press", "x": 150, "y": 160}, {"action": "wait", "ms": 700}, {"action": "release", "x": 150, "y": 160},
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ordering == 'light' and ha_app.ui.light1_switch.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "assert", "expr": "ha_app.ui.status.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "tap", "x": 412, "y": 152}, {"action": "wait", "ms": 100},           # the first card down
        {"action": "tap", "x": 344, "y": 152}, {"action": "wait", "ms": 100},           # the top one cannot go up
        {"action": "assert", "expr": f"{lights} == ['light.kitchen', 'light.living_room', 'light.hall']"},
        {"action": "tap", "widget": "tab_climate"}, {"action": "wait", "ms": 100},     # another tab ends it, as Done
        {"action": "assert", "expr": "ha_app.ordering is None and not ha_app.ui.light1_switch.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "assert", "expr": "[entry[0] for entry in cac_settings.section('ha_panel')['entities']] == "
                                     "['light.kitchen', 'light.living_room', 'light.hall', 'switch.desk_lamp', 'switch.washing_machine', 'switch.fan', 'switch.heater']"},
        {"action": "exec", "code": "ha_app.server.stop()\nha_app.start(ui)"}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": f"{lights} == ['light.kitchen', 'light.living_room', 'light.hall']"},
        {"action": "assert", "expr": "ha_app.ui.light2_card.get_index() == 0 and ha_app.ui.room1_card is not None"},
        {"action": "tap", "widget": "tab_lights"}, {"action": "wait", "ms": 100},
        {"action": "press", "x": 150, "y": 160}, {"action": "wait", "ms": 700}, {"action": "release", "x": 150, "y": 160},
        {"action": "wait", "ms": 100}, {"action": "tap", "x": 399, "y": 28}, {"action": "wait", "ms": 100},             # Done
        {"action": "assert", "expr": "ha_app.ordering is None and ha_app.ui.order_done is None"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


def test_the_energy_of_today_from_a_meter_that_counts_up():
    today = entities()["today"]
    assert today(100.0, None, 20000) == (0.0, [20000, 100.0])                 # first seen: from now
    assert today(101.5, [20000, 100.0], 20000) == (1.5, [20000, 100.0])
    assert today(103.0, [20000, 100.0], 20001) == (0.0, [20001, 103.0])       # a new day
    assert today(2.0, [20001, 103.0], 20001) == (0.0, [20001, 2.0])           # the meter went back
    assert today(None, [20001, 2.0], 20001) == (None, [20001, 2.0]) and today(5.0, None, None) == (None, None)


@needs_runtime
def test_the_board_works_out_the_energy_of_today_and_keeps_it():
    own = [["sensor.meter_power", "power", "power_now", {"history": True}], ["sensor.meter_energy", "energy", "used_today", {"daily": True}]]
    midnight = 20000 * 86400 - 3600                                            # in a time zone one hour east
    steps = [
        {"action": "wait", "ms": 100},
        {"action": "exec", "code": f"cac_settings.set_section('ha_panel', {{'entities': {own!r}}})\nha_app.server.stop()\nha_app.start(ui)\n"
                                   "ha_app.demo = False\nha_app._utc_offset = 3600\nimport time\n"
                                   f"ha_app.server.time = ({midnight + 600}, time.ticks_ms())\n"
                                   "ha_app._received('sensor.meter_energy', 'friendly_name')('Meter')\n"
                                   "ha_app._received('sensor.meter_power', 'friendly_name')('Channel 1')\n"
                                   "ha_app._received('sensor.meter_energy', '')('1762.8')"},
        {"action": "assert", "expr": "ha_app._daily_changed and 'daily' not in cac_settings.section('ha_panel')"},     # not in the poll
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ui.used_today.get_text() == '0.0 kWh' and ha_app.ui.used_today_caption.get_text() == 'METER TODAY'"},
        {"action": "assert", "expr": "ha_app.ui.power_now_caption.get_text() == 'CHANNEL 1'"},
        {"action": "exec", "code": "ha_app._received('sensor.meter_energy', '')('1765.3')"},
        {"action": "assert", "expr": "ha_app.ui.used_today.get_text() == '2.5 kWh'"},
        {"action": "assert", "expr": "cac_settings.section('ha_panel')['daily'] == {'sensor.meter_energy': [20000, 1762.8]}"},
        {"action": "exec", "code": f"ha_app.server.time = ({midnight + 86400 + 60}, time.ticks_ms())\nha_app.show('sensor.meter_energy')"},
        {"action": "assert", "expr": "ha_app.ui.used_today.get_text() == '0.0 kWh'"},
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "cac_settings.section('ha_panel')['daily'] == {'sensor.meter_energy': [20001, 1765.3]}"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


def test_the_file_of_a_board_names_its_entities():
    data = entities()
    entries, problems = data["from_config"]({
        "lights": ["light.a", {"entity": "light.b", "name": "B"}, 3], "plugs": [{"entity": "switch.c", "confirm": False}],
        "rooms": [{"name": "K", "temperature": "sensor.t", "humidity": "sensor.h"}, {"name": "X", "humidity": "sensor.h2"}, {"name": "Y"}],
        "weather": "weather.w", "power": ["sensor.p", "sensor.q"], "energy": [{"entity": "sensor.e", "daily": True}, "sensor.f", "sensor.g"]})
    assert entries == [
        ["light.a", "light", "", {}], ["light.b", "light", "", {"name": "B"}], ["switch.c", "switch", "", {"confirm": False}],
        ["sensor.t", "temperature", "room1_temp", {"room": "K"}], ["sensor.h", "humidity", "room1_hum", {}],
        ["sensor.h2", "humidity", "room2_hum", {"room": "X"}], ["weather.w", "weather", "weather", {"days": 5}],
        ["sensor.p", "power", "power_now", {"history": True}], ["sensor.q", "power", "solar_now", {}],
        ["sensor.e", "energy", "used_today", {"daily": True}], ["sensor.f", "energy", "made_today", {}]]
    assert problems == ["lights: 3", "rooms: {'name': 'Y'}", "energy: at most 2"]
    assert data["from_config"]([]) == ([], ["not an object"]) and data["from_config"]({}) == ([], [])
    assert data["in_order"]({"lights": ["light.a", {"entity": "light.b"}, "light.c"]}, "lights", ["light.c", "light.a", "light.b"]) == [
        "light.c", "light.a", {"entity": "light.b"}]


@needs_runtime
def test_the_panel_reads_its_file_and_keeps_the_order_in_it():
    own = {"name": "hall-panel", "lights": ["light.one", {"entity": "light.two", "name": "Second"}], "plugs": ["switch.one"],
           "rooms": [{"name": "Attic", "temperature": "sensor.attic_t", "humidity": "sensor.attic_h"}]}
    lights = "[entry[0] for entry in ha_app.entities if entry[1] == 'light']"
    steps = [
        {"action": "wait", "ms": 100},
        {"action": "exec", "code": f"import json\njson.dump({own!r}, open('ha_panel.json', 'w'))\nha_app.server.stop()\nha_app.start(ui)\nha_app.demo = False\nha_app.show_all()"},
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": f"{lights} == ['light.one', 'light.two'] and ha_app.config_source == 'file'"},
        {"action": "assert", "expr": "ha_app.ui.light2_name.get_text() == 'Second' and ha_app.ui.room1_name.get_text() == 'Attic'"},
        {"action": "assert", "expr": "ha_app.server.name == 'hall-panel' and ha_app.ui.climate_tab.get_child_count() == 1"},
        {"action": "press", "x": 150, "y": 160}, {"action": "wait", "ms": 700}, {"action": "release", "x": 150, "y": 160},
        {"action": "wait", "ms": 100}, {"action": "tap", "x": 412, "y": 152}, {"action": "wait", "ms": 100},
        {"action": "tap", "x": 399, "y": 28}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "json.load(open('ha_panel.json'))['lights'] == [{'entity': 'light.two', 'name': 'Second'}, 'light.one']"},
        {"action": "assert", "expr": "'entities' not in cac_settings.section('ha_panel')"},
        {"action": "exec", "code": "open('ha_panel.json', 'w').write('{\"lights\": [')\nha_app.server.stop()\nha_app.start(ui)"},
        {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ui.status.get_text().startswith('ha_panel.json:') and ha_app.config_source == ''"},
        {"action": "assert", "expr": f"{lights} == ['light.living_room', 'light.kitchen', 'light.hall']"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])



@needs_runtime
def test_the_simulator_reads_the_file_next_to_the_project(tmp_path, monkeypatch):
    """From the IDE and the MCP server, the app finds ha_panel.json in the folder of project.json;
    without that folder, as in the visual tests, it keeps the invented entities, even when the
    shell has LVSIM_PROJECT_DIR."""
    (tmp_path / "ha_panel.json").write_text(json.dumps({"lights": ["light.porch", {"entity": "light.desk", "name": "Desk"}]}))
    lights = "[entry[0] for entry in ha_app.entities if entry[1] == 'light']"
    steps = [{"action": "wait", "ms": 100},
             {"action": "assert", "expr": f"{lights} == ['light.porch', 'light.desk'] and ha_app.config_source == 'file'"},
             {"action": "assert", "expr": "ha_app.ui.light2_name.get_text() == 'Desk'"}]
    report = play(Project.load(PROJECT), 0, steps, project_dir=tmp_path)
    assert report["passed"], (report["failure"], report["console"])
    monkeypatch.setenv("LVSIM_PROJECT_DIR", str(tmp_path))
    steps = [{"action": "wait", "ms": 100},
             {"action": "assert", "expr": f"{lights} == ['light.living_room', 'light.kitchen', 'light.hall'] and ha_app.config_source == ''"}]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


@needs_runtime
def test_an_encryption_key_in_the_file_encrypts_and_a_wrong_one_stops_the_server():
    pytest.importorskip("aioesphomeapi")
    key = base64.b64encode(bytes(range(32))).decode()
    project = Project.load(PROJECT)
    port = free_port()
    with Session(project, 0, clock="real") as session:
        session.wait(0.2)
        session.probe("exec", f"import json\njson.dump({{'encryption_key': {key!r}}}, open('ha_panel.json', 'w'))\n"
                              f"ha_app.server.stop()\nha_app.start(ui)\nha_app.listen({port})")
        assert value(session, "ha_app.server.psk is not None and ha_app.stopped == ''")
        home = HomeAssistant(session, port, key)
        try:
            home.run(home.client.connect(login=False))
            info = home.run(home.client.device_info())
            assert info.name == "copper-panel" and info.api_encryption_supported is True
        finally:
            home.close()
        session.probe("exec", "json.dump({'encryption_key': 'not base64 of 32 bytes'}, open('ha_panel.json', 'w'))\n"
                              "ha_app.server.stop()\nha_app.start(ui)")
        assert value(session, "ha_app.server") is None
        until(session, "ha_app.ui.status.get_text().startswith('ha_panel.json:')")
        session.wait(11)                                         # after the notices, still said
        assert texts(session, "status")[0].startswith("ha_panel.json:")



# ---- Notices ----

NOTICE_OK = (104, 394)              # the buttons of a notice with two answers: Seen, Call me, OK
NOTICE_SEEN = (104, 394)
NOTICE_LAST = (380, 394)


@needs_runtime
def test_notices_in_the_alerts_tab_the_window_and_the_qr_code():
    alarm = "ha_app.ha_notify.notify('Water leak', 'Under the dishwasher.', 'mdi:water-alert', 'alarm', '', True, 0, 'Seen|Call me', 'leak')"
    steps = [
        {"action": "wait", "ms": 200},
        {"action": "assert", "expr": "ha_app.ui.alerts_badge.get_text() == '2' and len(ha_app.ha_notify.notices) == 3"},
        tap("tab_alerts"), {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.tab == 6 and not ha_app.ui.alerts_tab.has_flag(lv.obj.FLAG.HIDDEN)"},
        {"action": "assert", "expr": "ha_app.ui.alerts_tab.get_child_count() == 4 and ha_app.ui.alerts_count.get_text() == '2 unread'"},
        # an alarm: the window, its sound, again every 10 s until it is answered
        {"action": "exec", "code": alarm}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ha_notify._popup[1] == 'leak' and ha_app.ui.popup_title.get_text() == 'Water leak'"},
        {"action": "assert", "expr": "[b.get_child(0).get_text() for b in ha_app.ui.popup_buttons] == ['Seen', 'Call me', 'OK']"},
        {"action": "assert", "expr": "ha_app.ha_notify._repeat is not None and ha_app.ha_sound.playing()"},
        {"action": "wait", "ms": 10500}, {"action": "assert", "expr": "ha_app.ha_sound.playing()"},             # again
        {"action": "tap", "x": NOTICE_SEEN[0], "y": NOTICE_SEEN[1]}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ha_notify._popup is None and ha_app.ha_notify._repeat is None"},
        {"action": "assert", "expr": "ha_app.ha_notify.notices[0]['read'] and ha_app.ha_notify.unread() == 2"},
        # a tap on a card opens it; a timeout closes the window by itself
        {"action": "tap", "x": 240, "y": 400}, {"action": "wait", "ms": 100},                                  # Front door, not read yet
        {"action": "assert", "expr": "ha_app.ha_notify._popup is not None and ha_app.ha_notify.unread() == 1"},
        {"action": "tap", "x": 240, "y": 394}, {"action": "wait", "ms": 100},
        {"action": "exec", "code": "ha_app.ha_notify.notify('Mail', '', '', 'info', 'none', True, 2)"},
        {"action": "wait", "ms": 1000}, {"action": "assert", "expr": "ha_app.ha_notify._popup is not None"},
        {"action": "wait", "ms": 1500}, {"action": "assert", "expr": "ha_app.ha_notify._popup is None"},
        # kept on the card: a restart reads them again
        {"action": "wait", "ms": 100}, {"action": "exec", "code": "import json"},
        {"action": "assert", "expr": "len(json.load(open('ha_notices.json'))) == 5"},
        {"action": "exec", "code": "ha_app.server.stop()\nha_app.start(ui)"}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "[n['id'] for n in ha_app.ha_notify.notices][:2] == ['n5', 'leak'] and len(ha_app.ha_notify.notices) == 5"},
        {"action": "exec", "code": "ha_app.ha_notify.dismiss('n1')\nha_app.ha_notify.notify('Next', '', '', 'info', 'none', False)"},
        {"action": "assert", "expr": "ha_app.ha_notify.notices[0]['id'] == 'n6' and len(ha_app.ha_notify.notices) == 5"},   # not n5 again
        # dismiss one, then all
        {"action": "exec", "code": "ha_app.ha_notify.dismiss('leak')"},
        {"action": "assert", "expr": "len(ha_app.ha_notify.notices) == 4"},
        tap("tab_alerts"), {"action": "wait", "ms": 100},
        {"action": "tap", "x": 388, "y": 140}, {"action": "wait", "ms": 100},                                  # Clear all
        {"action": "assert", "expr": "ha_app.ha_notify.notices == [] and ha_app.ui.alerts_badge.has_flag(lv.obj.FLAG.HIDDEN)"},
        # the QR code
        {"action": "exec", "code": "ha_app.ha_notify.show_qr('WIFI:T:WPA;S:Guests;P:secret;;', 'Guest WiFi')"}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ui.qr_title.get_text() == 'Guest WiFi' and ha_app.ha_notify._popup is not None"},
        {"action": "tap", "x": 240, "y": 432}, {"action": "wait", "ms": 100},
        {"action": "assert", "expr": "ha_app.ha_notify._popup is None"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


@needs_runtime
def test_quiet_hours_keep_all_but_alarms_silent_and_a_missing_wav_chimes():
    steps = [
        {"action": "wait", "ms": 100},
        {"action": "exec", "code": "ha_app.ha_notify.quiet_hours = (22 * 60, 7 * 60)\nimport time\n"
                                   "ha_app.server.time = (20000 * 86400 + 23 * 3600, time.ticks_ms())\nha_app._utc_offset = 0"},
        {"action": "assert", "expr": "ha_app.ha_notify.in_quiet_hours()"},
        {"action": "exec", "code": "ha_app.ha_sound.stop()\nha_app.ha_notify.notify('Mail', 'In the box', '', 'info', '', False)"},
        {"action": "assert", "expr": "not ha_app.ha_sound.playing()"},
        {"action": "exec", "code": "ha_app.ha_notify.notify('Smoke', 'Kitchen', 'fire', 'alarm', '', False)"},
        {"action": "assert", "expr": "ha_app.ha_sound.playing()"},
        {"action": "exec", "code": "ha_app.ha_sound.stop()\nha_app.ha_notify._repeat = None\n"
                                   "ha_app.server.time = (20000 * 86400 + 12 * 3600, time.ticks_ms())"},
        {"action": "assert", "expr": "not ha_app.ha_notify.in_quiet_hours()"},
        {"action": "exec", "code": "ha_app.ha_notify.notify('Bell', '', 'doorbell', 'info', 'doorbell.wav', False)"},
        {"action": "assert", "expr": "ha_app.ha_sound.playing() and ha_app.ha_sound._notes[0][0] == 988"},   # the chime, after its first note
        {"action": "assert", "expr": "ha_app.clock_text() == '12:00' and ha_app.ha_notify.notices[0]['time'] == '12:00'"},
    ]
    report = play(Project.load(PROJECT), 0, steps)
    assert report["passed"], (report["failure"], report["console"])


@needs_runtime
def test_home_assistant_sends_a_notice_and_hears_the_answer():
    pytest.importorskip("aioesphomeapi")
    project = Project.load(PROJECT)
    port = free_port()
    with Session(project, 0, clock="real") as session:
        session.wait(0.2)
        assert value(session, f"ha_app.listen({port})") is True
        home = HomeAssistant(session, port)
        try:
            home.run(home.client.connect(login=False))
            _found, services = home.run(home.client.list_entities_services())
            services = {service.name: service for service in services}
            home.subscribe()
            until(session, "ha_app.ui.status.get_text() == 'Home Assistant'")
            home.run(home.client.execute_service(services["notify"], {"title": "Mail", "message": "In the box"}))
            until(session, "ha_app.ha_notify.notices and ha_app.ha_notify.notices[0]['title'] == 'Mail'")
            assert value(session, "ha_app.ha_notify.notices[0]['level']") == "info"
            home.run(home.client.execute_service(services["notify_full"], {
                "title": "Front door", "message": "Open for 5 minutes", "icon": "mdi:door-open", "level": "warning", "sound": "none",
                "popup": True, "timeout": 0, "buttons": "Close it|Leave it", "id": "door"}))
            until(session, "ha_app.ha_notify._popup is not None and ha_app.ui.popup_title.get_text() == 'Front door'")
            home.run(asyncio.sleep(0.3))
            assert home.states[key_of("last_notice")].state == "Front door"
            session.tap(104, 394)                                                    # "Close it"
            home.run(asyncio.sleep(0.5))
            events = [call for call in home.calls if call.is_event]
            assert [(call.service, dict(call.data)) for call in events] == [
                ("esphome.copper_panel_answer", {"id": "door", "title": "Front door", "answer": "Close it", "device": "copper-panel"})]
            assert home.states[key_of("unread_notices")].state == 0                    # both shown over the screen: read
            home.run(home.client.execute_service(services["show_page"], {"page": "weather"}))
            until(session, "ha_app.tab == 3")
            home.run(home.client.execute_service(services["show_qr"], {"text": "https://example.org", "title": "Link", "timeout": 0}))
            until(session, "ha_app.ha_notify._popup is not None and ha_app.ui.qr_title.get_text() == 'Link'")
            home.run(home.client.execute_service(services["dismiss"], {"id": ""}))
            until(session, "ha_app.ha_notify.notices == []")
        finally:
            home.close()
