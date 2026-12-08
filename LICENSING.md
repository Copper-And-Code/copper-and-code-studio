# Licensing

Copper and Code Studio uses two licenses, so the IDE stays free and users can do what they want with their own products.

| Part | License |
|---|---|
| The IDE: `copper_and_code_studio/` except as noted below, tests and packaging scripts | GPL-3.0-or-later, text in `LICENSE` |
| Code the IDE generates for your projects | MIT, text in `LICENSE-MIT.txt` |
| What the IDE embeds in projects and executables: `copper_and_code_studio/gen/output/`, the hardware blocks in `copper_and_code_studio/blocks/`, `native/lvsim/`, `runtime/display_driver.py` | MIT |
| The examples: `examples/`, except the files with a license of their own named below | MIT, text in `LICENSE-MIT.txt` |

## The examples

The examples are under MIT, so their code can be the start of your own products. These files keep their own license: the font of the shell, `examples/shell/ansifont.py`, from Terminus Font (SIL OFL 1.1, `examples/shell/OFL.txt`); the icons of the HA Panel, `ha_icons.ttf` in `examples/480x480/ha-panel/` and `examples/1024x600/ha-panel/`, a subset of Material Design Icons (Apache-2.0, `ICONS-LICENSE.txt` next to them). The kits of the boards made by `tools/board_kit.py` carry these texts, and those of the firmware, in their `licenses` folder.

## Generated code

Code the IDE generates from your projects, including the IDE fragments that end up in it, is under the MIT license, not the GPL. This also applies to executables built with the IDE: the IDE's GPL does not extend to your products.

Your projects and the code you write remain yours: the IDE acquires no rights over them.

Library licenses remain those of their authors: LVGL and MicroPython, for example, are MIT. Notices are in `THIRD_PARTY.md`, and the IDE copies the license texts next to the executables it creates. If you distribute them, keep the `licenses` folder with the executable.

This document summarizes the licenses and is not legal advice.

---

# Licenze

Copper and Code Studio usa due licenze, così l'IDE resta libero e chi lo usa può fare ciò che vuole con i propri prodotti.

| Parte | Licenza |
|---|---|
| L'IDE: `copper_and_code_studio/`, salvo quanto indicato sotto, test e script di pacchetto | GPL-3.0-or-later, testo in `LICENSE` |
| Il codice generato dall'IDE per i tuoi progetti | MIT, testo in `LICENSE-MIT.txt` |
| Ciò che l'IDE incorpora nei progetti e negli eseguibili: `copper_and_code_studio/gen/output/`, i blocchi hardware in `copper_and_code_studio/blocks/`, `native/lvsim/`, `runtime/display_driver.py` | MIT |
| Gli esempi: `examples/`, salvo i file con una licenza propria indicati sotto | MIT, testo in `LICENSE-MIT.txt` |

## Gli esempi

Gli esempi sono sotto licenza MIT, così il loro codice può essere il punto di partenza dei tuoi prodotti. Questi file mantengono la loro licenza: il font della shell, `examples/shell/ansifont.py`, da Terminus Font (SIL OFL 1.1, `examples/shell/OFL.txt`); le icone dell'HA Panel, `ha_icons.ttf` in `examples/480x480/ha-panel/` e `examples/1024x600/ha-panel/`, un sottoinsieme di Material Design Icons (Apache-2.0, `ICONS-LICENSE.txt` accanto a esse). I kit delle board creati da `tools/board_kit.py` portano questi testi, e quelli del firmware, nella loro cartella `licenses`.

## Il codice generato

Il codice che l'IDE genera dai tuoi progetti, compresi i frammenti dell'IDE che vi finiscono dentro, è sotto licenza MIT, non GPL. Questo vale anche per gli eseguibili creati con l'IDE: la GPL dell'IDE non si estende ai tuoi prodotti.

I tuoi progetti e il codice che scrivi restano tuoi: l'IDE non ne acquisisce alcun diritto.

Le licenze delle librerie restano quelle dei rispettivi autori: LVGL e MicroPython, per esempio, sono MIT. Gli avvisi sono in `THIRD_PARTY.md` e l'IDE copia i testi delle licenze accanto agli eseguibili che crea. Se li distribuisci, tieni la cartella `licenses` insieme all'eseguibile.

Questo documento riassume le licenze e non è un parere legale.
