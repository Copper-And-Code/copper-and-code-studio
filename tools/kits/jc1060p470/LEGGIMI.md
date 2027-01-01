# Il kit della JC1060P470C-I-W-Y

Tutto quello che serve alla JC1060P470C-I-W-Y di Guition (uno schermo touch da 7" 1024×600 con un
ESP32-P4, WiFi e Bluetooth tramite un ESP32-C6, un connettore per l'altoparlante) per fare da
stazione meteo, orologio, cornice per le foto e qualche gioco, senza PC una volta preparata.
Fatto con [Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio);
il firmware viene da [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In inglese: [README.md](README.md).

Il kit è stato messo su una board partendo da zero, come dice questa guida, il 16 dicembre 2026, e
aggiornato con il firmware v0.1.16 il 19 dicembre 2026. Il firmware di adesso, v0.1.20, è stato
provato da solo su questa board il 29 dicembre 2026; il kit con questo firmware non è stato messo su
una board.

| Cartella | Cos'è | Dove va |
|---|---|---|
| `firmware/` | MicroPython 1.29 con LVGL 9.6 per questa board | nella flash della board, con `esptool` |
| `flash/` | tutto il resto: `main.py`, `boot.py` e `cac_settings.py`, la home e il suo menu, le app, i giochi, la shell | nella flash della board, con `mpremote` |
| `sd/` | una cartella `photos` vuota | una scheda microSD, FAT32: solo per le foto, e solo se la vuoi |
| `licenses/` | le licenze del firmware e dei file, con un `README.md` che dice a quale parte va ciascuna | tienila con il kit quando lo passi ad altri |

Serve un computer con Python 3 e un cavo USB-C che porti i dati, nella porta USB della board che
si presenta come "USB JTAG/serial debug unit" (Espressif, `303a:1001`): `/dev/ttyACM0` su Linux,
`COM3` o simile su Windows (Gestione dispositivi, "Porte"), `/dev/cu.usbmodem…` su Mac. Qui
sotto è `PORTA`. Se la board si riavvia quando si accende lo
schermo, collega anche l'altra porta USB: con un cavo solo una delle nostre lo faceva, con due no.

Il firmware è per le board con un ESP32-P4 di revisione 3 o successiva, quelle con il pannello
che il produttore chiama "New Panel". esptool stampa la revisione quando si collega (`Chip is
ESP32-P4 (revision v3.2)`); su una più vecchia esptool rifiuta il file.

## 1. Il firmware

Una volta per ogni board. Cancella tutto quello che c'è nella flash, anche la demo del
produttore: per tenerla, copiala prima (16 MB, qualche minuto).

```bash
pip install esptool
esptool.py --chip esp32p4 -p PORTA read_flash 0 0x1000000 factory.bin      # solo per tenere la demo
esptool.py --chip esp32p4 -p PORTA erase_flash
esptool.py --chip esp32p4 -p PORTA -b 921600 write_flash 0x2000 firmware/JC1060P470-v0.1.20.bin
```

L'indirizzo è `0x2000`, non `0x0`: sull'ESP32-P4 il file comincia lì. (Con un esptool recente il
comando è `esptool` e i sottocomandi `read-flash`, `erase-flash` e `write-flash`.) Senza Python,
[ESP Tool](https://espressif.github.io/esptool-js/) di Espressif fa lo stesso da Chrome o Edge:
Connect, Erase Flash, poi il file all'indirizzo `0x2000`.

Se la board non compare sulla porta USB, o esptool non riesce a collegarsi: tieni premuto BOOT,
premi e rilascia RESET, rilascia BOOT. Il chip allora aspetta esptool e la porta c'è. È anche il
modo per recuperare una board il cui firmware non parte all'accensione: un firmware per un
ESP32-P4 v3.2 compilato con ESP-IDF precedente alla 5.5.3 parte dopo un reset dalla USB ma non
all'accensione, e la board non compare sulla USB. Il firmware del kit è compilato con ESP-IDF 5.5.5.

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

Non serve: senza scheda le foto della Cornice vanno nella flash. Con una microSD fino a 32 GB,
formattata FAT32, con una cartella `photos` in cima, vanno sulla scheda. Inseriscila con la
board staccata.

## 4. L'accensione

Collega la board: parte il Meteo. Poi, sulla board, l'app Impostazioni (dito giù dal bordo in
alto, casetta, Settings): **WiFi** per la rete, **Schermo** per la lingua, inglese o italiano,
**Avvio** per l'app che parte all'accensione. Sono le stesse app della ESP32-4848S040: la sua
[GUIDA.md](../esp32-4848s040/GUIDA.md) spiega come si usano.

## Aggiornare

Con un kit più nuovo: copia di nuovo il contenuto del suo `flash/`, come al punto 2. Foto e
impostazioni restano: le foto stanno in `photos/`, che il kit non riempie, e le impostazioni in
file che il kit non ha. Il firmware va riscritto solo quando le note della release lo dicono.

Chi ha i repository può fare lo stesso con `tools/board_sd.py --plan jc1060p470` di Copper and
Code Studio, che scrive solo quello che è cambiato: dalla porta seriale (`--port`), o via WiFi
con l'app Server FTP aperta sulla board (`--ftp`).
