/* Raccordi tra il codice Korg e prologue_lab.c */
  .syntax unified
  .thumb
  .section .text.innesti,"ax"
  .macro FN n
  .global \n
  .type \n,%function
  .thumb_func
\n:
  .endm

FN i_tick
  push {r4, lr}
  bl K_TICK
  bl tick
  pop {r4, pc}
FN i_suono
  push {r4, lr}
  bl suono
  pop {r4, lr}
  b.w K_SUONO
FN i_grafica
  push {r4, lr}
  bl editor
  bl grafica
  pop {r4, lr}
  b.w K_GRAFICA
FN i_avvio
  push {r0, lr}
  bl avvio
  pop {r0, lr}
  b.w K_STATO
FN i_tasti
  push {r0-r3, r4, lr}
  bl pannello
  cmp r0, #0
  pop {r0-r3, r4, lr}
  beq 1f
  bx lr
1: b.w K_TASTI
FN i_rotella
  push {r0-r3, r4, lr}
  bl rotella
  cmp r0, #0
  pop {r0-r3, r4, lr}
  beq 1f
  bx lr
1: b.w K_ROTELLA
FN i_param
  push {r0-r3, r12, lr}
  ldr r12, [sp, #24]
  push {r12, lr}
  bl param
  add sp, #8
  pop {r0-r3, r12, lr}
  push.w {r4-r11, lr}
  b.w K_PARAM
FN i_programma
  push {r0-r3, r4, lr}
  bl cambio_programma
  pop {r0-r3, r4, lr}
  b.w K_PROGRAMMA
/* ingresso delle due funzioni Korg delle rotelle: bend (origine, valore, ..) e modulation (valore, sorgente, vera) */
FN i_piega
  push {r0-r2, lr}
  movs r0, #0
  bl mossa
  ldm sp, {r0-r2}
  bl 1f
  str r0, [sp]
  movs r0, #0
  bl rimessa
  pop {r0-r2, pc}
1: push.w {r3-r11, lr}
  b.w K_PIEGA
FN i_modula
  push {r0-r2, lr}
  bl mossa_mod
  ldm sp, {r0-r2}
  bl 1f
  str r0, [sp]
  ldr r0, [sp, #4]
  uxtb r0, r0
  bl rimessa_mod
  pop {r0-r2, pc}
1: push.w {r4-r11, lr}
  b.w K_MODULA
/* al posto di ldrb.w r5, [r3, #0x64]: r3 = tabella + knob, r5 = parametro */
FN i_knob
  push {r0-r3, lr}
  ldrb.w r0, [r3, #0x64]
  bl knob
  mov r5, r0
  pop {r0-r3, pc}
/* al posto di ldrb.w r3, [r6, #0x8d] nei tre rami di tempo reale: r4 = messaggio - F8 */
FN i_midi
  push {r4, lr}
  mov r0, r4
  bl midi_tempo
  ldrb.w r3, [r6, #0x8d]
  pop {r4, pc}
/* dentro il passo dell'arpeggiatore: r3 = tipo, r4 = stato, [sp,#4] = ottava */
FN i_tipo
  cmp r3, #5
  bhi 1f
  b.w K_TIPO
1: mov r0, r3
  bl arpeggio
  uxtb r2, r0
  mov r8, r2
  lsls r7, r2, #3
  ubfx r5, r0, #8, #8
  str r5, [sp, #4]
  mov.w r6, #-1
  mov r9, r6
  b.w K_NOTA
/* ---- misuratore di carico ----
   Compito audio, priorita massima: tra un'attesa e la successiva sta lavorando a un blocco. */
FN i_audio
  push {r4, lr}
  mov r4, r0
  bl audio_fine
  mov r0, r4
  bl K_ATTESA
  mov r4, r0
  bl audio_inizio
  mov r0, r4
  pop {r4, pc}
/* Compito a vuoto, al posto del salto su se stesso di Korg: somma il tempo in cui nessun altro lavora.
   Non usa la pila e non chiama niente. Un giro piu lungo di 100 cicli vuol dire che qualcuno ha interrotto: non conta. */
FN vuoto
  ldr r0, =0xe0001004
  ldr r3, =VUOTO
  ldr r8, =0x20000088
  movs r2, #0
  movs r7, #0
  ldr r1, [r0]
1: ldr r5, [r0]
  subs r6, r5, r1
  mov r1, r5
  cmp r6, #100
  it lo
  addlo r2, r6
  adds r7, #1
  lsls r6, r7, #24
  bne 1b
  ldrb r6, [r8]
  cmp r6, #3
  it eq
  streq r2, [r3]
  b 1b
  .ltorg
/* ---- MT sul logo ---- */
FN i_logo
  push {r4, lr}
  bl K_IMMAGINE
  bl mt_mostra
  pop {r4, pc}
FN i_prima
  push {r0, lr}
  bl mt_togli
  pop {r0, lr}
  b.w K_PRIMA
FN i_errore
  push {r0, lr}
  bl mt_togli
  pop {r0, lr}
  b.w K_PULISCI
/* ---- PGM FETCH: il programma scelto per il Sub sta a 0xC079E6A0 dopo K_PRENDI ---- */
FN i_prendi
  push {r4, lr}
  bl K_PRENDI
  ldr r0, =0xc079e6a0
  bl fx_presi
  pop {r4, pc}
FN i_ridai
  push {r4, lr}
  bl K_RIDAI
  bl fx_ridati
  pop {r4, pc}
FN i_entra
  push {r0, lr}
  bl fx_inizio
  pop {r0, lr}
  b.w K_ENTRA
  .ltorg
