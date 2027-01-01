# Copper and Code Studio

**Copper and Code Studio** — un costruttore visuale di interfacce grafiche per MicroPython e LVGL.

In precedenza LVGL MPY Studio.

[![CI](https://github.com/Copper-And-Code/copper-and-code-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/Copper-And-Code/copper-and-code-studio/actions/workflows/ci.yml)

[English](README.md)

### [Sito del progetto](https://copper-and-code.github.io/copper-and-code-studio/) · [Prova le demo nel browser](https://copper-and-code.github.io/copper-and-code-studio/demos/) · [Apri l'IDE nel browser](https://copper-and-code.github.io/copper-and-code-studio-web/)

Il sito ha la documentazione (in inglese); le demo sono giochi e una shell fatti con Copper and Code Studio, che girano in WebAssembly senza installare nulla. L'IDE nel browser è sperimentale: vedi più sotto.

Un IDE desktop per progettare interfacce [LVGL](https://lvgl.io) 9.6 per board MicroPython: disegni le pagine, scrivi i gestori in Python, esegui l'applicazione in un simulatore che usa la vera LVGL e la carichi su una board. Un agente AI può fare lo stesso attraverso un server MCP.

[![L'IDE che costruisce un monitor industriale: widget trascinati sulla pagina, una proprietà cambiata, un gestore scritto, poi l'app toccata nel simulatore](https://copper-and-code.github.io/copper-and-code-studio/media/showreel/eim-01-short.gif)](https://copper-and-code.github.io/copper-and-code-studio/videos/)

Una riproduzione automatica dell'IDE vero, accelerata: [altri video](https://copper-and-code.github.io/copper-and-code-studio/videos/).

> **In evidenza: [un pannello a muro per Home Assistant](docs/ha-panel.it.md).**
> <img src="docs/images/ha-panel-notice.png" width="200" align="right" alt="Un avviso di HA Panel sullo schermo, con due risposte">
> Uno schermo touch da 4 pollici con ESP32 che Home Assistant aggiunge come un qualsiasi dispositivo
> ESPHome: luci, prese, stanze, meteo, energia, scene e automazioni in schede, avvisi con risposte che tornano alle tue
> automazioni, suoni e collegamento cifrato. MicroPython che parla la ESPHome native API, costruito
> da un agente AI attraverso il server MCP, provato su una board con un Home Assistant vero: un
> prototipo che funziona.
>
> [Guida](https://copper-and-code.github.io/copper-and-code-studio/it/ha-panel/) · [Guarda il video](https://copper-and-code.github.io/copper-and-code-studio/videos/#ha-panel) · [Provalo nel browser](https://copper-and-code.github.io/copper-and-code-studio/demos/ha-panel/) · [English](https://copper-and-code.github.io/copper-and-code-studio/ha-panel/) · [Deutsch](https://copper-and-code.github.io/copper-and-code-studio/ha-panel-de/)

> **Stato: 0.10.2 ([scarica](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest)).** I test automatici sono molti e le prove fatte da persone sono poche: molto è stato scritto e verificato dalle macchine, e poco è stato usato davvero. [Cosa è verificato, e come](docs/status.md) lo dice area per area.

## Se stai valutando questo progetto

Queste pagine sono in inglese.

| | |
|---|---|
| [Lo stack](docs/stack.md) | Dai registri del controller del display allo strumento chiamato da un agente: sette livelli, i repository che li contengono, e da dove cominciare a leggere. |
| [Come è stato costruito](docs/how-it-was-built.md) | Un ingegnere che dirige agenti AI: chi ha fatto cosa, il metodo, e perché la storia comincia dalla 0.5.0. |
| [Cosa è verificato](docs/status.md) | Ogni area rispetto a test, collaudo automatico e board vere; difetti noti; cosa manca. |
| [Caso d'uso](docs/case-study-eim-01.md) | Un monitor industriale di 5 pagine e 256 widget, costruito da un agente AI a partire da un prompt attraverso il server MCP, con i suoi limiti dichiarati. |
| [Pannello per Home Assistant](docs/ha-panel.it.md) | Un pannello a muro che Home Assistant aggiunge come dispositivo: MicroPython che parla la ESPHome native API, costruito da un agente AI attraverso il server MCP, provato su una board. Anche in [inglese](docs/ha-panel.md) e [tedesco](docs/ha-panel-de.md). |
| [Decisioni](docs/decisions.md) | Il registro datato di cosa è stato scelto e perché. |

## Cosa fa

- **Un solo motore ovunque.** Board, simulatore, eseguibili per Linux e Windows e versione per il browser eseguono lo stesso MicroPython e lo stesso LVGL, compilati dagli stessi sorgenti e non emulati: ogni correzione e ogni miglioramento dei due progetti arriva a tutti insieme ([perché](docs/stack.md#one-engine-four-places-it-runs)).
- **Disegno.** Un designer con trascinamento che mostra la pagina come la disegna LVGL, alla risoluzione della board, con annulla, allineamenti e un cambio di risoluzione che adatta il layout.
- **Codice.** Gestori e moduli in Python, con completamento, azioni in chiaro che inseriscono la chiamata LVGL esatta, ed errori che portano al gestore e alla riga, anche quando avvengono sulla board.
- **Esecuzione.** Un simulatore con touch, tastiera e suono; caricamento sulla board in bytecode; modifiche grafiche mostrate sulla board in esecuzione poco dopo averle fatte.
- **Board.** Board ESP32-S3, RP2350 e STM32H743 con pannelli RGB, e una ESP32-P4 con pannello MIPI-DSI, con il firmware costruito in [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards); le board Linux hanno il loro in [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards). Le [board senza LVGL](docs/boards.it.md#board-senza-lvgl) eseguono programmi, non pagine: provate su una Raspberry Pi Pico.
- **Blocchi hardware.** Componenti come Uscita digitale e Ingresso digitale, descritti da una cartella di dati e codice MicroPython che [chiunque può scrivere](docs/blocks.md).
- **Risorse.** Immagini e font TrueType conservati nel progetto e convertiti per LVGL dall'IDE, kerning compreso, senza strumenti esterni.
- **Distribuzione.** Eseguibili a file unico per Linux e Windows, una versione che gira nel browser in WebAssembly, e sorgenti C portabili.
- **Tutto l'IDE nel browser** (in lavorazione, sperimentale ma già usabile): [aprilo](https://copper-and-code.github.io/copper-and-code-studio-web/), senza installare niente. È sviluppato in [un repository a parte](https://github.com/Copper-And-Code/copper-and-code-studio-web) che riusa il nucleo di questo tramite Pyodide.
- **Più di un'anteprima sul PC.** Nel simulatore e negli eseguibili MicroPython è un programma del sistema operativo: un'applicazione LVGL può lanciare comandi, leggere e scrivere qualsiasi file, aprire socket, avviare thread e chiamare librerie C con `ffi`. Un chiosco, un banco di collaudo o una dashboard su un PC Linux, nello stesso MicroPython della board ([come](docs/pc-programs.md)).
- **Agenti.** Un [server MCP](docs/mcp.md) con 57 strumenti: un agente disegna, renderizza, simula e carica, e scrive programmi per board senza LVGL. [Da un prompt a un'app](docs/mcp-demo.md) è una sessione registrata.
- **Verifica.** Test visivi di un progetto su un orologio simulato, e un [collaudo automatico](docs/manual.it.md#collaudo-automatico) in cui l'IDE si usa da solo con mouse e tastiera.

![L'IDE con un monitor industriale in esecuzione nel simulatore, e il pannello Files](docs/images/ide-simulator.png)

## Provalo

L'AppImage della [release](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest) richiede glibc 2.38 o successiva: Ubuntu 24.04, Debian 13, Fedora 39, Linux Mint 22 o più recenti.

Linux, dai sorgenti, con Python 3.12 o successivo:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

Poi **File → Apri** e `examples/1024x600/eim-01/project.json`, e F5. La lingua si cambia da **Impostazioni → Lingua**. Requisiti, Windows, pacchetti e suite di test sono in [Building, testing and packaging](docs/development.md).

Per vedere l'IDE usarsi da solo, con il rapporto di ogni passo:

```bash
.venv/bin/copper-and-code-studio selftest --show
```

## Documentazione

- [Manuale utente](docs/manual.it.md), [board](docs/boards.it.md), [pubblicare un gioco sul web](docs/publish-web.it.md)
- [Server MCP](docs/mcp.md), [scrivere un blocco](docs/blocks.md)
- [Compilazione e test](docs/development.md), [costruire i pacchetti](docs/packaging.md), [changelog](CHANGELOG.md)

## Copper and Code

Questo IDE è uno dei progetti di Copper and Code: [la pagina di presentazione](https://copper-and-code.github.io/copper-and-code/) li racconta tutti.

| Repository | Cos'è |
|---|---|
| [copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards) | Firmware MicroPython + LVGL per board ESP32-S3, ESP32-P4, RP2350 e STM32 |
| [copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards) | Lo stesso per board Linux |
| [copper-and-code-studio](https://github.com/Copper-And-Code/copper-and-code-studio) | Questo repository: il costruttore visuale di interfacce, con simulatore e server MCP |
| [copper-and-code-studio-web](https://github.com/Copper-And-Code/copper-and-code-studio-web) | Il costruttore di interfacce nel browser |
| [velxio](https://github.com/Copper-And-Code/velxio) | Un fork di [Velxio](https://github.com/davidmonterocrespo24/velxio) che esegue il firmware delle board su chip emulati |

## Limiti

Linux e Windows x86-64, e macOS in via sperimentale. Il codice utente è Python: il C viene esportato come sorgenti, non caricato. Su Windows l'autore ha avviato il pacchetto della 0.10.2 su Windows 11, in una macchina virtuale: un esempio nel simulatore, con il suono, ed esportato in un solo file. L'ultimo usato lì con una board è quello della 0.9.10, e poco altro è stato provato. I due blocchi hardware hanno girato su una sola board. L'elenco completo è nella [pagina dello stato](docs/status.md).

macOS è sperimentale: non c'è un pacchetto, Studio si compila dai sorgenti ([come](docs/development.md#on-a-mac)). Supera i suoi test sui Mac di GitHub con chip Apple, macOS 15 e 27, e nessuno l'ha ancora provato su un Mac vero. Se lo fai, [raccontaci com'è andata](https://github.com/Copper-And-Code/copper-and-code-studio/issues), nel bene e nel male.

## Licenza

L'IDE è distribuito con licenza GPL-3.0-or-later. Il codice generato per i tuoi progetti e i componenti che l'IDE vi include sono sotto MIT, quindi i tuoi prodotti non diventano GPL. Vedi [LICENSING.md](LICENSING.md).

Built on [omnipython-lvgl](https://github.com/PyDevices/omnipython-lvgl) di PyDevices (contributi: [#6](https://github.com/PyDevices/omnipython-lvgl/pull/6), [#58](https://github.com/PyDevices/omnipython-lvgl/pull/58), [#60](https://github.com/PyDevices/omnipython-lvgl/pull/60)).

Copper and Code Studio è un progetto personale. L'autore lavora in STMicroelectronics, che produce i chip di alcune delle schede supportate; il progetto non fa parte di quel lavoro e usa solo documentazione pubblica. Non è sponsorizzato né approvato da ST o da altri produttori delle schede e dei chip nominati qui; i loro nomi servono solo a identificare l'hardware.

Non è affiliato a MicroPython, LVGL o PyDevices né approvato da loro; i loro nomi appartengono ai rispettivi titolari.
