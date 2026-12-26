# Korg Prologue Exploration

Studio del firmware di sistema del **Korg prologue** (8 e 16 voci, versione 2.10) per aggiungere funzioni nuove senza togliere niente di quelle originali.

> **Stato: sperimentale.** Prologue Lab 1.4 è verificato solo in emulazione. La 1.3 è installata e funziona su un solo prologue-8, con sistema 2.10 e un Mac, dopo prove ancora brevi. Una scrittura del firmware andata male può rendere inutilizzabile lo strumento. Usalo solo se accetti questo rischio.

Il repository **non contiene firmware Korg**. Gli strumenti lavorano sul file ufficiale che ognuno scarica da Korg.

**[Apri Prologue Lab nel browser](https://mongio.github.io/Editor-Lab/prologue-lab/1.4/)**: librarian, backup e installer per Chrome, su Mac o PC. Per installare serve il file ufficiale Korg 2.10, che scegli tu.

## Obiettivi

- **HOLD in due versioni**, alla tastiera e in arpeggio, accanto al LATCH originale.
- **Nuovi tipi di arpeggio** dopo i sei originali.
- **Bitimbricità più comoda sul prologue-8**, che non ha i comandi a pannello del 16.
- **Sequencer** ispirato a quello del minilogue xd.
- **Pagina web** con installer e librarian, unità logue comprese.

La prima versione con queste funzioni è [Prologue Lab 1](docs/PROLOGUE_LAB_1.md). La bitimbricità è ancora da fare.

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
| [`installer/`](installer) | Sorgente della pagina per Chrome: librarian, backup, ripristino e firmware. Senza codice Korg |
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

I file finiscono in `build/`. `Prologue-Lab-1.4.html` non contiene codice Korg e si può distribuire. I file `.vsb` e `Prologue-Lab-1.4-personale.html` lo contengono: sono solo per uso personale e Git li ignora. Per usare un Chrome già installato, indica il percorso nella variabile `CHROME`.

Si costruiscono Prologue Lab 1.4 e una build di prova che cambia **una sola scritta** nel menu.

## In English

Research on the Korg prologue 2.10 system firmware, aimed at adding features without removing any stock ones. **Prologue Lab 1.4 has only been run in emulation; 1.3 runs on a single prologue-8**, with short sessions so far. Everything else is checked against Korg's own bootloader running in emulation. No Korg firmware is included: the tools patch the official file you download yourself. With the stock firmware, Chrome on macOS receives long unit dumps truncated: `mac/Leggi-unita-prologue.command` reads them through CoreMIDI, so you can make a full backup before updating. The [browser page](https://mongio.github.io/Editor-Lab/prologue-lab/1.4/) (librarian, backup, installer) asks you for Korg's own 2.10 updater ZIP. Page and documentation are in Italian.

Progetto personale e indipendente, non legato a Korg. Korg, prologue, minilogue xd e NTS-1 sono marchi dei rispettivi proprietari.
