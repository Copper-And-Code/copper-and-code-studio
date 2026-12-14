# HA Panel

A wall panel for Home Assistant on the ESP32-4848S040 (480×480), in up to seven tabs, an icon
each (the same panel for the 1024×600 of the STM32H7_CORE is in
[examples/1024x600/ha-panel](../../1024x600/ha-panel/README.md)); a tab with nothing to show is hidden, and with five tabs or fewer every tab has its name:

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
  summer it starts at 1:00; the first day counts from when the board first sees the meter;
- **Scenes**: a button for each scene or script, with its icon, run with a tap (a script stays lit
  while it runs); under them the automations, with when they last ran, ▶ to run one now
  (`automation.trigger`, which skips its conditions) and a switch, both asking first;
- **Alerts**: the notices Home Assistant sends, with an icon, a level (info, warning, alarm), a
  sound and up to two answers; the important ones over the whole screen. An answer fires the event
  `esphome.copper_panel_answer`; an alarm sounds again every 10 s until it is answered; in the
  `quiet_hours` of `ha_panel.json` only alarms sound. The last 20 are kept on the board
  (`ha_notices.json`). Home Assistant can also show a QR code over the screen.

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
  sounds are kept in `cac_settings.json`;
- the notices: `esphome.copper_panel_notify` (`title`, `message`), `notify_full` (also `icon`,
  `level`, `sound`, `popup`, `timeout`, `buttons`, `id`: Home Assistant wants every field),
  `dismiss`, `show_page` and `show_qr`, and the sensors **Unread notices** and **Last notice**.
  See [the guide](../../../docs/ha-panel.md#8-notices) for examples.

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

A board keeps its own list in **`ha_panel.json` in the folder of its home**: the flash of the
ESP32-4848S040 (`/ha_panel.json`), the SD card of an STM32 board (`/sd/ha_panel.json`). Send it
with Device → Upload Files… or with the [FTP Server](../ftp-server/README.md) example, or, for a
card, write it on a PC with the card in its reader. Put the same file next to `project.json`
to try it in the simulator of Studio (from the IDE or the MCP server; the visual tests ignore it).
The guide shows how to find the entity ids, by hand or with an AI agent. An update of the app on
the card leaves it alone. A key left out hides its tab (Alerts always stays); a file without any
entity shows the examples:

```json
{
  "name": "living-room-panel",
  "lights": ["light.kitchen", {"entity": "light.hall", "name": "Hall"}],
  "plugs": ["switch.tv", {"entity": "switch.fan", "confirm": false}],
  "rooms": [{"name": "Kitchen", "temperature": "sensor.kitchen_temperature",
             "humidity": "sensor.kitchen_humidity"}],
  "weather": "weather.home",
  "power": [{"entity": "sensor.house_power", "history": true}, "sensor.solar_power"],
  "energy": [{"entity": "sensor.house_energy", "daily": true}, "sensor.solar_energy"],
  "scenes": ["scene.good_night", {"entity": "script.leaving_home", "icon": "mdi:home-export-outline"}],
  "automations": ["automation.garden_lights", {"entity": "automation.watering", "confirm": false}]
}
```

- `name` is the device name in Home Assistant, and the prefix of the board's actions
  (`esphome.living_room_panel_play_sound`); `friendly_name` is the name shown.
- `lights` and `plugs` are cards in this order; the long press and the arrows write the new order
  back to the file. A plug asks before it is switched unless `"confirm": false`.
- `power` and `energy` take two entities each; `"daily": true` is for a meter that only counts up.
- `scenes` are buttons (`scene.*`, `script.*`), run at once unless `"confirm": true`; `"icon"`
  takes an `mdi:` icon of `ha_icons.ttf`. `automations` ask before ▶ and the switch unless
  `"confirm": false`.
- `name` is shown instead of the name in Home Assistant.
- A file that is not right is named on the status line for a few seconds, with the first problem;
  what can be read of it is used.

Without the file, the section `ha_panel` of `cac_settings.json` can hold the same list, as
`"entities": [[entity id, kind, prefix, options], ...]`, the way the first boards were set up.

| Module | What it does |
|---|---|
| `ha_entities` | only data: which entity each widget shows, its kind, the demo values |
| `ha_app` | the panel: tabs, states on the widgets, taps to actions, the forecast, the chart, the board's own entities |
| `ha_sound` | the sounds, a note at a time from the timer: the speaker of the ESP32-4848S040 with its volume, the Buzzer component elsewhere |
| `ha_notify` | the notices: the Alerts tab, the window over the screen, the QR code, their sounds, kept on the board |
| `native_api` | the server: the protocol, the board's entities, `watch()` and `action()` |
| `native_noise` | the encryption: X25519, ChaCha20-Poly1305 and the Noise handshake |
| `cac_settings` | the shared settings of the examples, as in [Settings](../settings/README.md) |

The device is called `copper-panel` unless `ha_panel.json` names it. The backlight starts from the
brightness of the Display page of Settings; the volume, the touch sounds and the energy at midnight
are kept in `cac_settings.json`, section `ha_panel`.

When the connection is lost the panel keeps the last values, dimmed, and a tap only says that Home
Assistant is not linked. Home Assistant connects again by itself.

## Security

Give the board an **encryption key**: `"encryption_key"` in `ha_panel.json`, 32 random bytes in
base64 (`python3 -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"`). With
it every connection is encrypted with the Noise protocol of the native API, as with an ESPHome
device that has a key, and Home Assistant asks for the same key; `native_noise` does it in
MicroPython. A key that is not right stops the server rather than let it run in clear. The
handshake takes about 2 s on the ESP32-4848S040, once per connection, without stopping the screen.

Without a key the connection is plaintext: anyone on the home network can connect to port 6053,
read what the panel shows, command the panel's own entities and play sounds with its actions.
Either way nobody can make Home Assistant act through the board: Home Assistant performs actions
only for the device whose options allow it, through its own connection. No token and no Home
Assistant password is on the board; the key is in its `ha_panel.json`.

## Not yet

Tried on the board with a real Home Assistant, encrypted too: see [the guide](../../../docs/ha-panel.md).
No discovery: Home Assistant adds the board by its address. The chart starts empty at each start:
the board keeps the last hour only in memory. The backlight turned off from Home Assistant stays
off until Home Assistant turns it on again.

The panel is in English or Italian, the language chosen on the Display page of Settings.

The icons of the notices (`ha_icons.ttf`, 73 icons of Material Design Icons by Pictogrammers) are
under the Apache License 2.0, not MIT: see `ICONS-LICENSE.txt`. `make_icons.py` makes the font again
with other icons.
