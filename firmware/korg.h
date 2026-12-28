/* Indirizzi del firmware Korg prologue 2.10 usati dal codice aggiunto. Funzioni in modalita Thumb. */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16;
typedef unsigned int u32; typedef int s32;
#define B(a)  (*(volatile u8 *)(a))
#define H(a)  (*(volatile u16 *)(a))
#define W(a)  (*(volatile u32 *)(a))
#define K(a)  ((a) | 1u)

#define STATO        B(0x20000088)          /* 3 = strumento acceso normalmente */
#define MODO         B(0x200115a6)          /* 1 = pagina normale di esecuzione */
#define SUONO        (MODO == 1 || MODO == 12)   /* 12 = la stessa pagina con l'elenco SHIFT COMMANDS, aperto tenendo SHIFT da solo */
#define k_shift_usato ((void (*)(void))K(0x0804293c))   /* SHIFT serve a una combinazione: l'elenco non si apre, o si chiude */
#define OCCUPATO     B(0x2001149c + 6)      /* scrittura, trasferimento o altro in corso */
#define SHIFT        B(0x200115a8)
/* codici dei tasti, dalla tabella Korg a 0x08041D78 (fino alla 1.4 questi due erano scambiati) */
#define TASTO_EXIT   0x09
#define TASTO_WRITE  0x0a
#define CICLI        W(0xe0001004)              /* contatore di cicli a 180 MHz, acceso da Korg all'avvio */
#define VUOTO_C      W(0xc07f8000)              /* tempo a vuoto, stessa cella di VUOTO in lab.ld */
#define ANNULLATO    B(0x2000008a)              /* avvio interrotto: niente pagina di suono */
#define ORA          (W(W(0x20014638 + 0xc) + 0x24))   /* contatore a 1 MHz */

/* note */
#define CODA_IN      B(0x20015416)
#define CODA(i)      H(0x20015316 + 2 * (i))  /* 14-15 porta, 7-13 nota, 0-6 velocity */
#define SUB_ON       B(0x20007064 + 0x12)
#define SPLIT        B(0x20007064 + 0x14)
#define TIPO_SUB     B(0x20007064 + 0x95)     /* 2 = split */
#define SUB_ALTO     B(0x20007064 + 0x9a)
#define k_tasto_on   ((void (*)(u32, u32))K(0x080197ec))
#define k_tasto_off  ((void (*)(u32))K(0x080197fa))
#define k_voce_on    ((s32 (*)(u32, u32, u32, u32))K(0x0801b21c))   /* porta, parte, nota, velocity */
#define k_voce_off   ((void (*)(u32, u32, u32))K(0x0801b7c0))

/* arpeggiatore */
#define ARP          0x20007100
#define ARP_N        B(ARP + 0xb9)
#define ARP_RANGE    B(ARP + 0xa4)
#define ARP_PRIMO    B(ARP + 0xb8)
#define ARP_PARTI    B(ARP + 0xc2)
#define ARP_LATCH    B(ARP + 0xa1)
#define ARP_OUT      0x2001541c               /* anello di 32 note verso l'uscita */
#define ARP_OUT_I    B(0x2001543c)

/* SysEx in ingresso e USB in uscita */
#define SYSEX_POS(p) H(0x20005680 + 0x1c * (p) + 0x10)              /* posizione nel messaggio: 1 = primo byte dopo F0 */
#define k_sysex      ((u32 (*)(u32, u32))K(0x08014c0c))             /* porta, byte */
#define k_canale     ((u32 (*)(void))K(0x08043cb8))
#define k_usb        ((u32 (*)(u32, u32))K(0x08016b58))             /* cavo, byte */
#define k_usb_libero ((u32 (*)(void))K(0x08016f3c))                 /* byte SysEx che entrano nella coda */

/* parametri */
struct par { u32 f, nome, nome2; u16 off, sub, min, max, pre, sempre; u8 timbro, _a, _b, _c; };
#define PAR          ((const volatile struct par *)0x20000388)
#define TIMBRO       B(0x200115d8 + 0x164)
#define UN_TIMBRO    B(0x200115d8 + 0x2b8)
#define VM_DEPTH     0x44                   /* VOICE MODE DEPTH */
#define VM_MUTO      B(0x20007714 + 0x7ee)  /* 1 = il prossimo cambio non apre la finestra; Korg lo usa in 0x08020990 */
#define k_leggi      ((u32 (*)(u32, u32))K(0x08044354))             /* timbro, parametro */

/* display e LED */
#define k_scritta    ((void (*)(u32, const char *, u32, u32))K(0x080479d4))
#define POPUP_MS     W(0x2001220c + 0xc)
#define POPUP_TIPO   B(0x2001220c + 4)      /* finestra Korg aperta, 0 = nessuna */
#define STILE_POPUP(t) B(0x08068adc - 1 + (t))   /* 1-4 riquadri, 5 striscia in basso, 6 striscia al centro, 7 due strisce su due strati */
#define POPUP_DA     W(0x20012110)          /* quando si e aperta o aggiornata */
#define k_al_pannello ((u32 (*)(u32, const u8 *, u32))K(0x080217c0))  /* 0, byte, quanti: tutti o nessuno; 0 = coda piena */
#define T_TEMPO      0x17                   /* parametro: battiti al minuto per dieci */
#define k_led        ((void (*)(u32, u32, u32))K(0x08047f1c))       /* strato, LED, acceso */
#define k_led_tasto  ((void (*)(u32, u32, u32))K(0x08047fcc))       /* strato, tasto 0-7, acceso */
#define LED_BASE     W(0x20012118)
#define k_led_latch  ((void (*)(u32))K(0x080465a0))
#define k_dialogo    ((u32 (*)(u32))K(0x0804b748))
#define k_bloccato   ((u32 (*)(void))K(0x080212d4))
#define k_live       ((u32 (*)(void))K(0x0804e588))

/* programmi: numero corrente, elenco mostrato sul pannello, scelta con la manopola e con i tasti, scrittura */
#define PROGRAMMA    H(0x2001220c)
#define ELENCO       W(0x20013c8c + 0x10)
#define ELENCO_I     H(0x20013c8c + 0x14)
#define ELENCO_N     H(0x20013c8c + 0x16)
#define k_scegli     ((u32 (*)(s32))K(0x080429a2))                  /* 1 = programma cambiato */
#define k_preferito  ((void (*)(void))K(0x08041bcc))
#define k_scrivi_programma ((u32 (*)(u32, u32))K(0x08043644))       /* posto, 8 = programma in uso; 1 = scritto */

/* memoria esterna, con la protezione Korg per l'uso da piu compiti. 0 = riuscito */
#define k_leggi_flash ((u32 (*)(u32, void *, u32))K(0x0801730c))
#define k_scrivi     ((u32 (*)(u32, const void *, u32))K(0x08017338))
#define k_cancella   ((u32 (*)(u32))K(0x08017364))                  /* settore da 4 KB */

/* menu GLOBAL: valore, limiti e scrittura di una voce; numero in testo */
#define k_globale        ((s32 (*)(u32))K(0x08043b88))
#define k_globale_min    ((s32 (*)(u32))K(0x08043b58))
#define k_globale_max    ((s32 (*)(u32))K(0x08043b70))
#define k_globale_scrivi ((void (*)(u32, s32, u32))K(0x08043ba8))
#define k_prog_leggi     ((u32 (*)(u32, u32))K(0x080455c8))            /* timbro, parametro del programma */
#define k_prog_min       ((u32 (*)(u32))K(0x0804560c))
#define k_prog_max       ((u32 (*)(u32))K(0x080455f0))
#define k_param          ((void (*)(u32, u32, u32))K(0x080458d4))      /* cambia un parametro come dal pannello */
#define k_pannello(id, v) ((void (*)(u32, u32, u32, u32, s32))K(0x08044a54))(id, 1, v, 1, -1) /* come una manopola: in Main+Sub cambia tutti e due i timbri */
#define k_applica        ((void (*)(u32, u32, u32))K(0x08044df0))      /* timbro, parametro, 0: manda al suono il valore del programma */
#define k_mostra         ((void (*)(u32, u32, u32, u32))K(0x08046ab0)) /* finestra di una manopola: parametro, valore, manopola, 0 */
#define k_scatto         ((void (*)(u32, u32, u32, u32))K(0x08046d98)) /* finestra di un interruttore: numero, valore, 0, 1 se e quello salvato */
#define MANOPOLE         (0x080684d0 + 0x64)                          /* parametro di ciascuna delle 35 manopole */
#define k_numero         ((void (*)(char *, s32))K(0x080418f4))

/* due timbri: parametri del programma con le funzioni usate dai menu e dal pannello del 16 */
#define k_imposta    ((void (*)(u32, u32, u32))K(0x080458d4))       /* 0, parametro, valore */
#define k_tasto_sub  ((void (*)(void))K(0x08042974))                /* tasto SUB ON del 16 */
#define k_tasto_lungo ((void (*)(u32))K(0x08042480))                /* pressione lunga; 0x14 = PGM FETCH */
#define SUB_LUNGO    B(0x20011594 + 0x11)
/* arpeggiatore: parametro acceso/spento e coda delle note che suona */
#define ARP_ACCESO   0x3d
#define ARP_USCITA(i) B(0x2001541c + (i))
#define ARP_USCITE   B(0x2001543c)

/* note, Start e Stop in uscita: le funzioni della tastiera e del clock, nel compito del suono */
#define k_midi_on    ((void (*)(u32, u32))K(0x08016462))
#define k_midi_off   ((void (*)(u32))K(0x0801651c))
#define k_tempo_reale ((void (*)(u32))K(0x08015720))
#define CLOCK_MIDI   (B(0x20006f10 + 1) > 1)                        /* si segue il clock MIDI */
#define CLOCK_INTERNO (B(0x20006f10) <= 1)                          /* nessun SYNC in ingresso */
#define CLOCK_CONTA  B(0x20006f10 + 0x45)                           /* tick al prossimo clock MIDI, da 12 a 1 */
/* rotelle */
#define BEND         0x20007714
#define BEND_TIMBRI  B(BEND)
#define BEND_VOCI    B(BEND + 0x5a4)
#define BEND_VIVO    ((s32)(s16)H(BEND + 0x7c0))
#define BEND_RIFARE  (BEND + 0x7c2)
#define BEND_SU(t)   B(BEND + 0x7c6 + (t))
#define BEND_GIU(t)  B(BEND + 0x7c8 + (t))
#define BEND_ORA     0x20007ee0
#define k_bend       ((u32 (*)(u32, s32))K(0x08025fe2))             /* voci, valore */
#define PROGRAMMA_ORA 0x200115d8
#define MW_ASSEGNATO(t) B(0x2001172c + 8 * (t))
#define MW_VIVA      H(PROGRAMMA_ORA + 0x8a4)                       /* posizione + 1; 0 = mai mossa */
#define k_valore     ((u32 (*)(u32, u32, u32))K(0x08044100))        /* timbro, parametro, programma */
#define k_mw_gate    ((void (*)(u32, s32))K(0x0801ae48))
