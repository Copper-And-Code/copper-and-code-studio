# HA Panel: a Home Assistant wall panel in MicroPython

[Italiano](https://copper-and-code.github.io/copper-and-code-studio/it/ha-panel/) · [Deutsch](https://copper-and-code.github.io/copper-and-code-studio/ha-panel-de/)

<p class="page-links"><a class="md-button md-button--primary" href="https://copper-and-code.github.io/copper-and-code-studio/videos/#ha-panel">Watch the video</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/">Try it in your browser</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=en">Make your ha_panel.json</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/">All the examples</a> <a class="md-button" href="https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel">The code</a></p>

HA Panel turns a 4-inch, 480×480 touch screen with an ESP32-S3 (the ESP32-4848S040) into a wall
panel for Home Assistant. Home Assistant adds it like any ESPHome device, by its address, and from
then on the panel shows your lights, plugs, rooms, weather and energy, runs your scenes and
automations, switches them with a tap,
shows the notices your automations send, with answers that go back to them, and plays sounds.

The panel is not ESPHome firmware. It is a MicroPython app made with
[Copper and Code Studio](index.md): the screen is designed and simulated on the PC, and a small
module, `native_api`, **speaks the ESPHome native API**, the protocol Home Assistant uses with
ESPHome devices. You can change the panel in Python, try it in the simulator without a board,
and let an AI agent build it with you through the [MCP server](mcp.md) of Studio.

!!! note "A personal project"
    HA Panel and `native_api` are a personal project, **not affiliated with ESPHome, Nabu Casa
    or Home Assistant**. The message definitions come from the client library
    [aioesphomeapi](https://github.com/esphome/aioesphomeapi) (MIT); nothing comes from the
    ESPHome firmware.

![The Lights tab of HA Panel](images/ha-panel-lights.png){ width="360" }

[Try it in your browser](../demos/ha-panel/), with invented values, or watch it built and run on
the [Videos page](videos.md). The project is in
[`examples/480x480/ha-panel`](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel).

## What it shows

Up to seven tabs at the top of the screen, an icon each. A tab with nothing to show is hidden;
with five tabs or fewer every tab has its name under its icon, with more only the tab shown. A
status line says whether Home Assistant is connected.

| | |
|---|---|
| ![Lights](images/ha-panel-lights.png){ width="240" } | **Lights.** A card for each light, with its name from Home Assistant, its state, a switch, and a brightness slider when the light has one (Home Assistant says so in `supported_color_modes`). The list scrolls. |
| ![Plugs](images/ha-panel-plugs.png){ width="240" } | **Plugs.** A card for each plug or relay. A tap does not switch it at once: it asks first. |
| ![The question of a plug](images/ha-panel-confirm.png){ width="240" } | **The question.** *Turn off Washing machine?* Cancel, or Turn off. Without an answer the question goes away after 10 seconds and nothing happens: a modem or a UPS is not switched off by a brush of the hand. |
| ![Climate](images/ha-panel-climate.png){ width="240" } | **Climate.** A card for each room: temperature and humidity, from any two sensors. |
| ![Weather](images/ha-panel-weather.png){ width="240" } | **Weather.** The conditions now, from a `weather` entity, and five days of forecast. The panel asks Home Assistant for them with the action `weather.get_forecasts` when it connects and every 30 minutes. A day shows the chance of rain, or the rain in mm when the weather service gives only that (met.no, the default of Home Assistant). |
| ![Energy](images/ha-panel-energy.png){ width="240" } | **Energy.** Two powers now (house and solar, or two channels of a meter), the first one over the last hour as a chart, and two energies of today. For a meter that only counts up (most of them), the board works out the energy since midnight itself. |
| ![Scenes](images/ha-panel-scenes.png){ width="240" } | **Scenes.** A button for each scene or script, with its icon from Home Assistant: a tap runs it, and a script stays lit while it runs. Under them the automations: when each one last ran, **▶** to run it now and a switch to turn it on or off; both ask first. |
| ![The order of the cards](images/ha-panel-order.png){ width="240" } | **The order of the cards.** A long press on a light or a plug shows arrows; **Done** keeps the new order on the board. |
| ![Alerts](images/ha-panel-alerts.png){ width="240" } | **Alerts.** The notices Home Assistant sends: icon, title, time and message, the unread ones marked in the colour of their level, their number on the tab. A tap opens one again; **Clear all** empties the list. The last 20 are kept on the board. See [Notices](#8-notices). |
| ![A notice over the screen](images/ha-panel-notice.png){ width="240" } | **A notice over the screen.** The colour of its level (info, warning, alarm), a large icon, the title, the message, **OK** and up to two answers. An answer goes back to Home Assistant as an event. An alarm sounds again every 10 s until it is answered. |
| ![A QR code](images/ha-panel-qr.png){ width="240" } | **A QR code**, over the whole screen: the WiFi of the guests, a link. |

When the connection is lost the panel keeps the last values, dimmed, and a tap only says that
Home Assistant is not linked. Home Assistant connects again by itself.

The panel is in English or Italian, the language chosen in the Settings app of the board.

## How it works

```
      Home Assistant                                        the board (ESP32-4848S040)
┌──────────────────────┐   ESPHome native API, TCP 6053   ┌──────────────────────────────┐
│ ESPHome integration  │─────────────────────────────────►│ native_api   (the server)    │
│                      │◄─────────────────────────────────│ ha_app       (the panel)     │
│ entities, actions,   │  states of your entities         │ ha_entities  (what it shows) │
│ automations          │  actions: light.turn_on, ...     │ ha_sound     (the speaker)   │
└──────────────────────┘  the board's own entities        └──────────────────────────────┘
```

The board is the server and Home Assistant the client, as with ESPHome. Through that one
connection two things happen.

**Home Assistant's entities on the board.** The panel asks Home Assistant for the states of the
entities it shows (and of attributes such as `brightness` or `friendly_name`), and receives every
change. A tap asks Home Assistant to perform an action, such as `light.turn_on` or
`switch.turn_off`; the switch then follows the state Home Assistant sends back. Home Assistant
performs actions only for a device whose options allow it.

**The board's own entities in Home Assistant.** Home Assistant sees, on the device's page:

| Entity | What it does |
|---|---|
| Backlight (light) | The brightness of the screen, for a dimmer panel at night. |
| Page (select) | The tab shown: Lights, Plugs, Climate, Weather, Energy, Scenes, Alerts. A hidden tab is not shown. |
| Next page (button) | The next tab. |
| Volume (number) | 0 to 100; 0 is silence. |
| Touch sounds (switch) | A click at each tap. |
| Chime (button) | Plays a chime. |
| Unread notices (sensor) | How many notices are not read yet. |
| Last notice (text sensor) | The title of the last notice. |

and these **actions of the board**, for scripts and automations, named after the device
(`copper-panel` by default). Home Assistant makes every field of a device's action required:

| Action | Data |
|---|---|
| `esphome.copper_panel_notify` | `title`, `message` |
| `esphome.copper_panel_notify_full` | `title`, `message`, `icon`, `level`, `sound`, `popup`, `timeout`, `buttons`, `id`: see [Notices](#8-notices) |
| `esphome.copper_panel_dismiss` | `id`; empty: every notice |
| `esphome.copper_panel_show_page` | `page`: Lights, Plugs, Climate, Weather, Energy, Scenes or Alerts |
| `esphome.copper_panel_show_qr` | `text`, `title`, `timeout` (seconds; 0: until OK) |
| `esphome.copper_panel_play_sound` | `name`: `chime`, `doorbell`, `notify`, `alarm` or `error` |
| `esphome.copper_panel_play_tone` | `frequency` (Hz), `duration_ms` (up to 5000) |
| `esphome.copper_panel_stop_sound` | none |

The board also fires an **event**, `esphome.copper_panel_answer`, when a notice is answered.

`native_api` is plain MicroPython: sockets, a small protocol-buffer codec written by hand, at most
two clients, no threads. It is polled from the screen's timer every 20 ms, for at most 5 ms each
time, so the screen keeps its pace. With an encryption key the connection is **encrypted** as with
ESPHome; without one it is plaintext: see [Security](#security).

## What you need

- An **ESP32-4848S040** (480×480, ESP32-S3); an SD card is not needed. It is the only board with WiFi that
  Studio supports today; a 1024×600 version for an STM32H743 board is planned.
- **Home Assistant** with the **ESPHome** integration (it is built in).
- **Copper and Code Studio**, to install the firmware and to change the panel, or the ready-made
  kit of the ESP32-4848S040 from the [releases](https://github.com/Copper-And-Code/copper-and-code-studio/releases).

## Step by step

### 1. The firmware

In Studio: **Device → Install Firmware…**, board ESP32-4848S040. It writes MicroPython with LVGL
to the board with esptool, which comes with Studio. See [Boards](boards.md#installing-the-firmware).

### 2. The apps

The apps of the board, HA Panel among them, live in its flash, with the home menu of the board.
The kit has them in its `flash/` folder; `tools/board_sd.py` writes them through the board:

```bash
python tools/board_sd.py --port /dev/ttyUSB0 --boards <a copy of copper-and-code-mcu-boards>
```

It writes only what is missing or different, and never touches your files.

### 3. The WiFi

Start **Settings** from the board's menu and save your WiFi network. The panel connects to the
strongest access point with that name.

!!! warning "Two networks with one name"
    If a phone hotspot or a router in another mode broadcasts the same network name, the board
    may join it and get an address Home Assistant cannot reach. It happened while this panel was
    tried: the status line showed an address of another network. Switch the other one off, or
    give it another name.

### 4. Start the panel

Touch the screen to open the menu and choose **HA Panel**. The status line shows *Waiting for
Home Assistant* and the address of the board. (Settings can also make it the app of power-on.)

### 5. Add it to Home Assistant

1. **Settings → Devices & services → Add integration → ESPHome**.
2. Host: the address on the screen; port **6053**; the encryption key of `ha_panel.json`, if you
   gave the board one (see [Encryption](#encryption)), else none.
3. On the new device, **Configure**, and allow the device to **perform Home Assistant actions**.
   Without it Home Assistant ignores the taps of the panel and sends no forecast, and it reports
   a repair: *"… is not permitted to perform Home Assistant actions"*.

The status line turns green: *Home Assistant*.

### 6. Your entities: `ha_panel.json`

The panel shows invented entities until you tell it yours, in **`ha_panel.json` at the top of the
flash** of the board, `/ha_panel.json`. Send it with **Device → Upload Files…** of Studio, or with
the FTP Server app of the board; an update of the app does not touch it. A key left out hides its tab (Alerts always stays):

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

| Key | |
|---|---|
| `name`, `friendly_name` | The device in Home Assistant; `name` is also the prefix of its actions. |
| `encryption_key` | A key of 32 bytes in base64: with it every connection is encrypted. See [Encryption](#encryption). |
| `lights`, `plugs` | Cards, in this order. An item is an entity id, or an object with `entity` and options: `name` (instead of Home Assistant's), `confirm` (a plug asks unless `false`). |
| `rooms` | `name`, `temperature`, `humidity`. |
| `weather` | A `weather.*` entity. |
| `power` | Up to two sensors in W or kW; `history` draws the last hour. |
| `energy` | Up to two sensors in kWh; `daily` for a meter that only counts up. |
| `scenes` | Buttons, in this order: `scene.*` and `script.*`. Options: `name`, `icon` (an `mdi:` icon, instead of Home Assistant's; the panel has about seventy, and a default for the others), `confirm` (`true` to ask first). |
| `automations` | Cards, in this order: `automation.*`. Options: `name`, `confirm` (**▶** and the switch ask unless `false`). |
| `quiet_hours` | `["22:00", "07:00"]`: in these hours only alarms sound. |

The entity ids are in Home Assistant under **Settings → Devices & services → Entities**, or
**Developer tools → States**. An entity that does not exist shows *Unavailable* or `--`. A file
that is not right is named on the status line, with the first problem, and what can be read of it
is used. A file without any entity shows the invented ones, as the panel does before it has a file.

**▶** of an automation runs it with `automation.trigger`, as the button of Home Assistant does:
its actions, without its triggers and **without its conditions**. An automation that should only
run at night runs by day too, when you ask it.

#### Finding the entity ids

The list of entities in Home Assistant is long, and the panel needs only some of them. Home
Assistant can sort them for you: open **Developer tools → Template**, paste this template, and the
result on the right lists them by the key of `ha_panel.json` they go in, one a line, as
*area | entity id | name*:

```jinja
{%- set groups = {
  'lights': states.light | list,
  'plugs': states.switch | list,
  'temperature': states.sensor | selectattr('attributes.device_class', 'eq', 'temperature') | list,
  'humidity': states.sensor | selectattr('attributes.device_class', 'eq', 'humidity') | list,
  'weather': states.weather | list,
  'power': states.sensor | selectattr('attributes.device_class', 'eq', 'power') | list,
  'energy': states.sensor | selectattr('attributes.device_class', 'eq', 'energy') | list,
  'scenes': (states.scene | list) + (states.script | list),
  'automations': states.automation | list,
} %}
{%- for key, items in groups.items() %}
{{ key }}:
{%- for s in items | sort(attribute='entity_id') %}
  {{ area_name(s.entity_id) or '-' }} | {{ s.entity_id }} | {{ s.name }}
{%- endfor %}
{% endfor %}
```

The lists hold more than the panel wants, more so in a house with cameras: tried on a real Home
Assistant, the switches were about a hundred, and the plugs among them about ten. Leave out:

- the settings of devices that Home Assistant shows as switches and lights: recording, sirens,
  notifications, infrared, status LEDs, child locks, the mute of a voice assistant;
- the panel's own entities, such as its backlight and its touch sounds;
- the temperature *of a device* (a motion or door sensor measures its own), and the energy
  *returned* of a meter that has both directions.

The area and the name make the choice quick, and they pair the temperature and the humidity of
each room. A relay that Home Assistant shows as a light can go in `plugs`: the panel switches each
card with the actions of its own entity. A lamp on a `switch.*` entity goes in `plugs` too, with
`"confirm": false`, because a card of `lights` dims with `light.turn_on`.

[**Make your ha_panel.json**](https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=en), a page of the web site, writes the file for you: paste
the result of the template there, or open it as a file. The page ticks the entities by the rules
above, and you change what you want. It keeps the key of an `ha_panel.json` you already have, or
makes a new one. Then it downloads the file. Nothing is sent: it all happens in your browser.

Write the file by hand, or paste the result into any AI assistant, with the table above and a line
on what you want, and ask it to write `ha_panel.json`: it needs no access to your Home Assistant
for that.

#### Trying the file in the simulator

Open the project of the panel in Studio, `examples/480x480/ha-panel` or your copy of it, put
`ha_panel.json` **next to `project.json`**, and run it in the simulator. The simulator has no
Home Assistant, so the states are invented, but the cards, the rooms and their names are yours,
and a file that is not right is named on the status line, as on the board. The simulator writes
the order of the cards back to that file, as the board does. Studio gives the folder of the
project to the app only when you run it from the IDE or from its MCP server; the visual tests of
the example run without it, and keep the invented entities.

!!! warning "Your entities stay out of the repository"
    The `.gitignore` of Studio leaves out every file named `ha_panel.json`, so the entities of a
    real home cannot be committed by mistake. Keep the same rule in a repository of your own.

#### Putting the file on the board

Through the board while it is connected to Studio: **Device → Upload Files…**, the file, folder
**`/`**, the top of the flash. Or over the WiFi, with the FTP Server app of the board. Then
restart the panel: it reads the file when it starts.

#### Changing the file of a board

A board that already has its `ha_panel.json` keeps it in its flash: start from that one. Connect
the board to Studio and, in the **Files** panel, open `/` under the board: a double click on
`ha_panel.json` opens it in a tab marked `[board]`, and **Ctrl+S** writes it back to the board;
the menu of the file downloads it to the computer instead, to try it in the simulator or to keep a
copy. Restart the panel after a change.

!!! warning "The file holds the key"
    With an `encryption_key`, the file is the key of the panel: keep the copies on your computer
    private. Leave the key as it is: a key that Home Assistant does not have, or none, and Home
    Assistant can no longer connect, until you give it the new key too.

### 7. Sounds in your automations

```yaml
# A doorbell on the panel
automation:
  - alias: "Doorbell on the wall panel"
    triggers:
      - trigger: state
        entity_id: binary_sensor.doorbell
        to: "on"
    actions:
      - action: esphome.copper_panel_play_sound
        data:
          name: doorbell
```

```yaml
# A tone, and the panel dimmed at night
- action: esphome.copper_panel_play_tone
  data:
    frequency: 880
    duration_ms: 400
- action: light.turn_on
  target:
    entity_id: light.copper_panel_backlight
  data:
    brightness_pct: 20
```

The entity ids of the board's own entities depend on the device's name in Home Assistant: check
them on the device's page.

### 8. Notices

A notice from any automation, with the short action:

```yaml
- action: esphome.copper_panel_notify
  data:
    title: Parcel delivered
    message: A parcel is in the mailbox.
```

With everything (`notify_full`; Home Assistant wants every field):

```yaml
- action: esphome.copper_panel_notify_full
  data:
    title: Washing machine done
    message: Time to hang it out.
    icon: mdi:washing-machine      # an mdi: name; one the panel does not have shows a bell
    level: info                    # info, warning or alarm
    sound: ""                      # empty: the sound of the level; chime, doorbell, notify, alarm,
                                   # error, none, or a WAV file of the board: sounds/<name>.wav
    popup: true                    # over the whole screen
    timeout: 0                     # seconds before the window closes by itself; 0: it stays
    buttons: "Seen|Later"          # up to two answers, separated by |; empty: OK only
    id: washer                     # a name, to replace or dismiss the notice later; may be empty
```

An answer, and OK, fire the event `esphome.copper_panel_answer` with `id`, `title`, `answer` and
`device`. An automation can act on it:

```yaml
automation:
  - alias: "Stop the siren from the wall panel"
    triggers:
      - trigger: event
        event_type: esphome.copper_panel_answer
        event_data:
          id: leak
          answer: Seen
    actions:
      - action: siren.turn_off
        target:
          entity_id: siren.bathroom
```

Then `esphome.copper_panel_dismiss` with `id: washer` takes the notice away (for example when the
washing machine's door opens), and `esphome.copper_panel_show_qr` shows a code:

```yaml
- action: esphome.copper_panel_show_qr
  data:
    text: "WIFI:T:WPA;S:Guests;P:the-password;;"
    title: Guest WiFi
    timeout: 120
```

- **Sounds.** Info plays *notify*, warning a *chime*, alarm the *alarm*, again every 10 s until it
  is answered, for at most 2 minutes. In the `quiet_hours` of `ha_panel.json` only alarms sound.
  A WAV file goes to `sounds/` in the flash (PCM, 16 bit); a file that is not there plays a chime.
- **Icons.** 73 icons for the house, from Material Design Icons: `bell`, `doorbell`, `door-open`,
  `window-open-variant`, `garage-open`, `lock`, `washing-machine`, `tumble-dryer`, `dishwasher`,
  `fridge`, `fire`, `smoke-detector`, `water-alert`, `thermometer`, `package-variant-closed`,
  `mailbox`, `trash-can`, `recycle`, `car`, `battery-alert`, `wifi-off`, `weather-lightning`,
  `motion-sensor`, `cctv`, `pill`, `calendar` and more: `examples/480x480/ha-panel/make_icons.py` lists
  them, and makes the font again with others.
- **The screen** goes to full brightness while a notice is over it.
- **After an update of the panel**, Home Assistant may keep the old fields of an action in its
  form: reload the page, and if that is not enough, reload the ESPHome integration of the device.

## With an AI agent

HA Panel was built by an AI agent, and the same way of working is open to you. Two MCP servers
make it possible.

**The MCP server of Studio** ([guide](mcp.md)) gives the agent the IDE's hands: it reads and
changes the project, writes the Python modules, renders the pages with the real LVGL, runs the
app in the simulator and plays touches with assertions, records visual tests, measures flash and
RAM, and uploads to a board. The agent does not guess what the screen looks like: it sees it.

**On the side of Home Assistant**, an agent reads the entities, their names, ids, states and
device classes, either through Home Assistant's own **Model Context Protocol** integration, which shows it the
entities you expose to it, or through a skill or a tool of the agent that reads Home Assistant's
API with a token. That is the part a person finds tedious, finding forty entity ids in a long
list, and the part an agent does well.

### Connecting the agent to Home Assistant

With Home Assistant's own **Model Context Protocol** integration:

1. **Settings → Devices & services → Add integration → Model Context Protocol**.
2. **Settings → System → AI**: enable the Model Context Protocol card, then **Configure** next to
   **Main URL** and turn on **Read-only**. The agent then gets only the tools that change nothing.
   The read-only option applies to the main URL only: the individual URLs listed on that page are
   never read-only, so give the agent the main URL (it ends in `/api/mcp`).
3. Add that URL to the MCP servers of your agent, and sign in when it asks: Home Assistant uses
   OAuth. Some agents connect to MCP servers over HTTPS only. A cloud assistant needs your Home
   Assistant reachable from the internet.
4. Under the voice assistants settings, expose to them the entities the panel may show: the tools
   that read the house see only exposed entities.

Home Assistant's page of the integration has the details for each kind of client. A skill or a
tool of the agent that reads the REST API with a long-lived access token (from your profile in
Home Assistant, **Security**) works as well; keep its token to reading too.

### A request to start from

With the two MCP servers connected, a request like this one gives the agent all it needs. Change
the list to your house:

```text
Open the Studio project examples/480x480/ha-panel with the Studio MCP server.

From Home Assistant, only read: never call an action and never change anything.
Find the entity ids of my lights, my plugs, the temperature and humidity sensors of each room,
the weather entity, and the power (W) and energy (kWh) sensors. Leave out cameras, batteries,
updates and the switches that are not plugs. Then my scenes and scripts, and the automations
that make sense to run by hand.

Write ha_panel.json next to project.json, with the keys of the README of the example:
- lights and plugs in the order of the rooms, with short names where Home Assistant's are long;
- at most two power sensors, "history": true on the one of the whole house;
- at most two energy sensors, "daily": true on the meters that only count up;
- scenes and automations with "confirm": true where a tap by mistake would matter;
- no "encryption_key": I add it myself.

Run the panel in the simulator and show me each tab. Then tell me which entities you left out
and why, and which ones have no state or are unavailable in Home Assistant.
Do not upload anything to the board: I will copy the file to it myself.
```

The agent ends with a file checked in the simulator before it reaches the wall. The agent can also
change the panel itself: a new tab, another layout, a 1024×600 screen. Every change goes through
the simulator and the tests first.

!!! warning "Keep the agent to reading"
    An agent connected to Home Assistant can usually also *control* what you expose to it. Turn on
    **Read-only**, ask it to read only, expose only what the panel needs, and do the actions
    yourself. That is how this panel was built: the agent never switched anything in the house;
    the owner did every tap.

**How this panel was made.** An AI agent (Claude Code) wrote `native_api`, the panel and the
tests through the MCP server of Studio, from a plan written with the author and over many of the
author's requests, in about a day. The author gathered the entity ids of the home from Home
Assistant with an AI assistant; they are on the author's board only, never in the repository. The
author tried everything on that board and Home Assistant, and asked for each change: the scrolling lists,
the question of the plugs, the order of the cards, the names from Home Assistant, the energy of
today.

![The panel running in the simulator of Studio](images/ha-panel-ide.png)

*The panel running in the simulator of Studio, from the video of this example (the balloon is part
of the video).*

## Security

**Give the board an encryption key.** With it, every connection is encrypted and authenticated,
as with an ESPHome device that has one, and a program without the key is turned away. Without it
the connection is plaintext: anyone on your home network can connect to port 6053, read what the
panel shows, command the panel's own entities (backlight, page, sound) and play sounds with its
actions.

Either way, nobody can make Home Assistant act through the board: Home Assistant performs actions
only through its own connection, for the device whose options allow it. No token and no Home
Assistant password is on the board. The key is in `ha_panel.json` in the flash of the board:
whoever can connect it to a computer can read it.

### Encryption

The panel speaks the Noise protocol that Home Assistant uses with encrypted ESPHome devices,
`Noise_NNpsk0_25519_ChaChaPoly_SHA256`. The module `native_noise` does it in MicroPython, written
from the specifications (X25519, RFC 7748; ChaCha20-Poly1305, RFC 8439), with no change to the
firmware.

1. Make a key of 32 random bytes in base64, on the PC:

    ```bash
    python3 -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"
    ```

2. Put it in `ha_panel.json`: `"encryption_key": "…"`, and start the panel again.
3. In Home Assistant, a device that was added without a key asks for it (the ESPHome integration
   shows a notice to reconfigure or authenticate it); a new device is added with it.

A key that is not 32 bytes in base64 does not let the panel fall back to plaintext: the panel
starts no server, and its status line says why.

The handshake takes about **2 s** on the ESP32-4848S040, once for each connection; the screen does
not stop meanwhile, because the work goes on in steps of 5 ms. The messages after it cost little.

**Security.** `native_noise` is cryptography written for this project from the specifications, with
the help of an AI assistant, and no one else has reviewed it. It is not constant-time: X25519 works
on MicroPython's big integers and ChaCha20 on its own code, so how long they take can depend on the
key; only the comparison of the tag is made in constant time. What checks it: the test vectors of
RFC 7748 and RFC 8439, run by hand in the MicroPython of the simulator (no test in the repository
holds them), and the tests that connect aioesphomeapi, Home Assistant's own client, to it with a key.
It keeps the traffic between the panel and Home Assistant from whoever listens on the home network;
it is not meant to stand against someone who can measure the board's timing, nor to be taken into
another project as a library of cryptography.

## What is verified

| | How |
|---|---|
| The protocol | 23 tests run `native_api` in the MicroPython of the simulator against **aioesphomeapi**, the library Home Assistant uses: device info, every kind of entity, states and commands, Home Assistant's states and attributes, actions with and without a response, the board's actions with their arguments, optional ones included, the events the board fires, the time; frames cut anywhere, unknown messages, malformed frames, a third client refused, a silent client, a burst of 50 messages handled over several polls, 100 reconnections with flat memory; with a key, the same client encrypted, a client without the key told so, a client with another key told so, encrypted frames that are wrong, 20 encrypted reconnections with flat memory. `native_noise` passes the test vectors of RFC 7748 and RFC 8439, checked by hand (see **Security** above), and its handshake works with the one of aioesphomeapi. |
| The panel | 21 tests drive the panel in the simulator, with the same client in the place of Home Assistant: states reach the widgets, taps become actions, the board's entities follow commands, the forecast is asked and shown, the energy of today across midnight, the sound, `ha_panel.json` and the order written back to it, the file next to the project read in the simulator, scenes, scripts and automations run and switched, when an automation last ran, a tab with nothing to show hidden, a key in it that encrypts and a wrong one that stops the server, the notices (the list, the window, answers, the repeated alarm, the timeout, kept on the card and read again, dismissed), the quiet hours, a WAV file that is missing, the QR code, the actions and the event of the notices with the client in the place of Home Assistant; every control of the demo; the pictures of the tabs compared pixel by pixel. |
| On a board | 30 November 2026, the author's ESP32-4848S040 and Home Assistant 2026.11.3: 9 lights, 9 plugs, 5 rooms, the weather with its forecast, a two-channel meter, the order of the cards and the sound, as the author saw and heard them. A tap to the new state from Home Assistant: about 0.2 s (the first one 1.3 s). The screen's 20 ms timer: 24 ms on average, 64 ms at most. 4.4 MB of memory free. [The log](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/log/2026-11-30-ha-panel-esp32.md). |
| 30 minutes on a board | 1 December 2026, the same board, its entities in `ha_panel.json` on the card. **WiFi switched off for about a minute:** the panel noticed after 90 s of silence and dimmed; the board joined the WiFi again by itself and Home Assistant connected again by itself, about a minute and a half after the WiFi came back. **Home Assistant restarted:** the panel noticed at once, and Home Assistant connected again 41 s later. Memory: 1.5 kB less after 30 minutes and two reconnections. The screen's timer: 22.7 ms on average, 38 ms at most, 149 ms around a reconnection. The screen stops for at most 227 ms when Home Assistant connects (0.7 s before the change that spreads the work). Then **encrypted**, with the author's Home Assistant: a plaintext connection turned away, the key entered in Home Assistant, the handshake in about 2 s, the panel linked. Then **notices** from Home Assistant: a notice with two answers, and the answer's event received by Home Assistant; the short `notify`. [The log](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/log/2026-12-01-ha-panel-esp32.md). |

### Still to be tried on a board

These checks are planned and **not done yet**; until they are, read the panel as a working
prototype that has run for half an hour, not as a device proven over weeks:

- The memory after a day, and after a week on the wall.
- The energy of today over a whole day, across midnight.
- The frame rate of LVGL itself with Home Assistant connected and without (the timer of the
  screen was measured instead).
- The Scenes tab with the scenes, scripts and automations of a real Home Assistant.
- `ha_panel.json` written to the flash with **Upload Files…** on the ESP32 itself, and opened and
  saved there from the **Files** panel. A test does it on
  the virtual board of the tests (the MicroPython of the simulator behind a serial port, with
  the protocol of a board): the file replaces the old one, the other files stay, the board
  is not restarted. Until now the author wrote the file with the card in the PC's reader and
  through the REPL.

An improvement seen in the tests: the panel redraws every card at once when Home Assistant
connects, which makes the 227 ms. (It takes 90 s to notice a WiFi that is gone; on a wall panel
that was judged good enough.)
## Limits

- One board today: the ESP32-4848S040. A 1024×600 layout for an STM32H743 board, with Ethernet or
  a network accessory, is the next step; it reuses `ha_entities` and `native_api`.
- No discovery: Home Assistant adds the board by its address. Home Assistant cannot give the board
  a key (the provisioning of newer ESPHome devices): the key is written in `ha_panel.json`.
- Up to two powers and two energies; the cards of lights, plugs and rooms are as many as you list.
- The day of the energy follows Home Assistant's standard time, so in summer it starts at 1:00.
  The first day counts from when the board first sees the meter. The time an automation last ran
  is in standard time too: in summer it shows one hour less.
- The fonts of the board have no accented letters: the Italian texts are written without them.

## Names and licences

`native_api` and the example are MIT. They speak the ESPHome native API; they are not ESPHome and
not "ESPHome compatible". The message definitions come from aioesphomeapi (MIT). Problems seen
with this panel are its own, not ESPHome's or Home Assistant's. The icons of the notices are a
subset of Material Design Icons by Pictogrammers, under the Apache License 2.0
(`examples/480x480/ha-panel/ICONS-LICENSE.txt`).

## Files

| File | |
|---|---|
| `examples/480x480/ha-panel/project.json` | The project: the page, the code and the Python modules. |
| `examples/480x480/ha-panel/native_api.py` | The protocol, also as a file, to reuse in other MicroPython apps. |
| `examples/480x480/ha-panel/native_noise.py` | The encryption: X25519, ChaCha20-Poly1305 and the Noise handshake, in MicroPython. |
| `examples/480x480/ha-panel/ha_icons.ttf`, `make_icons.py`, `ICONS-LICENSE.txt` | The icons of the notices, the script that makes them, their licence. |
| `examples/480x480/ha-panel/README.md` | The short version of this page. |
| `tests/test_native_api.py`, `tests/test_ha_panel.py` | The tests. |
| `tools/board_sd.py`, `tools/kits/esp32-4848s040.json` | The files of the board, the panel in its menu. |
