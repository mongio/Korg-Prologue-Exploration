# Specifica delle funzioni nuove

Niente di quanto segue è ancora stato scritto. I sei tipi di arpeggio Korg, il LATCH e tutti i comandi esistenti restano identici.

## HOLD

| Modo | Comando | Cosa fa |
|---|---|---|
| LATCH (Korg) | Pressione lunga su ON/LATCH | Tiene le note. Se hai lasciato tutti i tasti, l'accordo nuovo sostituisce il vecchio |
| HOLD +/− | SHIFT + ON/LATCH | Ogni tasto aggiunge la nota. Ripremuto, la toglie |
| HOLD + | SHIFT + ON/LATCH, seconda volta | Aggiunge sempre, non toglie mai |

La terza pressione spegne.

- Con l'arpeggiatore spento agisce sulle note suonate, con l'arpeggiatore acceso sull'arpeggio.
- HOLD + alla tastiera si comporta come il pedale sustain: un tasto ripremuto risuona con un nuovo attacco. In arpeggio una nota già presente resta una volta sola.
- Limiti: 20 note in lista, 8 voci sul prologue-8.

## Display

Ogni comando nuovo mostra per un po' il suo stato nella finestra grande, la stessa che Korg usa per il tipo di arpeggio.

## Scorciatoie proposte per i due timbri

| Comando | Funzione |
|---|---|
| SHIFT + OCTAVE − | Sub acceso/spento |
| SHIFT + OCTAVE + | Timbro da modificare: Main, Main+Sub, Sub |
| SHIFT + TEMPO | Layer, XFade, Split |
| SHIFT + knob PORTAMENTO | Bilanciamento Main/Sub (da verificare) |

## Tipi di arpeggio da aggiungere

- Come sul NTS-1 mkII: Fall Rise, Converge, Diverge, Conv-Div, Div-Conv, Stochastic.
- Come su [MTXT-1](https://github.com/mongio/nts1-mkii-firmware-lab): UP2 (salta una nota), RIP (ogni nota due volte).
- Ispirati all'Hydrasynth: su e giù con estremi ripetuti, Chord (l'accordo intero a ogni ottava).

Più avanti: modi d'ottava, swing, Length, Step Offset, ratchet con probabilità, avanzamento a colpi di TAP, frasi scritte apposta.

**Come viene salvato:** il tipo sta nel programma, con i valori 6–15 per quelli nuovi. I programmi esistenti non cambiano. Sul firmware Korg originale un tipo nuovo torna al predefinito.
