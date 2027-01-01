# Il kit della STM32H7_CORE V1.0 e V1.3

**Una bozza, solo per provare, provata su una board solo in parte:** la sua scheda SD su una versione 1.3 e su una versione 1.0, non installata da zero come spiegato qui sotto. Il menu ha Impostazioni, con
una pagina per il Bluetooth, Meteo, Orologio, EIM-01, Server FTP, Cornice, Pannello HA e alcuni giochi: le altre app di Copper and Code Studio non
hanno ancora una pagina per questo schermo. Sulla versione 1.3 con un companion Copper and Code
Link, una tastiera e un gamepad Bluetooth funzionano accanto al touch: le frecce o la croce
spostano il focus, Invio o A premono, Esc o B tornano indietro, F12 o il tasto Home del gamepad
portano al menu. Serve il firmware V13LINK, sperimentale, che non è in questo kit:
è nella [release v0.1.20](https://github.com/Copper-And-Code/copper-and-code-mcu-boards/releases/tag/v0.1.20) del repository delle board.

Tutto quello che serve a una board STM32H7_CORE (una STM32H743 con uno schermo touch da 7"
1024×600, versione 1.0 o 1.3), in un solo zip. Fatto con
[Copper and Code Studio](https://github.com/Copper-And-Code/copper-and-code-studio); il
firmware viene da [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards).
In inglese: [README.md](README.md).

| Cartella | Cos'è | Dove va |
|---|---|---|
| `firmware/` | MicroPython 1.29 con LVGL 9.6: `-V10-` per la versione 1.0, `-V13-` per la versione 1.3 | la flash della board, con `dfu-util` |
| `flash/` | gli stessi `main.py` e `boot.py` della scheda, `cac_settings.py` e la shell: per una board senza scheda | `/flash` sulla board, con `mpremote` |
| `sd/` | `main.py` e `boot.py`, la home e il suo menu, i giochi | una scheda microSD, FAT32 |
| `licenses/` | le licenze del firmware e dei file, con un `README.md` che dice a quale parte va ciascuna | tienila con il kit quando lo passi ad altri |

Con una scheda inserita, la board avvia `boot.py` e `main.py` dalla scheda, non da `/flash`:
per questo li ha anche la scheda.

## 1. Il firmware

Con un cavo USB per i dati sulla porta USB della board stessa, e la board in modalità DFU:
tieni premuto BOOT0, premi e rilascia RESET, rilascia BOOT0. Poi, con il file della tua
versione:

```bash
dfu-util --alt 0 -D firmware/STM32H7_CORE-V10-v0.1.20.dfu    # versione 1.0
dfu-util --alt 0 -D firmware/STM32H7_CORE-V13-v0.1.20.dfu    # versione 1.3
```

Premi RESET quando ha finito. Copper and Code Studio fa lo stesso con **Dispositivo →
Installa firmware…**.

## 2. I file della flash

Qui sotto `PORTA` è la porta seriale della USB della board stessa: `/dev/ttyACM0` su Linux,
`COM3` o simile su Windows. `mpremote` non funziona attraverso un adattatore USB-seriale sulla UART
che resetta la board con le sue linee DTR e RTS: usa la USB della board.

```bash
pip install mpremote
cd flash
mpremote connect PORTA cp main.py boot.py cac_settings.py shell.py ansiterm.py ansifont.py OFL.txt :/flash/
mpremote connect PORTA reset
```

## 3. La scheda SD

Una scheda microSD fino a 32 GB, formattata FAT32. Copia **il contenuto** di `sd/` nella radice
della scheda, non la cartella. Inseriscila nella board con la board spenta.

Per aggiornare la scheda più avanti senza toglierla: apri **Server FTP** sulla board, imposta
*The clients see* su *Flash and SD card* e, da un PC sulla stessa rete WiFi, con il repository di
Copper and Code Studio e una copia del repository delle board:

```bash
python tools/board_sd.py --plan stm32h7-core --boards COPIA-DEL-REPOSITORY-DELLE-BOARD --ftp INDIRIZZO-SULLO-SCHERMO
```

Chiede la password mostrata sullo schermo e scrive solo ciò che è nuovo o cambiato.
