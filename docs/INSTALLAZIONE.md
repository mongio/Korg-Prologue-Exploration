# Installazione e recupero

*[English](en/INSTALLATION.md)*

> Riuscita su un prologue-8, da Mac con Chrome.

Apri in **Chrome**, su Mac o PC, la [pagina Prologue MT Lab](https://mongio.github.io/Editor-Lab/prologue-mt-lab/1.7/). Puoi anche scaricarla e usarla senza rete.

La pagina non contiene firmware Korg. Per installare scarica «System Updater 2.10» per Win dal [sito Korg](https://www.korg.com/us/support/download/product/0/778/), anche se usi un Mac, e scegli lo ZIP nella scheda **Firmware**. La pagina accetta solo il file originale, riconosciuto dall'impronta SHA-256, e applica le modifiche nel browser. **Conserva lo ZIP**: serve anche per tornare all'originale.

## Prima

1. Con il prologue acceso normalmente, fai il backup di programmi e unità logue. Con il firmware Korg e un Mac segui [Backup completo dal Mac](BACKUP_DAL_MAC.md). Il formato è descritto in [Backup e ripristino](BACKUP.md).
2. Accendi tenendo premuto **[8]**. System deve essere 2.10, senza "-" accanto a pannello e voci. Altrimenti completa prima l'aggiornamento ufficiale.
3. Su macOS Catalina o successivi non usare il KORG USB-MIDI Driver: basta quello di Apple.

## Installazione

Nella scheda **Firmware**:

1. Chiudi gli altri programmi MIDI e collega il cavo USB direttamente al computer.
2. Accendi tenendo premuti **[6] + [8]**. Deve comparire "Version Up Mode".
3. Premi **Verifica collegamento**. Questo passo legge soltanto.
4. Scegli Prologue MT Lab 1.7 e installa. Non spegnere e non staccare il cavo.
5. Con "Completed!" sul display, spegni e riaccendi.

## Se qualcosa va storto

Spegni, riaccendi con **[6] + [8]**, scegli di nuovo il file Korg se hai chiuso la pagina, ripeti la verifica e installa **Originale Korg 2.10**. Se il firmware è incompleto, la pagina permette solo quello.

Non usare [5] o [6] insieme a [EXIT] + [SHIFT]: avviano l'aggiornamento di voci e pannello, per i quali non è stato verificato alcun recupero.

## Cosa è stato provato

Su un prologue-8 vero: installazione di Prologue Lab 1.1 da Korg 2.10 e poi della 1.2, della 1.3, della 1.4, della 1.5, della 1.6 di prova e di Prologue MT Lab 1.7. Le installazioni sono state fatte con la versione personale della pagina, che contiene già il file Korg. La scelta del file Korg è provata in Chrome e in emulazione. In emulazione, contro il bootloader Korg: installazione, ritorno all'originale, blocco danneggiato, cavo staccato e recupero. Restano fuori USB elettrico, alimentazione, memoria reale e pannello.
