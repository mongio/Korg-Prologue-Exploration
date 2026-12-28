# Prologue MT Lab 1.7: commands

*[Italiano, with technical notes](../PROLOGUE_MT_LAB.md)*

> Called Prologue Lab up to 1.6. Version 1.7 runs on a single prologue-8, in short sessions so far: the editor and program changes in PLAY have been tried there. Choosing effects between Main and Sub, and everything else, is checked only in emulation. At power-on, "MT" appears next to the Korg logo.

"Program knob" is the PROGRAM/VALUE knob. Nothing Korg assigned to the panel has been removed.

## Sequencer

1 to 64 steps on eight pages, up to 8 notes per step. Steps from 1/32 to 1/1, including 1/16T, 1/8T and 1/4T triplets. Directions: Forward, Reverse, Bounce, Stochastic, Random. It follows Korg's tempo, SYNC and MIDI clock.

| Command | Function |
|---|---|
| SHIFT + EDIT MODE | enters the SEQ page; again, leaves and stops |
| EXIT | leaves, the sequence keeps playing |
| WRITE | opens the program write page; after saving or canceling you are back in SEQ, the sequence keeps playing |
| EDIT MODE | stopped: real time, step, off. While playing: record on/off |
| ON/LATCH | start, stop |
| 1–8, RANGE | steps, page |
| TYPE | real time: erases while held; step: rest or tie |
| SHIFT + TYPE | motion on/off |
| SHIFT + 1–8 and program knob | Length, Step, direction, Swing, Gate, destination, Smooth, Clear |
| SHIFT + 2 twice | quantize |
| SHIFT + 6 twice | what gets recorded: Rec Keys (the keys) or Rec Arp (the arpeggiator notes) |

- **Destination** (SHIFT + 6): Play Keys, Play Main or Play Sub. Use it to run a sequence on one timbre while you play the other.
- **Quant OFF**: notes play exactly when they were recorded, even with long steps. Swing has no effect then. The exact timing is always recorded, so you can change Quant later.
- **Step recording**: the chord goes into the step, which advances when all keys are released.
- **Motion**: eight parameters, 4 points per step. It acts on the sound and does not change the program. When off, nothing is recorded.
- **Pitch bend and modulation**: the wheels, or MIDI, record into two lanes of their own, on top of the eight for knobs. On playback they only affect the timbres the sequence plays. At Stop the real wheel position applies again. Motion turns them on and off. Firmware 1.2 and 1.3 cannot read a sequence that contains wheels and show that program without a sequence.
- **Rec Arp**: with the arpeggiator on, the notes it plays go into the sequence one by one. Real time only; step recording always takes the keys. To hear the sequence alone, turn the arpeggiator off outside the SEQ page. It goes back to Rec Keys at power-off.
- Nothing is ever recorded outside the SEQ page.

## MIDI

Three items at the end of GLOBAL 5, saved automatically.

| Item | Function | Default |
|---|---|---|
| MIDI Rx StartStop | the sequence follows Start, Continue and Stop, if Clock Source follows MIDI | On |
| MIDI Tx Seq/Arp | sends sequence and/or arpeggiator notes with velocity: Off, SEQ, ARP, SEQ+ARP | Off |
| MIDI Tx StartStop | sends Start and Stop with the sequence, except when following MIDI clock | Off |

Notes go out over USB and MIDI OUT on the prologue's own channel, after the internal voices have started. With ARP, the keys feeding the arpeggio are not sent. Bend, modulation and motion from the sequence are not sent.

## One sequence per program

The bottom line of the display shows state, step, length and tempo (or MIDI/SYNC with an external clock). When you move a control it gives way to the parameter, then returns. The waveform stays visible above.

WRITE saves the program and its sequence to the chosen slot. Changing program loads the new sequence. In PLAY it carries on from the same step, at the new program's tempo; if that program has no sequence, PLAY stays on, silent. While recording, the sequencer stops instead.

An unsaved sequence blocks program changes from the panel ("SEQ Unsaved"): WRITE saves it, EXIT twice within 5 seconds discards it. In versions up to 1.4 these two keys were swapped: WRITE twice discarded the sequence. MIDI Program Change always goes through and discards it.

- A sequence full of notes and movements may not fit: recording stops first, with "SEQ Full" or "Motion Full".
- "SEQ No Mem" means that memory area holds data Prologue MT Lab does not recognise, so it is left alone.
- The Korg Librarian cannot see sequences. The Prologue MT Lab page saves them in its backup.

## HOLD

SHIFT + ON/LATCH: HOLD +/- (playing a note again removes it), HOLD + (playing it again does not), off. It works for both keyboard and arpeggio. Korg's LATCH is not affected.

**Note limit**: hold SHIFT + ON/LATCH and turn the program knob, from 1 to 14 ("HOLD Max 6"). Beyond the limit a new note replaces the oldest. Keys you are still holding are never removed: the count is trimmed when you release them. The value applies to all programs. A limit below 14 is shown next to the mode: "HOLD + 6".

## Two timbres

The same controls as on the prologue 16 panel, using the same Korg functions. WRITE saves them in the program.

| Command | Function | On the 16 |
|---|---|---|
| SHIFT + OCTAVE − | Sub on/off | SUB ON |
| SHIFT + OCTAVE −, long press | load a program as the Sub | PGM FETCH |
| SHIFT + OCTAVE + | edit Main, Main+Sub, Sub | EDIT TIMBRE |
| SHIFT + TEMPO | Layer, XFade, Split | TYPE |
| hold SHIFT + TEMPO and press a key | sets the split point and switches to Split | — |
| SHIFT + PORTAMENTO knob | Main/Sub balance | MAIN/SUB BALANCE |

With the Sub off, the edit and type commands show "No Sub" and change nothing.

## Effects from Main or Sub

The prologue has one MOD effect and one DELAY/REVERB for the whole program, normally those of the Main. Two items added to PROGRAM EDIT 8, EFFECTS, choose which of the two programs they come from.

| Item | Choice |
|---|---|
| MOD From | Main or Sub |
| DL/RV From | Main or Sub |

- The chosen effect goes only to the timbre it comes from. Korg's own "Mod Effect" and "Delay/Reverb" items extend it to the other one.
- PGM FETCH brings in the Sub's effects and WRITE saves them. "Main only" means they are not known: this happens with programs made before 1.7. Load the Sub again once.
- They are stored after the program's sequence, so the page includes them in its backup. Versions up to 1.6 ignore them.
- Two delays or reverbs at once, one per timbre, are not available: there is no processor headroom.

## Real-time editor

The page's Editor tab reproduces the panel and shows every parameter of the current program, including those the prologue keeps in menus. It works both ways: what you move on screen sounds at once and opens Korg's own windows on the display, and what you move on the prologue moves the screen. Changes stay in the current program until you press WRITE. Parameters go through the same function as the knobs, so they are also sent as CCs if MIDI Tx CC is on.

The Load tab measures how much processing time the effects use.

## Arpeggios

After Korg's six types: Fall Rise, Converge, Diverge, Conv-Div, Div-Conv, Stochastic, Up 2, Repeat, Up/Down, Chord. A program saved with one of these types goes back to the default type on the stock firmware.
