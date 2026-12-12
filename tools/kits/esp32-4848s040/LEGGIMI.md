# Il kit della ESP32-4848S040

Tutto quello che serve alla ESP32-4848S040 (uno schermo touch da 4" 480×480 con un ESP32-S3) per
fare da stazione meteo, orologio, cornice per le foto e qualche gioco, senza PC una volta
preparata. Fatto con [Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio);
il firmware viene da [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In inglese: [README.md](README.md). Come si usa la board una volta preparata: [GUIDA.md](GUIDA.md).

| Cartella | Cos'è | Dove va |
|---|---|---|
| `firmware/` | MicroPython 1.29 con LVGL 9.6 per questa board | nella flash della board, con `esptool` |
| `flash/` | tutto il resto: `main.py`, `boot.py` e `cac_settings.py`, la home e il suo menu, le app, i giochi, la shell | nella flash della board, con `mpremote` |
| `sd/` | una cartella `photos` vuota | una scheda microSD, FAT32: solo per le foto, e solo se la vuoi |
| `licenses/` | le licenze del firmware e dei file, con un `README.md` che dice a quale parte va ciascuna | tienila con il kit quando lo passi ad altri |

Serve un computer con Python 3 e un cavo USB-C che porti i dati. La board si vede come porta
seriale: `/dev/ttyUSB0` su Linux, `COM3` o simile su Windows (Gestione dispositivi, "Porte"),
`/dev/cu.usbserial-…` su Mac. Qui sotto è `PORTA`.

## 1. Il firmware

Una volta per ogni board. Cancella tutto quello che c'è nella flash, anche le reti WiFi salvate.

```bash
pip install esptool
esptool.py --chip esp32s3 -p PORTA erase_flash
esptool.py --chip esp32s3 -p PORTA -b 460800 write_flash 0x0 firmware/ESP32_4848S040-v0.1.14.bin
```

(Con un esptool recente il comando è `esptool` e i sottocomandi `erase-flash` e `write-flash`.)
Senza Python, [ESP Tool](https://espressif.github.io/esptool-js/) di Espressif fa lo stesso da
Chrome o Edge: Connect, Erase Flash, poi il file all'indirizzo `0x0`.

## 2. I file della flash

Tutto il contenuto di `flash/`, cartelle comprese, nella cartella principale della flash
(qualche minuto):

```bash
pip install mpremote
cd flash
mpremote connect PORTA cp -r main.py boot.py cac_settings.py home.json apps bin lib :
mpremote connect PORTA reset
```

Si può fare anche con [Thonny](https://thonny.org/): interprete "MicroPython (ESP32)" su quella
porta, poi il contenuto di `flash/` con **Upload to /**.

## 3. La scheda SD, per le foto

Non serve: senza scheda le foto della Cornice vanno nella flash, che ne tiene una ventina. Con
una microSD fino a 32 GB, formattata FAT32, con una cartella `photos` in cima, vanno sulla
scheda. Inseriscila con la board staccata.

## 4. L'accensione

Collega la board: parte il Meteo. Poi, sulla board, l'app Impostazioni (dito giù dal bordo in
alto, casetta, Settings): **WiFi** per la rete, **Schermo** per la lingua, inglese o italiano,
**Avvio** per l'app che parte all'accensione. Vedi [GUIDA.md](GUIDA.md).

## Aggiornare

Con un kit più nuovo: copia di nuovo il contenuto del suo `flash/`, come al punto 2. Foto e
impostazioni restano: le foto stanno in `photos/`, che il kit non riempie, e le impostazioni in
file che il kit non ha. Il firmware va riscritto solo quando le note della release lo dicono.

Chi ha i repository può fare lo stesso con `tools/board_sd.py` di Copper and Code Studio, che
scrive solo quello che è cambiato: dalla porta seriale (`--port`), o via WiFi con l'app Server
FTP aperta sulla board (`--ftp`).
