# Prologue Lab 1.2

> Funziona su un solo prologue-8, con prove ancora brevi. Il resto è verificato in emulazione.

Codice in `firmware/`: `prologue_lab.c` (funzioni), `innesti.S` (raccordi), `korg.h` (mappa), `lab.ld` (posizione). Occupa 0x08072AC0 in poi; le variabili stanno in SDRAM a 0xC07F0000. `tools/compila.py` elenca ogni punto modificato con il valore Korg atteso.

## Sequencer

Da 1 a 64 passi, su otto pagine, fino a 8 note per passo. Passi da 1/32 a 1/1, con le terzine 1/16T, 1/8T e 1/4T. Direzioni: Forward, Reverse, Bounce, Stochastic, Random. Segue tempo, SYNC e MIDI clock Korg.

| Comando | Funzione |
|---|---|
| SHIFT + EDIT MODE | entra; di nuovo, esce e ferma |
| EXIT | esce, la sequenza continua |
| EDIT MODE | da fermo: tempo reale, a passi, spento. Mentre suona: registra sì/no |
| ON/LATCH | avvia, ferma |
| 1–8, RANGE | passi, pagina |
| TYPE | in tempo reale cancella finché è premuto; a passi pausa o legatura |
| SHIFT + TYPE | motion sì/no |
| SHIFT + 1–8 e manopola | Length, Step, direzione, Swing, Gate, destinazione, Smooth, Clear |
| SHIFT + 2 due volte | quantizzazione |

- **Quant OFF**: le note suonano nel momento in cui sono state registrate, anche con passi lunghi. In questo caso lo swing non agisce. Il momento esatto si registra sempre, quindi Quant si può cambiare dopo.
- **A passi**: l’accordo entra nel passo e si avanza quando tutti i tasti sono rilasciati.
- **Motion**: otto parametri, 4 punti per passo. Agisce sul suono e non modifica il programma. Se spento non registra.
- Fuori dalla pagina SEQ non si registra mai.
- **MIDI**: Start, Continue e Stop comandano la sequenza se Clock Source segue il MIDI. Korg li riceve ma non li usa. Si disattivano in GLOBAL 5, voce aggiunta «MIDI Start/Stop»; la scelta si salva da sola uscendo dal menu.

## Una sequenza per programma

WRITE salva il programma e la sua sequenza nella posizione scelta. Al cambio programma si carica quella nuova; se la precedente suonava, riparte dal primo passo.

Una sequenza non salvata blocca il cambio programma dal pannello («SEQ Unsaved»): WRITE la salva, EXIT due volte la scarta. Il Program Change MIDI passa sempre e la scarta.

Le sequenze stanno nella memoria esterna da 4 MB, tra 0x310000 e 0x3B7FFF, una zona che il codice Korg 2.10 non nomina mai.

- 167 settori da 4 KB, tre posti da 1360 byte ciascuno, più un settore di scorta.
- Un settore che non è vuoto e non porta la sigla di Prologue Lab non viene toccato: compare «SEQ No Mem».
- Il nuovo contenuto va prima nella scorta. Se manca la corrente durante il salvataggio, si completa alla riaccensione.
- Una sequenza piena di note e movimenti può non starci: la registrazione si ferma prima, con «SEQ Full» o «Motion Full». In casi estremi i valori di motion vengono arrotondati, al massimo di 15 su 1023.
- Il Librarian Korg non vede le sequenze. Le salva la pagina di Prologue Lab, vedi [Backup e ripristino](BACKUP.md).

## HOLD

SHIFT + ON/LATCH: HOLD +/- (ribattere toglie), HOLD + (ribattere non toglie), spento. Vale per tastiera e arpeggio. Al massimo 14 note: l'elenco Korg ne contiene 20. Il LATCH Korg non viene toccato.

## Arpeggi

Dopo i sei Korg: Fall Rise, Converge, Diverge, Conv-Div, Div-Conv, Stochastic, Up 2, Repeat, Up/Down, Chord. Un programma salvato con uno di questi tipi, sul firmware Korg originale, torna al tipo predefinito.

## Dialogo con il computer

Comandi SysEx 7A (lettura) e 7C (scrittura di una sequenza), a blocchi da 128 byte. Il formato è descritto in `prologue_lab.c`.

## Corretti dalla 1.1

- Sequenza unica, persa allo spegnimento.
- Registrazione che continuava fuori dalla pagina SEQ e con Motion OFF.
- VOICE MODE DEPTH in motion apriva di continuo la sua finestra Korg («Sub», «Detune», «DUO», il nome dell'accordo). Ora si apre solo girando il knob.
- Avviso «Motion Full» ripetuto fino a 66 volte al secondo. Insieme al punto precedente è la causa più probabile di display e LED spenti.
- Scritte più lunghe del riquadro, che lasciavano pezzi di lettere.
- HOLD spento che disattivava il LATCH: segnalato sullo strumento, mai riprodotto in emulazione. Ora HOLD ripristina comunque lo stato del LATCH.

## Prove

`tests/prova_lab.py` esegue il codice Korg vero: con le funzioni spente eventi, stato e programma sono identici all'originale. `tests/prova_sequenze.py` prova passi, salvataggio, mancanza di corrente a ogni operazione e dati rovinati. `tests/prova_pagina_sequenze.py` prova la pagina in Chrome.
