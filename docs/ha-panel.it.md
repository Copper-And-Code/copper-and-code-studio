# HA Panel: un pannello a muro per Home Assistant in MicroPython

[English](https://copper-and-code.github.io/copper-and-code-studio/ha-panel/) · [Deutsch](https://copper-and-code.github.io/copper-and-code-studio/ha-panel-de/)

<p class="page-links"><a class="md-button md-button--primary" href="https://copper-and-code.github.io/copper-and-code-studio/videos/#ha-panel">Guarda il video</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/">Provalo nel browser</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=it">Crea il tuo ha_panel.json</a> <a class="md-button" href="https://copper-and-code.github.io/copper-and-code-studio/demos/">Tutti gli esempi</a> <a class="md-button" href="https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel">Il codice</a></p>

HA Panel trasforma uno schermo touch da 4 pollici, 480×480, con un ESP32-S3 (l'ESP32-4848S040), in
un pannello a muro per Home Assistant. Home Assistant lo aggiunge come un qualsiasi dispositivo
ESPHome, con il suo indirizzo, e da quel momento il pannello mostra luci, prese, stanze, meteo ed
energia, avvia le tue scene e automazioni, li comanda con un tocco, mostra gli avvisi che mandano le tue automazioni, con risposte che
tornano a loro, e suona.

Il pannello non è un firmware ESPHome. È un'app MicroPython fatta con
[Copper and Code Studio](index.md): lo schermo si disegna e si prova sul PC, e un piccolo modulo,
`native_api`, **parla la ESPHome native API**, il protocollo che Home Assistant usa con i
dispositivi ESPHome. Puoi cambiare il pannello in Python, provarlo nel simulatore senza la board,
e farlo costruire insieme a te da un agente AI attraverso il [server MCP](mcp.md) di Studio.

> **Un progetto personale.** HA Panel e `native_api` sono un progetto personale, **non affiliato
> a ESPHome, Nabu Casa o Home Assistant**. Le definizioni dei messaggi vengono dalla libreria
> client [aioesphomeapi](https://github.com/esphome/aioesphomeapi) (MIT); niente viene dal
> firmware ESPHome.

![La scheda Luci di HA Panel](images/ha-panel-lights.png)

[Provalo nel browser](https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/), con
valori inventati, o guardalo costruire e partire nella
[pagina dei video](https://copper-and-code.github.io/copper-and-code-studio/videos/). Il progetto
è in [`examples/480x480/ha-panel`](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/ha-panel).

## Cosa mostra

Fino a sette schede in alto sullo schermo, ognuna con un'icona. Una scheda che non ha niente da
mostrare è nascosta; con cinque schede o meno ogni scheda ha il suo nome sotto l'icona, con di più
solo la scheda mostrata. Una riga di stato dice se Home Assistant è collegato.

| | |
|---|---|
| ![Luci](images/ha-panel-lights.png) | **Luci.** Una scheda per ogni luce, con il nome preso da Home Assistant, lo stato, un interruttore e un cursore della luminosità quando la luce ce l'ha (lo dice Home Assistant, in `supported_color_modes`). La lista scorre. |
| ![Prese](images/ha-panel-plugs.png) | **Prese.** Una scheda per ogni presa o relè. Un tocco non la commuta subito: prima chiede. |
| ![La domanda di una presa](images/ha-panel-confirm.png) | **La domanda.** *Spegnere Lavatrice?* Annulla, o Spegni. Senza risposta la domanda sparisce dopo 10 secondi e non succede niente: un modem o un UPS non si spengono sfiorando lo schermo. |
| ![Clima](images/ha-panel-climate.png) | **Clima.** Una scheda per ogni stanza: temperatura e umidità, da due sensori qualsiasi. |
| ![Meteo](images/ha-panel-weather.png) | **Meteo.** Le condizioni attuali, da un'entità `weather`, e cinque giorni di previsioni. Il pannello le chiede a Home Assistant con l'azione `weather.get_forecasts` quando si collega e ogni 30 minuti. Un giorno mostra la probabilità di pioggia, o i mm di pioggia quando il servizio meteo dà solo quelli (met.no, quello predefinito di Home Assistant). |
| ![Energia](images/ha-panel-energy.png) | **Energia.** Due potenze attuali (casa e fotovoltaico, o due canali di un misuratore), la prima anche nell'ultima ora come grafico, e due energie di oggi. Per un contatore che conta solo in avanti (quasi tutti), l'energia da mezzanotte la calcola la board. |
| ![Scenari](images/ha-panel-scenes.png) | **Scenari.** Un pulsante per ogni scena o script, con la sua icona di Home Assistant: un tocco lo avvia, e uno script resta acceso finché gira. Sotto, le automazioni: quando è partita l'ultima volta, **▶** per avviarla subito e un interruttore per attivarla o disattivarla; tutti e due chiedono prima. |
| ![L'ordine delle schede](images/ha-panel-order.png) | **L'ordine delle schede.** Una pressione lunga su una luce o una presa mostra le frecce; **Fatto** salva il nuovo ordine sulla board. |
| ![Avvisi](images/ha-panel-alerts.png) | **Avvisi.** Gli avvisi che manda Home Assistant: icona, titolo, ora e messaggio, quelli non letti segnati con il colore del loro livello, il loro numero sulla linguetta. Un tocco ne riapre uno; **Cancella tutti** svuota l'elenco. Gli ultimi 20 restano sulla board. Vedi [Avvisi](#8-avvisi). |
| ![Un avviso sullo schermo](images/ha-panel-notice.png) | **Un avviso sullo schermo.** Il colore del livello (info, attenzione, allarme), un'icona grande, il titolo, il messaggio, **OK** e fino a due risposte. Una risposta torna a Home Assistant come evento. Un allarme suona di nuovo ogni 10 s finché non gli si risponde. |
| ![Un codice QR](images/ha-panel-qr.png) | **Un codice QR**, a tutto schermo: il WiFi degli ospiti, un link. |

Se il collegamento cade, il pannello tiene gli ultimi valori, attenuati, e un tocco dice soltanto
che Home Assistant non è collegato. Home Assistant si ricollega da solo.

Il pannello è in inglese o in italiano, la lingua scelta nell'app Settings della board.

## Come funziona

```
      Home Assistant                                        la board (ESP32-4848S040)
┌──────────────────────┐   ESPHome native API, TCP 6053   ┌──────────────────────────────┐
│ integrazione ESPHome │─────────────────────────────────►│ native_api   (il server)     │
│                      │◄─────────────────────────────────│ ha_app       (il pannello)   │
│ entità, azioni,      │  stati delle tue entità          │ ha_entities  (cosa mostra)   │
│ automazioni          │  azioni: light.turn_on, ...      │ ha_sound     (l'altoparlante)│
└──────────────────────┘  le entità della board           └──────────────────────────────┘
```

La board è il server e Home Assistant il client, come con ESPHome. Su quell'unico collegamento
succedono due cose.

**Le entità di Home Assistant sulla board.** Il pannello chiede a Home Assistant gli stati delle
entità che mostra (e di attributi come `brightness` o `friendly_name`) e riceve ogni cambiamento.
Un tocco chiede a Home Assistant di eseguire un'azione, come `light.turn_on` o `switch.turn_off`;
l'interruttore poi segue lo stato che Home Assistant rimanda. Home Assistant esegue azioni solo per
un dispositivo le cui opzioni lo permettono.

**Le entità della board in Home Assistant.** Nella pagina del dispositivo Home Assistant vede:

| Entità | Cosa fa |
|---|---|
| Backlight (luce) | La luminosità dello schermo, per un pannello più scuro di notte. |
| Page (selezione) | La scheda mostrata: Lights, Plugs, Climate, Weather, Energy, Scenes, Alerts. Una scheda nascosta non viene mostrata. |
| Next page (pulsante) | La scheda successiva. |
| Volume (numero) | Da 0 a 100; 0 è silenzio. |
| Touch sounds (interruttore) | Un clic a ogni tocco. |
| Chime (pulsante) | Suona un chime. |
| Unread notices (sensore) | Quanti avvisi non sono ancora letti. |
| Last notice (testo) | Il titolo dell'ultimo avviso. |

e queste **azioni della board**, per script e automazioni, con il nome del dispositivo
(`copper-panel` se non lo cambi). Home Assistant rende obbligatorio ogni campo dell'azione di un
dispositivo:

| Azione | Dati |
|---|---|
| `esphome.copper_panel_notify` | `title`, `message` |
| `esphome.copper_panel_notify_full` | `title`, `message`, `icon`, `level`, `sound`, `popup`, `timeout`, `buttons`, `id`: vedi [Avvisi](#8-avvisi) |
| `esphome.copper_panel_dismiss` | `id`; vuoto: tutti gli avvisi |
| `esphome.copper_panel_show_page` | `page`: Lights, Plugs, Climate, Weather, Energy, Scenes o Alerts |
| `esphome.copper_panel_show_qr` | `text`, `title`, `timeout` (secondi; 0: fino a OK) |
| `esphome.copper_panel_play_sound` | `name`: `chime`, `doorbell`, `notify`, `alarm` o `error` |
| `esphome.copper_panel_play_tone` | `frequency` (Hz), `duration_ms` (fino a 5000) |
| `esphome.copper_panel_stop_sound` | nessuno |

La board manda anche un **evento**, `esphome.copper_panel_answer`, quando si risponde a un avviso.

`native_api` è MicroPython semplice: socket, un piccolo codec protobuf scritto a mano, al massimo
due client, nessun thread. Lo chiama il timer dello schermo ogni 20 ms, per al massimo 5 ms ogni
volta, così lo schermo mantiene il suo ritmo. Con una chiave di cifratura il collegamento è
**cifrato** come con ESPHome; senza è in chiaro: vedi [Sicurezza](#sicurezza).

## Cosa serve

- Una **ESP32-4848S040** (480×480, ESP32-S3); la scheda SD non serve. Oggi è l'unica board con WiFi
  supportata da Studio; è prevista una versione 1024×600 per una board STM32H743.
- **Home Assistant** con l'integrazione **ESPHome** (è già inclusa).
- **Copper and Code Studio**, per installare il firmware e cambiare il pannello, oppure il kit
  pronto della ESP32-4848S040 dalle [release](https://github.com/Copper-And-Code/copper-and-code-studio/releases).

## Passo per passo

### 1. Il firmware

In Studio: **Dispositivo → Installa firmware…**, board ESP32-4848S040. Scrive MicroPython con LVGL
sulla board con esptool, che è incluso in Studio. Vedi la [guida alle board](boards.it.md).

### 2. Le app

Le app della board, HA Panel compreso, stanno nella sua flash, con il menu della board. Il kit le
ha nella cartella `flash/`; `tools/board_sd.py` le scrive attraverso la board:

```bash
python tools/board_sd.py --port /dev/ttyUSB0 --boards <una copia di copper-and-code-mcu-boards>
```

Scrive solo ciò che manca o è diverso, e non tocca mai i tuoi file.

### 3. Il WiFi

Avvia **Settings** dal menu della board e salva la tua rete WiFi. Il pannello si collega
all'access point più forte con quel nome.

> **Due reti con lo stesso nome.** Se un hotspot del telefono, o un router in un'altra modalità,
> trasmette lo stesso nome di rete, la board può collegarsi lì e prendere un indirizzo che Home
> Assistant non raggiunge. È successo durante le prove di questo pannello: la riga di stato
> mostrava un indirizzo di un'altra rete. Spegni l'altra, o dalle un altro nome.

### 4. Avvia il pannello

Tocca lo schermo per aprire il menu e scegli **Pannello HA**. La riga di stato mostra *Aspetto Home
Assistant* e l'indirizzo della board. (Settings può anche farlo partire all'accensione.)

### 5. Aggiungilo a Home Assistant

1. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → ESPHome**.
2. Host: l'indirizzo sullo schermo; porta **6053**; la chiave di cifratura di `ha_panel.json`, se
   ne hai data una alla board (vedi [Cifratura](#cifratura)), altrimenti nessuna.
3. Sul nuovo dispositivo, **Configura**, e permetti al dispositivo di **eseguire azioni di Home
   Assistant**. Senza, Home Assistant ignora i tocchi del pannello, non manda le previsioni e
   segnala una riparazione: *"… is not permitted to perform Home Assistant actions"*.

La riga di stato diventa verde: *Home Assistant*.

### 6. Le tue entità: `ha_panel.json`

Il pannello mostra entità inventate finché non gli dici le tue, in **`ha_panel.json` nella radice
della flash** della board, `/ha_panel.json`. Mandalo con **Dispositivo → Carica file…** di Studio,
o con l'app Server FTP della board; un aggiornamento dell'app non lo
tocca. Una chiave omessa nasconde la sua scheda (Avvisi resta sempre):

```json
{
  "name": "pannello-soggiorno",
  "lights": ["light.cucina", {"entity": "light.ingresso", "name": "Ingresso"}],
  "plugs": ["switch.tv", {"entity": "switch.ventilatore", "confirm": false}],
  "rooms": [{"name": "Cucina", "temperature": "sensor.cucina_temperatura",
             "humidity": "sensor.cucina_umidita"}],
  "weather": "weather.casa",
  "power": [{"entity": "sensor.potenza_casa", "history": true}, "sensor.potenza_solare"],
  "energy": [{"entity": "sensor.energia_casa", "daily": true}, "sensor.energia_solare"],
  "scenes": ["scene.buonanotte", {"entity": "script.esco_di_casa", "icon": "mdi:home-export-outline"}],
  "automations": ["automation.luci_giardino", {"entity": "automation.irrigazione", "confirm": false}]
}
```

| Chiave | |
|---|---|
| `name`, `friendly_name` | Il dispositivo in Home Assistant; `name` è anche il prefisso delle sue azioni. |
| `encryption_key` | Una chiave di 32 byte in base64: con questa ogni collegamento è cifrato. Vedi [Cifratura](#cifratura). |
| `lights`, `plugs` | Schede, in questo ordine. Un elemento è un id di entità, o un oggetto con `entity` e opzioni: `name` (al posto di quello di Home Assistant), `confirm` (una presa chiede, a meno di `false`). |
| `rooms` | `name`, `temperature`, `humidity`. |
| `weather` | Un'entità `weather.*`. |
| `power` | Fino a due sensori in W o kW; `history` disegna l'ultima ora. |
| `energy` | Fino a due sensori in kWh; `daily` per un contatore che conta solo in avanti. |
| `scenes` | Pulsanti, in questo ordine: `scene.*` e `script.*`. Opzioni: `name`, `icon` (un'icona `mdi:`, al posto di quella di Home Assistant; il pannello ne ha una settantina, e una predefinita per le altre), `confirm` (`true` per chiedere prima). |
| `automations` | Schede, in questo ordine: `automation.*`. Opzioni: `name`, `confirm` (**▶** e l'interruttore chiedono, a meno di `false`). |
| `quiet_hours` | `["22:00", "07:00"]`: in queste ore suonano solo gli allarmi. |

Gli id delle entità sono in Home Assistant in **Impostazioni → Dispositivi e servizi → Entità**, o
in **Strumenti per sviluppatori → Stati**. Un'entità che non esiste mostra *Non disponibile* o
`--`. Un file scritto male viene nominato sulla riga di stato, con il primo problema, e il
pannello usa la parte che riesce a leggere. Un file senza nessuna entità mostra quelle inventate,
come fa il pannello prima di avere un file.

**▶** di un'automazione la avvia con `automation.trigger`, come il pulsante di Home Assistant: le
sue azioni, senza i suoi attivatori e **senza le sue condizioni**. Un'automazione che dovrebbe
partire solo di notte parte anche di giorno, se glielo chiedi.

#### Trovare gli id delle entità

L'elenco delle entità di Home Assistant è lungo, e al pannello ne servono solo alcune. Home
Assistant può ordinarle per te: apri **Strumenti per sviluppatori → Modello**, incolla questo
modello, e il risultato a destra le elenca divise per la chiave di `ha_panel.json` in cui vanno,
una per riga, come *area | id dell'entità | nome*:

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

Gli elenchi contengono più di quanto serve al pannello, tanto più in una casa con telecamere:
provato su un Home Assistant vero, gli switch erano un centinaio, e le prese fra loro una decina.
Lascia fuori:

- le impostazioni dei dispositivi che Home Assistant mostra come switch e luci: registrazione,
  sirene, notifiche, infrarossi, LED di stato, blocco bambini, il muto di un assistente vocale;
- le entità del pannello stesso, come la sua retroilluminazione e i suoni dei tocchi;
- la temperatura *di un dispositivo* (un sensore di movimento o di porta misura la propria), e
  l'energia *restituita* di un contatore che misura nei due sensi.

L'area e il nome rendono la scelta rapida, e abbinano temperatura e umidità di ogni stanza. Un relè
che Home Assistant mostra come luce può andare in `plugs`: il pannello accende e spegne ogni scheda
con le azioni della sua entità. Anche una lampada su un'entità `switch.*` va in `plugs`, con
`"confirm": false`, perché una scheda di `lights` regola la luminosità con `light.turn_on`.

[**Crea il tuo ha_panel.json**](https://copper-and-code.github.io/copper-and-code-studio-web/ha-panel-file.html?lang=it), una pagina del sito web, scrive il file per te: incolla
lì il risultato del modello, o aprilo come file. La pagina spunta le entità con le regole qui sopra,
e tu cambi quello che vuoi. Tiene la chiave di un `ha_panel.json` che hai già, o ne crea una nuova.
Poi scarica il file. Non viene inviato niente: tutto avviene nel tuo browser.

Scrivi il file a mano, oppure incolla il risultato in un assistente AI qualsiasi, con la tabella
qui sopra e una riga su ciò che vuoi, e chiedigli di scrivere `ha_panel.json`: per questo non gli
serve l'accesso al tuo Home Assistant.

#### Provare il file nel simulatore

Apri in Studio il progetto del pannello, `examples/480x480/ha-panel` o la tua copia, metti
`ha_panel.json` **accanto a `project.json`** e avvialo nel simulatore. Il simulatore non ha Home
Assistant, quindi gli stati sono inventati, ma le schede, le stanze e i loro nomi sono i tuoi, e
un file scritto male viene nominato sulla riga di stato, come sulla board. Il simulatore riscrive
in quel file l'ordine delle schede, come fa la board. Studio passa all'app la cartella del
progetto solo quando la avvii dall'IDE o dal suo server MCP; i test visivi dell'esempio girano
senza, e tengono le entità inventate.

!!! warning "Le tue entità restano fuori dal repository"
    Il `.gitignore` di Studio esclude ogni file che si chiama `ha_panel.json`, così le entità di
    una casa vera non possono finire in un commit per sbaglio. Tieni la stessa regola in un tuo
    repository.

#### Mettere il file sulla board

Attraverso la board collegata a Studio: **Dispositivo → Carica file…**, il file, cartella
**`/`**, la cartella principale della flash. Oppure via WiFi, con l'app FTP Server della board.
Poi riavvia il pannello: legge il file quando parte.

#### Cambiare il file di una board

Una board che ha già il suo `ha_panel.json` lo tiene nella sua flash: parti da quello. Collega la
board a Studio e, nel pannello **File**, apri `/` sotto la board: un doppio clic su
`ha_panel.json` lo apre in una tab segnata `[board]`, e **Ctrl+S** lo riscrive sulla board; il
menu del file invece lo scarica sul computer, per provarlo nel simulatore o per tenerne una copia.
Dopo una modifica, riavvia il pannello.

!!! warning "Il file contiene la chiave"
    Con una `encryption_key`, il file è la chiave del pannello: tieni riservate le copie sul tuo
    computer. Lascia la chiave com'è: con una chiave che Home Assistant non ha, o senza chiave,
    Home Assistant non riesce più a collegarsi, finché non gli dai anche la chiave nuova.

### 7. I suoni nelle tue automazioni

```yaml
# Il campanello sul pannello
automation:
  - alias: "Campanello sul pannello a muro"
    triggers:
      - trigger: state
        entity_id: binary_sensor.campanello
        to: "on"
    actions:
      - action: esphome.copper_panel_play_sound
        data:
          name: doorbell
```

```yaml
# Una nota, e il pannello più scuro di notte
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

Gli id delle entità della board dipendono dal nome del dispositivo in Home Assistant: controllali
nella pagina del dispositivo.

### 8. Avvisi

Un avviso da un'automazione qualsiasi, con l'azione breve:

```yaml
- action: esphome.copper_panel_notify
  data:
    title: Pacco consegnato
    message: Un pacco nella cassetta delle lettere.
```

Con tutto (`notify_full`; Home Assistant vuole ogni campo):

```yaml
- action: esphome.copper_panel_notify_full
  data:
    title: Lavatrice finita
    message: Da stendere.
    icon: mdi:washing-machine      # un nome mdi:; uno che il pannello non ha mostra una campanella
    level: info                    # info, warning o alarm
    sound: ""                      # vuoto: il suono del livello; chime, doorbell, notify, alarm,
                                   # error, none, o un WAV della board: sounds/<nome>.wav
    popup: true                    # a tutto schermo
    timeout: 0                     # secondi prima che la finestra si chiuda da sola; 0: resta
    buttons: "Visto|Dopo"          # fino a due risposte, separate da |; vuoto: solo OK
    id: lavatrice                  # un nome, per sostituire o togliere l'avviso dopo; può essere vuoto
```

Una risposta, e OK, mandano l'evento `esphome.copper_panel_answer` con `id`, `title`, `answer` e
`device`. Un'automazione può usarlo:

```yaml
automation:
  - alias: "Spegni la sirena dal pannello"
    triggers:
      - trigger: event
        event_type: esphome.copper_panel_answer
        event_data:
          id: perdita
          answer: Visto
    actions:
      - action: siren.turn_off
        target:
          entity_id: siren.bagno
```

Poi `esphome.copper_panel_dismiss` con `id: lavatrice` toglie l'avviso (per esempio quando si apre
lo sportello della lavatrice), e `esphome.copper_panel_show_qr` mostra un codice:

```yaml
- action: esphome.copper_panel_show_qr
  data:
    text: "WIFI:T:WPA;S:Ospiti;P:la-password;;"
    title: WiFi ospiti
    timeout: 120
```

- **Suoni.** Info suona *notify*, warning un *chime*, alarm l'*allarme*, di nuovo ogni 10 s finché
  non gli si risponde, per al massimo 2 minuti. Nelle `quiet_hours` di `ha_panel.json` suonano solo
  gli allarmi. Un file WAV va in `sounds/` nella flash (PCM, 16 bit); un file che non c'è suona un
  chime.
- **Icone.** 73 icone per la casa, da Material Design Icons: `bell`, `doorbell`, `door-open`,
  `window-open-variant`, `garage-open`, `lock`, `washing-machine`, `tumble-dryer`, `dishwasher`,
  `fridge`, `fire`, `smoke-detector`, `water-alert`, `thermometer`, `package-variant-closed`,
  `mailbox`, `trash-can`, `recycle`, `car`, `battery-alert`, `wifi-off`, `weather-lightning`,
  `motion-sensor`, `cctv`, `pill`, `calendar` e altre: `examples/480x480/ha-panel/make_icons.py` le elenca e
  rifà il font con altre.
- **Lo schermo** va alla massima luminosità finché un avviso è sopra.
- **Dopo un aggiornamento del pannello** Home Assistant può tenere i campi vecchi di un'azione nel
  suo modulo: ricarica la pagina e, se non basta, ricarica l'integrazione ESPHome del dispositivo.

I font della board non hanno lettere accentate: scrivi titoli e messaggi senza (per esempio "Lavatrice
finita", non "È finita la lavatrice").

## Con un agente AI

HA Panel è stato costruito da un agente AI, e lo stesso modo di lavorare è aperto anche a te. Due
server MCP lo rendono possibile.

**Il server MCP di Studio** ([guida](mcp.md)) dà all'agente le mani dell'IDE: legge e cambia il
progetto, scrive i moduli Python, disegna le pagine con il vero LVGL, fa girare l'app nel
simulatore e ci gioca con tocchi e verifiche, registra i test visivi, misura flash e RAM, e carica
sulla board. L'agente non tira a indovinare com'è lo schermo: lo vede.

**Dal lato di Home Assistant** un agente legge le entità, con nomi, id, stati e classi dei
dispositivi, attraverso l'integrazione **Model Context Protocol** di Home Assistant, che gli mostra le entità
che gli esponi, oppure con una skill o uno strumento dell'agente che legge l'API di Home Assistant
con un token. È la parte noiosa per una persona, trovare quaranta id in un lungo elenco, e quella
in cui un agente è bravo.

### Collegare l'agente a Home Assistant

Con l'integrazione **Model Context Protocol** di Home Assistant:

1. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Model Context Protocol**.
2. **Impostazioni → Sistema → AI**: attiva la scheda Model Context Protocol, poi **Configura**
   accanto all'**URL principale** e accendi **Sola lettura** (*Read-only*). L'agente riceve così
   solo gli strumenti che non cambiano niente. La sola lettura vale soltanto per l'URL
   principale: gli URL singoli elencati nella stessa pagina non sono mai in sola lettura, quindi
   dai all'agente l'URL principale (finisce con `/api/mcp`).
3. Aggiungi quell'URL ai server MCP del tuo agente, e accedi quando lo chiede: Home Assistant usa
   OAuth. Alcuni agenti si collegano ai server MCP solo in HTTPS. Un assistente nel cloud ha
   bisogno che il tuo Home Assistant sia raggiungibile da internet.
4. Nelle impostazioni degli assistenti vocali, esponi le entità che il pannello può mostrare: gli
   strumenti che leggono la casa vedono solo le entità esposte.

La pagina dell'integrazione sul sito di Home Assistant ha i dettagli per ogni tipo di client. Va
bene anche una skill o uno strumento dell'agente che legge l'API REST con un token di accesso a
lunga durata (dal tuo profilo in Home Assistant, **Sicurezza**); anche in quel caso, solo lettura.

### Una richiesta da cui partire

Con i due server MCP collegati, una richiesta come questa dà all'agente tutto ciò che serve.
Adatta l'elenco alla tua casa:

```text
Apri il progetto di Studio examples/480x480/ha-panel con il server MCP di Studio.

Da Home Assistant leggi soltanto: non chiamare mai un'azione e non cambiare niente.
Trova gli id delle mie luci, delle mie prese, dei sensori di temperatura e umidità di ogni
stanza, dell'entità del meteo e dei sensori di potenza (W) e di energia (kWh). Lascia fuori
telecamere, batterie, aggiornamenti e gli switch che non sono prese. Poi le mie scene e i miei
script, e le automazioni che ha senso avviare a mano.

Scrivi ha_panel.json accanto a project.json, con le chiavi del README dell'esempio:
- luci e prese nell'ordine delle stanze, con nomi brevi dove quelli di Home Assistant sono lunghi;
- al massimo due sensori di potenza, "history": true su quello di tutta la casa;
- al massimo due sensori di energia, "daily": true sui contatori che contano solo in avanti;
- scene e automazioni con "confirm": true dove un tocco per sbaglio conterebbe;
- niente "encryption_key": la aggiungo io.

Avvia il pannello nel simulatore e mostrami ogni scheda. Poi dimmi quali entità hai lasciato
fuori e perché, e quali non hanno uno stato o non sono disponibili in Home Assistant.
Non caricare niente sulla board: copio io il file.
```

L'agente finisce con un file provato nel simulatore prima di arrivare sul muro. L'agente può anche
cambiare il pannello stesso: una nuova scheda, un'altra disposizione, uno schermo 1024×600. Ogni
modifica passa prima dal simulatore e dai test.

> **Fai solo leggere l'agente.** Un agente collegato a Home Assistant di solito può anche
> *comandare* ciò che gli esponi. Accendi **Sola lettura**, chiedigli di leggere soltanto, esponi
> solo ciò che serve al pannello, e le azioni falle tu. Così è stato costruito questo pannello: l'agente non ha mai
> acceso o spento niente in casa; ogni tocco l'ha fatto il proprietario.

**Come è nato questo pannello.** Un agente AI (Claude Code) ha scritto `native_api`, il pannello e
i test attraverso il server MCP di Studio, da un piano scritto con l'autore e su molte richieste
dell'autore, in circa un giorno. L'autore ha raccolto da Home Assistant gli id delle entità di
casa con un assistente AI; stanno solo sulla board dell'autore, mai nel repository. L'autore ha
provato tutto sulla sua board e con il suo Home Assistant, e ha chiesto ogni modifica: le liste
che scorrono, la domanda delle prese, l'ordine delle schede, i nomi da Home Assistant, l'energia di
oggi.

![Il pannello nel simulatore di Studio](images/ha-panel-ide.png)

*Il pannello nel simulatore di Studio, dal video di questo esempio (il fumetto fa parte del video).*

## Sicurezza

**Dai alla board una chiave di cifratura.** Con la chiave ogni collegamento è cifrato e
autenticato, come con un dispositivo ESPHome che ne ha una, e un programma senza la chiave viene
respinto. Senza chiave il collegamento è in chiaro: chiunque sia sulla tua rete di casa può
collegarsi alla porta 6053, leggere ciò che il pannello mostra, comandare le entità del pannello
(luminosità, scheda, suono) e far suonare le sue azioni.

In entrambi i casi nessuno può far agire Home Assistant attraverso la board: Home Assistant esegue
azioni solo attraverso il proprio collegamento, per il dispositivo le cui opzioni lo permettono.
Sulla board non c'è nessun token e nessuna password di Home Assistant. La chiave sta in
`ha_panel.json` nella flash della board: chi può collegarla a un computer può leggerla.

### Cifratura

Il pannello parla il protocollo Noise che Home Assistant usa con i dispositivi ESPHome cifrati,
`Noise_NNpsk0_25519_ChaChaPoly_SHA256`. Lo fa il modulo `native_noise`, in MicroPython, scritto a
partire dalle specifiche (X25519, RFC 7748; ChaCha20-Poly1305, RFC 8439), senza cambiare il
firmware.

1. Crea sul PC una chiave di 32 byte casuali in base64:

    ```bash
    python3 -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"
    ```

2. Mettila in `ha_panel.json`: `"encryption_key": "…"`, e riavvia il pannello.
3. In Home Assistant un dispositivo aggiunto senza chiave la chiede (l'integrazione ESPHome mostra
   un avviso per riconfigurarlo o autenticarlo); un dispositivo nuovo si aggiunge con la chiave.

Una chiave che non è di 32 byte in base64 non fa tornare il pannello in chiaro: il pannello non
avvia il server, e la riga di stato dice perché.

L'handshake dura circa **2 s** sulla ESP32-4848S040, una volta per ogni collegamento; intanto lo
schermo non si ferma, perché il lavoro avanza a passi di 5 ms. I messaggi successivi costano poco.

**Sicurezza.** `native_noise` è crittografia scritta per questo progetto a partire dalle specifiche,
con l'aiuto di un assistente AI, e nessun altro l'ha revisionata. Non è a tempo costante: X25519
lavora sugli interi grandi di MicroPython e ChaCha20 sul proprio codice, quindi il tempo che
impiegano può dipendere dalla chiave; solo il confronto del tag è fatto a tempo costante. Cosa la
verifica: i vettori di prova di RFC 7748 e RFC 8439, fatti girare a mano nel MicroPython del
simulatore (nessun test del repository li contiene), e i test che collegano aioesphomeapi, il client
di Home Assistant, con una chiave. Protegge il traffico tra il pannello e Home Assistant da chi
ascolta sulla rete di casa; non è pensata per resistere a chi può misurare i tempi della board, né
per essere presa in un altro progetto come libreria di crittografia.

## Cosa è verificato

| | Come |
|---|---|
| Il protocollo | 23 test fanno girare `native_api` nel MicroPython del simulatore contro **aioesphomeapi**, la libreria che usa Home Assistant: informazioni del dispositivo, ogni tipo di entità, stati e comandi, stati e attributi di Home Assistant, azioni con e senza risposta, le azioni della board con i loro argomenti, anche facoltativi, gli eventi che la board manda, l'ora; messaggi tagliati in ogni punto, messaggi sconosciuti o malformati, un terzo client rifiutato, un client muto, 50 messaggi in un colpo solo elaborati in più passaggi, 100 ricollegamenti con la memoria che non cala; con una chiave, lo stesso client cifrato, un client senza chiave avvisato, un client con un'altra chiave avvisato, messaggi cifrati sbagliati, 20 ricollegamenti cifrati con la memoria che non cala. `native_noise` passa i vettori di prova di RFC 7748 e RFC 8439, controllati a mano (vedi **Sicurezza** sopra), e il suo handshake funziona con quello di aioesphomeapi. |
| Il pannello | 21 test guidano il pannello nel simulatore, con lo stesso client al posto di Home Assistant: gli stati arrivano ai widget, i tocchi diventano azioni, le entità della board seguono i comandi, le previsioni vengono chieste e mostrate, l'energia di oggi a cavallo della mezzanotte, il suono, `ha_panel.json` e l'ordine riscritto nel file, il file accanto al progetto letto nel simulatore, scene, script e automazioni avviati e accesi o spenti, quando un'automazione è partita l'ultima volta, una scheda senza niente da mostrare nascosta, una chiave nel file che cifra e una sbagliata che ferma il server, gli avvisi (l'elenco, la finestra, le risposte, l'allarme ripetuto, la chiusura a tempo, salvati sulla scheda e riletti, tolti), le ore di silenzio, un file WAV che manca, il codice QR, le azioni e l'evento degli avvisi con il client al posto di Home Assistant; ogni controllo della demo; le immagini delle schede confrontate pixel per pixel. |
| Su una board | 30 novembre 2026, la ESP32-4848S040 e il Home Assistant 2026.11.3 dell'autore: 9 luci, 9 prese, 5 stanze, il meteo con le previsioni, un misuratore a due canali, l'ordine delle schede e il suono, come l'autore li ha visti e sentiti. Dal tocco al nuovo stato da Home Assistant: circa 0,2 s (il primo 1,3 s). Il timer di 20 ms dello schermo: 24 ms in media, 64 ms al massimo. 4,4 MB di memoria libera. [Il registro](log/2026-11-30-ha-panel-esp32.md). |
| 30 minuti su una board | 1 dicembre 2026, la stessa board, con le sue entità in `ha_panel.json` sulla scheda. **WiFi spento per circa un minuto:** il pannello se n'è accorto dopo 90 s di silenzio e si è attenuato; la board è tornata sul WiFi da sola e Home Assistant si è ricollegato da solo, circa un minuto e mezzo dopo il ritorno del WiFi. **Home Assistant riavviato:** il pannello se n'è accorto subito, e Home Assistant si è ricollegato 41 s dopo. Memoria: 1,5 kB in meno dopo 30 minuti e due ricollegamenti. Il timer dello schermo: 22,7 ms in media, 38 ms al massimo, 149 ms intorno a un ricollegamento. Lo schermo si ferma al massimo 227 ms quando Home Assistant si collega (0,7 s prima della modifica che distribuisce il lavoro). Poi **cifrato**, con il Home Assistant dell'autore: un collegamento in chiaro respinto, la chiave inserita in Home Assistant, l'handshake in circa 2 s, il pannello collegato. Poi gli **avvisi** da Home Assistant: un avviso con due risposte, e l'evento della risposta ricevuto da Home Assistant; il `notify` breve. [Il registro](log/2026-12-01-ha-panel-esp32.md). |

### Ancora da provare su una board

Queste prove sono previste e **non ancora fatte**; finché mancano, consideralo un prototipo che
ha funzionato per mezz'ora, non un dispositivo provato per settimane:

- La memoria dopo un giorno, e dopo una settimana sul muro.
- L'energia di oggi su un giorno intero, passando la mezzanotte.
- I fotogrammi al secondo di LVGL con Home Assistant collegato e senza (è stato misurato il timer
  dello schermo).
- La scheda Scenari con le scene, gli script e le automazioni di un Home Assistant vero.
- `ha_panel.json` scritto nella flash con **Carica file…** sulla ESP32 vera, e lì aperto e salvato
  dal pannello **File**. Un test lo fa sulla
  board virtuale dei test (il MicroPython del simulatore dietro una porta seriale, con il
  protocollo di una board): il file sostituisce quello vecchio, gli altri file restano, la
  board non viene riavviata. Finora l'autore ha scritto il file con la scheda nel lettore del PC e
  attraverso il REPL.

Un miglioramento emerso dalle prove: quando Home Assistant si collega il pannello ridisegna tutte
le schede in una volta, da cui i 227 ms. (Impiega 90 s ad accorgersi che il WiFi non c'è più; per
un pannello a muro è stato giudicato sufficiente.)
## Limiti

- Oggi una sola board: la ESP32-4848S040. Il passo successivo è una disposizione 1024×600 per una
  board STM32H743, con Ethernet o un accessorio di rete; riusa `ha_entities` e `native_api`.
- Niente scoperta automatica: Home Assistant aggiunge la board con il suo indirizzo. Home
  Assistant non può dare la chiave alla board (come fa con i dispositivi ESPHome più recenti): la
  chiave si scrive in `ha_panel.json`.
- Fino a due potenze e due energie; le schede di luci, prese e stanze sono quante ne elenchi.
- Il giorno dell'energia segue l'ora solare di Home Assistant, quindi d'estate comincia all'1. Il
  primo giorno conta da quando la board vede il contatore per la prima volta. Anche l'ora in cui
  un'automazione è partita l'ultima volta è in ora solare: d'estate segna un'ora in meno.
- I font della board non hanno lettere accentate: i testi italiani sono scritti senza.

## Nomi e licenze

`native_api` e l'esempio sono MIT. Parlano la ESPHome native API; non sono ESPHome e non sono
"compatibili ESPHome". Le definizioni dei messaggi vengono da aioesphomeapi (MIT). I problemi visti
con questo pannello sono suoi, non di ESPHome o di Home Assistant. Le icone degli avvisi sono un
sottoinsieme di Material Design Icons di Pictogrammers, con la licenza Apache 2.0
(`examples/480x480/ha-panel/ICONS-LICENSE.txt`).

## File

| File | |
|---|---|
| `examples/480x480/ha-panel/project.json` | Il progetto: la pagina, il codice e i moduli Python. |
| `examples/480x480/ha-panel/native_api.py` | Il protocollo, anche come file, da riusare in altre app MicroPython. |
| `examples/480x480/ha-panel/native_noise.py` | La cifratura: X25519, ChaCha20-Poly1305 e l'handshake Noise, in MicroPython. |
| `examples/480x480/ha-panel/ha_icons.ttf`, `make_icons.py`, `ICONS-LICENSE.txt` | Le icone degli avvisi, lo script che le crea, la loro licenza. |
| `examples/480x480/ha-panel/README.md` | La versione breve di questa pagina. |
| `tests/test_native_api.py`, `tests/test_ha_panel.py` | I test. |
| `tools/board_sd.py`, `tools/kits/esp32-4848s040.json` | I file della board, il pannello nel suo menu. |
