# Su un Chromebook

Un Chromebook può eseguire l'AppImage Linux di Copper and Code Studio dentro l'ambiente di
sviluppo Linux di ChromeOS. Non serve cambiare nulla di ChromeOS.

## Cosa serve

- Un Chromebook con **processore Intel o AMD**: l'AppImage è compilata per x86-64 e non gira sui
  Chromebook ARM.
- L'**ambiente di sviluppo Linux** attivo, con un container su **Debian 13 (trixie)** o
  successiva. L'AppImage vuole glibc 2.38 o successiva, e Debian 12 ha la 2.36.

## Passi

1. Attiva Linux: **Impostazioni → Informazioni su ChromeOS → Sviluppatori → Ambiente di sviluppo
   Linux → Configura**. Quando è pronto, ChromeOS apre un terminale.
2. Controlla la versione del container, in quel terminale:

   ```bash
   grep PRETTY /etc/os-release; ldd --version | head -1
   ```

   Deve dire Debian 13 e glibc 2.38 o successiva. Su Debian 12, aggiorna prima il container a
   Debian 13, oppure esegui l'IDE [dai sorgenti](https://github.com/Copper-And-Code/copper-and-code-studio/blob/main/docs/development.md) con Python 3.12.
3. Scarica `Copper_and_Code_Studio-x86_64.AppImage` dall'[ultima
   release](https://github.com/Copper-And-Code/copper-and-code-studio/releases/latest) e, nell'app
   File, spostala da **Download** a **File di Linux**.
4. Rendila eseguibile e avviala, nel terminale:

   ```bash
   chmod +x Copper_and_Code_Studio-x86_64.AppImage
   ./Copper_and_Code_Studio-x86_64.AppImage
   ```

   Se si ferma con un errore su `libfuse.so.2`, installa FUSE 2 con
   `sudo apt install libfuse2t64`, oppure avviala senza FUSE:
   `./Copper_and_Code_Studio-x86_64.AppImage --appimage-extract-and-run`.
5. Per controllare l'installazione, esegui il collaudo automatico: l'IDE si usa da solo e finisce
   con `RESULT: PASSED`.

   ```bash
   ./Copper_and_Code_Studio-x86_64.AppImage selftest
   ```

## Una board via USB

Il container Linux non vede i dispositivi USB finché ChromeOS non li condivide: collega la board,
poi **Impostazioni → Informazioni su ChromeOS → Sviluppatori → Ambiente di sviluppo Linux →
Gestisci dispositivi USB**, e attiva la board. La porta seriale compare allora nell'IDE, di solito
come `/dev/ttyACM0` o `/dev/ttyUSB0`. La condivisione dura finché la board resta collegata.

Se l'IDE non riesce ad aprire la porta, l'utente Linux non ha i permessi. Aggiungi l'utente al
gruppo `dialout`, una volta sola:

```bash
sudo usermod -aG dialout $USER
```

poi riavvia Linux dal menu del terminale nella barra (**Arresta Linux**) e riapri il terminale.
Per una prova veloce senza riavviare, `sudo chmod a+rw /dev/ttyACM0` apre la porta finché la
board non viene scollegata.

## Cosa è stato verificato

Il 14 novembre 2026 l'autore ha installato l'AppImage della 0.7.0 su un Chromebook,
nell'ambiente di sviluppo Linux su Debian 13 (trixie), glibc 2.41, e l'ha usata: il simulatore
con tocco e suono, e una board via USB, condivisa con Linux e aperta sia dopo `chmod` sulla porta
sia tramite il gruppo `dialout`. Il collaudo automatico è passato.
[Cosa è verificato](status.md) viene tenuto aggiornato (in inglese).
