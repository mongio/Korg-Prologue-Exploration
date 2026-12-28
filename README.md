# Korg Prologue Exploration

*[English below](#in-english)*

Studio del firmware di sistema del **Korg prologue** (8 e 16 voci, versione 2.10) per aggiungere funzioni nuove senza togliere niente di quelle originali.

> **Stato: sperimentale.** Prologue MT Lab 1.7 (prima si chiamava Prologue Lab) è installato e funziona su un solo prologue-8, con sistema 2.10 e un Mac, dopo prove ancora brevi. La scelta degli effetti tra Main e Sub e il resto sono verificati solo in emulazione. Una scrittura del firmware andata male può rendere inutilizzabile lo strumento. Usalo solo se accetti questo rischio.

Il repository **non contiene firmware Korg**. Gli strumenti lavorano sul file ufficiale che ognuno scarica da Korg.

**[Apri Prologue MT Lab nel browser](https://mongio.github.io/Editor-Lab/prologue-mt-lab/1.7/)**: editor in tempo reale, librarian, backup e installer per Chrome, su Mac o PC. Per installare serve il file ufficiale Korg 2.10, che scegli tu. La pagina è in italiano e in inglese.

## Obiettivi

- **HOLD in due versioni**, alla tastiera e in arpeggio, accanto al LATCH originale.
- **Nuovi tipi di arpeggio** dopo i sei originali.
- **Bitimbricità più comoda sul prologue-8**, che non ha i comandi a pannello del 16.
- **Sequencer** ispirato a quello del minilogue xd.
- **Editor in tempo reale**, con il pannello del prologue sullo schermo.
- **Pagina web** con installer e librarian, unità logue comprese.

Tutto questo è in [Prologue MT Lab](docs/PROLOGUE_MT_LAB.md).

**Prima di installare** fai un [backup completo dal Mac](docs/BACKUP_DAL_MAC.md): con il firmware Korg il browser da solo non riceve le unità logue.

Dettagli in [Specifica](docs/SPECIFICA.md) e [Cose da fare](docs/ROADMAP.md).

## Regole

1. Sempre aggiungere, mai sostituire: comandi e funzioni Korg restano com'erano.
2. Calibrazione, menu di servizio, bootloader, tabelle logue SDK, firmware delle schede voce e del pannello non si toccano. [`tools/guardiano.py`](tools/guardiano.py) rifiuta ogni build che lo fa.
3. Si deve sempre poter tornare al firmware Korg originale.

## Cosa c'è

| Cartella | Contenuto |
|---|---|
| [`docs/`](docs) | [Analisi del firmware](docs/ANALISI.md), specifica, installazione, cose da fare |
| [`firmware/`](firmware) | Codice aggiunto al firmware: sequencer, motion, HOLD e arpeggi |
| [`tools/`](tools) | Guardiano delle build, costruzione dei file, prologue virtuale (bootloader e modalità normale) |
| [`installer/`](installer) | Sorgente della pagina per Chrome: editor, librarian, backup, ripristino e firmware. Senza codice Korg |
| [`mac/`](mac) | Programma per Mac che legge le unità logue con il firmware Korg |
| [`tests/`](tests) | Prove su guardiano, avvio, funzioni nuove, installer, backup e librarian |

## Costruire e provare

Servono Python 3, Chrome, `clang` con `lld` e `llvm`, e il file `prologue_SYSTEM_ver0210.vsb` dell'aggiornamento ufficiale, da mettere in [`korg/`](korg/LEGGIMI.md).

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
./esegui_prove.sh
```

I file finiscono in `build/`. `Prologue-MT-Lab-1.7.html` non contiene codice Korg e si può distribuire. I file `.vsb` e `Prologue-MT-Lab-1.7-personale.html` lo contengono: sono solo per uso personale e Git li ignora. Per usare un Chrome già installato, indica il percorso nella variabile `CHROME`.

Si costruiscono Prologue MT Lab 1.7 e una build di prova che cambia **una sola scritta** nel menu.

## In English

Research on the **Korg prologue** 2.10 system firmware (8 and 16 voices), aimed at adding features without removing any stock ones.

> **Experimental.** Prologue MT Lab 1.7 (formerly Prologue Lab) runs on a single prologue-8 with system 2.10 and a Mac, in short sessions so far. Choosing effects between Main and Sub, and everything else, is checked only in emulation, against Korg's own code. A failed firmware write can leave the instrument unusable. Use it only if you accept that risk.

**[Open Prologue MT Lab in your browser](https://mongio.github.io/Editor-Lab/prologue-mt-lab/1.7/?lang=en)**: real-time editor, librarian, backup and installer for Chrome, on a Mac or PC, in English and Italian.

It adds a real-time editor laid out like the prologue panel, a 64-step sequencer with motion, pitch bend and modulation saved in every program, effects taken from Main or Sub, MIDI output for sequence and arpeggiator, HOLD modes with a note limit, ten more arpeggio types, and prologue-16-style commands for the two timbres.

- [Commands](docs/en/PROLOGUE_MT_LAB.md)
- [Installation and recovery](docs/en/INSTALLATION.md)
- [Full backup from a Mac](docs/en/BACKUP_FROM_MAC.md): **do this first**. With the stock firmware, the browser alone cannot receive logue units.

This repository contains **no Korg firmware**. The tools work on the official 2.10 file that you download from Korg yourself. Calibration, service menus, bootloader, logue SDK tables, and voice and panel firmware are never touched. The technical notes are in Italian.

Personal, independent project, not affiliated with Korg. Korg, prologue, minilogue xd and NTS-1 are trademarks of their respective owners.

---

Progetto personale e indipendente, non legato a Korg. Korg, prologue, minilogue xd e NTS-1 sono marchi dei rispettivi proprietari.
