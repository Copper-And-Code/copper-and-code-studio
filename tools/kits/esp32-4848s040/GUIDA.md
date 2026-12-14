# Il tuo schermo intelligente

Uno schermo touch da 4 pollici con dentro un piccolo computer: fa da stazione meteo, da orologio,
da cornice per le foto e ha qualche gioco. Funziona da solo, senza PC.

## 1. Accenderlo

Collegalo con il cavo USB-C a un alimentatore da telefono (5 V, almeno 1 A). Non ha un tasto di
accensione: parte appena riceve corrente, e si spegne staccandolo.

All'accensione compare per due secondi il nome dell'app che sta per partire (all'inizio il
Meteo, in inglese Forecast), poi l'app.

## 2. Tornare al menu

Da qualsiasi app: **trascina il dito dal bordo in alto verso il basso**. In alto al centro compare
una **casetta**: toccala e dopo qualche secondo si apre il menu delle app.

Nel menu c'è anche il tasto **Shell**: apre uno schermo nero con del testo, per chi vuole scrivere
comandi. Non serve: se ci finisci per sbaglio, tocca lo schermo e torni al menu.

## 3. La prima volta: lingua e WiFi

All'inizio lo schermo parla inglese. Apri **Settings** (in italiano **Impostazioni**). La prima
pagina dice com'è impostato adesso: il WiFi, la lingua e l'app che parte all'accensione. In alto
a destra ci sono tre tasti: **WiFi**, **Start** (Avvio) e **Display** (Schermo).

- **Lingua.** Tocca **Display**, poi scegli **Italiano** in **Language**. Le app prendono la
  lingua quando partono: torna al menu e riapri l'app.
- **WiFi.** Tocca **WiFi**, poi **Aggiungi** e **Cerca**. Tocca il nome della tua rete, scrivi la
  password con la tastiera e tocca **Salva**. Aspetta qualche secondo: deve comparire
  "Connesso a ...". Con **Indietro** torni alla prima pagina, che ora dice che il WiFi è connesso.

  Lo schermo usa solo il WiFi a **2,4 GHz**. Se il tuo modem ha due reti con nomi simili (per
  esempio una con "5G" nel nome), scegli quella senza "5G".

- **App all'accensione.** Tocca **Avvio** e scegli l'app che deve partire da sola quando lo
  accendi: Meteo, Orologio, Cornice... oppure **Shell**: all'accensione compare la shell, e un
  tocco apre il menu.

## 4. Meteo

Mostra il tempo di adesso e dei prossimi cinque giorni per fino a cinque località.

- **Cambiare località:** tocca **SET** in alto a destra. Tocca uno dei tasti da **1** a **5**,
  scrivi il nome del paese, tocca **Cerca** e poi il risultato giusto nell'elenco. Poi **Avanti**,
  **Avanti** e **Salva**.
- **Passare da una località all'altra:** scorri il dito a sinistra o a destra sullo schermo
  (uno scorrimento, non un tocco).
- Nella seconda pagina di SET scegli colori e unità; nella terza la luminosità di notte.

## 5. Orologio

Un orologio a lancette con la data. L'ora arriva da internet, quindi serve il WiFi. Di notte
diventa rosso scuro e meno luminoso, negli stessi orari impostati nel Meteo.

## 6. Cornice per le foto

Mostra le foto una dopo l'altra. Scorri a sinistra o a destra per cambiare foto; un tocco mostra
l'ora e il tasto **Opzioni**.

**Mettere le foto dal telefono:**

1. Tocca lo schermo, poi **Opzioni**, poi **Aggiungi foto**.
2. Compare un codice QR: inquadralo con la fotocamera del telefono (il telefono deve essere sulla
   **stessa rete WiFi**). Se non legge il codice, scrivi nel browser l'indirizzo che vedi sotto e
   il PIN.
3. Nella pagina che si apre tocca **Scegli le foto** e prendile dalla galleria. Il telefono le
   prepara e le manda da solo: qualche secondo per foto.
4. Quando hai finito tocca **Fine** sullo schermo.

Dalla stessa pagina puoi anche eliminare le foto. Tieni la pagina aperta finché le foto non sono
tutte "nella cornice".

In **Opzioni** scegli anche ogni quanto cambiare foto e gli orari in cui lo schermo si spegne di
notte (un tocco lo riaccende per un minuto).

## 7. Giochi

Nella cartella **Giochi** del menu: Snake, Bricks, Paddles, Repeat, Tris, Block Drop, Star Guard,
Cruciverba, Frog, Orbit, Sandwich Tower e Quindici. Per uscire da un gioco: dito giù dal bordo in
alto e casetta.

## 8. Le altre app

- **EIM-01**: il pannello di controllo di una macchina industriale, per dimostrazione: i valori
  sono inventati. I tasti in basso aprono le sue pagine.
- **Server FTP**: per chi vuole copiare file tra un computer e lo schermo. Mostra un indirizzo,
  un utente e una password da scrivere in un programma come FileZilla, sulla stessa rete WiFi.
- **Pannello HA**: per chi ha Home Assistant: luci, prese, stanze, meteo ed energia della casa
  sullo schermo. Prima Home Assistant deve aggiungere lo schermo (ESPHome, con l'indirizzo che lo
  schermo mostra), e qualcuno deve scegliere quali luci e prese mostrare.

## Se qualcosa non va

- **Si è bloccato:** stacca e riattacca il cavo.
- **Un'app all'accensione non funziona:** riattacca il cavo e, mentre compare il suo nome (i primi
  due secondi), **tocca lo schermo**: si apre la shell; toccala ancora per il menu, poi cambia
  l'app in **Impostazioni → Avvio**.
- **Meteo o Orologio senza dati:** controlla il WiFi in **Impostazioni**.
- **La scheda di memoria** (la SD sul retro), se c'è, contiene le foto: non toglierla mentre è
  acceso. Senza scheda le foto stanno nella board, una ventina.
