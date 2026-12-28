# Analisi del firmware prologue 2.10

Ricavata dalla lettura del codice e, dove indicato, dalla sua esecuzione in emulazione. Gli indirizzi valgono solo per la 2.10. Nomi e significati sono nostre interpretazioni.

## File VSB

- Intestazione di 0x100 byte, poi 0xC0000 byte di immagine. Posizione nel file = indirizzo − 0x08000000 + 0x100.
- Versione ai byte 0x2A–0x2B dell'intestazione. Processore ARM Cortex-M4 (famiglia STM32F4).
- Un solo firmware per i modelli a 8 e 16 voci.
- Non è cifrato e non è stata trovata nessuna firma.

| Immagine | Contenuto |
|---|---|
| 0x00000–0x07FFF | Bootloader e modalità aggiornamento |
| 0x08000–0x7FFFF | Programma principale |
| 0x80000–0xBFFFF | Archivio compresso per le schede, scritto nella flash esterna a 0x3C0000 |

La somma delle parole a 16 bit dell'immagine interna vale 0, compensata dalla parola a 0x0807FD00. Anche l'archivio somma a 0. Non è stato trovato codice che lo controlli, ma le build mantengono la somma corretta.

La versione interna sta a 0x0807FC0C e resta 2.10.

## Aggiornamento e recupero

- I tasti all'accensione sono letti dal bootloader, prima del programma. In emulazione si entra in aggiornamento anche con il programma cancellato o azzerato.
- Il ricevitore gira in RAM: 0x08000C00 viene copiato a 0x20000000.
- Protocollo SysEx con prefisso `F0 42 23 00 01 4B`, 768 blocchi da 1.024 byte codificati a 7 bit, con somma di controllo per blocco.
- Riceve solo sul secondo cavo USB-MIDI (porta SOUND) e risponde sullo stesso cavo in uscita (porta KBD/KNOB).

| Comando | Uso | Risposta |
|---|---|---|
| `10 n` | Eco | `11 n` |
| `02 00` | Versione | `03 maggiore minore` |
| `00` | Parametri | `01 01 00 00 08 00 02` |
| `04 …` | Intestazione: indirizzo, dimensione, versione | `05 00 00` |
| `06 …` | Blocco dati | `05 00`, oppure `05` e codice d'errore |

- I settori da 16 KB già identici vengono saltati. Partendo dalla 2.10 il bootloader non viene mai cancellato.
- Nella flash esterna viene riscritta solo la fascia 0x3C0000–0x3FFFFF.

## Zone protette

| Indirizzi | Contenuto |
|---|---|
| 0x08000000–0x08008000 | Bootloader |
| 0x080239B2–0x08023B00 | Lettura dell'archivio, chiamata dal bootloader |
| 0x0802862C–0x08031B00 | Menu di servizio, test, calibrazione |
| 0x08065DEC–0x08066F00 | Tabelle del menu di servizio |
| 0x0806C808–0x0806D2F0 | Testi di servizio e aggiornamento schede |
| 0x0807B000–0x0807CAB0 | Tabelle logue SDK v1 |
| 0x0807FC00–0x0807FC10 | Versione |
| 0x80000 in poi | Archivio delle schede |

**Da mappare prima di aggiungere codice:** accordatura automatica, protocollo verso le schede voce, scritture in flash, caricamento delle unità, funzioni offerte dall'SDK.

Il bootloader contiene indirizzi fissi del programma (0x0806EE68, 0x20003C50, 0x0800CF78, 0x08008340, 0x08050BB0). Niente va spostato: solo modifiche sul posto e codice nuovo nello spazio libero.

## Spazio libero

- 0x08072AC0–0x0807B000: 34.112 byte
- 0x0807CAB0–0x0807FC00: 12.624 byte

Tutto a FF, senza riferimenti diretti trovati nel codice. La RAM libera è da misurare.

## Arpeggiatore

Stato a 0x20007100, con una lista di massimo 20 note da 8 byte:

| Byte | Significato |
|---|---|
| +0 | Nota |
| +2 | Velocity |
| +3 | Tasto tenuto, per parte |
| +4, +5 | Parti, parti in arpeggio |
| +6 | Bit 0 nota tenuta, bit 4 nota da eliminare |

Dopo la lista: +0xA1 latch, +0xA2 sustain, +0xA3 in corso, +0xA4/A5 range, +0xA8/A9 tipo, +0xAA gate, +0xAC/AE rate, +0xB9 numero di note, +0xBA note in arpeggio, +0xC2/C3/C4 parti attive.

| Funzione | Indirizzo |
|---|---|
| Nota premuta / rilasciata | 0x0801A828 / 0x0801AA9C |
| Passo dell'arpeggio | 0x0801A038 |
| Scelta della nota per tipo | 0x0801A1AA |
| Imposta / legge il latch | 0x0801ADF8 / 0x0801AE0C |
| Azzera la lista | 0x0801AE20 |
| Accende o spegne l'arpeggio per parte | 0x08019E7C |

Con il latch attivo e nessun tasto tenuto, da 0x0801A97A tutte le note vengono segnate da eliminare. Il passo successivo le toglie: per questo un tasto nuovo fa partire un arpeggio nuovo.

## Tasti e display

- Azioni dei tasti a 0x08041CB8, pressione lunga a 0x08042480, stato di SHIFT a 0x08042B60.
- Codici: 0x0B SHIFT, 0x10 ARP ON/LATCH, 0x11 e 0x12 TYPE e RANGE (ordine da confermare), 0x13 TEMPO, 0x14 SUB ON/PGM FETCH (solo sul 16), 0x16 OCTAVE −, 0x17 OCTAVE +.
- Parametri dei timbri: 0x0F Sub, 0x10 Edit Timbre, 0x13 Type, 0x14 Balance, 0x15 Position, 0x16 Split Point.
- La funzione del tasto SUB (0x08042974) è presente anche sull'8.
- Finestra grande del display: 0x080479D4, scorciatoia 0x08047DA0.
- Knob: 0x0804105E riceve numero e posizione (0–16383); la tabella 0x080684D0 + 0x64 dà il parametro. Knob 5 = PORTAMENTO (0x42), knob 3 = BALANCE (0x14), solo sul 16.
- Parametro dal pannello: 0x080458D4(0, parametro, valore).
- PGM FETCH è la pressione lunga del codice 0x14; il menu relativo è a 0x08069194.
- Note suonate dall'arpeggiatore: coda di 32 byte a 0x2001541C, indice a 0x2001543C, bit 7 = inizio nota.

## Rotelle, uscita MIDI e accensione

- Bend: 0x0801F29C(origine, valore 0–16383, ..), da pannello e MIDI. Valori per timbro a 0x20007EE0, messaggi alle voci con 0x08025FE2.
- Modulation e aftertouch: 0x0804596C(valore, sorgente, vera), con sorgente 0 per la rotella e 2 per l'aftertouch di canale. Quello polifonico è ignorato. Parametro assegnato a 0x2001172C, un byte per timbro ogni 8.
- Note in uscita: 0x08016462(nota, forza) e 0x0801651C(nota), chiamate dalla scansione dei tasti 0x08017798. L'arpeggiatore Korg non le chiama. Presa MIDI 0x0801680C, USB 0x08016B58, tempo reale 0x08015720.
- Scansione dei tasti, arpeggiatore, clock e note girano nello stesso compito. Il clock MIDI esce ogni 12 tick, contati a 0x20006F55.
- Schermata iniziale: 0x08049B4C, che chiede al pannello l'immagine 0 con 0x080227E4. L'immagine e del pannello e non si tocca: «MT» e un testo su uno strato sopra (x 99, y 31, 20 x 14, carattere 5), solo con stato 0 (0x20000088) e avvio non interrotto. Si toglie in 0x080409F0, subito prima che Korg cambi schermata (0x0804AEB0), e di nuovo al primo giro del compito principale.

## Carico del processore

- ChibiOS: stato a 0x20014338, attesa di un evento 0x080091F2, creazione di un compito 0x080088AC. Priorita: audio 255 (0x0801200C), 250 (0x0804F749), tasti e sequenza 128 (0x08017798), effetti 127 (0x08034275), a vuoto 1.
- Il compito audio aspetta in 0x080120E0. Tra un'attesa e la successiva lavora a un blocco di 64 campioni: 240000 cicli a 180 MHz.
- Compito a vuoto: descrizione a 0x08057F08, funzione a 0x08057F18 (0x08008344, un salto su se stesso). Il contatore di cicli 0xE0001004 e acceso da Korg in 0x08008396.
- SysEx 7A con cosa 8: posizione 0 legge i contatori (30 parole, vedi `struct carico`), 1 li azzera, 2 legge i primi 80 byte del programma in uso (MOD 41 e 71, DELAY/REVERB 62, 67, 68 e 72, Sub 17).
- SHIFT da solo per 500 ms porta la modalità 0x200115A6 da 1 a 12, elenco «SHIFT COMMANDS» (0x08048644). 0x0804293C annulla l'attesa o chiude l'elenco: Korg la chiama a ogni combinazione.
