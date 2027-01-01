# Board MicroPython

[English](https://copper-and-code.github.io/copper-and-code-studio/boards/)

### Prerequisiti e primo avvio

Il primo profilo è **Waveshare RP2350-Touch-LCD-4**: pannello ST7701S 480×480, UI LVGL 240×240 RGB565, touch GT911 e scala hardware 2×. Serve un firmware MicroPython con LVGL e i moduli `display_driver`, `rgbpanel` e `gt911` già installati. Copiare i file su una MicroPython generica non installa LVGL o i driver: **Dispositivo → Installa firmware…** scrive il firmware del [repository delle board](https://github.com/Copper-And-Code/copper-and-code-mcu-boards), vedi [Installare il firmware](#installare-il-firmware). Caricare un'app non modifica `boot.py`.

1. Nel selettore accanto ad **Avvia** scegli la board. Il profilo e la risoluzione 240×240 vengono applicati al progetto in un'unica operazione annullabile; posizioni, dimensioni e font dei widget si adattano alla nuova risoluzione, ogni asse per conto suo, e vengono segnalati i widget che restano fuori area. I punti del widget Line non vengono scalati.
2. Premi **Avvia** (F5): se c'è una sola porta seriale viene usata, altrimenti ti viene chiesta una volta. La scelta è una preferenza locale per ogni board e non viene salvata nel progetto; **Cambia porta…** la modifica. Il codice C si ottiene da **Progetto → Esporta codice C…** e non si può caricare su una board.
3. La connessione si apre da sola e resta aperta per console e REPL. **Disconnetti** nella barra di stato libera la porta per altri strumenti.
4. **Dispositivo → Connetti** e **Informazioni dispositivo** servono a verificare firmware, LVGL, memoria, buffer, touch e compatibilità senza avviare nulla. Il controllo importa `display_driver` e può inizializzare il display; non avviene durante la semplice enumerazione delle porte.
5. **Carica progetto** copia senza avviare; **Carica ed esegui** copia e avvia. F5 usa la voce scelta nel selettore, Shift+F5 la ferma.

Il componente **Buzzer** usa il pin della chiave `buzzer` del profilo board: GPIO1 sulla Waveshare RP2350, l'altoparlante tramite `audio.py` sulla ESP32-4848S040 e sulla JC1060P470C-I-W-Y e il DAC su PA5 tramite `audio.py` sulle STM32H7_CORE V1.0 e V1.3. Lo hanno dal firmware v0.1.14 del repository delle board in poi; **Dispositivo → Installa firmware…** e i loro kit danno la v0.1.20. Dalla v0.1.14 in poi il DAC suona, e il suono si sente con un amplificatore collegato a PA5; senza amplificatore il DAC suona lo stesso e non si sente nulla. Con un firmware precedente le chiamate non fanno nulla. In entrambi i casi l'app continua. Se il profilo non la indica, come sulla DEV190806042 e sulla FK743M5-XIH6, le chiamate non fanno nulla e l'IDE lo segnala. Un progetto il cui profilo salvato è precedente a questa chiave usa quella del profilo incluso con lo stesso id.

La scelta del selettore e il profilo board vengono salvati nel progetto (`runTarget`, `board`) e viaggiano con il file; la porta seriale no, perché dipende dal computer. **Usa come predefinito per i nuovi progetti**, nello stesso selettore, salva destinazione, board e risoluzione nelle preferenze locali; **Rimuovi predefinito** torna al comportamento iniziale.

L'applicazione viene generata in `build/board/<id-profilo>/` e trasferita in `/lms_apps/app_<hash>/`. L'hash deriva dal `projectId` salvato nel progetto, quindi progetti con lo stesso nome non si sostituiscono a vicenda; **Salva con nome** crea un nuovo id. I progetti creati prima dell'id lo ricevono al salvataggio successivo nell'IDE, e la loro vecchia cartella resta sulla board. La CLI non salva, quindi per quei file continua a usare la cartella basata sul nome. Prima del reset e del trasferimento tutti i sorgenti vengono compilati; gli errori sono ricollegati al gestore e alla riga originale e non attivano la nuova versione. Il probe verifica le versioni minime di MicroPython/LVGL, i moduli, le API, la risoluzione e il touch richiesti dal profilo del progetto. L'upload usa una directory temporanea, verifica le dimensioni dei file e conserva la versione precedente in `.previous`. Un file che la board ha già, con le stesse dimensioni e lo stesso SHA-256 nella versione attiva, viene copiato dentro la board invece di essere inviato di nuovo, così un secondo upload dopo una piccola modifica invia solo ciò che è cambiato. I font e le immagini del progetto sono file a sé (`lms_font_<hash>.bin`, `lms_image_<hash>.png`), letti da `ui.py` all'avvio, quindi viaggiano solo quando cambiano; un firmware senza `hashlib` riceve tutti i file. **Esporta codice MicroPython** li lascia dentro `ui.py`, così un'esportazione è fatta di soli sorgenti. Non cancella altre directory o file utente. Dopo un trasferimento interrotto ripeti l'upload: la directory temporanea viene ricreata e l'ultima versione attiva non viene sostituita fino alla verifica.

Il driver del firmware possiede framebuffer, touch e timer LVGL. Il codice generato non importa `lvsim`, non alloca un altro framebuffer e non crea un secondo event loop. Al termine del bootstrap l'app resta attiva grazie al timer del driver.

### STM32H7_CORE V1.3

Il profilo **STM32H7_CORE V1.3 (1024×600)** usa il pannello IPS LTDC 1024×600 RGB565, touch GT911 e scala 1×. Richiede MicroPython 1.29 o successivo, LVGL 9.5 o successivo e i moduli `display_driver`, `gt911` e `st_ltdc`. Selezionare la board nel selettore accanto ad **Avvia**: la risoluzione logica è 1024×600.

Il collegamento avviene tramite UART1 e convertitore CH340 a **115200 8N1**, normalmente `/dev/ttyUSB0` su Linux. La USB nativa non viene usata. L'IDE imposta DTR=1 e RTS=0 prima dell'apertura, attende 3 secondi per il boot e mantiene la stessa porta aperta per probe, upload, esecuzione e console. Non usare `mpremote` o un altro programma sulla stessa porta: RTS=1 tiene la scheda in reset e ogni riapertura provoca un hard reset. Il comando **Riavvia** usa il soft reset senza riaprire la porta. Le app vengono installate in `/flash/lms_apps/`; l'avvio automatico riguarda soltanto `/flash/main.py` e non modifica `display_config.py` né gli altri file utente.

### Altre board STM32, e la RP2350 a 480×480

Questi profili sono nell'IDE per le altre board del [repository delle board](https://github.com/Copper-And-Code/copper-and-code-mcu-boards). La loro firmware ha girato su ciascuna board. **La prova dell'IDE con queste board è in corso**, nel laboratorio dell'autore: finché i risultati non sono nella [pagina dello stato](status.md), considera questi profili non provati.

- **STM32H7_CORE V1.0, DEV190806042 e FK743M5-XIH6 (1024×600)**: lo stesso pannello LTDC, lo stesso touch GT911 e gli stessi moduli della V1.3 (`display_driver`, `gt911`, `st_ltdc`), raggiunte sulla USB della board (`/dev/ttyACM0` su Linux) con `mpremote`, come la ESP32 e la RP2350. Le applicazioni si installano in `/flash/lms_apps/` e l'avvio automatico scrive `/flash/main.py`.
- **STM32F769I-DISCO (800×480)**, con il display MB1166: MIPI-DSI attraverso l'LTDC, touch FT6206, codec audio; servono i moduli `display_driver`, `ft6x06`, `st_ltdc` e `audio`, e si raggiunge sulla sua USB. La sua firmware è in sviluppo e non è ancora in nessuna release del repository delle board. Un profilo con lo stesso id importato prima da quel repository diventa una personalizzazione di quello integrato.
- **Waveshare RP2350-Touch-LCD-4 con PSRAM (480×480)**: la RP2350 con una PSRAM QSPI da 8 MB saldata sull'impronta vuota U9, con scala 1×. La firmware (v0.1.8 o successiva) sceglie 480×480 all'avvio se la PSRAM c'è, altrimenti 240×240: la verifica di **Informazioni dispositivo** segnala una board la cui risoluzione non è quella del profilo.

### ESP32-4848S040

Il profilo **ESP32-4848S040 (480×480)** usa la risoluzione nativa 480×480 RGB565, touch GT911 e scala 1×. Richiede MicroPython 1.29 o successivo, LVGL 9.5 o successivo e i moduli `display_driver` e `gt911`. Il driver del display integra il supporto al pannello: il modulo separato `rgbpanel` non è richiesto. La connessione USB seriale usa `mpremote`, normalmente su `/dev/ttyUSB0`; le app vengono installate in `/lms_apps/` senza modificare `boot.py` o `main.py`.

Su questa board un'app installata si può avviare anche da un menu: la home del repository delle board ([`examples/home`](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/tree/main/examples/home)) avvia all'accensione l'app scelta nella pagina Start di Settings, Forecast finché non se ne sceglie un'altra, oppure una shell sul display, dove un tocco apre un menu delle app elencate in `home.json` (nella flash di questa board), con cartelle come Games. Ogni app ha un pulsante home che torna al menu, nascosto finché non lo si tira giù dal bordo superiore, così non copre niente dell'app. Gli esempi Settings, Forecast, Clock, FTP Server e Photo Frame di Studio sono scritti per questo menu: legge le reti WiFi, la luminosità e la lingua che Settings tiene in `cac_settings.json`. L'[esempio Settings](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/examples/480x480/settings) mostra le righe di `home.json` per loro.

### JC1060P470C-I-W-Y

Il profilo **JC1060P470C-I-W-Y (1024×600)** è per la board di Guition con un ESP32-P4, un pannello MIPI-DSI da 7" e un ESP32-C6 per Wi-Fi e Bluetooth: 1024×600 RGB565 nativi, touch GT911, scala 1×. Richiede il firmware v0.1.16 del repository delle board o successivo, e un ESP32-P4 di revisione 3 o successiva. Usa la porta USB che compare come "USB JTAG/serial debug unit", normalmente `/dev/ttyACM0` su Linux. Una delle nostre board, con un solo cavo USB, si riavviava all'accensione della retroilluminazione: con entrambe le porte USB collegate no. Home, menu e app funzionano come sulla ESP32-4848S040, e il suo [kit](https://github.com/Copper-And-Code/copper-and-code-studio/tree/main/tools/kits/jc1060p470) ha le app con una pagina 1024×600.

### Installare il firmware

**Dispositivo → Installa firmware…** scrive MicroPython con LVGL su una board. Il firmware viene dalla release v0.1.20 del [repository delle board](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.20), scaricato una volta sola e controllato con il `SHA256SUMS` di quella release, oppure da un file che scegli tu, di cui si controlla l'intestazione prima di scrivere qualsiasi cosa. La finestra chiede conferma prima di scrivere e mostra cosa stampa lo strumento.

| Board | Strumento | Come ci arriva la board |
|---|---|---|
| ESP32-4848S040, JC1060P470C-I-W-Y | esptool, incluso nell'IDE, attraverso la porta seriale | esptool riavvia da solo la board nel bootloader; se non risponde, tieni premuto BOOT, premi RESET, lascia BOOT |
| STM32H7_CORE V1.0 e V1.3, DEV190806042, FK743M5-XIH6 | dfu-util, un programma del sistema, attraverso la USB della board | **Riavvia nel bootloader** da un firmware del repository delle board acceso, oppure tieni premuto BOOT0, premi e lascia RESET, lascia BOOT0; dopo la scrittura premi RESET |
| Waveshare RP2350-Touch-LCD-4 | una copia del file `.uf2` sull'unità chiamata RP2350 | **Riavvia nel bootloader**, oppure tieni premuto BOOT e premi RESET; la board si riavvia da sola |

La STM32F769I-DISCO non ha ancora un firmware nelle release.

- **Cosa resta.** Sulla ESP32 i file sulla board restano, a meno di spuntare **Prima cancella tutta la flash**: spuntalo su una board che aveva un altro firmware, altrimenti può fermarsi all'avvio con "The filesystem appears to be corrupted". Il DFU scrive solo la flash interna dello STM32, quindi `/flash` tiene i suoi file; anche la RP2350 li tiene.
- **dfu-util** non fa parte dell'IDE: `sudo apt install dfu-util` su Debian e Ubuntu, che installa anche la regola udev; il tuo utente deve essere nel gruppo `plugdev`. Su Windows la board in modalità DFU ha bisogno del driver WinUSB, da installare con [Zadig](https://zadig.akeo.ie), e `dfu-util.exe` deve essere nel `PATH`.
- **La porta seriale.** Prima che uno strumento la apra, l'IDE chiude la propria connessione alla board.
- Le procedure vengono dal repository delle board: [DFU](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/flash-dfu.md), [ESP32-4848S040](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/esp32-4848s040.md), [JC1060P470C-I-W-Y](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/blob/main/docs/jc1060p470.md). L'installazione dall'IDE è stata provata solo sulla ESP32-4848S040, con i firmware v0.1.18 e v0.1.20, e non ancora sulle altre board: la [pagina dello stato](status.md) ha i dettagli.

### Modifica dal vivo

Mentre un'applicazione avviata dall'IDE è in esecuzione, **Dispositivo → Modifica dal vivo** invia le modifiche grafiche alla board circa mezzo secondo dopo l'ultima modifica, senza riavviare. Ricrea tutte le pagine fuori schermo, mostra la pagina aperta nel designer e poi elimina le vecchie. Lo stato dei moduli Python resta, ma quello dei widget, come un testo digitato o la posizione di uno slider, torna ai valori del progetto. Le modifiche a codice, Buzzer o Timer non vengono inviate: la barra di stato chiede di premere F5.

### Console, Stop e avvio automatico

La **Console dispositivo** mostra incrementalmente anche stampe e traceback prodotti dopo il bootstrap e accetta comandi REPL quando la sessione è pronta. Il lettore continuo viene sospeso durante i comandi che richiedono la porta, così esiste un solo proprietario della seriale. **Annulla operazione** interrompe un comando bloccato. **Interrompi** nel menu Dispositivo ferma sempre la board, anche quando è selezionato il simulatore; F5 e Shift+F5 usano invece la destinazione selezionata. Stop rimuove i moduli dell'app dalla cache e chiama `display_driver.stop()`. L'ultima immagine può restare sul display: lo scan-out continua anche quando il timer è fermo. Ogni nuova esecuzione effettua un soft reset per evitare timer e moduli obsoleti.

**Installa avvio automatico…** è un'azione separata da F5. Sostituisce `/main.py` con un launcher riconoscibile e salva un eventuale `main.py` precedente in `~/.config/copper-and-code-studio/autostart-backups/<id-board>/<app>/<transazione>/` (o sotto `XDG_CONFIG_HOME`). L'identità usa `machine.unique_id()`, non la porta USB. Ogni transazione verifica hash del launcher e backup; una modifica manuale, un manifest invalido o un backup mancante blocca il ripristino senza sovrascrivere file. **Rimuovi avvio automatico…** agisce solo sul launcher della transazione corrente e dell'app selezionata.

Se un'app in avvio automatico non risponde, usa la modalità sicura/recupero prevista dal firmware della board oppure scollega l'alimentazione, apri un altro strumento MicroPython e rimuovi soltanto il launcher `/main.py` riconoscibile. Non formattare il filesystem: i file dell'app restano in `/lms_apps/`.

### CLI

```bash
copper-and-code-studio --language it device list
copper-and-code-studio --language it device info --port /dev/ttyACM0
copper-and-code-studio device upload progetto.json --port /dev/ttyACM0
copper-and-code-studio device run progetto.json --port /dev/ttyACM0
copper-and-code-studio device stop --port /dev/ttyACM0
copper-and-code-studio device reset --port /dev/ttyACM0
copper-and-code-studio device repl --port /dev/ttyACM0
copper-and-code-studio device autostart-install progetto.json --port /dev/ttyACM0
copper-and-code-studio device autostart-remove progetto.json --port /dev/ttyACM0
```

Per un progetto senza profilo incorporato, aggiungi `--board-profile <id>`. `upload` e `run` accettano `--output <directory>`. Il progetto salva una copia portabile del profilo, quindi resta apribile anche se quel profilo non è presente nel catalogo locale.

Ctrl+C durante un comando non interattivo restituisce il codice 130. Nella REPL interattiva, Ctrl+C interrompe il programma remoto; esci dalla REPL con Ctrl+] secondo `mpremote`. Alla chiusura del comando la porta viene rilasciata. Non aprire contemporaneamente IDE, REPL e altri programmi sulla stessa porta.

### Lingua e profili

**Impostazioni → Lingua** cambia immediatamente italiano/inglese e salva la preferenza senza modificare il progetto. **Dispositivo → Gestisci profili board…** permette nuovo, modifica, duplicazione, eliminazione e ripristino. Le modifiche diventano persistenti solo con **Applica**. Modificare un profilo incluso crea una personalizzazione nella configurazione utente; eliminarlo lo nasconde. I progetti mantengono la propria copia e vengono aggiornati solo tramite **Aggiorna profilo del progetto**, con undo.

### Definizioni di board da un file

Una board che l'IDE non porta con sé si aggiunge da un file, senza cambiare l'IDE. Il file è una definizione di board `.json` con gli stessi campi dei profili in `copper_and_code_studio/boards/` (`schemaVersion` 1), al massimo 64 KiB, in UTF-8.

```json
{
  "schemaVersion": 1,
  "id": "my_board_320x240",
  "revision": 1,
  "name": "My board (320×240)",
  "adapter": "my_board",
  "firmware": {"microPython": "1.29.0", "lvgl": "9.5.0", "modules": ["lvgl", "display_driver"]},
  "physicalWidth": 320, "physicalHeight": 240, "logicalWidth": 320, "logicalHeight": 240, "scale": 1,
  "colorFormat": "RGB565",
  "fonts": [14, 16, 24],
  "orientations": [0],
  "config": {"driver": "display_driver", "buffers": "driver", "eventLoop": "driver", "appRoot": "/lms_apps", "mainPath": "/main.py"}
}
```

`adapter` dà il nome alla parte firmware della board. Un adapter per cui l'IDE non ha codice è accettato se è un identificatore (`a-z`, `0-9` e `_`, fino a 64 caratteri): la board allora deve avere i moduli di `firmware.modules` e il formato colore del profilo, e l'IDE la raggiunge con `mpremote`, come tutte le board tranne la STM32 su UART. Il firmware deve fornire `display_driver` come le board incluse.

- **Dispositivo → Gestisci profili board… → Importa…** legge il file e mostra la board come *Importato*; **Applica** la tiene. Una board con l'id di una inclusa è rifiutata; una con l'id di una board già importata la sostituisce dopo una domanda. **Esporta…** scrive la board scelta in un file che si reimporta come la stessa board. **Elimina** toglie una board importata; una inclusa viene nascosta e si può ripristinare.
- Dalla riga di comando:

  ```bash
  copper-and-code-studio board list
  copper-and-code-studio board import my_board.json            # --replace per sostituire una board importata con lo stesso id
  copper-and-code-studio board export my_board_320x240 copy.json
  copper-and-code-studio board delete my_board_320x240
  ```

- Per gli agenti, gli strumenti MCP `import_board` e `delete_board`; `list_boards` mostra le board importate con `"origin": "imported"`, e `set_board` le seleziona.

Le board importate stanno in `board-profiles.json`, nella cartella delle impostazioni (`~/.config/copper-and-code-studio/` o `XDG_CONFIG_HOME`). Un progetto tiene una sua copia della board: si apre e funziona anche dopo che la board è stata eliminata, o su un computer dove non è mai stata importata, e il pannello Output lo dice.

### Board senza LVGL

Una board con MicroPython semplice, senza LVGL e senza display, si può usare per programmi e file. Non può eseguire un progetto con pagine. Il firmware è quello del produttore della board o di [micropython.org](https://micropython.org/download/): **Installa firmware…** non lo propone.

**Dispositivo → Connetti a** elenca le board in due gruppi, **Con LVGL** e **Senza LVGL**. Scegli **Generic MicroPython board (no LVGL)**: la board vale solo per la connessione, e il progetto aperto tiene la sua. Se lì scegli una board con LVGL, diventa quella del progetto, come con il selettore accanto ad **Avvia**.

| Con una board senza LVGL | |
|---|---|
| Funzionano | Console dispositivo e REPL, Interrompi, Informazioni dispositivo, Carica file…, Esegui file sulla board…, Esegui sulla board…, la board nel pannello **File**: elenco, apertura, modifica, salvataggio |
| Non disponibili | Carica progetto, Carica ed esegui, Modifica dal vivo, Installa avvio automatico… e Rimuovi avvio automatico…; un `main.py` copiato con Carica file… parte all'accensione, e l'IDE chiede prima di sostituirne uno |
| **Avvia** (F5) | esegue ciò che mostra la scheda attiva: in **Codice**, il codice di **(Generale)**, dalla memoria della board e senza scrivere file; un file `.py`, come fa Esegui sulla board…. Il codice degli eventi e i moduli Python del progetto non vengono inviati, e il pannello Output lo dice. **Interrompi** (Shift+F5) ferma il programma |
| Esegui programma… | il programma gira nel simulatore senza schermo, vedi [Programmi senza pagine](manual.it.md#programmi-senza-pagine) |

Provata su: Raspberry Pi Pico (RP2040) con MicroPython 1.19.1, il 19 dicembre 2026. Le altre board che `mpremote` raggiunge dovrebbero funzionare e non sono state provate; la [pagina dello stato](status.md) tiene l'elenco.

Un profilo tuo si crea in **Dispositivo → Gestisci profili board…** con **Nuovo senza LVGL**, oppure si importa da un file:

```json
{
  "schemaVersion": 2,
  "kind": "plain",
  "id": "my_plain_board",
  "revision": 1,
  "name": "My board (no LVGL)",
  "adapter": "mpremote",
  "firmware": {"modules": []},
  "config": {"appRoot": "/"}
}
```

`firmware.modules` elenca i moduli che la board deve avere, e può essere vuoto. Un profilo senza LVGL non ha campi del display: uno con una dimensione o dei font è rifiutato. La versione 0.9.11 e le precedenti rifiutano questi file.

### Font

Un profilo può elencare in `fonts` le misure di Montserrat del suo firmware, per esempio `"fonts": [14, 16, 24, 32, 40]`. Un testo chiesto in una misura che la board non ha viene disegnato nella più vicina, allo stesso modo nell'anteprima del designer, nel simulatore e sulla board. Un profilo senza elenco vale 14, 16 e 24; un progetto senza board usa le cinque misure del simulatore: 14, 16, 24, 32 e 40.

A ogni caricamento l'IDE legge i font che il firmware ha davvero. Se sono diversi da quelli del profilo, il codice viene generato per i font della board e un avviso lo dice: aggiungi l'elenco al profilo per vedere lo stesso testo nell'anteprima. **Dispositivo → Informazioni dispositivo** mostra l'elenco come `fonts`.

Errori comuni:

- `device.busy`: chiudi REPL, monitor seriali o altre IDE che usano la porta.
- `device.permissions`: verifica i permessi della porta seriale e le regole della distribuzione; non copiare file come root.
- `device.absent`: ricollega la board e seleziona di nuovo la porta dopo un reset o una disconnessione USB.
- `device.timeout`: controlla che la board risponda; interrompi eventuali programmi bloccati prima di riprovare. Dopo un caricamento il messaggio dice quale file non è passato: l'app non è stata attivata.
- `device.prerequisites`: installa un firmware con i moduli richiesti oppure correggi risoluzione/touch del profilo.
- `device.resolution`: imposta il progetto sulle dimensioni logiche del profilo; per questa Waveshare 240×240, non 480×480.
- `device.transfer.incomplete`: ripeti l'upload e controlla spazio libero e collegamento USB.
- `device.autostart.not-owned`: `/main.py` non è un launcher riconoscibile dell'IDE e non viene rimosso.
