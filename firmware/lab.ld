/* punti del firmware Korg raggiunti dai raccordi */
K_TICK = 0x08027578;
K_SUONO = 0x0801cce8;
K_GRAFICA = 0x08040a2c;
K_STATO = 0x0800ffe4;
K_TASTI = 0x08040e34;
K_ROTELLA = 0x08040fbc;
K_PARAM = 0x08044538;
K_PROGRAMMA = 0x08040e18;
K_TIPO = 0x0801a1b0;
K_NOTA = 0x0801a222;
K_PIEGA = 0x0801f2a0;
K_MODULA = 0x08045970;
K_ATTESA = 0x080091f2;
K_PRENDI = 0x0804361c;
K_RIDAI = 0x08045fb0;
K_ENTRA = 0x0804cd18;
K_IMMAGINE = 0x080227e4;
K_PRIMA = 0x0804aeb0;
K_PULISCI = 0x08048d16;
VUOTO = 0xc07f8000;
ENTRY(i_tick)
SECTIONS {
  . = 0x08072AC0;
  .lab : { *(.text*) *(.rodata.nomi) *(.rodata*) }
  .vietato : { *(.data*) *(.bss*) *(COMMON) *(.got*) }
  ASSERT(SIZEOF(.vietato) == 0, "variabili fuori dalla SDRAM")
  ASSERT(. <= 0x0807B000, "spazio finito")
  /DISCARD/ : { *(.ARM.*) *(.comment*) *(.note*) }
}
