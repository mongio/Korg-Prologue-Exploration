# Backup e ripristino

> Backup provato su un prologue-8. Il ripristino è provato solo in emulazione.

Procedura da seguire prima di cambiare firmware: [Backup completo dal Mac](BACKUP_DAL_MAC.md).

La pagina legge programmi e unità dallo strumento acceso normalmente e può rimetterli al loro posto. Usa solo i comandi MIDI Korg di lettura e di invio, mai quelli di cancellazione. Il librarian ne usa uno solo, per svuotare una singola posizione.

## Che cosa entra nel file

| Dato | Salvato | Ripristinato |
|---|---|---|
| 500 programmi | sì | sì, solo quelli diversi |
| Unità logue, codice compreso | sì | sì, una per una a scelta |
| Live Set | sì | sì |
| Accordature utente | sì | no |
| Impostazioni generali | sì | no |

Accordature e impostazioni non vengono riscritte: non è ancora verificato che i comandi MIDI le rendano permanenti.

## Controlli

- Ogni dato viene letto due volte e accettato solo se le due letture coincidono.
- Il file `.prologuelab` contiene un'impronta SHA-256, controllata all'apertura.
- Prima di scrivere, la pagina scarica un backup dello stato attuale.
- Ogni unità e ogni programma scritto viene riletto e confrontato.
- Le unità presenti sul prologue ma non nel file restano al loro posto.
- Se il ripristino si interrompe, il confronto successivo mostra solo ciò che manca.

## Protocollo

Ricavato dal firmware 2.10 e provato sulle funzioni originali. Si usa la porta SOUND in uscita e KBD/KNOB in ingresso (cavo USB-MIDI 1). Prefisso `F0 42 3g 00 01 4B`, dove `g` è il canale MIDI globale.

| Richiesta | Risposta | Contenuto |
|---|---|---|
| `1C ll hh` | `4C ll hh …` | programma 0–499, 336 byte |
| `18 mm` | `48 mm 00 …` | limiti del modulo e numero di posizioni |
| `19 mm ss` | `49 mm ss 00 …` | primi 32 byte dell'intestazione; niente se vuoto |
| `1A mm ss` | `4A mm ss 00 …` | dimensione, codice di controllo, unità |
| `16` | `46 …` | Live Set, 4 × 32 byte |
| `0E` | `51 …` | impostazioni generali, 32 byte |
| `14 nn` / `15 nn` | `44 nn …` / `45 nn …` | accordature utente 0–5, 384 e 36 byte senza codifica |

Moduli: 1 modulazione (16 posizioni), 2 delay (8), 3 riverbero (8), 4 oscillatore (16). Salvo dove indicato, i dati sono a 7 bit: un byte con i bit alti, dal meno significativo, e fino a sette byte.

Per scrivere si inviano gli stessi messaggi `4C`, `4A` e `46`. La conferma è `23`, gli errori vanno da `24` a `2F`.

Particolarità trovate:

- Nelle risposte `48`, `49` e `4A` c'è un byte `00` in più prima dei dati. Nell'invio di `4A` non ci va.
- Il codice di controllo delle unità non dipende dal contenuto: la routine a `0x080102F0` non carica mai le parole da controllare. Non serve quindi a verificare una copia.
- I programmi vengono scritti in flash a gruppi di 12, con un breve ritardo dopo l'ultimo. Una rilettura immediata può restituire il contenuto vecchio.
- La calibrazione è salvata nella stessa area in cui il firmware annota ogni salvataggio, e ogni tanto quell'area viene riscritta per intero. Non bisogna mai spegnere durante una scrittura.

## Librarian

Lavora su una copia letta dallo strumento. «Scrivi» controlla che il prologue non sia cambiato, scarica un backup, scrive solo le differenze e le rilegge. `1B modulo posizione` svuota una posizione unità. `1E modulo a b` scambia due posizioni dentro lo strumento, anche se una è vuota: serve quando il codice non arriva al browser.

Campi del programma che richiamano un'unità:

| Unità | Condizione | Numero |
|---|---|---|
| Oscillatore, Main e Sub | byte 109 e 235 = 2 | byte 113 e 239 |
| Modulazione | byte 41 = 5 | byte 50 |
| Delay | byte 62 = 1 | byte 68, da 12 in su |
| Riverbero | byte 62 = 2 | byte 67, da 10 in su |

Live Set: 4 banchi da 32 byte, 8 numeri a 16 bit dal byte 4. Il valore 500 indica un posto vuoto.

Un'unità inviata è formata da 1024 byte di intestazione, codice e 132 zeri. Formato confrontato con [logue-patcher](https://github.com/privatepublic-de/logue-patcher), che segnala anche un possibile problema: sul minilogue xd l'uscita USB inserisce byte `F7` nei SysEx lunghi. Lo stesso succede sul prologue-8 di prova, collegato a un Mac.

## Lettura a blocchi

Prologue Lab 1.1 e successivi aggiungono un comando di sola lettura. Korg ignora questo codice.

- Richiesta: `F0 42 3g 00 01 4B 7A mm ss ll hh F7`, con `ll hh` numero del blocco da 128 byte.
- Risposta: `F0 42 3g 00 01 4B 7B mm ss ll hh`, dati a 7 bit, somma su due byte da 7 bit, `F7`.
- I dati sono quelli del comando `1A`: dimensione, codice di controllo e unità.
- Con `mm` a 0 la risposta contiene la versione del comando: 2 con la 1.1, 3 con la 1.2 e la 1.3, 4 con la 1.4, 5 con la 1.5, 7 con Prologue MT Lab 1.7.

## Editor

- `7A 09 pp 00 00`: con `pp` da 0 a 2 il programma in uso, 336 byte in blocchi da 128; con 3 lo stato (impronta del programma, numero, modo, sequencer, effetti del Sub); da 4 a 6 il valore massimo di ogni parametro, che può dipendere dalle unità caricate.
- `7E`, poi gruppi di 5 byte: numero del parametro (7 + 7 bit) e valore (7 + 7 + 7 bit). Nessuna risposta: la pagina rilegge il programma.
- `79`, 13 caratteri e 11 caratteri: nome e valore da mostrare nella riga in basso sul display.
- `7A 08`: misuratore di carico.

Con il firmware Korg la pagina salva solo i nomi delle unità spezzate e lo dichiara. Per completarle si usa il [programma per Mac](BACKUP_DAL_MAC.md).

## Sequenze

Con Prologue Lab 1.2 il backup dei programmi comprende le loro sequenze, nel campo `sequenze`: numero del programma da 0 e dati in base64. Il ripristino le confronta come il resto e toglie quelle che nel file non ci sono. Un backup senza questo campo non le tocca. Nel librarian la sequenza segue il proprio programma.

- `7A 05 pp bb hh`: blocco `bb` della sequenza del programma `pp + 128 × hh`. Nessun dato se non c'è.
- `7A 06 00 00 00`: elenco dei programmi con sequenza, un bit ciascuno.
- `7C pp hh bb`, 128 byte a 7 bit, somma: scrive un blocco. Risposta `7D pp hh bb 01`. Il blocco 127, con la lunghezza su due byte, controlla e salva.
- `7A 07 00 00 00`: esito dell'ultima scrittura. 0 in corso, 1 riuscita, altri valori errore.

## Backup parziali

Il campo `parti` elenca che cosa contiene il file: `p` programmi con sequenze, Live Set, accordature e impostazioni, `4` oscillatori, `1` modulazioni, `2` delay, `3` riverberi. Se manca, il backup è completo. Confronto e ripristino toccano solo quelle parti.
