# Copper and Code Studio

**Copper and Code Studio** — un costruttore visuale di interfacce grafiche per MicroPython e LVGL. Prima si chiamava LVGL MPY Studio.

Copper and Code Studio è un IDE desktop per costruire interfacce grafiche con LVGL 9.6 e MicroPython. Disegni le pagine in modo visuale, scrivi in Python i gestori degli eventi e provi l'applicazione in un simulatore che usa la vera libreria LVGL.

<div class="home-feature" markdown>
<div class="home-feature-text" markdown>

## Un pannello a muro per Home Assistant

**HA Panel** trasforma uno schermo touch ESP32 da 4 pollici in un dispositivo che Home Assistant
aggiunge come qualsiasi dispositivo ESPHome: luci, prese, stanze, meteo, energia, scene e automazioni in schede,
avvisi con risposte che tornano alle tue automazioni, suoni e una connessione cifrata. È
MicroPython che parla la ESPHome native API, ed è stato costruito da un agente AI attraverso il
server MCP di Studio.

Provato su una board con un vero Home Assistant, anche con il WiFi caduto e un riavvio: un
prototipo funzionante, con scritto ciò che resta da provare.

[Leggi la guida](ha-panel.md){ .md-button .md-button--primary }
[Provalo nel browser](../demos/ha-panel/){ .md-button }

Anche in [Deutsch](ha-panel-de.md)

</div>
<div class="home-feature-image" markdown>

![Un avviso di HA Panel sopra lo schermo, con due risposte](images/ha-panel-notice.png)

</div>
</div>

Lo stesso progetto si può caricare su una board supportata, esportare come sorgenti C portabili, compilare come applicazione autonoma o pubblicare nel browser con WebAssembly. Gli agenti AI possono fare tutto il lavoro attraverso il server MCP.

Sul PC lo stesso MicroPython è un programma del sistema operativo: un'applicazione può eseguire comandi, leggere e scrivere file, aprire socket e chiamare librerie C. Vedi [File, comandi e rete sul PC](pc-programs.md).

**Tutto l'IDE nel browser** è un lavoro in corso, sperimentale ma già usabile: [aprilo](https://copper-and-code.github.io/copper-and-code-studio-web/), non c'è nulla da installare. È costruito in [un repository a parte](https://github.com/Copper-And-Code/copper-and-code-studio-web) che riusa il nucleo di questo.

![L'IDE con un monitor industriale in esecuzione nel simulatore, e il pannello File](images/ide-simulator.png)

> **Stato: 0.10.0 ([scarica](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest)).** I test automatici sono molti e le prove di persone poche: molto è stato scritto e controllato da macchine, poco è stato usato da persone. [Cosa è verificato, e come](status.md) descrive ogni area (in inglese).

<div class="home-grid" markdown>
<div class="home-card" markdown>

## Documentazione

Installa l'IDE, crea il primo progetto e impara a pubblicarlo.

[Per iniziare](getting-started.md){ .md-button .md-button--primary }
[Manuale utente](manual.md){ .md-button }

</div>
<div class="home-card" markdown>

## Demo nel browser

Prova applicazioni e giochi costruiti con Copper and Code Studio, che girano su un runtime WebAssembly condiviso.

[Apri la galleria](demos.md){ .md-button .md-button--primary }
[Guarda i video](videos.md){ .md-button }

</div>
<div class="home-card" markdown>

## Valutare il progetto

Esamina l'architettura, il metodo di sviluppo, le decisioni registrate e i limiti attuali delle verifiche. Queste pagine sono in inglese.

[Lo stack](stack.md){ .md-button .md-button--primary }
[Cosa è verificato](status.md){ .md-button }

</div>
</div>
