# Prologue Lab 1.1

> Prime prove riuscite su un prologue-8: strumento normale, lettura delle unità, sequencer e HOLD. Il resto è provato in emulazione.

Codice in `firmware/`: `prologue_lab.c` (funzioni), `innesti.S` (raccordi), `korg.h` (mappa), `lab.ld` (posizione). Occupa 0x08072AC0 in poi; le variabili stanno in SDRAM a 0xC07F0000. `tools/compila.py` elenca ogni punto modificato con il valore Korg atteso.

## Sequencer

16 passi su due pagine, fino a 8 note per passo, registrazione in tempo reale con sovraincisione. Quattro parametri in motion, 4 punti per passo. Il motion agisce sul suono e non modifica il programma in memoria. Segue tempo, SYNC e MIDI clock Korg. Direzioni: Forward, Reverse, Bounce, Stochastic, Random. La sequenza sta in RAM e si perde allo spegnimento.

## HOLD

SHIFT + ON/LATCH: HOLD +/- (ribattere toglie), HOLD + (ribattere non toglie), spento. Vale per tastiera e arpeggio. Al massimo 14 note: l'elenco Korg ne contiene 20.

## Arpeggi

Dopo i sei Korg: Fall Rise, Converge, Diverge, Conv-Div, Div-Conv, Stochastic, Up 2, Repeat, Up/Down, Chord. Un programma salvato con uno di questi tipi, sul firmware Korg originale, torna al tipo predefinito.

## Lettura delle unità

La versione 1.1 aggiunge un comando di sola lettura che spedisce le unità a blocchi. Vedi [Backup e ripristino](BACKUP.md).

## Difetti noti

Segnalati durante le prove sullo strumento, da correggere:

- La sequenza è una sola: resta al cambio di programma e si perde allo spegnimento. Dovrà essercene una per programma.
- Durante il motion il display mostra i valori che cambiano.
- HOLD spento disattiva anche il LATCH.
- Uscendo con SHIFT + EDIT MODE la sequenza continua: comportamento da decidere.

## Prove

`tests/prova_lab.py` esegue il codice Korg vero: con le funzioni spente eventi, stato e programma sono identici all'originale.
