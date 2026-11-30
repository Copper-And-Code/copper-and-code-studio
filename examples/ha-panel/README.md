# HA Panel

A wall panel for Home Assistant on the ESP32-4848S040 (480×480), in five tabs:

- **Lights**: a card for each light, with a switch, and a slider when the light has a brightness;
- **Plugs**: a card for each plug or relay, with a switch that asks first: *Turn off Heater?*,
  Cancel or Turn off (no answer in 10 s: nothing happens);
- **Climate**: a card for each room, with its temperature and humidity;
- **Weather**: the conditions now, from a weather entity, and five days of forecast, asked with
  the action `weather.get_forecasts` every 30 minutes;
- **Energy**: two powers now (used and produced, or two channels of a meter), the first one in
  the last hour as a chart (a point a minute, kept by the board), and two energies of today. The
  captions are the names of the entities in Home Assistant. For a meter that only counts up, the
  option `daily` makes the board work out the energy since midnight: it keeps the meter at
  midnight in `cac_settings.json`. The day is that of Home Assistant's standard time, so in
  summer it starts at 1:00; the first day counts from when the board first sees the meter.

The lists of lights, plugs and rooms scroll, and the app makes their cards from `ha_entities`: one
line there is one card. The names come from Home Assistant (`friendly_name`), and whether a light
has a slider from its `supported_color_modes`. A long press on a light or a plug shows arrows to
put the cards in order; **Done**, or another tab, keeps the order. A day of the forecast shows the
chance of rain, or the rain expected in mm when the weather service gives only that (met.no).

The board is a device of Home Assistant. Home Assistant connects to it, sends the states of the
entities the panel shows, and performs the actions of the panel: a tap on a switch asks for
`light.turn_on`, `switch.turn_off` and so on, and the switch follows the state Home Assistant sends
back. Home Assistant also sees and drives the board:

- the **Backlight** of the display, the **Page** shown, and a **Next page** button, for
  automations such as a dimmer panel at night;
- the sound: a **Volume** (0 is silence), **Touch sounds** (a click at each tap), a **Chime**
  button, and three actions of the board for scripts and automations:
  `esphome.copper_panel_play_sound` with `name` (`chime`, `doorbell`, `notify`, `alarm`, `error`),
  `esphome.copper_panel_play_tone` with `frequency` and `duration_ms`, and
  `esphome.copper_panel_stop_sound`. The prefix is the device name. The volume and the touch
  sounds are kept in `cac_settings.json`.

*A personal project, not affiliated with ESPHome or Home Assistant.* The module `native_api` speaks
the ESPHome native API, the protocol Home Assistant uses with ESPHome devices, but it is not
ESPHome: the message definitions come from the client library `aioesphomeapi` (MIT), and nothing
comes from the ESPHome firmware.

## Try it

- **In the simulator** (F5) the panel shows invented values: every switch, slider and tab answers.
  The desktop simulator also runs the server, on `127.0.0.1` port 6053: a program on the same PC
  can connect to it, as `tests/test_ha_panel.py` does with `aioesphomeapi`.
- **On the board**: save a WiFi network with the [Settings](../settings/README.md) example, then
  run this app. The status line shows *Waiting for Home Assistant* and the address of the board.
  In Home Assistant: Settings, Devices & services, Add integration, ESPHome, and the address of the
  board, without an encryption key. Then, in the options of the new device, tick the one that lets
  it perform actions: without it Home Assistant ignores the taps of the panel, and sends no
  forecast.

## Your entities

The entity ids in `ha_entities` are invented (`light.living_room`, `switch.washing_machine`,
`weather.home`, `sensor.house_power`...). Put those of your Home Assistant, which you find in
Settings, Devices & services, Entities. An entity that Home Assistant does not have shows
*Unavailable* or `--`.

A board can keep its own list instead, without changing the app: in `cac_settings.json`, section
`ha_panel`, key `entities`, a list of `[entity id, kind]` (lights and plugs) or `[entity id, kind,
prefix, options]` (rooms: `["sensor.kitchen_temperature", "temperature", "room1_temp", {"room":
"Kitchen"}]` and `["sensor.kitchen_humidity", "humidity", "room1_hum", {}]`). The kinds listed
there replace the same kinds of `ha_entities`, and an update of the app on the card leaves them
alone. The order of the cards is kept there too.

| Module | What it does |
|---|---|
| `ha_entities` | only data: which entity each widget shows, its kind, the demo values |
| `ha_app` | the panel: tabs, states on the widgets, taps to actions, the forecast, the chart, the board's own entities |
| `ha_sound` | the sounds, a note at a time from the timer: the speaker of the ESP32-4848S040 with its volume, the Buzzer component elsewhere |
| `native_api` | the server: the protocol, the board's entities, `watch()` and `action()` |
| `cac_settings` | the shared settings of the examples, as in [Settings](../settings/README.md) |

`cac_settings.json`, section `ha_panel`, can hold `name` (the device name in Home Assistant,
`copper-panel` by default) and `friendly_name`. The backlight starts from the brightness of the
Display page of Settings.

When the connection is lost the panel keeps the last values, dimmed, and a tap only says that Home
Assistant is not linked. Home Assistant connects again by itself.

## Security

Version 1 is plaintext, without encryption. Anyone on the home network can connect to port 6053,
read what the panel shows, command the panel's own entities (backlight, page, sound) and play
sounds with its actions. They
cannot make Home Assistant act: Home Assistant performs actions only for the device whose options
allow it, through its own connection. No token and no Home Assistant password is on the board. Use
it on your own network.

## Not yet

Not tried on the board with a real Home Assistant yet: only the protocol, in a spike on a PC.
Whether Home Assistant answers `weather.get_forecasts` to this board is checked only with
`aioesphomeapi` so far. No encryption and no discovery: Home Assistant adds the board by its
address. The chart starts empty at each start: the board keeps the last hour only in memory. The
backlight turned off from Home Assistant stays off until Home Assistant turns it on again.

The panel is in English or Italian, the language chosen on the Display page of Settings.
