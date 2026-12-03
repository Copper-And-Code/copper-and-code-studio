# Per iniziare

!!! tip "Provalo senza installare nulla"
    [L'IDE nel browser](https://copper-and-code.github.io/copper-and-code-studio-web/) si apre senza installare nulla. È un lavoro in corso, sperimentale ma già usabile: i progetti restano nel browser, e una board si raggiunge con Web Serial, che Chrome ed Edge hanno e Firefox e Safari no. Il resto di questa pagina riguarda l'IDE sul PC.

## Installare dai sorgenti

Su Linux servono Python 3.12 o successivo (con Python 3.11 PySide6 6.12.0 va in crash), un compilatore C, CMake, `pkg-config`, gli header di sviluppo di SDL2 e `xvfb` per le finestre del simulatore senza schermo. La prima compilazione del runtime scarica anche i sorgenti di SDL2 alla versione fissata.

```bash
git clone https://github.com/Copper-And-Code/copper-and-code-studio.git
cd copper-and-code-studio
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
./runtime/build.sh
.venv/bin/copper-and-code-studio
```

I requisiti completi e le istruzioni per Windows e per i pacchetti sono in [Building and testing](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md) su GitHub, in inglese.

## Aprire un progetto completo

Scegli **File → Apri**, seleziona `examples/1024x600/eim-01/project.json` e premi **F5**. Il simulatore esegue il monitor industriale con il vero runtime LVGL, compresi il tocco e il suono.

## Creare il primo progetto

1. Scegli **File → Nuovo**.
2. Dalla **Toolbox** trascina un **Label** e un **Button** sulla pagina.
3. Fai doppio clic sul pulsante e aggiungi il suo gestore di eventi in Python.
4. Premi **F5** per provare la pagina nel simulatore.
5. Salva il progetto come un unico file `.json`.

Il [primo progetto passo per passo](manual.md#2-il-primo-progetto-in-cinque-minuti) contiene il gestore di un contatore di tocchi. Continua con il [manuale utente](manual.md), la [guida alle board](boards.md) o [Pubblicare sul web](publish-web.md).
