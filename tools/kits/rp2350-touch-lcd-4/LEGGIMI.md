# Il kit della Waveshare RP2350-Touch-LCD-4

**Una bozza, solo per provare: per una board con una PSRAM aggiunta.** Tutto quello che serve
alla Waveshare RP2350-Touch-LCD-4 (uno schermo touch da 4" a 480×480 con un RP2350) per mostrare
la home di [Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio) e
le sue app; il firmware viene da [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In inglese: [README.md](README.md).

La board come la vende Waveshare non ha PSRAM: il suo posto, U9, è vuoto. Queste app hanno
bisogno di una PSRAM da 8 MB (APS6404L) saldata su U9: con quella il firmware la trova
all'accensione e disegna a 480×480. Senza, il firmware disegna a 240×240 e le app di questo kit
non ci stanno.

La board non ha Wi-Fi né Bluetooth: Meteo, Pannello HA, Server FTP e le foto mandate dal
telefono partono, ma non raggiungono niente. Orologio, EIM-01, la Cornice con le foto nella
flash e i giochi funzionano. Il firmware non usa la scheda SD della board: è tutto nella flash.

| Cartella | Cos'è | Dove va |
|---|---|---|
| `firmware/` | MicroPython 1.29 con LVGL 9.6 per questa board | la flash della board, come un disco |
| `flash/` | tutto il resto: `main.py`, `boot.py` e `cac_settings.py`, la home e il suo menu, le app, i giochi, la shell | la flash della board, con `mpremote` |
| `licenses/` | le licenze del firmware e dei file, con un `README.md` che dice quale è di cosa | da tenere con il kit quando lo passi a qualcuno |

Serve un computer con Python 3 e un cavo USB-C che porti i dati. La board si presenta come una
porta seriale: `/dev/ttyACM0` su Linux, `COM3` o simile su Windows (Gestione dispositivi,
"Porte"), `/dev/cu.usbmodem…` su Mac. Qui sotto è `PORTA`.

## 1. Il firmware

Una volta per ogni board. Tieni premuto il tasto BOOT della board mentre la colleghi: compare
come un disco di nome `RP2350`. Copiaci `firmware/WAVESHARE_RP2350_TOUCH_LCD_4-v0.1.14.uf2`: la
board si riavvia da sola con il firmware nuovo. I file già nella flash restano.

## 2. I file della flash

Tutto il contenuto di `flash/`, cartelle comprese, in cima alla flash (qualche minuto):

```bash
pip install mpremote
cd flash
mpremote connect PORTA cp -r main.py boot.py cac_settings.py home.json apps bin lib :
mpremote connect PORTA reset
```

Lo fa anche [Thonny](https://thonny.org/): interprete "MicroPython (Raspberry Pi Pico)" su
quella porta, poi il contenuto di `flash/` con **Upload to /**.

## 3. L'accensione

Collega la board: compare la shell, sul display. Un tocco apre il menu delle app; in un'app,
trascinando giù dal bordo in alto dello schermo compare la casetta, che torna al menu. L'app
Impostazioni: **Schermo** per la lingua, inglese o italiano, **Avvio** per un'app che parta
all'accensione al posto della shell.

## Aggiornare

Un kit più nuovo: copia di nuovo il contenuto della sua `flash/`, come al punto 2. Foto e
impostazioni restano: le foto sono in `photos/`, che il kit non riempie, e le impostazioni in
file che il kit non ha. Il firmware va riscritto solo quando lo dicono le note della release.

Chi ha i repository può fare lo stesso con `tools/board_sd.py` di Copper and Code Studio, che
scrive solo quello che è cambiato attraverso la porta seriale:
`tools/board_sd.py --plan rp2350-touch-lcd-4 --boards <il repository delle board> --port PORTA`.
