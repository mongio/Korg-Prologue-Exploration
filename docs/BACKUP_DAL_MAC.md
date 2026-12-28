# Backup completo dal Mac, prima di cambiare firmware

*[English](en/BACKUP_FROM_MAC.md)*

> Provato su un prologue-8 con sistema Korg 2.10 e un iMac Intel con macOS Ventura.

## Perché serve

Con il firmware Korg il prologue spedisce ogni unità logue in un unico messaggio SysEx, che può superare 37.000 byte. La sua coda USB ne contiene circa 1.500: quando si svuota a metà messaggio, sul Mac compare un `F7` di troppo. Chrome considera finito il messaggio e scarta il resto.

Programmi, Live Set e impostazioni sono messaggi corti e si leggono bene da Chrome. Per le unità c'è [`mac/Leggi-unita-prologue.command`](../mac/Leggi-unita-prologue.command), che riceve il MIDI senza passare dal browser e toglie gli `F7` in più. Funziona con il firmware Korg e manda **solo richieste di lettura**.

Con Prologue Lab 1.1 o successivo già installato questo passaggio non serve: le unità arrivano a blocchi e la pagina le legge da sola.

## 1. Leggere le unità

1. Accendi il prologue normalmente e collega il cavo USB. Chiudi Chrome, il Librarian Korg e gli altri programmi MIDI.
2. Scarica `Leggi-unita-prologue.command`. Non aprirlo con il doppio clic: macOS potrebbe bloccarlo.
3. Apri il **Terminale**, scrivi `bash` e uno spazio, trascina il file nella finestra e premi Invio. Se macOS chiede l'accesso alla cartella Download, consenti.
4. Aspetta la riga **«Tutto letto»**. Ogni unità viene letta due volte e accettata solo se le due letture coincidono.

Il risultato è `Prologue_unita_AAAA-MM-GG_OOMM.syx` nella cartella Download. Conservalo: contiene il codice di tutte le unità.

Se compare «NON LETTA», ripeti senza suonare e senza toccare i comandi. Per fermare il programma premi Ctrl + C.

## 2. Creare il backup completo

1. Apri la pagina Prologue MT Lab in Chrome, scheda **Backup**. Si costruisce con `python3 tools/costruisci.py`.
2. Apri «Se le unità arrivano spezzate» e scegli il file `.syx`.
3. Premi **Crea il backup completo**. Il messaggio finale deve iniziare con «Backup completo».

La pagina usa il codice del file solo per le unità che sul prologue hanno la stessa intestazione. Lo stesso file, aperto nel **Librarian** prima di «Leggi dal prologue», permette di esportare e copiare le unità.

## 3. Prima dell'aggiornamento

1. Copia il `.prologuelab` e il `.syx` anche su un altro disco.
2. Nella scheda **Ripristino** scegli il `.prologuelab`: deve comparire «File integro» con il numero giusto di programmi e unità.
3. Passa a [Installazione e recupero](INSTALLAZIONE.md).

## Il programma

Il sorgente è [`mac/leggi_unita.c`](../mac/leggi_unita.c). Il file `.command` contiene il programma già compilato per Mac Intel, con la sua impronta SHA-256 controllata a ogni avvio. Su Apple Silicon dovrebbe girare con Rosetta, ma non è stato provato. Si ricostruisce da Linux con `mac/costruisci.sh`, che lo mette in `build/`.
