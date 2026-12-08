# HA Panel: ein Wandpanel für Home Assistant in MicroPython

[English](https://copper-and-code.github.io/copper-and-code-studio/ha-panel/) · [Italiano](https://copper-and-code.github.io/copper-and-code-studio/it/ha-panel/)

<p class="page-links"><a class="md-button md-button--primary" href="https://copper-and-code.github.io/copper-and-code-studio/videos/#ha-panel">Video ansehen</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/">Im Browser ausprobieren</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=de">Deine ha_panel.json erstellen</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/">Alle Beispiele</a> <a class="md-button" href="https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel">Der Code</a></p>

*Diese Übersetzung wurde mit einem KI-Assistenten erstellt und noch nicht von Muttersprachlern
geprüft. Im Zweifel gilt die [englische Fassung](ha-panel.md).*

HA Panel macht aus einem 4-Zoll-Touchscreen mit 480×480 Pixeln und einem ESP32-S3 (dem
ESP32-4848S040) ein Wandpanel für Home Assistant. Home Assistant fügt es wie jedes ESPHome-Gerät
über seine Adresse hinzu. Danach zeigt das Panel deine Lichter, Steckdosen, Räume, das Wetter und
die Energie, startet deine Szenen und Automationen, schaltet sie mit einer Berührung, zeigt die Hinweise, die deine Automationen schicken,
mit Antworten, die an sie zurückgehen, und spielt Töne.

Das Panel ist keine ESPHome-Firmware. Es ist eine MicroPython-App, gebaut mit
[Copper and Code Studio](index.md): Der Bildschirm wird am PC entworfen und simuliert, und ein
kleines Modul, `native_api`, **spricht die ESPHome Native API**, das Protokoll, mit dem Home
Assistant ESPHome-Geräte anspricht. Du kannst das Panel in Python ändern, es ohne Board im
Simulator ausprobieren und es zusammen mit einem KI-Agenten über den [MCP-Server](mcp.md) von
Studio bauen lassen.

> **Ein persönliches Projekt.** HA Panel und `native_api` sind ein persönliches Projekt, **nicht
> mit ESPHome, Nabu Casa oder Home Assistant verbunden**. Die Nachrichtendefinitionen stammen aus
> der Client-Bibliothek [aioesphomeapi](https://github.com/esphome/aioesphomeapi) (MIT); nichts
> stammt aus der ESPHome-Firmware.

![Der Tab Lights von HA Panel](images/ha-panel-lights.png)

[Im Browser ausprobieren](https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/),
mit erfundenen Werten, oder auf der
[Video-Seite](https://copper-and-code.github.io/copper-and-code-studio/videos/) zusehen, wie es
gebaut wird und läuft. Das Projekt liegt in [`examples/480x480/ha-panel`](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel).

## Was es zeigt

Bis zu sieben Tabs oben auf dem Bildschirm, jeder mit einem Symbol. Ein Tab ohne Inhalt ist
ausgeblendet; bei fünf Tabs oder weniger steht unter jedem Symbol sein Name, bei mehr nur unter
dem angezeigten. Eine Statuszeile zeigt, ob Home Assistant verbunden ist. Die
Texte auf dem Bildschirm sind englisch oder italienisch (siehe unten).

| | |
|---|---|
| ![Lights](images/ha-panel-lights.png) | **Lights (Lichter).** Eine Karte pro Licht, mit dem Namen aus Home Assistant, dem Zustand, einem Schalter und einem Helligkeitsregler, wenn das Licht dimmbar ist (Home Assistant meldet das in `supported_color_modes`). Die Liste lässt sich scrollen. |
| ![Plugs](images/ha-panel-plugs.png) | **Plugs (Steckdosen).** Eine Karte pro Steckdose oder Relais. Eine Berührung schaltet nicht sofort: Das Panel fragt erst. |
| ![Die Rückfrage einer Steckdose](images/ha-panel-confirm.png) | **Die Rückfrage.** *Turn off Washing machine?* Cancel oder Turn off. Ohne Antwort verschwindet die Frage nach 10 Sekunden und nichts passiert: Ein Router oder eine USV wird nicht aus Versehen ausgeschaltet. |
| ![Climate](images/ha-panel-climate.png) | **Climate (Klima).** Eine Karte pro Raum: Temperatur und Luftfeuchtigkeit, aus beliebigen zwei Sensoren. |
| ![Weather](images/ha-panel-weather.png) | **Weather (Wetter).** Das aktuelle Wetter aus einer `weather`-Entität und eine Vorhersage für fünf Tage. Das Panel fragt sie mit der Aktion `weather.get_forecasts` beim Verbinden und alle 30 Minuten bei Home Assistant ab. Ein Tag zeigt die Regenwahrscheinlichkeit oder die Regenmenge in mm, wenn der Wetterdienst nur diese liefert (met.no, der Standard von Home Assistant). |
| ![Energy](images/ha-panel-energy.png) | **Energy (Energie).** Zwei aktuelle Leistungen (Haus und Solar oder zwei Kanäle eines Zählers), die erste zusätzlich als Diagramm der letzten Stunde, und zwei Energiewerte von heute. Bei einem Zähler, der nur hochzählt (die meisten), rechnet das Board die Energie seit Mitternacht selbst aus. |
| ![Szenen](images/ha-panel-scenes.png) | **Szenen.** Eine Schaltfläche für jede Szene und jedes Skript, mit ihrem Symbol aus Home Assistant: Eine Berührung startet sie, und ein Skript bleibt hervorgehoben, solange es läuft. Darunter die Automationen: wann sie zuletzt liefen, **▶**, um sie sofort zu starten, und ein Schalter, um sie ein- oder auszuschalten; beide fragen vorher nach. |
| ![Die Reihenfolge der Karten](images/ha-panel-order.png) | **Die Reihenfolge der Karten.** Langes Drücken auf ein Licht oder eine Steckdose zeigt Pfeile; **Done** speichert die neue Reihenfolge auf dem Board. |
| ![Alerts](images/ha-panel-alerts.png) | **Alerts (Hinweise).** Die Hinweise, die Home Assistant schickt: Symbol, Titel, Uhrzeit und Text, die ungelesenen in der Farbe ihrer Stufe markiert, ihre Zahl auf dem Tab. Eine Berührung öffnet einen erneut; **Clear all** leert die Liste. Die letzten 20 bleiben auf dem Board. Siehe [Hinweise](#8-hinweise). |
| ![Ein Hinweis über dem Bildschirm](images/ha-panel-notice.png) | **Ein Hinweis über dem Bildschirm.** Die Farbe seiner Stufe (info, warning, alarm), ein großes Symbol, der Titel, der Text, **OK** und bis zu zwei Antworten. Eine Antwort geht als Ereignis an Home Assistant zurück. Ein Alarm ertönt alle 10 s erneut, bis jemand antwortet. |
| ![Ein QR-Code](images/ha-panel-qr.png) | **Ein QR-Code** über den ganzen Bildschirm: das WLAN für Gäste, ein Link. |

Geht die Verbindung verloren, behält das Panel die letzten Werte, abgedunkelt, und eine Berührung
meldet nur, dass Home Assistant nicht verbunden ist. Home Assistant verbindet sich von selbst
wieder.

Das Panel spricht Englisch oder Italienisch, je nach der Sprache in der Settings-App des Boards.
Eine deutsche Oberfläche gibt es noch nicht.

## Wie es funktioniert

```
      Home Assistant                                         das Board (ESP32-4848S040)
┌──────────────────────┐   ESPHome Native API, TCP 6053   ┌──────────────────────────────┐
│ ESPHome-Integration  │─────────────────────────────────►│ native_api   (der Server)    │
│                      │◄─────────────────────────────────│ ha_app       (das Panel)     │
│ Entitäten, Aktionen, │  Zustände deiner Entitäten       │ ha_entities  (was es zeigt)  │
│ Automationen         │  Aktionen: light.turn_on, ...    │ ha_sound     (Lautsprecher)  │
└──────────────────────┘  die Entitäten des Boards        └──────────────────────────────┘
```

Das Board ist der Server und Home Assistant der Client, wie bei ESPHome. Über diese eine
Verbindung passieren zwei Dinge.

**Die Entitäten von Home Assistant auf dem Board.** Das Panel fragt bei Home Assistant die
Zustände der angezeigten Entitäten ab (und Attribute wie `brightness` oder `friendly_name`) und
erhält jede Änderung. Eine Berührung bittet Home Assistant um eine Aktion, etwa `light.turn_on`
oder `switch.turn_off`; der Schalter folgt dann dem Zustand, den Home Assistant zurückschickt. Home
Assistant führt Aktionen nur für Geräte aus, deren Optionen das erlauben.

**Die eigenen Entitäten des Boards in Home Assistant.** Auf der Geräteseite sieht Home Assistant:

| Entität | Was sie tut |
|---|---|
| Backlight (Licht) | Die Helligkeit des Bildschirms, etwa für ein dunkleres Panel in der Nacht. |
| Page (Auswahl) | Der angezeigte Tab: Lights, Plugs, Climate, Weather, Energy, Scenes, Alerts. Ein ausgeblendeter Tab wird nicht angezeigt. |
| Next page (Taste) | Der nächste Tab. |
| Volume (Zahl) | 0 bis 100; 0 ist stumm. |
| Touch sounds (Schalter) | Ein Klick bei jeder Berührung. |
| Chime (Taste) | Spielt einen Gong. |
| Unread notices (Sensor) | Wie viele Hinweise noch ungelesen sind. |
| Last notice (Text) | Der Titel des letzten Hinweises. |

dazu diese **Aktionen des Boards** für Skripte und Automationen, benannt nach dem Gerät
(standardmäßig `copper-panel`). Home Assistant macht jedes Feld der Aktion eines Geräts zur Pflicht:

| Aktion | Daten |
|---|---|
| `esphome.copper_panel_play_sound` | `name`: `chime`, `doorbell`, `notify`, `alarm` oder `error` |
| `esphome.copper_panel_play_tone` | `frequency` (Hz), `duration_ms` (bis 5000) |
| `esphome.copper_panel_stop_sound` | keine |
| `esphome.copper_panel_notify` | `title`, `message` |
| `esphome.copper_panel_notify_full` | `title`, `message`, `icon`, `level`, `sound`, `popup`, `timeout`, `buttons`, `id`: siehe [Hinweise](#8-hinweise) |
| `esphome.copper_panel_dismiss` | `id`; leer: alle Hinweise |
| `esphome.copper_panel_show_page` | `page`: Lights, Plugs, Climate, Weather, Energy, Scenes oder Alerts |
| `esphome.copper_panel_show_qr` | `text`, `title`, `timeout` (Sekunden; 0: bis OK) |

Das Board löst außerdem ein **Ereignis** aus, `esphome.copper_panel_answer`, wenn jemand auf einen
Hinweis antwortet.

`native_api` ist schlichtes MicroPython: Sockets, ein kleiner, von Hand geschriebener
Protobuf-Codec, höchstens zwei Clients, keine Threads. Der Timer des Bildschirms ruft es alle 20 ms
auf, jeweils für höchstens 5 ms, damit der Bildschirm flüssig bleibt. Mit einem Schlüssel ist die
Verbindung **verschlüsselt** wie bei ESPHome, ohne ist sie unverschlüsselt: siehe
[Sicherheit](#sicherheit).

## Was du brauchst

- Ein **ESP32-4848S040** (480×480, ESP32-S3); eine SD-Karte ist nicht nötig. Es ist heute das einzige Board
  mit WLAN, das Studio unterstützt; eine 1024×600-Version für ein STM32H743-Board ist geplant.
- **Home Assistant** mit der **ESPHome**-Integration (sie ist eingebaut).
- **Copper and Code Studio**, um die Firmware zu installieren und das Panel zu ändern, oder das
  fertige Kit des ESP32-4848S040 aus den
  [Releases](https://github.com/Copper-And-Code/copper-and-code-studio/releases).

## Schritt für Schritt

### 1. Die Firmware

In Studio: **Device → Install Firmware…**, Board ESP32-4848S040. Studio schreibt MicroPython mit
LVGL mit esptool auf das Board; esptool ist in Studio enthalten. Siehe
[Boards](boards.md#installing-the-firmware) (englisch).

### 2. Die Apps

Die Apps des Boards, darunter HA Panel, liegen zusammen mit dem Menü des Boards in seinem Flash.
Das Kit hat sie im Ordner `flash/`; `tools/board_sd.py` schreibt sie über das Board:

```bash
python tools/board_sd.py --port /dev/ttyUSB0 --boards <eine Kopie von copper-and-code-mcu-boards>
```

Es schreibt nur, was fehlt oder sich geändert hat, und rührt deine eigenen Dateien nie
an.

### 3. Das WLAN

Starte **Settings** aus dem Menü des Boards und speichere dein WLAN. Das Panel verbindet sich mit
dem stärksten Access Point dieses Namens.

> **Zwei Netze mit einem Namen.** Sendet ein Handy-Hotspot oder ein Router in einem anderen Modus
> denselben Netzwerknamen, kann sich das Board dort anmelden und eine Adresse bekommen, die Home
> Assistant nicht erreicht. Genau das ist beim Ausprobieren dieses Panels passiert: Die
> Statuszeile zeigte eine Adresse aus einem anderen Netz. Schalte das andere Netz aus oder gib
> ihm einen anderen Namen.

### 4. Das Panel starten

Berühre den Bildschirm, um das Menü zu öffnen, und wähle **HA Panel**. Die Statuszeile zeigt
*Waiting for Home Assistant* und die Adresse des Boards. (In Settings lässt es sich auch als App
beim Einschalten festlegen.)

### 5. In Home Assistant hinzufügen

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen → ESPHome**.
2. Host: die Adresse auf dem Bildschirm; Port **6053**; der Schlüssel aus `ha_panel.json`, wenn
   du dem Board einen gegeben hast (siehe [Verschlüsselung](#verschluesselung)), sonst keiner.
3. Beim neuen Gerät **Konfigurieren** und erlauben, dass das Gerät **Home-Assistant-Aktionen
   ausführen** darf. Ohne diese Option ignoriert Home Assistant die Berührungen des Panels,
   schickt keine Vorhersage und meldet eine Reparatur: *"… is not permitted to perform Home
   Assistant actions"*.

Die Statuszeile wird grün: *Home Assistant*.

### 6. Deine Entitäten: `ha_panel.json`

Das Panel zeigt erfundene Entitäten, bis du ihm deine nennst, in **`ha_panel.json` im
Hauptverzeichnis des Flash** des Boards, `/ha_panel.json`. Schick sie mit **Device → Upload
Files…** von Studio oder mit der App FTP Server des Boards; ein Update
der App lässt sie unverändert. Ein fehlender Schlüssel blendet seinen Tab aus (Alerts bleibt immer):

```json
{
  "name": "wohnzimmer-panel",
  "lights": ["light.kueche", {"entity": "light.flur", "name": "Flur"}],
  "plugs": ["switch.tv", {"entity": "switch.ventilator", "confirm": false}],
  "rooms": [{"name": "Kueche", "temperature": "sensor.kueche_temperatur",
             "humidity": "sensor.kueche_luftfeuchtigkeit"}],
  "weather": "weather.zuhause",
  "power": [{"entity": "sensor.hausleistung", "history": true}, "sensor.solarleistung"],
  "energy": [{"entity": "sensor.hausenergie", "daily": true}, "sensor.solarenergie"],
  "scenes": ["scene.gute_nacht", {"entity": "script.haus_verlassen", "icon": "mdi:home-export-outline"}],
  "automations": ["automation.gartenlicht", {"entity": "automation.bewaesserung", "confirm": false}]
}
```

| Schlüssel | |
|---|---|
| `name`, `friendly_name` | Das Gerät in Home Assistant; `name` ist auch das Präfix seiner Aktionen. |
| `encryption_key` | Ein Schlüssel aus 32 Bytes in Base64: Damit ist jede Verbindung verschlüsselt. Siehe [Verschlüsselung](#verschluesselung). |
| `lights`, `plugs` | Karten in dieser Reihenfolge. Ein Eintrag ist eine Entitäts-ID oder ein Objekt mit `entity` und Optionen: `name` (statt des Namens aus Home Assistant), `confirm` (eine Steckdose fragt nach, außer bei `false`). |
| `rooms` | `name`, `temperature`, `humidity`. |
| `weather` | Eine `weather.*`-Entität. |
| `power` | Bis zu zwei Sensoren in W oder kW; `history` zeichnet die letzte Stunde. |
| `energy` | Bis zu zwei Sensoren in kWh; `daily` für einen Zähler, der nur hochzählt. |
| `scenes` | Schaltflächen in dieser Reihenfolge: `scene.*` und `script.*`. Optionen: `name`, `icon` (ein `mdi:`-Symbol statt dem aus Home Assistant; das Panel hat etwa siebzig, und ein Standardsymbol für die anderen), `confirm` (`true`, um vorher zu fragen). |
| `automations` | Karten in dieser Reihenfolge: `automation.*`. Optionen: `name`, `confirm` (**▶** und der Schalter fragen nach, außer bei `false`). |
| `quiet_hours` | `["22:00", "07:00"]`: In diesen Stunden ertönen nur Alarme. |

Die Entitäts-IDs findest du in Home Assistant unter **Einstellungen → Geräte & Dienste →
Entitäten** oder unter **Entwicklerwerkzeuge → Zustände**. Eine Entität, die es nicht gibt, zeigt
*Unavailable* oder `--`. Eine fehlerhafte Datei wird in der Statuszeile mit dem ersten Problem
genannt, und das Panel verwendet, was sich lesen lässt. Eine Datei ohne eine einzige Entität
zeigt die erfundenen, wie das Panel vor der ersten Datei.

**▶** einer Automation startet sie mit `automation.trigger`, wie die Schaltfläche in Home
Assistant: ihre Aktionen, ohne ihre Auslöser und **ohne ihre Bedingungen**. Eine Automation, die
nur nachts laufen soll, läuft auch tagsüber, wenn du sie startest.

Die Schriften des Boards haben keine Umlaute: Schreib Namen auf dem Bildschirm am besten ohne ä, ö,
ü und ß (zum Beispiel „Kueche“).

#### Die Entitäts-IDs finden

Die Liste der Entitäten in Home Assistant ist lang, und das Panel braucht nur einige davon. Home
Assistant kann sie für dich sortieren: Öffne **Entwicklerwerkzeuge → Template**, füge diese
Vorlage ein, und das Ergebnis rechts listet sie nach dem Schlüssel von `ha_panel.json`, in den sie
gehören, eine pro Zeile, als *Bereich | Entitäts-ID | Name*:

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

Die Listen enthalten mehr, als das Panel braucht, erst recht in einem Haus mit Kameras: Auf einem
echten Home Assistant ausprobiert, waren es etwa hundert Schalter, und Steckdosen darunter etwa
zehn. Lass weg:

- die Einstellungen von Geräten, die Home Assistant als Schalter und Lichter zeigt: Aufnahme,
  Sirenen, Benachrichtigungen, Infrarot, Status-LEDs, Kindersicherungen, die Stummschaltung eines
  Sprachassistenten;
- die Entitäten des Panels selbst, etwa seine Hintergrundbeleuchtung und seine Touch-Töne;
- die Temperatur *eines Geräts* (ein Bewegungs- oder Türsensor misst seine eigene) und die
  *zurückgespeiste* Energie eines Zählers, der in beide Richtungen misst.

Bereich und Name machen die Wahl schnell und ordnen Temperatur und Feuchte jedes Raums einander
zu. Ein Relais, das Home Assistant als Licht zeigt, kann in `plugs`: Das Panel schaltet jede Karte
mit den Aktionen ihrer eigenen Entität. Auch eine Lampe an einer `switch.*`-Entität gehört in
`plugs`, mit `"confirm": false`, weil eine Karte von `lights` mit `light.turn_on` dimmt.

[**Deine ha_panel.json erstellen**](https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=de), eine Seite der Website, schreibt die Datei für dich:
Füge dort das Ergebnis der Vorlage ein, oder öffne es als Datei. Die Seite hakt die Entitäten nach
den Regeln oben an, und du änderst, was du willst. Sie behält den Schlüssel einer `ha_panel.json`,
die du schon hast, oder erzeugt einen neuen. Dann lädt sie die Datei herunter. Nichts wird
gesendet: Alles geschieht in deinem Browser.

Schreib die Datei von Hand, oder füge das Ergebnis in einen beliebigen KI-Assistenten ein, mit der
Tabelle oben und einer Zeile dazu, was du willst, und bitte ihn, `ha_panel.json` zu schreiben:
Dafür braucht er keinen Zugang zu deinem Home Assistant.

#### Die Datei im Simulator ausprobieren

Öffne das Projekt des Panels in Studio, `examples/480x480/ha-panel` oder deine Kopie davon, leg
`ha_panel.json` **neben `project.json`** und starte es im Simulator. Der Simulator hat kein Home
Assistant, die Zustände sind also erfunden, aber die Karten, die Räume und ihre Namen sind deine,
und eine fehlerhafte Datei wird in der Statuszeile genannt, wie auf dem Board. Der Simulator
schreibt die Reihenfolge der Karten in diese Datei zurück, wie das Board. Studio gibt der App den
Ordner des Projekts nur, wenn du sie aus der IDE oder über ihren MCP-Server startest; die visuellen
Tests des Beispiels laufen ohne ihn und behalten die erfundenen Entitäten.

!!! warning "Deine Entitäten bleiben außerhalb des Repositorys"
    Die `.gitignore` von Studio schließt jede Datei namens `ha_panel.json` aus, damit die
    Entitäten eines echten Zuhauses nicht aus Versehen in einen Commit geraten. Behalte dieselbe
    Regel in einem eigenen Repository.

#### Die Datei auf das Board bringen

Über das Board, während es mit Studio verbunden ist: **Device → Upload Files…**, die Datei,
Ordner **`/`**, ganz oben im Flash. Oder über das WLAN, mit der App FTP Server des Boards. Danach
das Panel neu starten: Es liest die Datei beim Start.

#### Die Datei eines Boards ändern

Ein Board, das schon seine `ha_panel.json` hat, behält sie in seinem Flash: Fang mit dieser an.
Verbinde das Board mit Studio und öffne im Panel **Files** den Ordner `/` unter dem Board: Ein
Doppelklick auf `ha_panel.json` öffnet sie in einem Tab mit `[board]`, und **Ctrl+S** schreibt sie
zurück auf das Board; das Menü der Datei lädt sie stattdessen auf den Computer herunter, um sie im
Simulator auszuprobieren oder eine Kopie zu behalten. Nach einer Änderung das Panel neu starten.

!!! warning "Die Datei enthält den Schlüssel"
    Mit einem `encryption_key` ist die Datei der Schlüssel des Panels: Halte die Kopien auf deinem
    Computer privat. Lass den Schlüssel, wie er ist: Mit einem Schlüssel, den Home Assistant nicht
    hat, oder ohne Schlüssel kann sich Home Assistant nicht mehr verbinden, bis du ihm auch den
    neuen gibst.

### 7. Töne in deinen Automationen

```yaml
# Die Türklingel auf dem Panel
automation:
  - alias: "Türklingel auf dem Wandpanel"
    triggers:
      - trigger: state
        entity_id: binary_sensor.tuerklingel
        to: "on"
    actions:
      - action: esphome.copper_panel_play_sound
        data:
          name: doorbell
```

```yaml
# Ein Ton, und das Panel nachts dunkler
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

Die IDs der Board-Entitäten hängen vom Gerätenamen in Home Assistant ab: Prüfe sie auf der
Geräteseite.

### 8. Hinweise

Ein Hinweis aus einer beliebigen Automation, mit der kurzen Aktion:

```yaml
- action: esphome.copper_panel_notify
  data:
    title: Paket zugestellt
    message: Ein Paket liegt im Briefkasten.
```

Mit allem (`notify_full`; Home Assistant verlangt jedes Feld):

```yaml
- action: esphome.copper_panel_notify_full
  data:
    title: Waschmaschine fertig
    message: Zeit zum Aufhaengen.
    icon: mdi:washing-machine      # ein mdi:-Name; ein Name, den das Panel nicht hat, zeigt eine Glocke
    level: info                    # info, warning oder alarm
    sound: ""                      # leer: der Ton der Stufe; chime, doorbell, notify, alarm, error,
                                   # none oder eine WAV-Datei des Boards: sounds/<name>.wav
    popup: true                    # ueber den ganzen Bildschirm
    timeout: 0                     # Sekunden, bis sich das Fenster selbst schliesst; 0: es bleibt
    buttons: "Gesehen|Spaeter"     # bis zu zwei Antworten, getrennt durch |; leer: nur OK
    id: waschmaschine              # ein Name, um den Hinweis spaeter zu ersetzen oder zu entfernen
```

Eine Antwort, und OK, lösen das Ereignis `esphome.copper_panel_answer` aus, mit `id`, `title`,
`answer` und `device`. Eine Automation kann darauf reagieren:

```yaml
automation:
  - alias: "Sirene vom Wandpanel aus abschalten"
    triggers:
      - trigger: event
        event_type: esphome.copper_panel_answer
        event_data:
          id: leck
          answer: Gesehen
    actions:
      - action: siren.turn_off
        target:
          entity_id: siren.bad
```

`esphome.copper_panel_dismiss` mit `id: waschmaschine` entfernt den Hinweis dann wieder (zum
Beispiel, wenn sich die Tür der Waschmaschine öffnet), und `esphome.copper_panel_show_qr` zeigt einen
Code:

```yaml
- action: esphome.copper_panel_show_qr
  data:
    text: "WIFI:T:WPA;S:Gaeste;P:das-passwort;;"
    title: WLAN fuer Gaeste
    timeout: 120
```

- **Töne.** Info spielt *notify*, warning einen *chime*, alarm den *alarm*, alle 10 s erneut, bis
  jemand antwortet, höchstens 2 Minuten lang. In den `quiet_hours` von `ha_panel.json` ertönen nur
  Alarme. Eine WAV-Datei gehört nach `sounds/` im Flash (PCM, 16 Bit); eine fehlende Datei
  spielt einen Gong.
- **Symbole.** 73 Symbole für das Zuhause aus den Material Design Icons: `bell`, `doorbell`,
  `door-open`, `window-open-variant`, `garage-open`, `lock`, `washing-machine`, `tumble-dryer`,
  `dishwasher`, `fridge`, `fire`, `smoke-detector`, `water-alert`, `thermometer`,
  `package-variant-closed`, `mailbox`, `trash-can`, `recycle`, `car`, `battery-alert`, `wifi-off`,
  `weather-lightning`, `motion-sensor`, `cctv`, `pill`, `calendar` und weitere:
  `examples/480x480/ha-panel/make_icons.py` listet sie auf und erzeugt die Schrift mit anderen neu.
- **Der Bildschirm** geht auf volle Helligkeit, solange ein Hinweis darüber liegt.
- **Nach einem Update des Panels** kann Home Assistant die alten Felder einer Aktion im Formular
  behalten: Lade die Seite neu und, wenn das nicht reicht, die ESPHome-Integration des Geräts.

Die Texte auf dem Bildschirm haben keine Umlaute (die Schriften des Boards haben keine): Schreib
Titel und Text am besten ohne ä, ö, ü und ß.

## Mit einem KI-Agenten

HA Panel wurde von einem KI-Agenten gebaut, und diese Arbeitsweise steht auch dir offen. Zwei
MCP-Server machen es möglich.

**Der MCP-Server von Studio** ([Anleitung](mcp.md), englisch) gibt dem Agenten die Hände der IDE:
Er liest und ändert das Projekt, schreibt die Python-Module, rendert die Seiten mit dem echten
LVGL, lässt die App im Simulator laufen und spielt Berührungen mit Prüfungen ab, nimmt visuelle
Tests auf, misst Flash und RAM und lädt auf ein Board. Der Agent muss nicht raten, wie der
Bildschirm aussieht: Er sieht ihn.

**Auf der Seite von Home Assistant** liest ein Agent die Entitäten mit Namen, IDs, Zuständen und
Geräteklassen, entweder über die Integration **„Model Context Protocol“** von Home Assistant, die ihm die
freigegebenen Entitäten zeigt, oder über einen Skill oder ein Werkzeug des Agenten, das die API
von Home Assistant mit einem Token liest. Für einen Menschen ist das der mühsame Teil, vierzig
Entitäts-IDs in einer langen Liste zu finden, und genau der Teil, den ein Agent gut kann.

### Den Agenten mit Home Assistant verbinden

Mit der Integration **„Model Context Protocol“** von Home Assistant:

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Model Context Protocol**.
2. **Einstellungen → System → KI**: Aktiviere die Karte Model Context Protocol, dann
   **Konfigurieren** neben der **Haupt-URL** und schalte **Nur lesen** (*Read-only*) ein. Der
   Agent bekommt dann nur die Werkzeuge, die nichts ändern. Nur lesen gilt nur für die Haupt-URL:
   Die einzelnen URLs auf derselben Seite sind nie schreibgeschützt, gib dem Agenten also die
   Haupt-URL (sie endet auf `/api/mcp`).
3. Füge diese URL zu den MCP-Servern deines Agenten hinzu und melde dich an, wenn er fragt: Home
   Assistant verwendet OAuth. Manche Agenten verbinden sich mit MCP-Servern nur über HTTPS. Ein
   Assistent in der Cloud braucht dein Home Assistant aus dem Internet erreichbar.
4. Gib in den Einstellungen der Sprachassistenten die Entitäten frei, die das Panel zeigen darf:
   Die Werkzeuge, die das Haus lesen, sehen nur freigegebene Entitäten.

Die Seite der Integration auf der Website von Home Assistant hat die Einzelheiten für jede Art von
Client. Ein Skill oder ein Werkzeug des Agenten, das die REST-API mit einem langlebigen
Zugriffstoken liest (aus deinem Profil in Home Assistant, **Sicherheit**), geht ebenso; auch dann
nur lesend.

### Eine Bitte zum Anfangen

Mit beiden MCP-Servern verbunden, gibt eine Bitte wie diese dem Agenten alles, was er braucht.
Pass die Liste an dein Zuhause an:

```text
Öffne das Studio-Projekt examples/480x480/ha-panel mit dem MCP-Server von Studio.

Aus Home Assistant nur lesen: Rufe nie eine Aktion auf und ändere nichts.
Finde die IDs meiner Lichter, meiner Steckdosen, der Temperatur- und Feuchtesensoren jedes
Raums, der Wetter-Entität und der Leistungs- (W) und Energiesensoren (kWh). Lass Kameras,
Batterien, Updates und die Schalter weg, die keine Steckdosen sind. Dann meine Szenen und
Skripte und die Automationen, die man sinnvoll von Hand startet.

Schreib ha_panel.json neben project.json, mit den Schlüsseln aus dem README des Beispiels:
- Lichter und Steckdosen in der Reihenfolge der Räume, mit kurzen Namen ohne ä, ö, ü und ß;
- höchstens zwei Leistungssensoren, "history": true beim Sensor des ganzen Hauses;
- höchstens zwei Energiesensoren, "daily": true bei Zählern, die nur hochzählen;
- Szenen und Automationen mit "confirm": true, wo eine versehentliche Berührung zählen würde;
- kein "encryption_key": den trage ich selbst ein.

Starte das Panel im Simulator und zeig mir jeden Tab. Sag mir dann, welche Entitäten du
weggelassen hast und warum, und welche in Home Assistant keinen Zustand haben oder nicht
verfügbar sind. Lade nichts auf das Board: Die Datei kopiere ich selbst darauf.
```

Am Ende hat der Agent eine im Simulator geprüfte Datei, bevor sie an die Wand kommt. Der Agent kann
auch das Panel selbst ändern: ein neuer Tab, ein anderes Layout, ein 1024×600-Bildschirm. Jede
Änderung geht zuerst durch den Simulator und die Tests.

> **Lass den Agenten nur lesen.** Ein Agent, der mit Home Assistant verbunden ist, kann meist auch
> *steuern*, was du ihm freigibst. Schalte **Nur lesen** ein, bitte ihn, nur zu lesen, gib nur
> frei, was das Panel braucht, und führe Aktionen selbst aus. So ist dieses Panel entstanden: Der Agent hat im Haus nie etwas
> geschaltet; jede Berührung kam vom Besitzer.

**Wie dieses Panel entstanden ist.** Ein KI-Agent (Claude Code) hat `native_api`, das Panel und
die Tests über den MCP-Server von Studio geschrieben, nach einem gemeinsam mit dem Autor
geschriebenen Plan und auf viele Wünsche des Autors hin, in etwa einem Tag. Die Entitäts-IDs des
Zuhauses hat der Autor mit einem KI-Assistenten aus Home Assistant zusammengestellt; sie liegen nur
auf dem Board des Autors, nie im Repository. Der Autor hat alles auf dem eigenen Board und mit dem
eigenen Home Assistant ausprobiert und jede Änderung selbst gewünscht: die scrollenden Listen, die
Rückfrage der Steckdosen, die Reihenfolge der Karten, die Namen aus Home Assistant, die Energie von
heute.

![Das Panel im Simulator von Studio](images/ha-panel-ide.png)

*Das Panel im Simulator von Studio, aus dem Video dieses Beispiels (die Sprechblase gehört zum
Video).*

## Sicherheit

**Gib dem Board einen Schlüssel.** Damit ist jede Verbindung verschlüsselt und authentifiziert,
wie bei einem ESPHome-Gerät mit Schlüssel, und ein Programm ohne den Schlüssel wird abgewiesen.
Ohne Schlüssel ist die Verbindung unverschlüsselt: Jeder in deinem Heimnetz kann sich mit Port 6053
verbinden, lesen, was das Panel zeigt, die eigenen Entitäten des Panels steuern (Helligkeit, Tab,
Ton) und mit seinen Aktionen Töne abspielen.

So oder so kann niemand Home Assistant über das Board zu Aktionen bringen: Home Assistant führt
Aktionen nur über seine eigene Verbindung aus, für das Gerät, dessen Optionen es erlauben. Auf dem
Board liegt kein Token und kein Home-Assistant-Passwort. Der Schlüssel steht in `ha_panel.json` im
Flash des Boards: Wer es an einen Computer anschließen kann, kann ihn lesen.

<a id="verschluesselung"></a>

### Verschlüsselung

Das Panel spricht das Noise-Protokoll, das Home Assistant mit verschlüsselten ESPHome-Geräten
verwendet, `Noise_NNpsk0_25519_ChaChaPoly_SHA256`. Das Modul `native_noise` erledigt das in
MicroPython, geschrieben nach den Spezifikationen (X25519, RFC 7748; ChaCha20-Poly1305, RFC 8439),
ohne die Firmware zu ändern.

1. Erzeuge am PC einen Schlüssel aus 32 Zufallsbytes in Base64:

    ```bash
    python3 -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"
    ```

2. Trag ihn in `ha_panel.json` ein: `"encryption_key": "…"`, und starte das Panel neu.
3. In Home Assistant fragt ein Gerät, das ohne Schlüssel hinzugefügt wurde, danach (die
   ESPHome-Integration zeigt einen Hinweis zum Neukonfigurieren oder Authentifizieren); ein neues
   Gerät wird gleich mit Schlüssel hinzugefügt.

Ein Schlüssel, der keine 32 Bytes in Base64 sind, lässt das Panel nicht unverschlüsselt weiterlaufen:
Das Panel startet keinen Server, und die Statuszeile sagt, warum.

Der Handshake dauert auf dem ESP32-4848S040 etwa **2 s**, einmal pro Verbindung; der Bildschirm
bleibt dabei nicht stehen, weil die Arbeit in Schritten von 5 ms weiterläuft. Die Nachrichten danach
kosten wenig.

**Sicherheit.** `native_noise` ist Kryptographie, die für dieses Projekt nach den Spezifikationen
geschrieben wurde, mit Hilfe eines KI-Assistenten, und niemand sonst hat sie geprüft. Sie läuft
nicht in konstanter Zeit: X25519 rechnet mit den großen Ganzzahlen von MicroPython und ChaCha20 mit
eigenem Code, ihre Laufzeit kann also vom Schlüssel abhängen; nur der Vergleich des Tags erfolgt in
konstanter Zeit. Was sie prüft: die Testvektoren von RFC 7748 und RFC 8439, von Hand im MicroPython
des Simulators ausgeführt (kein Test im Repository enthält sie), und die Tests, die aioesphomeapi,
den Client von Home Assistant, mit einem Schlüssel verbinden. Sie schützt den Verkehr zwischen Panel
und Home Assistant vor jemandem, der im Heimnetz mithört; sie ist nicht dafür gedacht, jemandem
standzuhalten, der die Zeiten des Boards messen kann, und nicht dafür, als Kryptographie-Bibliothek
in ein anderes Projekt übernommen zu werden.

## Was geprüft ist

| | Wie |
|---|---|
| Das Protokoll | 23 Tests lassen `native_api` im MicroPython des Simulators gegen **aioesphomeapi** laufen, die Bibliothek, die Home Assistant verwendet: Geräteinfo, jede Art von Entität, Zustände und Befehle, Zustände und Attribute aus Home Assistant, Aktionen mit und ohne Antwort, die Aktionen des Boards mit ihren Argumenten, auch optionalen, die Ereignisse des Boards, die Uhrzeit; an beliebiger Stelle geteilte Nachrichten, unbekannte und fehlerhafte Nachrichten, ein abgewiesener dritter Client, ein stummer Client, 50 Nachrichten auf einmal, verteilt auf mehrere Durchläufe, 100 Neuverbindungen ohne Speicherverlust; mit Schlüssel derselbe Client verschlüsselt, ein Client ohne Schlüssel und einer mit einem anderen Schlüssel, die jeweils einen Hinweis bekommen, fehlerhafte verschlüsselte Nachrichten, 20 verschlüsselte Neuverbindungen ohne Speicherverlust. `native_noise` besteht die Testvektoren von RFC 7748 und RFC 8439, von Hand geprüft (siehe **Sicherheit** oben), und sein Handshake funktioniert mit dem von aioesphomeapi. |
| Das Panel | 21 Tests steuern das Panel im Simulator, mit demselben Client anstelle von Home Assistant: Zustände erreichen die Widgets, Berührungen werden zu Aktionen, die Entitäten des Boards folgen Befehlen, die Vorhersage wird abgefragt und angezeigt, die Energie von heute über Mitternacht, der Ton, `ha_panel.json` und die dorthin zurückgeschriebene Reihenfolge, die Datei neben dem Projekt im Simulator gelesen, Szenen, Skripte und Automationen gestartet und geschaltet, wann eine Automation zuletzt lief, ein Tab ohne Inhalt ausgeblendet, ein Schlüssel darin, der verschlüsselt, und ein falscher, der den Server anhält, die Hinweise (die Liste, das Fenster, die Antworten, der wiederholte Alarm, das Schließen nach Zeit, auf der Karte gespeichert und wieder gelesen, entfernt), die Ruhezeiten, eine fehlende WAV-Datei, der QR-Code, die Aktionen und das Ereignis der Hinweise mit dem Client anstelle von Home Assistant; jedes Bedienelement der Demo; die Bilder der Tabs Pixel für Pixel verglichen. |
| Auf einem Board | 30. November 2026, das ESP32-4848S040 und Home Assistant 2026.11.3 des Autors: 9 Lichter, 9 Steckdosen, 5 Räume, das Wetter mit Vorhersage, ein Zweikanal-Zähler, die Reihenfolge der Karten und der Ton, so wie der Autor sie gesehen und gehört hat. Von der Berührung bis zum neuen Zustand aus Home Assistant: etwa 0,2 s (die erste 1,3 s). Der 20-ms-Timer des Bildschirms: im Mittel 24 ms, höchstens 64 ms. 4,4 MB freier Speicher. [Das Protokoll](log/2026-11-30-ha-panel-esp32.md) (englisch). |
| 30 Minuten auf einem Board | 1. Dezember 2026, dasselbe Board, seine Entitäten in `ha_panel.json` auf der Karte. **WLAN etwa eine Minute aus:** Das Panel bemerkte es nach 90 s Stille und wurde abgedunkelt; das Board verband sich von selbst wieder mit dem WLAN, und Home Assistant verband sich von selbst wieder, etwa anderthalb Minuten nachdem das WLAN zurück war. **Home Assistant neu gestartet:** Das Panel bemerkte es sofort, Home Assistant verband sich 41 s später wieder. Speicher: 1,5 kB weniger nach 30 Minuten und zwei Neuverbindungen. Der Timer des Bildschirms: im Mittel 22,7 ms, höchstens 38 ms, 149 ms um eine Neuverbindung herum. Der Bildschirm steht höchstens 227 ms, wenn sich Home Assistant verbindet (0,7 s vor der Änderung, die die Arbeit verteilt). Danach **verschlüsselt**, mit dem Home Assistant des Autors: eine unverschlüsselte Verbindung abgewiesen, der Schlüssel in Home Assistant eingegeben, der Handshake in etwa 2 s, das Panel verbunden. Danach **Hinweise** aus Home Assistant: ein Hinweis mit zwei Antworten, und das Ereignis der Antwort kam in Home Assistant an; das kurze `notify`. [Das Protokoll](log/2026-12-01-ha-panel-esp32.md) (englisch). |

### Noch auf einem Board zu prüfen

Diese Prüfungen sind geplant und **noch nicht gemacht**; bis dahin ist das Panel ein Prototyp,
der eine halbe Stunde lang lief, kein über Wochen erprobtes Gerät:

- Der Speicher nach einem Tag und nach einer Woche an der Wand.
- Die Energie von heute über einen ganzen Tag, über Mitternacht hinweg.
- Die Bildrate von LVGL selbst mit und ohne verbundenes Home Assistant (gemessen wurde
  stattdessen der Timer des Bildschirms).
- Der Tab Szenen mit den Szenen, Skripten und Automationen eines echten Home Assistant.
- `ha_panel.json` mit **Upload Files…** in den Flash des echten ESP32 geschrieben und dort im
  Panel **Files** geöffnet und gespeichert. Ein Test
  macht es auf dem virtuellen Board der Tests (das MicroPython des Simulators hinter einer
  seriellen Schnittstelle, mit dem Protokoll eines Boards): Die Datei ersetzt die alte, die anderen
  Dateien bleiben, das Board wird nicht neu gestartet. Bisher hat der Autor die Datei mit der
  Karte im Kartenleser des PCs und über die REPL geschrieben.

Dazu eine Verbesserung aus den Tests: Beim Verbinden von Home Assistant zeichnet das Panel alle
Karten auf einmal neu, daher die 227 ms. (Es braucht 90 s, um ein verschwundenes WLAN zu bemerken;
für ein Wandpanel wurde das als ausreichend beurteilt.)
## Grenzen

- Heute ein einziges Board: das ESP32-4848S040. Der nächste Schritt ist ein 1024×600-Layout für
  ein STM32H743-Board mit Ethernet oder einem Netzwerkzubehör; es nutzt `ha_entities` und
  `native_api` weiter.
- Keine automatische Erkennung: Home Assistant fügt das Board über seine Adresse hinzu. Home
  Assistant kann dem Board keinen Schlüssel geben (wie bei neueren ESPHome-Geräten): Der Schlüssel
  wird in `ha_panel.json` eingetragen.
- Bis zu zwei Leistungen und zwei Energiewerte; Karten für Lichter, Steckdosen und Räume so viele,
  wie du einträgst.
- Der Tag der Energie folgt der Normalzeit (Winterzeit) von Home Assistant; im Sommer beginnt er
  daher um 1:00 Uhr. Der erste Tag zählt ab dem Moment, in dem das Board den Zähler zum ersten Mal
  sieht. Auch die Zeit, zu der eine Automation zuletzt lief, ist Normalzeit: Im Sommer zeigt sie
  eine Stunde weniger.
- Die Schriften des Boards haben keine Umlaute oder Akzente.

## Namen und Lizenzen

`native_api` und das Beispiel stehen unter MIT. Sie sprechen die ESPHome Native API; sie sind
weder ESPHome noch „ESPHome-kompatibel“. Die Nachrichtendefinitionen stammen aus aioesphomeapi
(MIT). Probleme mit diesem Panel sind seine eigenen, nicht die von ESPHome oder Home Assistant.
Die Symbole der Hinweise sind eine Teilmenge der Material Design Icons von Pictogrammers, unter der
Apache-Lizenz 2.0 (`examples/480x480/ha-panel/ICONS-LICENSE.txt`).

## Dateien

| Datei | |
|---|---|
| `examples/480x480/ha-panel/project.json` | Das Projekt: die Seite, der Code und die Python-Module. |
| `examples/480x480/ha-panel/native_api.py` | Das Protokoll, auch als Datei, zur Wiederverwendung in anderen MicroPython-Apps. |
| `examples/480x480/ha-panel/native_noise.py` | Die Verschlüsselung: X25519, ChaCha20-Poly1305 und der Noise-Handshake, in MicroPython. |
| `examples/480x480/ha-panel/ha_icons.ttf`, `make_icons.py`, `ICONS-LICENSE.txt` | Die Symbole der Hinweise, das Skript, das sie erzeugt, ihre Lizenz. |
| `examples/480x480/ha-panel/README.md` | Die Kurzfassung dieser Seite (englisch). |
| `tests/test_native_api.py`, `tests/test_ha_panel.py` | Die Tests. |
| `tools/board_sd.py`, `tools/kits/esp32-4848s040.json` | Die Dateien des Boards, das Panel in seinem Menü. |
