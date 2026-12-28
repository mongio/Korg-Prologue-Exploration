# Prologue MT Lab 1.7

*[English](en/PROLOGUE_MT_LAB.md)*

> Fino alla 1.6 si chiamava Prologue Lab. La 1.7 funziona su un solo prologue-8, con prove ancora brevi: editor e cambio programma in PLAY sono stati provati lì. La scelta degli effetti tra Main e Sub e il resto sono verificati solo in emulazione. All’accensione, accanto al logo Korg compare «MT».

Codice in `firmware/`: `prologue_lab.c` (funzioni), `innesti.S` (raccordi), `korg.h` (mappa), `lab.ld` (posizione). Occupa 0x08072AC0 in poi; le variabili stanno in SDRAM a 0xC07F0000. `tools/compila.py` elenca ogni punto modificato con il valore Korg atteso.

## Sequencer

Da 1 a 64 passi, su otto pagine, fino a 8 note per passo. Passi da 1/32 a 1/1, con le terzine 1/16T, 1/8T e 1/4T. Direzioni: Forward, Reverse, Bounce, Stochastic, Random. Segue tempo, SYNC e MIDI clock Korg.

| Comando | Funzione |
|---|---|
| SHIFT + EDIT MODE | entra; di nuovo, esce e ferma |
| EXIT | esce, la sequenza continua |
| WRITE | apre la scrittura del programma; dopo aver salvato o annullato si torna in SEQ, la sequenza continua |
| EDIT MODE | da fermo: tempo reale, a passi, spento. Mentre suona: registra sì/no |
| ON/LATCH | avvia, ferma |
| 1–8, RANGE | passi, pagina |
| TYPE | in tempo reale cancella finché è premuto; a passi pausa o legatura |
| SHIFT + TYPE | motion sì/no |
| SHIFT + 1–8 e manopola | Length, Step, direzione, Swing, Gate, destinazione, Smooth, Clear |
| SHIFT + 2 due volte | quantizzazione |
| SHIFT + 6 due volte | che cosa si registra: Rec Keys (i tasti) o Rec Arp (le note dell'arpeggiatore) |

- **Quant OFF**: le note suonano nel momento in cui sono state registrate, anche con passi lunghi. In questo caso lo swing non agisce. Il momento esatto si registra sempre, quindi Quant si può cambiare dopo.
- **A passi**: l’accordo entra nel passo e si avanza quando tutti i tasti sono rilasciati.
- **Motion**: otto parametri, 4 punti per passo. Agisce sul suono e non modifica il programma. Se spento non registra.
- **Bend e modulation**: le rotelle, del prologue o dal MIDI, si registrano in due corsie loro, oltre alle otto dei knob, con 4 punti per passo e valori intermedi. Una corsia scrive finché la rotella non torna a riposo, più un passo. In riproduzione agisce solo sui timbri che la sequenza suona. La rotella vera, intanto, muove l'altro. Allo Stop vale di nuovo la posizione della rotella. Le accende e le spegne Motion. I firmware 1.2 e 1.3 non leggono una sequenza con le rotelle e mostrano quel programma senza sequenza.
- **Rec Arp**: con l'arpeggiatore acceso entrano nella sequenza le note che suona, una per una, con la forza dei tasti premuti. Vale in tempo reale; a passi si registrano sempre i tasti. Per riascoltare la sola sequenza spegni l'arpeggiatore fuori dalla pagina SEQ. La scelta torna a Rec Keys allo spegnimento.
- Fuori dalla pagina SEQ non si registra mai.
- **MIDI**: Start, Continue e Stop comandano la sequenza se Clock Source segue il MIDI. Korg li riceve ma non li usa. Si disattivano in GLOBAL 5, voce aggiunta «MIDI Rx StartStop»; la scelta si salva da sola uscendo dal menu.

## Uscita MIDI

Due voci in fondo a GLOBAL 5, spente di partenza e salvate da sole.

- **MIDI Tx Seq/Arp** (Off, SEQ, ARP, SEQ+ARP): manda note e velocity della sequenza e dell'arpeggiatore, su USB e presa MIDI, sul canale del prologue. Usa le funzioni con cui Korg manda i tasti, nello stesso compito e dopo che tutte le voci di quell'istante sono partite. Con ARP non escono i tasti che alimentano l'arpeggio. Una nota tenuta da più parti si chiude quando l'ultima la lascia. Bend, modulation e motion della sequenza non escono.
- **MIDI Tx StartStop**: Start con il primo passo, Stop quando la sequenza si ferma. Il clock MIDI Korg viene messo in fase: il primo clock cade un tick dopo Start. Con SYNC in ingresso il clock non si sposta. Se si segue il clock MIDI non si manda nulla.

## Una sequenza per programma

La riga in basso sul display mostra stato, passo, lunghezza e tempo (o MIDI/SYNC con un clock esterno). Quando si muove un controllo lascia il posto al parametro, poi torna. La forma d'onda resta visibile sopra.

WRITE salva il programma e la sua sequenza nella posizione scelta. Al cambio programma si carica quella nuova. In PLAY si prosegue dallo stesso passo, con il tempo del programma nuovo; se questo non ha una sequenza, PLAY resta acceso in silenzio. In registrazione, invece, il sequencer si ferma.

Una sequenza non salvata blocca il cambio programma dal pannello («SEQ Unsaved»): WRITE la salva, EXIT due volte entro 5 secondi la scarta. Nelle versioni fino alla 1.4 questi due tasti erano scambiati: WRITE due volte scartava la sequenza. Il Program Change MIDI passa sempre e la scarta.

Le sequenze stanno nella memoria esterna da 4 MB, tra 0x310000 e 0x3B7FFF, una zona che il codice Korg 2.10 non nomina mai.

- 167 settori da 4 KB, tre posti da 1360 byte ciascuno, più un settore di scorta.
- Un settore che non è vuoto e non porta la sigla di Prologue Lab non viene toccato: compare «SEQ No Mem».
- Il nuovo contenuto va prima nella scorta. Se manca la corrente durante il salvataggio, si completa alla riaccensione.
- Una sequenza piena di note e movimenti può non starci: la registrazione si ferma prima, con «SEQ Full» o «Motion Full». In casi estremi i valori di motion vengono arrotondati, al massimo di 15 su 1023.
- Il Librarian Korg non vede le sequenze. Le salva la pagina di Prologue MT Lab, vedi [Backup e ripristino](BACKUP.md).

## HOLD

SHIFT + ON/LATCH: HOLD +/- (ribattere toglie), HOLD + (ribattere non toglie), spento. Vale per tastiera e arpeggio. Il LATCH Korg non viene toccato.

**Limite di note**: tieni premuti SHIFT + ON/LATCH e gira la manopola, da 1 a 14 («HOLD Max 6»). Oltre il limite la nota nuova sostituisce la più vecchia. I tasti ancora premuti non vengono mai tolti: contano, ma si sfoltisce quando li rilasci. Il valore vale per tutti i programmi e si salva da solo quando la sequenza è ferma. Il massimo è 14 perché l'elenco Korg contiene 20 note. Se il limite è sotto 14, compare accanto al modo: «HOLD + 6».

## Due timbri

Gli stessi comandi del pannello del prologue 16, con le stesse funzioni Korg. Si salvano nel programma con WRITE.

| Comando | Funzione | Sul 16 |
|---|---|---|
| SHIFT + OCTAVE − | Sub acceso/spento | SUB ON |
| SHIFT + OCTAVE − a lungo | carica un programma come Sub | PGM FETCH |
| SHIFT + OCTAVE + | modifica Main, Main+Sub, Sub | EDIT TIMBRE |
| SHIFT + TEMPO | Layer, XFade, Split | TYPE |
| SHIFT + TEMPO tenuti e un tasto | punto di split, e passa a Split | — |
| SHIFT + knob PORTAMENTO | bilanciamento Main/Sub | MAIN/SUB BALANCE |

Con Sub spento i comandi di modifica e di tipo mostrano «No Sub» e non cambiano nulla.

## Effetti dal Main o dal Sub

Il prologue ha un solo MOD e un solo DELAY/REVERB per tutto il programma, e di norma sono quelli del Main. Due voci aggiunte in PROGRAM EDIT 8, EFFECTS, scelgono da quale dei due programmi prenderli.

| Voce | Scelta |
|---|---|
| MOD From | Main o Sub |
| DL/RV From | Main o Sub |

- L'effetto scelto va solo al timbro da cui viene. Le voci Korg «Mod Effect» e «Delay/Reverb» lo estendono all'altro.
- Gli effetti del Sub si prendono con PGM FETCH e si salvano con WRITE. «Main only» vuol dire che non sono noti: succede con i programmi preparati prima della 1.7, basta ricaricare il Sub una volta.
- Stanno in coda alla sequenza del programma, quindi entrano nel backup della pagina. Le versioni fino alla 1.6 li ignorano.
- Due delay o riverberi insieme, uno per timbro, non ci sono: il processore non ha margine.

## Editor in tempo reale

La scheda «Editor» della pagina riproduce il pannello e mostra tutti i parametri del programma in uso, anche quelli che sul prologue stanno nei menu. Funziona nei due versi: i movimenti sullo schermo suonano subito e aprono sul display le finestre Korg, quelli sul prologue muovono lo schermo. Le modifiche restano nel programma in uso finché non premi WRITE. I parametri passano per la stessa funzione dei knob: se MIDI Tx CC è acceso, escono anche come CC.

La scheda «Carico» misura quanto tempo di calcolo usano gli effetti.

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

## Corretti dalla 1.3

- Tenere SHIFT da solo per mezzo secondo apre l'elenco «SHIFT COMMANDS» di Korg. Prima chiudeva anche la pagina SEQ e fermava la registrazione, e da lì le combinazioni aggiunte non rispondevano. Ora SEQ resta aperto e le combinazioni valgono comunque.
- PGM FETCH con SHIFT + OCTAVE − a lungo non partiva, per lo stesso motivo.

## Prove

`tests/prova_lab.py` esegue il codice Korg vero: con le funzioni spente eventi, stato e programma sono identici all'originale. `tests/prova_sequenze.py` prova passi, salvataggio, mancanza di corrente a ogni operazione e dati rovinati. `tests/prova_1_7.py` prova effetti, cambio programma in PLAY e comandi dell'editor. `tests/prova_pagina_sequenze.py` e `tests/prova_pagina_editor.py` provano la pagina in Chrome.
