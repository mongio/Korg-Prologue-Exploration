# Installazione e recupero

> Riuscita su un prologue-8, da Mac con Chrome.

La pagina `build/Prologue-Lab-0.6.html` si costruisce con `python3 tools/costruisci.py`. Contiene Prologue Lab 1.2, la build di prova e il firmware Korg originale. Va aperta come file locale in **Chrome**, su Mac o PC.

## Prima

1. Con il prologue acceso normalmente, fai il backup di programmi e unità logue. Con il firmware Korg e un Mac segui [Backup completo dal Mac](BACKUP_DAL_MAC.md). Il formato è descritto in [Backup e ripristino](BACKUP.md).
2. Accendi tenendo premuto **[8]**. System deve essere 2.10, senza "-" accanto a pannello e voci. Altrimenti completa prima l'aggiornamento ufficiale.
3. Su macOS Catalina o successivi non usare il KORG USB-MIDI Driver: basta quello di Apple.

## Installazione

Nella scheda **Firmware**:

1. Chiudi gli altri programmi MIDI e collega il cavo USB direttamente al computer.
2. Accendi tenendo premuti **[6] + [8]**. Deve comparire "Version Up Mode".
3. Premi **Verifica collegamento**. Questo passo legge soltanto.
4. Scegli il firmware e installa. Non spegnere e non staccare il cavo.
5. Con "Completed!" sul display, spegni e riaccendi.

## Se qualcosa va storto

Spegni, riaccendi con **[6] + [8]**, ripeti la verifica e installa **Originale Korg 2.10**. Se il firmware è incompleto, la pagina permette solo quello.

Non usare [5] o [6] insieme a [EXIT] + [SHIFT]: avviano l'aggiornamento di voci e pannello, per i quali non è stato verificato alcun recupero.

## Cosa è stato provato

Su un prologue-8 vero: installazione di Prologue Lab 1.1 da Korg 2.10. La 1.2 non è ancora stata installata. In emulazione, contro il bootloader Korg: installazione, ritorno all'originale, blocco danneggiato, cavo staccato e recupero. Restano fuori USB elettrico, alimentazione, memoria reale e pannello.
