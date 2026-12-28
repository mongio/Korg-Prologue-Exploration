/* Prologue MT Lab: sequencer in tempo reale con motion, HOLD +/- e HOLD +, tipi di arpeggio aggiunti.
   Gira accanto al firmware Korg 2.10. Tutto lo stato sta nella SDRAM non usata da Korg.
   Compiti: suono (tick, suono), pannello (pannello, rotella, param) e principale (grafica). */
#include "korg.h"
#define STEP 64
#define NOTE 8
#define KNOB 8                                         /* corsie per i knob */
#define FX_N 24                                        /* byte del programma che descrivono gli effetti, vedi fx_dove */
#define CORSIE 10                                      /* piu le due rotelle: 8 bend, 9 modulation */
#define ROTELLE 0xf0                                   /* numero di parametro delle rotelle: 0xf0, 0xf1 */
#define SUBS 4
#define PUNTI (STEP * SUBS)
#define MAGIA 0x31514553u
#define USA __attribute__((used, noinline))

struct nota { u8 n, v, salta; s8 dove; u16 gate; };         /* dove, gate: settantaduesimi di passo */
struct passo { u8 num; struct nota n[NOTE]; };
struct corsia { volatile u8 usata, par, timbri, calda, via; u8 applicata; u16 resto, vivo, ultimo; volatile u32 valido[PUNTI / 32]; volatile u16 v[PUNTI]; };
/* tutto quello che si salva con il programma */
struct seq {
  volatile u8 lun, ris, dir, dest, morbido, motion, quant; volatile s8 swing; volatile u8 gate; volatile u32 attivi[2];
  struct passo p[STEP]; struct corsia c[CORSIE];
  /* effetti dell'altro timbro: noti = 1 se si conoscono; da_sub bit 0 MOD, bit 1 DELAY/REVERB: quelli in uso vengono dal Sub */
  u8 noti, da_sub, fx[FX_N];
};
struct evento { u8 par, timbri; u16 v; };
struct suona { u8 on, n, parti; u32 fine; };
struct aperta { u8 on, n, passo; u32 da; };

/* carico dall'ultimo azzeramento; tempi in cicli a 180 MHz salvo dove scritto. Un blocco audio: 64 campioni, 240000 cicli */
struct carico {
  u32 da, blocchi, somma, somma_alta, picco, oltre;    /* da: microsecondi dall'azzeramento; oltre: blocchi piu lunghi del loro tempo */
  u32 libero, libero_alto;                             /* tempo in cui nessun compito lavorava */
  u32 tasti;                                           /* massima distanza, in microsecondi, tra due giri di tasti, arpeggiatore e sequenza */
  u32 fasce[21];                                       /* blocchi per fascia del 5%; l'ultima e il 100% e oltre */
};
struct stato {
  u32 magia;
  /* comandi e impostazioni, scritti dal pannello */
  volatile u8 seq, play, rec, attesa, pagina, cancella, scelta, conferma, bersaglio;
  volatile u8 c_play, c_stop, c_midi, c_note, c_motion;     /* richieste al compito del suono; c_motion: corsia+1, 99 = tutte */
  volatile u8 pieno, detto;                            /* avviso di memoria piena: 1 motion, 2 note; una volta per registrazione */
  /* registrazione a passi */
  volatile u8 passi, qui, c_pausa, avanza; u8 accordo, lega; u32 tasti[4];
  /* sequenza in uso e sequenza che sta arrivando */
  struct seq *volatile q; struct seq banco[2];
  volatile u8 sporca, colma, fermo, riparti, c_cambia, blocco; volatile u16 carica, salva; u32 t_blocco, t_peso, t_fresco; u8 fresco;
  /* riga di stato in basso sul display; torna: 1 = aperta la pagina WRITE da SEQ, 2 = la pagina WRITE si e vista */
  u8 riga, riga_tipo; volatile u8 torna; u32 riga_da, t_riga, t_torna; char riga_a[14], riga_b[12];
  u32 mangiati, t_scelta, t_led, t_motion, led_prima; u8 tick_grafica;
  /* posizione, scritta dal compito del suono */
  volatile u8 passo, dopo; volatile u16 t; u8 verso; volatile u8 avviato; u32 orologio, caso; u8 letti;
  struct suona s[24]; struct aperta a[24];
  /* motion */
  struct evento e[16]; volatile u8 e_in, e_out;
  volatile u16 mossa[2];                               /* rotelle mosse dal vivo: valore + 1, per il compito del suono */
  volatile s32 ruota_v[2]; volatile u8 ruota_t[2];     /* valore della sequenza e timbri a cui e applicato */
  /* uscita MIDI: tx bit 0 sequenza, bit 1 arpeggiatore; fuori[] = chi tiene la nota: 1 tasti, 2 sequenza, 4 arpeggiatore */
  volatile u8 tx, tx_start; u8 tx_ora, partito, fuori[128], arp_fuori, in_coda, coda_n[64], coda_v[64], coda_chi[64];
  /* hold */
  volatile u8 hold; volatile u8 giu[128], tenuta[128], via[128]; u32 quando[128], conto;
  volatile u8 tenute, da_togliere;                     /* limite di note tenute, 1-14; via[] = da togliere anche con il LATCH */
  /* SHIFT + ON, TEMPO, OCTAVE -: agiscono al rilascio, salvo che nel frattempo siano serviti ad altro */
  volatile u8 tenuto, usato, split; u32 t_tenuto;
  /* arpeggio */
  u32 arp_pos; s32 arp_k; volatile u8 sorgente; u8 arp_letti, da_arp;      /* sorgente: 1 = si registra cio che suona l'arpeggiatore */
  char testo[24];
  /* SysEx ricevuto e sequenze scambiate con il computer */
  u8 sx[180], sx_n; volatile u8 rx_chiedi, rx_esito; u16 rx_posto, rx_lun; u32 rx[352], uscita[32];
  /* archivio */
  volatile u8 archivio, scrivendo, esito, trasporto, opzioni;    /* trasporto: Start e Stop MIDI ascoltati */
  u8 usati[64]; u32 t_opzioni, pacco[340], settore[1024];
  /* effetti all'inizio di PGM FETCH, da rimettere se si annulla */
  u8 fx_salvo, fx_noti, fx_da, fx_altri[FX_N], fx_uso[FX_N];
  /* editor: parametri dalla pagina, e quello appena cambiato da mostrare nella riga in basso */
  volatile u8 ed_in, ed_out; volatile u16 ed_id[32], ed_v[32]; char ed_a[14], ed_b[12]; u32 t_ed;
  /* cambio di programma in PLAY: la posizione va avanti in silenzio */
  volatile u8 muto; u32 saltati;
  volatile u8 mt;                                      /* MT forse ancora sul display: da togliere */
  /* misuratore di carico: scritto dal compito audio, letto dalla pagina */
  volatile u8 azzera; u32 au_da, au_vuoto, t_suono; struct carico car;
};
#define S ((struct stato *)0xC07F0000)
#define Q (S->q)
static inline int pronto(void) { return STATO == 3 && S->magia == MAGIA; }

/* ---- testo ---- */
static char *metti(char *d, const char *s) { while (*s) *d++ = *s++; *d = 0; return d; }
static char *numero(char *d, s32 v) {
  if (v < 0) { *d++ = '-'; v = -v; }
  if (v >= 100) *d++ = '0' + v / 100;
  if (v >= 10) *d++ = '0' + v / 10 % 10;
  *d++ = '0' + v % 10; *d = 0; return d;
}
static void mostra(const char *s) {                    /* al massimo 11 caratteri: oltre, il display lascia pezzi di lettere */
  k_scritta(5, s, 0, 0);
  if (POPUP_MS == 1000) POPUP_MS = 1500;
}

/* ---- parti suonate da una nota del sequencer: le stesse che suonerebbe la tastiera, o una fissa ---- */
static u32 parti(u32 n) {
  if (!SUB_ON || Q->dest == 1) return 1;
  if (Q->dest == 2) return 2;
  if (TIPO_SUB != 2) return 3;
  return (n < SPLIT) == !SUB_ALTO ? 2 : 1;
}
#define PORTA 2      /* priorita piu bassa: la tastiera puo sempre prendere le voci */
/* ---- uscita MIDI delle note, con le funzioni Korg dei tasti e nello stesso compito: prima suonano le voci, poi parte il messaggio ---- */
static void esce(u32 n, u32 v, u32 chi) {
  if (v) {
    if (S->fuori[n]) k_midi_off(n);                    /* gia accesa: va ribattuta */
    if (chi == 4 && !(S->fuori[n] & 4)) S->arp_fuori++;
    S->fuori[n] |= chi; k_midi_on(n, v);
  } else if (S->fuori[n] & chi) {
    if (chi == 4) S->arp_fuori--;
    S->fuori[n] &= ~chi; if (!S->fuori[n]) k_midi_off(n);
  }
}
static void svuota(void) { for (u32 i = 0; i < S->in_coda; i++) esce(S->coda_n[i], S->coda_v[i], S->coda_chi[i]); S->in_coda = 0; }
static void accoda(u32 n, u32 v, u32 chi) {
  if (n > 127 || (!(S->tx & chi >> 1) && (v || !S->fuori[n]))) return;
  if (S->in_coda == 64) svuota();
  S->coda_n[S->in_coda] = n; S->coda_v[S->in_coda] = v; S->coda_chi[S->in_coda++] = chi;
}
static void rilascia(u32 chi) { for (u32 n = 0; n < 128; n++) if (S->fuori[n] & chi) esce(n, 0, chi); }
static void manda_midi(void) {                         /* a fine giro */
  svuota();
  if (S->tx != S->tx_ora) {
    S->tx_ora = S->tx;
    if (!(S->tx & 1)) rilascia(2);
    if (!(S->tx & 2)) rilascia(4);
  }
  if (S->arp_fuori && (!ARP_PARTI || !ARP_N)) rilascia(4);      /* arpeggiatore spento o svuotato: nulla resta acceso fuori */
}
/* tasti del prologue. Con l'arpeggiatore in uscita il tasto che lo alimenta non esce: escono le note dell'arpeggio */
USA void midi_on(u32 n, u32 v) {
  if (!pronto() || !S->tx || n > 127) { k_midi_on(n, v); return; }
  u32 q = !SUB_ON ? 1 : TIPO_SUB != 2 ? 3 : (n < SPLIT) == !SUB_ALTO ? 2 : 1;
  if (S->tx & 2 && !(q & ~ARP_PARTI)) return;
  esce(n, v, 1);
}
USA void midi_off(u32 n) { if (pronto() && n < 128 && S->fuori[n]) esce(n, 0, 1); else k_midi_off(n); }
/* Start e Stop: solo con il clock del prologue o SYNC. Con il clock MIDI comanda chi lo manda */
static void parte(void) {
  if (!S->tx_start || CLOCK_MIDI) return;
  k_tempo_reale(0xfa); S->partito = 1;
  if (CLOCK_INTERNO) CLOCK_CONTA = 2;                  /* il primo clock dopo Start cade un tick dopo il primo passo */
}
static void finita(void) { if (S->partito) { S->partito = 0; k_tempo_reale(0xfc); } }

static void zitta(struct suona *x) {
  if (x->parti & 1) k_voce_off(PORTA, 0, x->n);
  if (x->parti & 2) k_voce_off(PORTA, 1, x->n);
  x->on = 0; accoda(x->n, 0, 2);
}
static void zitte(void) { for (u32 i = 0; i < 24; i++) if (S->s[i].on) zitta(&S->s[i]); }
static void accendi(u32 n, u32 v, u32 dura) {
  struct suona *x = 0; u32 q = parti(n);
  for (u32 i = 0; i < 24; i++) {
    struct suona *y = &S->s[i];
    if (y->on && y->n == n) zitta(y);
    if (!y->on && !x) x = y;
  }
  if (!x) { x = &S->s[0]; zitta(x); }
  if (q & 1) k_voce_on(PORTA, 0, n, v);
  if (q & 2) k_voce_on(PORTA, 1, n, v);
  if (S->tx & 1) accoda(n, v, 2);
  x->n = n; x->parti = q; x->fine = S->orologio + (dura ? dura : 1); x->on = 1;
}

/* ---- sequenza ---- */
static const u16 tempi[9] = { 36, 48, 72, 96, 144, 192, 288, 576, 1152 };   /* tick per passo: 72 = un sedicesimo */
static inline u32 durata(void) { return tempi[Q->ris]; }
static inline u32 attivo(u32 p) { return Q->attivi[p >> 5] >> (p & 31) & 1; }
static u32 caso(void) { u32 x = S->caso; x ^= x << 13; x ^= x >> 17; x ^= x << 5; return S->caso = x; }
static s32 scarto(u32 p) { return p & 1 ? (s32)durata() * Q->swing / 100 : 0; }
static int aperta(u32 n) { for (u32 i = 0; i < 24; i++) if (S->a[i].on && S->a[i].n == n) return 1; return 0; }
/* istante della nota rispetto al proprio passo, in tick. Senza quantizzazione conta solo il momento in cui e stata suonata */
static s32 quando(u32 p, const struct nota *x) { return Q->quant ? scarto(p) : x->dove * (s32)durata() / 72; }
/* note del passo p che cadono adesso; presto = il passo p e il prossimo, inizio = la sequenza comincia ora */
static void suona_note(u32 p, s32 t, u32 presto, u32 inizio) {
  struct passo *q = &Q->p[p];
  for (u32 i = 0; i < q->num; i++) {
    struct nota *x = &q->n[i]; s32 s = quando(p, x);
    if (presto ? s >= 0 || t != (s32)durata() + s : s < 0 ? !inizio : t != s) continue;
    if (x->salta) { x->salta = 0; continue; }          /* appena suonata a mano, un attimo prima */
    if (!attivo(p) || (S->rec && (S->cancella || aperta(x->n)))) continue;
    accendi(x->n, x->v, (u32)x->gate * durata() / 72 * Q->gate / 100);
  }
}
static u32 prossimo(u32 p) {
  u32 n = Q->lun;
  if (n < 2) return 0;
  switch (Q->dir) {
    case 1: return p == 0 || p >= n ? n - 1 : p - 1;
    case 2:
      if (p >= n - 1) S->verso = 1; else if (p == 0) S->verso = 0;
      return S->verso ? (p >= n ? n - 1 : p - 1) : p + 1;
    case 3: { u32 r = caso() >> 8 & 3; return r < 2 ? (p + 1) % n : r == 2 ? p % n : (p + n - 1) % n; }
    case 4: return caso() % n;
  }
  return p + 1 >= n ? 0 : p + 1;
}

static u32 primo(void) { return Q->dir == 1 && Q->lun ? Q->lun - 1u : 0; }

/* ---- motion: scrittura, nel compito del suono ---- */
static void segna(struct corsia *c, u32 k) { c->v[k] = c->vivo; c->valido[k >> 5] |= 1u << (k & 31); }
static u32 punto(u32 p, u32 t) { u32 q = durata() / SUBS; t /= q; return p * SUBS + (t < SUBS ? t : SUBS - 1); }
#define RIPOSO(i) ((i) == KNOB ? 512u : 0u)            /* bend al centro, modulation a zero */
static void punto_motion(void) {
  u32 k = punto(S->passo, S->t);
  for (u32 i = 0; i < CORSIE; i++) {
    struct corsia *c = &Q->c[i];
    if (!c->calda) continue;
    segna(c, k);
    if (i >= KNOB && c->vivo != RIPOSO(i)) c->resto = SUBS + 1;      /* la rotella scrive finche non torna a riposo, piu un passo */
    if (!S->rec || !--c->resto) c->calda = 0;          /* finito: la corsia suona da sola */
  }
}
static void avvisa(u32 k) { if (!(S->detto & k)) { S->detto |= k; S->pieno = k; } }
static void apri(struct corsia *c, u32 par, u32 timbri) {
  if (c->usata) return;
  c->par = par; c->timbri = timbri; for (u32 i = 0; i < PUNTI / 32; i++) c->valido[i] = 0;
  c->usata = 1;
}
static void evento_rotella(u32 i, u32 v) {
  struct corsia *c = &Q->c[KNOB + i];
  if (c->via) return;
  if (!c->usata && v == RIPOSO(KNOB + i)) return;      /* ferma a riposo: niente da scrivere */
  if (S->colma) { avvisa(1); return; }
  apri(c, ROTELLE + i, 3);
  c->vivo = v; c->resto = SUBS; c->calda = 1; S->sporca = 1;
  segna(c, punto(S->passo, S->t));
}
static void evento_motion(struct evento e) {
  struct corsia *c = 0;
  for (u32 i = 0; i < KNOB; i++) {
    struct corsia *x = &Q->c[i];
    if (x->via) continue;
    if (x->usata && x->par == e.par && x->timbri == e.timbri) { c = x; break; }
    if (!x->usata && !c) c = x;
  }
  if (!c || S->colma) { avvisa(1); return; }
  apri(c, e.par, e.timbri);
  /* un giro intero dal primo tocco; chi continua a muovere riscrive solo finche muove */
  if (!c->calda) c->resto = Q->lun * SUBS; else if (c->resto < SUBS) c->resto = SUBS;
  c->vivo = e.v; c->calda = 1; S->sporca = 1;
  segna(c, punto(S->passo, S->t));
}

/* ---- registrazione delle note, nel compito del suono ---- */
static struct nota *posto(u32 p, u32 n) {
  struct passo *q = &Q->p[p];
  for (u32 i = 0; i < q->num; i++) if (q->n[i].n == n) return &q->n[i];
  if (S->colma) { avvisa(2); return 0; }
  return q->num == NOTE ? 0 : &q->n[q->num];
}
static void registra(u32 n, u32 v) {
  s32 d = durata(), t = S->t, k = 0, s; u32 p, poi = 0; struct nota *x;
  if (!S->avviato) p = primo();
  else if (t >= d / 2) { p = S->dopo; k = t - d; poi = 1; }
  else { p = S->passo; k = t; }
  if (!(x = posto(p, n))) return;
  x->dove = k * 72 / d;                                /* da -36 a 35 */
  s = quando(p, x);
  x->n = n; x->v = v; x->gate = 54;
  x->salta = !S->avviato || (poi ? s >= 0 || t < d + s : t < s);       /* suonera ancora in questo giro? */
  if (x == &Q->p[p].n[Q->p[p].num]) Q->p[p].num++;
  Q->attivi[p >> 5] |= 1u << (p & 31); S->sporca = 1;
  for (u32 i = 0; i < 24; i++) if (!S->a[i].on) {
    S->a[i].n = n; S->a[i].passo = p; S->a[i].da = S->orologio; S->a[i].on = 1; break;
  }
}
static void chiudi(u32 n) {
  for (u32 i = 0; i < 24; i++) {
    struct aperta *a = &S->a[i];
    if (!a->on || a->n != n) continue;
    u32 g = (S->orologio - a->da) * 72 / durata(), m = 72u * Q->lun; struct passo *q = &Q->p[a->passo];
    g = g < 1 ? 1 : g > m ? m : g;
    for (u32 j = 0; j < q->num; j++) if (q->n[j].n == n) q->n[j].gate = g;
    a->on = 0;
  }
}
/* ---- registrazione a passi: l'accordo entra nel passo, al rilascio di tutti i tasti si avanza ---- */
static int tasti_giu(void) { return (S->tasti[0] | S->tasti[1] | S->tasti[2] | S->tasti[3]) != 0; }
static void avanza(u32 p) {
  if (p >= Q->lun) { S->passi = S->rec = 0; S->avanza = 2; }
  else { S->qui = p; S->avanza = 1; }
}
static void passo_nota(u32 n, u32 v) {
  struct nota *x; u32 p;
  if (!v) {
    if (!(S->tasti[n >> 5] >> (n & 31) & 1)) return;
    S->tasti[n >> 5] &= ~(1u << (n & 31));
    if (!tasti_giu()) avanza(S->accordo + 1u + S->lega);
    return;
  }
  if (!tasti_giu()) { S->accordo = S->qui; S->lega = 0; Q->p[S->qui].num = 0; }
  S->tasti[n >> 5] |= 1u << (n & 31); p = S->accordo;
  if (!(x = posto(p, n))) return;
  x->n = n; x->v = v; x->dove = 0; x->salta = 0; x->gate = 54 + 72 * S->lega;
  if (x == &Q->p[p].n[Q->p[p].num]) Q->p[p].num++;
  Q->attivi[p >> 5] |= 1u << (p & 31); S->sporca = 1;
}
static void pausa(void) {
  if (!tasti_giu()) { Q->p[S->qui].num = 0; S->sporca = 1; avanza(S->qui + 1u); return; }
  if (S->accordo + S->lega + 1u >= Q->lun) return;     /* legatura: non oltre l'ultimo passo */
  S->lega++; Q->p[S->accordo + S->lega].num = 0; S->avanza = 3; S->sporca = 1;
  for (u32 i = 0; i < Q->p[S->accordo].num; i++) Q->p[S->accordo].n[i].gate = 54 + 72 * S->lega;
}
static void ferma(void) {
  finita(); zitte(); S->muto = 0; S->play = S->rec = S->attesa = S->avviato = S->cancella = S->passi = 0; S->passo = S->t = 0;
  for (u32 i = 0; i < 24; i++) if (S->a[i].on) chiudi(S->a[i].n);
  for (u32 i = 0; i < CORSIE; i++) Q->c[i].calda = 0;
}

static int vuota(const struct seq *q) {
  for (u32 i = 0; i < STEP; i++) if (q->p[i].num) return 0;
  for (u32 i = 0; i < CORSIE; i++) if (q->c[i].usata && !q->c[i].via) return 0;
  return 1;
}
/* cambio di programma in PLAY: si tace, ma il tempo continua. Poi la sequenza nuova prosegue dallo stesso punto */
static void tace(void) {
  zitte(); S->rec = S->attesa = S->cancella = S->passi = 0; S->muto = 1; S->saltati = 0;
  for (u32 i = 0; i < 24; i++) S->a[i].on = 0;
  for (u32 i = 0; i < CORSIE; i++) Q->c[i].calda = 0;
}
static void riprendi(u32 luogo, u32 gia) {
  u32 d = durata(), n = Q->lun ? Q->lun : 1, t = luogo % d, u = S->saltati < t ? t - S->saltati : 0;
  S->muto = 0; if (!gia) return;                       /* non era ancora partita: comincera dal primo passo */
  S->passo = luogo / d % n; S->t = t; S->verso = 0; S->dopo = prossimo(S->passo);
  if (S->saltati) for (; u <= t; u++) suona_note(S->passo, u, 0, 0);      /* cio che e caduto durante il caricamento, subito */
  svuota();
}
/* chiamata a ogni giro del compito del suono */
static void giro_tasti(void);
USA void suono(void) {
  if (!pronto()) return;
  giro_tasti();
  if (S->c_stop) { S->c_stop = 0; if (S->riparti) tace(); else ferma(); }
  if (S->c_cambia) {                                   /* la sequenza del nuovo programma e pronta nell'altro banco */
    u32 segue = S->riparti && S->play, luogo = S->passo * durata() + S->t, gia = S->avviato;
    if (!segue) ferma();
    Q = &S->banco[Q == &S->banco[0]];
    for (u32 i = 0; i < 4; i++) S->tasti[i] = 0;
    S->sporca = S->colma = S->blocco = S->pagina = S->qui = 0;
    if (segue) riprendi(luogo, gia);
    else if (S->riparti && !vuota(Q)) S->play = 1;
    S->riparti = S->c_midi = S->c_play = S->c_note = S->c_motion = S->fermo = 0; S->c_cambia = 0;
  }
  if (S->fermo) S->c_play = 0;
  if (S->c_play) { S->c_play = 0; zitte(); S->avviato = 0; S->attesa = S->passi = 0; S->play = 1; }
  if (S->c_midi) {                                     /* Start, Continue, Stop dal MIDI */
    u32 k = S->c_midi; S->c_midi = 0;
    if (k == 3) { if (S->play) { u32 p = S->passo, t = S->t; ferma(); S->passo = p; S->t = t; S->avviato = 1; } }
    else if (!S->fermo && !S->passi && (S->rec || !vuota(Q))) {
      if (k == 1) { zitte(); S->avviato = 0; }
      S->attesa = 0; S->play = 1;
    }
  }
  if (S->c_note) { S->c_note = 0; for (u32 i = 0; i < STEP; i++) Q->p[i].num = 0; Q->attivi[0] = Q->attivi[1] = ~0u; S->sporca = 1; }
  if (S->c_motion) {
    u32 m = S->c_motion; S->c_motion = 0; S->sporca = 1;
    for (u32 i = 0; i < CORSIE; i++) if (Q->c[i].usata && (m == 99 || m == i + 1)) { Q->c[i].calda = 0; Q->c[i].via = 1; }
  }
  if (S->c_pausa) { S->c_pausa = 0; if (S->passi) pausa(); }
  u32 da_arp = S->sorgente && !S->passi && k_leggi(0, ARP_ACCESO);
  if (da_arp != S->da_arp) { S->da_arp = da_arp; for (u32 i = 0; i < 24; i++) S->a[i].on = 0; }
  while (S->letti != CODA_IN) {
    u32 w = CODA(S->letti), n = w >> 7 & 127, v = w & 127;
    S->letti = (S->letti + 1) & 127;
    if (w >> 14 == 3) continue;
    if (S->passi) { passo_nota(n, v); continue; }
    if (da_arp) continue;
    if (!v) { chiudi(n); continue; }
    if (!S->rec) continue;
    if (S->attesa) { S->attesa = 0; S->avviato = 0; S->play = 1; }     /* la prima nota fa partire la sequenza */
    if (S->play) registra(n, v);
  }
  while (S->arp_letti != ARP_USCITE) {                 /* note suonate dall'arpeggiatore: bit 7 = inizio */
    u32 x = ARP_USCITA(S->arp_letti), n = x & 127, v = 0;
    S->arp_letti = (S->arp_letti + 1) & 31;
    if (x & 128) {
      for (u32 i = 0, m = ARP_N; i < m && i < 20; i++) if (B(ARP + i * 8 + 1) == n && B(ARP + i * 8 + 2)) v = B(ARP + i * 8 + 2) & 127;
      if (!v) v = 100;
    }
    accoda(n, v, 4);
    if (!da_arp) continue;
    if (!(x & 128)) { chiudi(n); continue; }
    if (!S->rec) continue;
    if (S->attesa) { S->attesa = 0; S->avviato = 0; S->play = 1; }
    if (!S->play) continue;
    for (u32 i = 0; i < 24; i++) if (S->s[i].on && S->s[i].n == n) zitta(&S->s[i]);      /* la stessa nota dal giro prima: una basta */
    registra(n, v);
  }
  if (S->da_togliere) {                                /* con il LATCH una nota rilasciata resta in elenco: si toglie qui */
    S->da_togliere = 0;
    for (u32 i = 0, m = ARP_N; i < m && i < 20; i++) {
      u32 e = ARP + i * 8, n = B(e);
      if (n > 127 || !S->via[n]) continue;
      if (B(e + 6) & 1) S->da_togliere = 1; else { B(e + 6) |= 0x10; S->via[n] = 0; }
    }
  }
  while (S->e_out != S->e_in) {
    struct evento e = S->e[S->e_out];
    S->e_out = (S->e_out + 1) & 15;
    if (S->play && S->avviato && S->rec) evento_motion(e);
  }
  for (u32 i = 0; i < 2; i++) if (S->mossa[i]) {
    u32 v = S->mossa[i] - 1u; S->mossa[i] = 0;
    if (S->play && S->avviato && S->rec) evento_rotella(i, v >> 4);
  }
  manda_midi();
}
/* chiamata da Korg 72 volte per sedicesimo, con clock interno, MIDI o SYNC */
USA void tick(void) {
  if (!pronto() || !S->play) return;
  u32 d = durata(), inizio = 0;
  S->orologio++;
  for (u32 i = 0; i < 24; i++) if (S->s[i].on && (s32)(S->orologio - S->s[i].fine) >= 0) zitta(&S->s[i]);
  if (!S->avviato) {
    S->verso = 0; S->passo = primo(); S->t = 0; S->dopo = prossimo(S->passo); S->avviato = 1; inizio = 1; parte();
  } else if (S->t + 1u >= d) { S->t = 0; S->passo = S->dopo; S->dopo = prossimo(S->passo); }
  else S->t++;
  if (!S->t && S->rec && S->cancella) { Q->p[S->passo].num = 0; S->sporca = 1; }
  if (S->muto) { S->saltati++; svuota(); return; }
  suona_note(S->passo, S->t, 0, inizio);
  suona_note(S->dopo, S->t, 1, 0);
  if (!(S->t % (d / SUBS))) punto_motion();
  svuota();                                            /* le voci di questo istante sono gia partite tutte */
}

/* ---- motion: lettura dei knob e riproduzione. Il programma in memoria non viene mai modificato ---- */
static int registrabile(u32 p) {
  return p == 0x23 || p == 0x24 || p == 0x35 || p == 0x36 || (p >= 0x42 && p <= 0x44) || (p >= 0x49 && p <= 0x55) || p == 0x57 ||
         (p >= 0x5b && p <= 0x64) || (p >= 0x67 && p <= 0x73) || (p >= 0x86 && p <= 0x89);
}
USA void param(u32 p, u32 da, u32 v, u32 applica, u32 timbro) {
  if (!pronto() || !S->rec || !S->play || !Q->motion || S->fermo || da != 1 || !applica || !registrabile(p)) return;
  u32 q = 1, i = S->e_in, j = (i + 1) & 15;
  if (PAR[p].timbro) q = timbro <= 1 ? 1u << timbro : UN_TIMBRO ? 3 : 1u << (TIMBRO & 1);
  if (j == S->e_out) return;
  v = v < PAR[p].min ? PAR[p].min : v > PAR[p].max ? PAR[p].max : v;
  S->e[i].par = p; S->e[i].timbri = q; S->e[i].v = v; S->e_in = j;
}
static void manda(struct corsia *c, int base, u32 v) {
  const volatile struct par *p = &PAR[c->par];
  if (c->par == VM_DEPTH) VM_MUTO = 1;                 /* Korg qui apre da solo la finestra (Sub, Detune, accordi...): solo se gira il knob */
  for (u32 t = 0; t < 2; t++) if (c->timbri >> t & 1)
    ((void (*)(u32, u32, u32))p->f)(t, p->sub, base ? k_leggi(t, c->par) : v), VM_MUTO = c->par == VM_DEPTH && !t;
  VM_MUTO = 0;
}
/* ---- rotelle: la sequenza muove bend e modulation solo sui timbri che suona. Stessi calcoli di Korg (0x0801F29C e 0x0804596C), un timbro alla volta ---- */
USA void piega(u32 t, s32 v) {                      /* v da -0x2000 a 0x1fff */
  s32 a = v * (s32)(v >= 0 ? BEND_SU(t) : BEND_GIU(t)) >> 5; u32 n = BEND_VOCI, m = 0;
  if ((s32)W(BEND_ORA + 4 * t) == a) return;
  W(BEND_ORA + 4 * t) = a;
  if (BEND_TIMBRI <= t) return;
  if (BEND_TIMBRI > 1) m = (1u << n) - 1;
  if (k_bend(m << n * t, a)) H(BEND_RIFARE + 2 * t) &= ~m; else H(BEND_RIFARE + 2 * t) |= m;
  for (u32 i = 0; i < n; i++) if (m >> i & 1) H(0x2000771c + 0x2c0 * t + 0x2c * i + 0x2a) &= ~1;
}
USA void modula(u32 t, u32 v) {
  u32 p = MW_ASSEGNATO(t); s32 b, x;
  if (!p || p > 0x9e || (t && p == MW_ASSEGNATO(0) && !PAR[p].timbro)) return;
  if (k_dialogo(0x20012278) && p != 0x98 && p != 0x14) return;
  b = k_valore(t, (u32)&PAR[p], PROGRAMMA_ORA); H(0x20011728 + 2 * t) = v;
  x = ((s32)v + 1) * ((s32)k_valore(t, 0x200012a0, PROGRAMMA_ORA) - 100) / 200;
  if (p == 0x9e) { k_mw_gate(t, x + 0x2000); return; }
  if ((p & 0xef) == 0x62 || p == 0x4e) {               /* parametri con lo zero a 512: si sposta la grandezza, non il segno */
    u32 meno = b < 0x200; b = meno ? 0x200 - b : b - 0x200;
    if (x >= 0) b += (0x200 - b) * x >> 13; else b = b * (x + 0x2000) >> 13;
    b = meno ? 0x200 - b : 0x200 + b;
  } else if (x >= 0) b += x * ((s32)PAR[p].max - b) >> 13;
  else b -= -x * (b - (s32)PAR[p].min) >> 13;
  if (!PAR[p].f) return;
  if (p == VM_DEPTH) VM_MUTO = 1;
  ((void (*)(u32, u32, u32))PAR[p].f)(t, p == VM_DEPTH && TIMBRO != t ? 0 : PAR[p].sub, (u16)b);
  VM_MUTO = 0;
}
static void ruota(u32 i, u32 timbri, u32 viva) {       /* viva: si torna alla posizione della rotella vera */
  for (u32 t = 0; t < 2; t++) if (timbri >> t & 1) {
    if (i) modula(t, viva ? (MW_VIVA ? MW_VIVA - 1u : 0) : (u32)S->ruota_v[1]);
    else piega(t, viva ? BEND_VIVO : S->ruota_v[0] - 0x2000);
  }
}
static u32 timbri_seq(void) { return !SUB_ON || Q->dest == 1 ? 1 : Q->dest == 2 ? 2 : 3; }
/* prima e dopo le funzioni Korg delle rotelle, dal pannello e dal MIDI */
USA void mossa(u32 i, u32 v) { if (pronto() && S->rec && S->play && Q->motion && !S->fermo) S->mossa[i] = (v > 0x3fff ? 0x3fff : v) + 1; }
USA void rimessa(u32 i) { if (pronto() && S->ruota_t[i]) ruota(i, S->ruota_t[i], 0); }     /* la sequenza riprende subito i suoi timbri */
USA void mossa_mod(u32 v, u32 da, u32 vera) { if (!da && vera) mossa(1, v); }
USA void rimessa_mod(u32 da) { if (!da) rimessa(1); }
static s32 largo(u32 v) { return v >= 1023 ? 0x3fff : (s32)v << 4; }
static void motion_rotella(u32 i, struct corsia *c, u32 k, u32 k2, u32 t, u32 q, u32 ripeti) {
  u32 r = RIPOSO(KNOB + i), m = timbri_seq(), prima = S->ruota_t[i];
  if (c->via || c->calda || !S->play || !S->avviato || !Q->motion) {
    S->ruota_t[i] = 0;
    if (prima && !c->calda) ruota(i, prima, 1);
    if (c->via) { c->usata = 0; c->via = 0; }
    return;
  }
  #define PUNTO(k) largo(c->valido[(k) >> 5] >> ((k) & 31) & 1 ? c->v[k] : r)
  s32 x = PUNTO(k); x += (PUNTO(k2) - x) * (s32)t / (s32)q;
  if (prima == m && x == S->ruota_v[i] && !ripeti) return;
  S->ruota_v[i] = x; S->ruota_t[i] = m;
  if (prima & ~m) ruota(i, prima & ~m, 1);
  ruota(i, m, 0);
}
static void motion(void) {
  if (S->fermo || S->c_cambia) return;
  u32 ripeti = S->fresco && ORA - S->t_fresco >= 150000;   /* quattro volte, mentre Korg carica il programma */
  if (ripeti) { S->t_fresco = ORA; S->fresco--; }
  u32 p, t, dopo, q = durata() / SUBS;
  do { p = S->passo; dopo = S->dopo; t = S->t; } while (p != S->passo);
  u32 k = punto(p, t), sub = k % SUBS, k2 = sub < SUBS - 1 ? k + 1 : dopo * SUBS;
  for (u32 i = 0; i < CORSIE; i++) {
    struct corsia *c = &Q->c[i];
    if (!c->usata) continue;
    if (i >= KNOB) { motion_rotella(i - KNOB, c, k, k2, t % q, q, ripeti); continue; }
    if (c->via || c->calda || !S->play || !S->avviato || !Q->motion) {
      if (c->applicata && !c->calda) manda(c, 1, 0);     /* torna al valore del programma */
      c->applicata = 0;
      if (c->via) { c->usata = 0; c->via = 0; }
      continue;
    }
    if (!(c->valido[k >> 5] >> (k & 31) & 1)) continue;
    s32 x = c->v[k];
    if (Q->morbido && PAR[c->par].max > 127 && (c->valido[k2 >> 5] >> (k2 & 31) & 1)) x += ((s32)c->v[k2] - x) * (s32)(t % q) / (s32)q;
    if (c->applicata && x == c->ultimo && !ripeti) continue;
    manda(c, 0, x); c->ultimo = x; c->applicata = 1;
  }
}

/* ---- pagina SEQ ---- */
enum { L_REC = 8, L_PLAY = 0x13, L_TIPO = 0x14, L_RANGE = 0x15 };
static void luci(void) {
  u32 lampo = ORA >> 17 & 1, o = S->pagina * 8;
  for (u32 i = 0; i < 8; i++) {
    u32 p = o + i, on = p < Q->lun && attivo(p);
    if (S->passi) on = p == S->qui ? lampo : p < Q->lun && Q->p[p].num;      /* a passi: pieni accesi, quello da scrivere lampeggia */
    if (S->play && S->avviato && p == S->passo) on = !on;
    k_led_tasto(0, i, on);
  }
  k_led(0, L_PLAY, S->play); k_led(0, L_REC, S->rec && (S->play || lampo));
  k_led(0, L_RANGE, S->pagina != 0); k_led(0, L_TIPO, Q->motion);
}
static void pagina_seq(void) {
  S->led_prima = LED_BASE; S->scelta = S->conferma = S->torna = 0;
  if (ARP_LATCH) k_led(2, L_PLAY, 0);
  S->seq = 1;
}
static void entra(void) { pagina_seq(); mostra("SEQ ON"); }
static void esci(void) {                               /* fuori dalla pagina non si registra mai */
  S->seq = 0; S->scelta = S->cancella = S->rec = S->attesa = S->passi = 0;
  for (u32 i = 0; i < 8; i++) k_led_tasto(0, i, S->led_prima >> (B(0x08068b48 + i) & 31) & 1);
  k_led(0, L_REC, 0); k_led(0, L_RANGE, 0); k_led(0, L_TIPO, 0);
  if (ARP_LATCH) k_led_latch(1); else k_led(0, L_PLAY, k_leggi(0, 0x3d) != 0);
}
/* nomi accorciati: con quelli Korg la scritta uscirebbe dal riquadro */
static const char *nome(u32 p) {
  static const struct { u8 p; char n[11]; } corti[] = {
    { 0x23, "MODFX SPD" }, { 0x24, "MODFX DPT" }, { 0x36, "DL/RV DPT" }, { 0x4a, "VCO1 OCT" }, { 0x4e, "PEG INT" }, { 0x50, "VCO2 OCT" },
    { 0x5b, "MULTI SHP" }, { 0x5c, "SHIFT SHP" }, { 0x5f, "MULTI LEV" }, { 0x62, "CUT EG INT" }, { 0x67, "AEG ATTACK" }, { 0x68, "AEG DECAY" }, { 0x69, "AEG SUST" },
    { 0x6a, "AEG REL" }, { 0x86, "MULTI 1" }, { 0x87, "MULTI 2" }, { 0x88, "MULTI 3" }, { 0x89, "MULTI 4" } };
  if (p >= ROTELLE) return p == ROTELLE ? "BEND" : "MOD WHEEL";
  for (u32 i = 0; i < sizeof corti / sizeof *corti; i++) if (corti[i].p == p) return corti[i].n;
  return (const char *)PAR[p].nome2;
}
static void mostra_scelta(void) {
  static const char dir[5][11] = { "Forward", "Reverse", "Bounce", "Stochastic", "Random" };
  static const char pas[9][6] = { "1/32", "1/16T", "1/16", "1/8T", "1/8", "1/4T", "1/4", "1/2", "1/1" };
  char *d = S->testo;
  switch (S->scelta) {
    case 1: numero(metti(d, "Length "), Q->lun); break;
    case 2: metti(metti(d, "Step "), pas[Q->ris]); break;
    case 3: metti(d, dir[Q->dir]); break;
    case 4: numero(metti(d, "Swing "), Q->swing); break;
    case 5: numero(metti(d, "Gate "), Q->gate); break;
    case 6: metti(d, Q->dest == 1 ? "Play Main" : Q->dest == 2 ? "Play Sub" : "Play Keys"); break;
    case 7: metti(d, Q->morbido ? "Smooth ON" : "Smooth OFF"); break;
    case 8:
      if (S->bersaglio < 3) metti(d, S->bersaglio == 0 ? "Clear All?" : S->bersaglio == 1 ? "Clr Notes?" : "Clr Motion?");
      else { char *e = d; const char *n = nome(Q->c[S->bersaglio - 3].par); for (u32 i = 0; i < 10 && n[i]; i++) *e++ = n[i]; *e++ = '?'; *e = 0; }
      break;
    case 9: metti(d, Q->quant ? "Quant ON" : "Quant OFF"); break;
    case 10: metti(d, S->sorgente ? "Rec Arp" : "Rec Keys"); break;
  }
  mostra(d); S->t_scelta = ORA;
}
static s32 entro(s32 v, s32 a, s32 b) { return v < a ? a : v > b ? b : v; }
#define TENUTE 14    /* l'elenco note Korg ha 20 posti: il limite scelto non puo superare questo */
static void togli(u32 n) { S->tenuta[n] = 0; k_tasto_off(n); if (ARP_LATCH) { S->via[n] = 1; S->da_togliere = 1; } }
/* oltre il limite escono le note tenute da piu tempo, mai quelle ancora sotto le dita */
static void sfoltisci(void) {
  for (;;) {
    u32 q = 0, v = 128;
    for (u32 i = 0; i < 128; i++) if (S->tenuta[i]) {
      q++;
      if (!S->giu[i] && (v == 128 || (s32)(S->quando[i] - S->quando[v]) < 0)) v = i;
    }
    if (q <= S->tenute || v == 128) return;
    togli(v);
  }
}
/* 1 = movimento usato qui, 0 = lo gestisce Korg */
USA u32 rotella(u32 r, u32 quale, u32 mossa) {
  (void)r; s32 m = entro((s16)mossa, -8, 8);
  if (pronto() && S->tenuto == 0x10 && !quale && m && SUONO && !OCCUPATO) {      /* SHIFT + ON premuti: limite di HOLD */
    S->usato = 1; S->tenute = entro(S->tenute + (m > 0 ? 1 : -1), 1, TENUTE); S->opzioni = 2; S->t_opzioni = ORA; sfoltisci();
    numero(metti(S->testo, "HOLD Max "), S->tenute); mostra(S->testo); return 1;
  }
  if (!pronto() || !S->seq || !S->scelta || quale || !SUONO || OCCUPATO || !m) return 0;
  if (MODO == 12) k_shift_usato();
  switch (S->scelta) {
    case 1: Q->lun = entro(Q->lun + m, 1, STEP); break;
    case 2: Q->ris = entro(Q->ris - (m > 0 ? 1 : -1), 0, 8); break;
    case 3: Q->dir = entro(Q->dir + (m > 0 ? 1 : -1), 0, 4); break;
    case 4: Q->swing = entro(Q->swing + m, -75, 75); break;
    case 5: Q->gate = entro(Q->gate + m * (Q->gate + (m < 0 ? -1 : 0) >= 100 ? 5 : 1), 5, 200); break;
    case 6: Q->dest = entro(Q->dest + (m > 0 ? 1 : -1), 0, 2); break;
    case 7: Q->morbido = m > 0; break;
    case 9: Q->quant = m > 0; break;
    case 10: S->sorgente = m > 0; break;
    case 8: {
      s32 b = S->bersaglio;
      do { b += m > 0 ? 1 : -1; } while (b >= 3 && b < 3 + CORSIE && !Q->c[b - 3].usata);
      if (b >= 0 && b < 3 + CORSIE) S->bersaglio = b;
    }
  }
  if (S->scelta != 8 && S->scelta != 10) S->sporca = 1;
  if (S->pagina * 8 >= Q->lun) S->pagina = (Q->lun - 1) / 8;
  mostra_scelta(); return 1;
}
static void hold_spento(void) {                        /* il LATCH Korg non si tocca: resta com'era */
  u32 l = ARP_LATCH; S->hold = 0;
  for (u32 n = 0; n < 128; n++) if (S->tenuta[n]) { S->tenuta[n] = 0; if (!S->giu[n]) k_tasto_off(n); }
  ARP_LATCH = l; if (l && !S->seq) k_led_latch(1);
}
static void ciclo_hold(void) {
  u32 h = S->hold == 2 ? 0 : S->hold + 1;
  if (h == 1) for (u32 n = 0; n < 128; n++) if (S->giu[n]) S->tenuta[n] = 1;
  if (h) S->hold = h; else hold_spento();
  char *d = metti(S->testo, h == 1 ? "HOLD +/-" : h == 2 ? "HOLD +" : "HOLD OFF");
  if (h && S->tenute < TENUTE) { *d++ = ' '; numero(d, S->tenute); }
  mostra(S->testo);
}
static void mostra_passo(u32 p) { numero(metti(S->testo, "Step "), p + 1); mostra(S->testo); }
static void tasto_seq(u32 c) {
  if (c < 8 && SHIFT) {
    if (c == 7 && S->scelta == 8) {
      u32 b = S->bersaglio;
      if (b != 2 && b < 3) S->c_note = 1;
      if (b != 1) S->c_motion = b < 3 ? 99 : b - 2;
      S->scelta = 0; mostra("Cleared"); return;
    }
    S->scelta = c == 1 && S->scelta == 2 ? 9 : c == 5 && S->scelta == 6 ? 10 : c + 1; S->bersaglio = 0; mostra_scelta(); return;
  }
  S->scelta = 0;
  if (c < 8) {
    u32 p = S->pagina * 8 + c;
    if (S->passi) { if (p < Q->lun) { S->qui = p; mostra_passo(p); } }
    else { Q->attivi[p >> 5] ^= 1u << (p & 31); S->sporca = 1; }
    return;
  }
  switch (c) {
    case 0x10: if (S->play) { S->c_stop = 1; mostra("STOP"); } else { if (S->passi) S->rec = 0; S->c_play = 1; mostra(S->rec ? "REC" : "PLAY"); } break;
    case 0x08:
      S->detto = 0;
      if (S->play && !S->rec) { S->rec = 1; mostra("REC"); }
      else if (!S->rec) { S->attesa = 1; S->rec = 1; mostra("REC Ready"); }
      else if (S->attesa) {                            /* fermo: tempo reale, a passi, spento */
        if (S->hold) hold_spento();
        for (u32 i = 0; i < 4; i++) S->tasti[i] = 0;
        S->attesa = 0; S->qui = S->pagina * 8; S->passi = 1; mostra("Step REC");
      }
      else { S->rec = S->attesa = S->cancella = S->passi = 0; mostra("REC OFF"); }
      break;
    case 0x12: {
      char *d;
      S->pagina = (S->pagina + 1u) * 8 < Q->lun ? S->pagina + 1 : 0;
      d = numero(metti(S->testo, "Step "), S->pagina * 8 + 1); *d++ = '-'; numero(d, S->pagina * 8 + 8); mostra(S->testo); break;
    }
    case 0x11:
      if (SHIFT) { Q->motion ^= 1; S->sporca = 1; mostra(Q->motion ? "Motion ON" : "Motion OFF"); }
      else if (S->passi) S->c_pausa = 1;
      else if (S->rec && S->play) { S->cancella = 1; mostra("REST"); }
      break;
  }
}
/* ---- cambio programma: una sequenza non salvata lo blocca ---- */
static int protetta(void) {
  if (!pronto() || !S->sporca || S->fermo || vuota(Q)) return 0;
  if (S->blocco != 1 || ORA - S->t_blocco > 300000) { S->blocco = 1; S->t_blocco = ORA; mostra("SEQ Unsaved"); }
  return 1;
}
static void ricarica(u32 p) { S->riparti = S->riparti || S->play; S->fermo = 1; S->c_stop = 1; S->carica = p + 1; }
USA u32 scegli(s32 mossa) { return protetta() ? 0 : k_scegli(mossa); }
USA void preferito(void) {
  if (!protetta()) { k_preferito(); return; }
  for (u32 i = 0; i < ELENCO_N; i++) if (H(ELENCO + 2 * i) == PROGRAMMA) { ELENCO_I = i; return; }
}
/* ---- due timbri: i comandi del pannello del prologue 16, con le stesse funzioni Korg ---- */
enum { T_SUB = 0x0f, T_EDIT = 0x10, T_TIPO = 0x13, T_BILANCIO = 0x14, T_SPLIT = 0x16 };
static int c_e_sub(void) { if (k_leggi(0, T_SUB)) return 1; mostra("No Sub"); return 0; }
static void timbro_sub(void) { k_tasto_sub(); mostra(k_leggi(0, T_SUB) ? "SUB ON" : "SUB OFF"); }
static void timbro_edit(void) {                        /* Main, Main+Sub, Sub: Korg li numera 2, 1, 0 */
  if (!c_e_sub()) return;
  u32 v = k_leggi(0, T_EDIT); v = v ? v - 1 : 2; k_imposta(0, T_EDIT, v);
  mostra(v == 2 ? "Edit Main" : v ? "Edit M+S" : "Edit Sub");
}
static void timbro_tipo(void) {
  if (!c_e_sub()) return;
  u32 v = k_leggi(0, T_TIPO); v = v >= 2 ? 0 : v + 1; k_imposta(0, T_TIPO, v);
  mostra(v == 0 ? "Layer" : v == 1 ? "XFade" : "Split");
}
/* nel compito principale: PGM FETCH con SHIFT + OCTAVE - a lungo, punto di split preso dalla tastiera */
static void timbri(void) {
  if (S->tenuto == 0x16 && !S->usato && ORA - S->t_tenuto > 700000) { S->usato = 1; k_tasto_lungo(0x14); SUB_LUNGO = 0; return; }
  if (S->split) {
    u32 n = S->split - 1u; S->split = 0;
    if (!c_e_sub()) return;
    k_imposta(0, T_SPLIT, n); if (k_leggi(0, T_TIPO) != 2) k_imposta(0, T_TIPO, 2);
    char *d = metti(S->testo, "Split ");
    *d++ = "CCDDEFFGGAAB"[n % 12]; if (0x54a >> n % 12 & 1) *d++ = '#';        /* i cinque tasti neri */
    numero(d, (s32)(n / 12) - 1); mostra(S->testo);
  }
}
/* SHIFT + knob PORTAMENTO = MAIN/SUB BALANCE */
USA u32 knob(u32 p) { return p == 0x42 && pronto() && SUONO && !OCCUPATO && SHIFT ? T_BILANCIO : p; }
/* 1 = tasto usato qui, 0 = lo gestisce Korg */
USA u32 pannello(u32 r, u32 c, u32 premuto) {
  (void)r;
  if (!pronto() || c > 31) return 0;
  u32 b = 1u << c;
  if (!premuto) {
    if (!(S->mangiati & b)) return 0;
    S->mangiati &= ~b; if (c == 0x11) S->cancella = 0;
    if (c && S->tenuto == c) {                           /* il tasto 1 ha codice 0 */
      S->tenuto = 0;
      if (!S->usato && SUONO && !OCCUPATO) { if (c == 0x10) ciclo_hold(); else if (c == 0x13) timbro_tipo(); else timbro_sub(); }
    }
    return 1;
  }
  if (!SUONO || OCCUPATO || k_bloccato() || k_live() || k_dialogo(0x20012278)) return 0;
  if (S->blocco && c == TASTO_EXIT && !SHIFT && ORA - S->t_blocco < 5000000) {     /* EXIT due volte: rinuncia alle modifiche */
    if (S->blocco == 1) { S->blocco = 2; S->t_blocco = ORA; mostra("Discard?"); }
    else { S->blocco = 0; ricarica(PROGRAMMA); mostra("Discarded"); }
    S->mangiati |= b; return 1;
  }
  S->blocco = 0;
  if (SHIFT && (c == 0x08 || c == 0x10 || c == 0x13 || c == 0x16 || c == 0x17 || (S->seq && (c < 8 || c == 0x11 || c == 0x12)))) k_shift_usato();      /* come fa Korg a ogni combinazione */
  if (SHIFT && (c == 0x10 || c == 0x13 || c == 0x16)) { S->tenuto = c; S->usato = 0; S->t_tenuto = ORA; }
  else if (SHIFT && c == 0x17) timbro_edit();
  else if (SHIFT && c == 0x08) { if (S->seq) { S->c_stop = 1; esci(); mostra("SEQ OFF"); } else entra(); }
  else {
    if (SHIFT && c == TASTO_EXIT) { S->c_stop = 1; if (S->seq) esci(); return 0; }   /* accordatura Korg: silenzio */
    if (!S->seq) return 0;
    if (c == TASTO_WRITE) { if (!SHIFT) { esci(); S->torna = 1; S->t_torna = ORA; } return 0; }      /* WRITE resta quello di Korg; poi si torna qui */
    if (c == TASTO_EXIT) { esci(); mostra(S->play ? "SEQ Playing" : "SEQ OFF"); }  /* la sequenza continua */
    else if (c < 9 || (c >= 0x10 && c <= 0x12)) tasto_seq(c);
    else return 0;
  }
  S->mangiati |= b; return 1;
}
/* ---- archivio: una sequenza per programma, nella parte di memoria esterna che Korg non usa.
   Tre posti da 1360 byte per settore da 4 KB, piu 16 byte di riconoscimento. Un settore non vuoto e non mio non si tocca.
   Prima di riscrivere un settore il nuovo contenuto va in quello di scorta: se manca la corrente si completa alla riaccensione. ---- */
#define ZONA 0x310000u
#define SCORTA (ZONA + 167 * 4096u)
#define POSTO 1360u
#define CORPO (3 * POSTO)
#define SIGLA 0x32514553u
static u32 indirizzo(u32 n) { return ZONA + n / 3 * 4096 + n % 3 * POSTO; }
static u32 controllo(const u8 *d, u32 n) {
  u32 c = ~0u;
  while (n--) { c ^= *d++; for (u32 i = 0; i < 8; i++) c = c >> 1 ^ (0xEDB88320u & -(c & 1)); }
  return ~c;
}
static int bianco(const u32 *d, u32 n) { while (n--) if (*d++ != ~0u) return 0; return 1; }
/* Azzerare la sigla capovolta annulla la copia di scorta: il settore 0 esiste, il numero non basta. */
/* settore mio e integro: sigla, controllo del corpo, a chi appartiene, sigla capovolta */
static int mio(const u32 *d, u32 di_chi) {
  const u32 *f = d + CORPO / 4;
  return f[0] == SIGLA && f[3] == ~SIGLA && (di_chi == ~0u || f[2] == di_chi) && f[1] == controllo((const u8 *)d, CORPO);
}
static int scrivi_settore(u32 a, u32 di_chi) {
  u32 *d = S->settore, *f = d + CORPO / 4;
  f[0] = SIGLA; f[1] = controllo((const u8 *)d, CORPO); f[2] = di_chi; f[3] = ~SIGLA;
  if (k_cancella(a >> 12) || k_scrivi(a + CORPO, f, 4) || k_scrivi(a, d, CORPO) || k_scrivi(a + CORPO + 4, f + 1, 12)) return 0;
  u32 b[4], x = 0;
  for (u32 i = 0; i < 4096; i += 16) { if (k_leggi_flash(a + i, b, 16)) return 0; for (u32 j = 0; j < 4; j++) x |= b[j] ^ d[i / 4 + j]; }
  return !x;
}
/* 1 = fatto, 0 = errore, 2 = zona occupata da altro */
static u32 archivia(u32 n, const u32 *dati, u32 lun) {
  u32 a = indirizzo(n) & ~4095u, k = n / 3, *d = S->settore, *p = d + n % 3 * (POSTO / 4), zero = 0, r;
  if (S->archivio != 1) return 2;
  if (k_leggi_flash(a, d, 4096)) return 0;
  if (!mio(d, k)) { if (!bianco(d, 1024)) return 2; if (!lun) return 1; }
  for (u32 i = 0, u = 0; ; i++) {                      /* uguale a prima: niente da scrivere */
    if (i == POSTO / 4) { if (!u) return 1; break; }
    u |= p[i] ^ (i < (lun + 3) / 4 ? dati[i] : ~0u);
  }
  for (u32 i = 0; i < POSTO / 4; i++) p[i] = i < (lun + 3) / 4 ? dati[i] : ~0u;
  S->scrivendo = 1;
  r = scrivi_settore(SCORTA, k) && scrivi_settore(a, k);
  if (r) { k_scrivi(SCORTA + CORPO + 12, &zero, 4); if (lun) S->usati[n >> 3] |= 1u << (n & 7); else S->usati[n >> 3] &= ~(1u << (n & 7)); }
  S->scrivendo = 0;
  return r;
}
static void apri_archivio(void) {
  u32 *d = S->settore, trovati = 0, bianca, k;
  S->archivio = 2;
  if (k_leggi_flash(SCORTA, d, 4096)) return;
  bianca = bianco(d, 1024) || d[CORPO / 4] == SIGLA; k = d[CORPO / 4 + 2];
  if (k < 167 && mio(d, k)) {                          /* salvataggio interrotto: si completa */
    u32 zero = 0;
    if (!scrivi_settore(ZONA + k * 4096, k)) return;
    k_scrivi(SCORTA + CORPO + 12, &zero, 4);
  }
  for (u32 i = 0; i < 167; i++) {
    u32 f[4];
    if (k_leggi_flash(ZONA + i * 4096 + CORPO, f, 16)) return;
    if (f[0] != SIGLA || f[3] != ~SIGLA || f[2] != i) continue;
    trovati++;
    for (u32 j = 0; j < 3; j++) {                      /* 500 programmi, e nel posto 500 le impostazioni */
      u32 x, n = i * 3 + j;
      if (k_leggi_flash(indirizzo(n), &x, 4)) return;
      if ((x & 0xffff) != 0xffff) S->usati[n >> 3] |= 1u << (n & 7);
    }
  }
  if (bianca || trovati) S->archivio = 1;
  if ((S->usati[62] >> 4 & 1) && !k_leggi_flash(indirizzo(500), d, 12) && d[0] == (12 | 2u << 16) && d[1] == controllo((const u8 *)(d + 2), 4)) { S->trasporto = d[2] & 1; S->tx = d[2] >> 8 & 3; S->tx_start = d[2] >> 10 & 1; if (d[2] >> 4 & 15) S->tenute = entro(d[2] >> 4 & 15, 1, TENUTE); }
}
static void salva_opzioni(void) {
  u32 *d = S->pacco;
  d[0] = 12 | 2u << 16; d[2] = S->trasporto | S->tenute << 4 | S->tx << 8 | S->tx_start << 10; d[1] = controllo((const u8 *)(d + 2), 4);
  archivia(500, d, 12);
}

/* ---- sequenza <-> pacchetto: lunghezza(16) versione(16) controllo(32), poi bit di seguito.
   Motion: 00 = otto punti uguali, 01 = un punto uguale, 10 = scarto di 5 bit, 110 = valore, 111 = nessun valore. ---- */
struct bit { u8 *d; u32 pos, fine; };                  /* d = 0: conta soltanto */
static void metti_bit(struct bit *b, u32 v, u32 n) {
  while (n--) {
    if (b->d && b->pos < b->fine) { u8 *q = &b->d[b->pos >> 3], m = 1u << (b->pos & 7); if (v >> n & 1) *q |= m; else *q &= ~m; }
    b->pos++;
  }
}
static u32 leggi_bit(struct bit *b, u32 n) {
  u32 v = 0;
  while (n--) { v <<= 1; if (b->pos < b->fine) v |= b->d[b->pos >> 3] >> (b->pos & 7) & 1; b->pos++; }
  return v;
}
#define NIENTE 0xffffu
/* s = bit meno importanti tolti ai valori di motion: 0 salvo sequenze estreme */
static u32 impacca(const struct seq *q, u8 *d, u32 s) {
  struct bit b = { d, 64, POSTO * 8 }; u32 n = 0;
  metti_bit(&b, q->lun, 7); metti_bit(&b, q->ris, 4); metti_bit(&b, q->dir, 3); metti_bit(&b, q->dest, 2); metti_bit(&b, q->morbido, 1); metti_bit(&b, q->motion, 1);
  metti_bit(&b, q->quant, 1); metti_bit(&b, (u8)q->swing, 8); metti_bit(&b, q->gate, 8); metti_bit(&b, s, 3); metti_bit(&b, q->attivi[0], 32); metti_bit(&b, q->attivi[1], 32);
  for (u32 i = 0; i < STEP; i++) {
    u32 k = q->p[i].num;
    metti_bit(&b, k != 0, 1); if (!k) continue;
    metti_bit(&b, k - 1, 3);
    for (u32 j = 0; j < k; j++) { const struct nota *x = &q->p[i].n[j]; metti_bit(&b, x->n, 7); metti_bit(&b, x->v, 7); metti_bit(&b, x->dove + 36, 7); metti_bit(&b, x->gate, 13); }
  }
  for (u32 i = 0; i < CORSIE; i++) n += q->c[i].usata && !q->c[i].via;
  metti_bit(&b, n, 4);
  for (u32 i = 0; i < CORSIE; i++) {
    const struct corsia *c = &q->c[i]; u32 prima = NIENTE, uguali = 0;
    if (i >= KNOB) s = 0;                              /* il centro del bend deve restare esatto */
    if (!c->usata || c->via) continue;
    metti_bit(&b, c->par, 8); metti_bit(&b, c->timbri, 2);
    for (u32 k = 0; k <= PUNTI; k++) {
      u32 v = k == PUNTI ? ~0u : c->valido[k >> 5] >> (k & 31) & 1 ? (u32)c->v[k] >> s : NIENTE;
      if (v == prima) { uguali++; continue; }
      for (; uguali >= 8; uguali -= 8) metti_bit(&b, 0, 2);
      for (; uguali; uguali--) metti_bit(&b, 1, 2);
      if (k == PUNTI) break;
      s32 z = (s32)v - (s32)prima;
      if (v == NIENTE) metti_bit(&b, 7, 3);
      else if (prima != NIENTE && z >= -16 && z <= 16) { metti_bit(&b, 2, 2); metti_bit(&b, z < 0 ? z + 16 : z + 15, 5); }
      else { metti_bit(&b, 6, 3); metti_bit(&b, v, 10 - s); }
      prima = v;
    }
  }
  if (q->noti) { metti_bit(&b, 0xe5, 8); metti_bit(&b, q->da_sub, 2); for (u32 i = 0; i < FX_N; i++) metti_bit(&b, q->fx[i], 8); }   /* in coda: le versioni fino alla 1.6 si fermano prima */
  return (b.pos + 7) >> 3;
}
#define LIMITE (POSTO - 4)
/* peso con il taglio piu piccolo che basta; oltre LIMITE se non basta nemmeno il massimo */
static u32 pesa(const struct seq *q, u32 *taglio) {
  u32 n = 0;
  for (*taglio = 0; *taglio < 5; ++*taglio) if ((n = impacca(q, 0, *taglio)) <= LIMITE) return n;
  *taglio = 4; return n;
}
static u32 pacchetto(const struct seq *q) {            /* in S->pacco; 0 = non ci sta */
  u32 s, n = pesa(q, &s); u8 *d = (u8 *)S->pacco;
  if (n > LIMITE) return 0;
  for (u32 i = 0; i < POSTO / 4; i++) S->pacco[i] = ~0u;
  impacca(q, d, s); S->pacco[0] = n | 1u << 16; S->pacco[1] = controllo(d + 8, n - 8);
  return n;
}
static void iniziale(struct seq *q) {
  u8 *d = (u8 *)q;
  for (u32 i = 0; i < sizeof *q; i++) ((volatile u8 *)d)[i] = 0;
  q->lun = 16; q->ris = 2; q->gate = 100; q->motion = q->morbido = q->quant = 1; q->attivi[0] = q->attivi[1] = ~0u;
}
/* i valori arrivano dalla flash o dal computer: fuori dai limiti Korg non si usano */
static u32 fx_u16(const u8 *f, u32 i) { return f[i] | f[i + 1] << 8; }
static u32 fx_buoni(const u8 *f) {
  for (u32 i = 5; i < 10; i++) if (f[i] > 15) return 0;
  return f[0] - 1u < 5 && fx_u16(f, 1) < 1024 && fx_u16(f, 3) < 1024 && f[10] < 2 && fx_u16(f, 11) - 1u < 1025 && f[13] < 16 && f[14] < 16 && f[15] < 16
    && f[16] - 1u < 2 && fx_u16(f, 17) < 1024 && fx_u16(f, 19) < 1024 && f[21] < 18 && f[22] < 20 && f[23] < 2;
}
static int spacca(struct seq *q, const u32 *w) {       /* 1 = buona. Controlla ogni valore: puo arrivare dal computer */
  u32 n = w[0] & 0xffff, s, k; u8 *d = (u8 *)w; struct bit b = { d, 64, n * 8 };
  iniziale(q);
  if (n < 24 || n > POSTO || w[0] >> 16 != 1 || w[1] != controllo(d + 8, n - 8)) return 0;
  q->lun = leggi_bit(&b, 7); q->ris = leggi_bit(&b, 4); q->dir = leggi_bit(&b, 3); q->dest = leggi_bit(&b, 2); q->morbido = leggi_bit(&b, 1); q->motion = leggi_bit(&b, 1);
  q->quant = leggi_bit(&b, 1); q->swing = leggi_bit(&b, 8); q->gate = leggi_bit(&b, 8); s = leggi_bit(&b, 3); q->attivi[0] = leggi_bit(&b, 32); q->attivi[1] = leggi_bit(&b, 32);
  if (!q->lun || q->lun > STEP || q->ris > 8 || q->dir > 4 || q->dest > 2 || q->swing < -75 || q->swing > 75 || q->gate < 5 || q->gate > 200 || s > 4) goto male;
  for (u32 i = 0; i < STEP; i++) {
    if (!leggi_bit(&b, 1)) continue;
    k = leggi_bit(&b, 3) + 1;
    for (u32 j = 0; j < k; j++) {
      struct nota *x = &q->p[i].n[j]; u32 g;
      x->n = leggi_bit(&b, 7); x->v = leggi_bit(&b, 7); g = leggi_bit(&b, 7); x->gate = leggi_bit(&b, 13); x->dove = (s32)g - 36;
      if (!x->v || g > 72 || !x->gate || x->gate > 72 * STEP) goto male;
    }
    q->p[i].num = k;
  }
  if ((k = leggi_bit(&b, 4)) > CORSIE) goto male;
  for (u32 i = 0; i < k; i++) {
    u32 v = NIENTE, max, par = leggi_bit(&b, 8), r = par >= ROTELLE;
    if (r ? par > ROTELLE + 1 || q->c[KNOB + par - ROTELLE].usata : i >= KNOB || !registrabile(par)) goto male;
    struct corsia *c = &q->c[r ? KNOB + par - ROTELLE : i];
    if (r) s = 0;                                      /* le rotelle sono sempre in fondo */
    c->par = par; if (!(c->timbri = leggi_bit(&b, 2))) goto male;
    max = r ? 1023 : PAR[par].max;
    for (u32 j = 0; j < PUNTI; ) {
      u32 m = 1;
      if (!leggi_bit(&b, 1)) m = leggi_bit(&b, 1) ? 1 : 8;
      else if (!leggi_bit(&b, 1)) { s32 z = leggi_bit(&b, 5); if (v == NIENTE) goto male; v += z < 16 ? z - 16 : z - 15; }
      else v = leggi_bit(&b, 1) ? NIENTE : leggi_bit(&b, 10 - s);
      if (j + m > PUNTI || (v != NIENTE && v << s > max)) goto male;
      for (; m; m--, j++) if (v != NIENTE) { c->v[j] = v << s; c->valido[j >> 5] |= 1u << (j & 31); }
    }
    c->ultimo = 0xffff; c->usata = 1;
  }
  if (b.pos > n * 8) goto male;
  if (b.pos + 10 + FX_N * 8 <= n * 8 && leggi_bit(&b, 8) == 0xe5) {
    q->da_sub = leggi_bit(&b, 2); for (u32 i = 0; i < FX_N; i++) q->fx[i] = leggi_bit(&b, 8);
    q->noti = fx_buoni(q->fx); if (!q->noti) q->da_sub = 0;
  }
  return 1;
male:
  iniziale(q); return 0;
}
/* nel compito principale: richieste di salvataggio, di caricamento e dal computer, una per giro */
static void servizio(void) {
  struct seq *altro = &S->banco[Q == &S->banco[0]];
  if (!S->archivio) { apri_archivio(); ricarica(PROGRAMMA); return; }
  if (S->salva) {
    u32 n = S->salva - 1u, nota = S->sporca, r, l;
    S->salva = 0; if (n >= 500) return;
    S->sporca = 0;
    u32 niente = vuota(Q) && !Q->noti; l = niente ? 0 : pacchetto(Q); r = !l && !niente ? 3 : archivia(n, S->pacco, l);
    if (r != 1) S->sporca = nota;
    if (r != 1 || (nota && l)) { S->esito = r + 1; }
    return;
  }
  if (S->opzioni && MODO == 1 && (S->opzioni == 1 || (!S->play && ORA - S->t_opzioni > 3000000))) { S->opzioni = 0; salva_opzioni(); return; }
  if (S->c_cambia || S->c_stop) return;                /* il compito del suono non ha ancora finito */
  if (S->rx_chiedi) {
    u32 r = 0, n = S->rx_posto;
    if (!S->rx_lun || (S->rx_lun == (S->rx[0] & 0xffff) && spacca(altro, S->rx) && (!vuota(altro) || altro->noti))) r = archivia(n, S->rx, S->rx_lun);
    S->rx_esito = r == 1 ? 1 : r + 2; S->rx_chiedi = 0;
    if (r == 1 && n == PROGRAMMA && !S->sporca) ricarica(n);
    return;
  }
  if (S->carica) {
    u32 n = S->carica - 1u;
    S->carica = 0;
    for (u32 i = 0; i < CORSIE; i++) if (Q->c[i].applicata) { Q->c[i].applicata = 0; manda(&Q->c[i], 1, 0); }
    for (u32 i = 0; i < 2; i++) if (S->ruota_t[i]) { u32 t = S->ruota_t[i]; S->ruota_t[i] = 0; ruota(i, t, 1); }
    if (n < 500 && S->archivio == 1 && (S->usati[n >> 3] >> (n & 7) & 1) && !k_leggi_flash(indirizzo(n), S->pacco, POSTO)) spacca(altro, S->pacco); else iniziale(altro);
    S->fresco = 4; S->t_fresco = ORA;
    if (!S->carica) S->c_cambia = 1;                   /* nel frattempo un altro cambio: si ricomincia */
  }
}
/* ---- riga di stato, in basso sul display ----
   Il pannello ha due strati sopra la forma d'onda. Il primo serve alle finestre Korg, il secondo solo a quelle di stile 7 e di tipo 15.
   Il secondo si vede solo sotto il primo: la riga sta dove Korg scrive i parametri, e lascia il posto finche una finestra arriva laggiu.
   Ogni invio e un messaggio solo, cosi non si mescola con quelli di Korg. */
static u32 testo_riga(u8 *m, u32 stile, u32 x, u32 largo, const char *s) {
  u32 n = 8; m[0] = 0x85; m[2] = 0; m[3] = stile; m[4] = x; m[5] = 0; m[6] = largo - 1; m[7] = 11;
  while (*s) m[n++] = *s++;
  m[n++] = 0; m[1] = n; return n;
}
static u32 pezzo(u8 *m, const char *s) { u32 n = (u8)s[1]; for (u32 i = 0; i < n; i++) m[i] = (u8)s[i]; return n; }
/* 0 = uguali, 1 = cambia qualche lettera, 2 = cambia la lunghezza */
static u32 diversa(const char *a, const char *b) { u32 d = 0; while (*a && *b) d |= *a++ != *b++; return *a || *b ? 2 : d; }
/* ---- MT accanto al logo Korg, su uno strato sopra l'immagine: il logo resta quello del pannello. Solo in un avvio normale ---- */
USA void mt_mostra(void) {
  u8 m[40]; u32 n;
  if (STATO || ANNULLATO) return;
  n = pezzo(m, "\x85\x09\x08\1\0\x63\x1f\x13\x0d"); n += testo_riga(m + n, 0x15, 0, 20, "MT"); n += pezzo(m + n, "\x85\4\x09\2");
  k_al_pannello(0, m, n);
}
USA u32 mt_togli(void) { u8 m[4]; return k_al_pannello(0, m, pezzo(m, "\x85\4\x0a\2")); }
static void riga(void) {
  u32 o = ORA, tipo = POPUP_TIPO, da = POPUP_DA, stile = tipo ? STILE_POPUP(tipo) : 1, avviso = S->blocco && o - S->t_blocco < 5000000, ed = !avviso && S->ed_a[0] && o - S->t_ed < 1500000, n, k;
  char a[14], b[12]; u8 m[80];
  if (MODO != 1 || (stile != 1 && stile != 2 && stile != 6) || (!S->seq && !avviso && !ed)) {
    if (S->riga && (stile == 7 || tipo == 15 || k_al_pannello(0, m, pezzo(m, "\x85\4\x0a\2")))) S->riga = 0;
    return;
  }
  if (S->riga && (tipo != S->riga_tipo || da != S->riga_da) && k_al_pannello(0, m, pezzo(m, "\x85\4\x09\2"))) { S->riga_tipo = tipo; S->riga_da = da; }   /* ogni finestra la spegne */
  if (S->riga && o - S->t_riga < 80000) return;
  if (avviso) { metti(a, S->blocco == 1 ? "WRITE SAVE" : "EXIT AGAIN"); metti(b, S->blocco == 1 ? "EXIT LOSE" : "TO LOSE"); }
  else if (ed) { metti(a, S->ed_a); metti(b, S->ed_b); }
  else {
    char *d = numero(metti(a, S->passi ? "STEP " : S->attesa ? "READY " : !S->play ? "STOP " : S->rec ? "REC " : "PLAY "), (S->passi ? S->qui : S->play && S->avviato ? S->passo : 0) + 1);
    *d++ = '/'; numero(d, Q->lun);
    if (CLOCK_MIDI) metti(b, "MIDI");
    else if (!CLOCK_INTERNO) metti(b, "SYNC");
    else { u32 v = k_leggi(0, T_TEMPO); d = numero(b, v / 10); *d++ = '.'; numero(d, v % 10); }
  }
  k = S->riga ? diversa(S->riga_a, a) | diversa(S->riga_b, b) : 2;
  if (!k) return;
  n = pezzo(m, S->riga ? "\x85\5\x0b\1\1" : "\x85\x09\x08\1\0\0\x34\x7f\x0b");
  if (S->riga && k > 1) n += pezzo(m + n, "\x85\x08\1\0\0\0\x7f\x0b");
  k = avviso ? 68 : 88;
  n += testo_riga(m + n, avviso ? 0x17 : 0x12, 0, k, a); n += testo_riga(m + n, avviso ? 0x57 : 0x52, k, 128 - k, b);
  n += pezzo(m + n, S->riga ? "\x85\5\x0b\1\0" : "\x85\4\x09\2");
  if (!k_al_pannello(0, m, n)) return;                 /* coda piena: si riprova al prossimo giro */
  if (!S->riga) { S->riga = 1; S->riga_tipo = tipo; S->riga_da = da; }
  metti(S->riga_a, a); metti(S->riga_b, b); S->t_riga = o;
}
/* dopo WRITE, salvato o annullato, si torna nella pagina SEQ */
static void ritorno(void) {
  u32 m = MODO;
  if (m == 10) S->torna = 2;
  else if (m != 1) S->torna = 0;
  else if (!OCCUPATO && (S->torna == 2 || ORA - S->t_torna > 500000)) { if (S->seq) S->torna = 0; else pagina_seq(); }
}
/* chiamata a ogni giro del compito principale */
USA void grafica(void) {
  if (!pronto()) return;
  u32 o = ORA;
  if (S->mt && mt_togli()) S->mt = 0;
  if (S->torna) ritorno();
  riga();
  if (o - S->t_motion >= 4000) { S->t_motion = o; motion(); }
  if (!OCCUPATO) servizio();
  if (o - S->t_led < 15000) return;
  S->t_led = o;
  if (S->sporca && o - S->t_peso >= 400000) { u32 s; S->t_peso = o; S->colma = pesa(Q, &s) > LIMITE - 100; }
  if (MODO == 1 && !OCCUPATO) {
    timbri();
    if (S->pieno) { u32 k = S->pieno; S->pieno = 0; mostra(k == 1 ? "Motion Full" : "SEQ Full"); }
    if (S->esito) { u32 k = S->esito - 1u; S->esito = 0; mostra(k == 1 ? "SEQ Saved" : k == 3 ? "SEQ Full" : k == 2 ? "SEQ No Mem" : "SEQ Error"); }
    if (S->avanza && S->seq) {
      u32 k = S->avanza; S->avanza = 0;
      if (k == 1) { S->pagina = S->qui / 8; mostra_passo(S->qui); } else mostra(k == 2 ? "REC End" : "Tie");
    }
  }
  if (!S->seq) return;
  if (MODO == 12) return;                              /* elenco SHIFT COMMANDS: la pagina SEQ aspetta sotto */
  if (MODO != 1) { S->seq = S->rec = S->attesa = S->passi = 0; return; }
  if (S->scelta && o - S->t_scelta > 5000000) S->scelta = 0;
  luci();
}

/* messaggi di tempo reale arrivati con il clock MIDI attivo: 2 Start, 3 Continue, 4 Stop */
USA void midi_tempo(u32 m) { if (pronto() && S->trasporto) S->c_midi = m - 1; }
/* voce aggiunta in fondo a GLOBAL 5: numero 0x19, il primo dopo quelli Korg */
#define VOCE 0x19
#define MENU_PAGINA B(0x20012278 + 4)
#define MENU_VOCE   B(0x20012278 + 5)
USA s32 voce_leggi(u32 v) { return v == VOCE ? S->trasporto : v == VOCE + 1 ? S->tx : v == VOCE + 2 ? S->tx_start : k_globale(v); }
USA s32 voce_min(u32 v) { return v - VOCE < 3 ? 0 : k_globale_min(v); }
USA s32 voce_max(u32 v) { return v - VOCE < 3 ? v == VOCE + 1 ? 3 : 1 : k_globale_max(v); }
USA void voce_scrivi(u32 v, s32 x, u32 z) {
  if (v - VOCE > 2) { k_globale_scrivi(v, x, z); return; }
  volatile u8 *d = v == VOCE ? &S->trasporto : v == VOCE + 1 ? &S->tx : &S->tx_start;
  x = x < 0 ? 0 : x > voce_max(v) ? voce_max(v) : x;
  if (*d != x) { *d = x; S->opzioni = 1; }
}
USA void voce_testo(char *d, s32 x) {
  static const char usc[4][8] = { "Off", "SEQ", "ARP", "SEQ+ARP" };
  if (MODO != 8 || MENU_PAGINA != 4 || MENU_VOCE < 4) k_numero(d, x);
  else metti(d, MENU_VOCE == 5 ? usc[(x - 1) & 3] : x > 1 ? "On" : "Off");
}
/* ---- effetti dal Main o dal Sub ----
   Nel programma Korg stanno sempre gli effetti in uso; quelli dell'altro timbro stanno con la sequenza. Cambiare origine li scambia. */
#define P_(x) B(PROGRAMMA_ORA + (x))
static const u8 fx_dove[FX_N] = { 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 71, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 72 };
#define FX_MOD 11                                      /* i primi sono del MOD */
#define FX_VOCE 0xb0                                   /* numeri di parametro liberi: MOD From, DL/RV From */
/* un programma caricato nel Sub: i suoi effetti vanno dove servono */
static void fx_copia(volatile u8 *a, const volatile u8 *b) { for (u32 i = 0; i < FX_N; i++) a[i] = b[i]; }
USA void fx_presi(u32 programma) {
  u8 f[FX_N];
  if (!pronto()) return;
  if (!S->fx_salvo) { S->fx_salvo = 1; S->fx_noti = Q->noti; S->fx_da = Q->da_sub; fx_copia(S->fx_altri, Q->fx); for (u32 i = 0; i < FX_N; i++) S->fx_uso[i] = P_(fx_dove[i]); }
  for (u32 i = 0; i < FX_N; i++) f[i] = B(programma + fx_dove[i]);
  if (!fx_buoni(f)) return;
  for (u32 i = 0; i < FX_N; i++) if (Q->da_sub >> (i >= FX_MOD) & 1) P_(fx_dove[i]) = f[i]; else Q->fx[i] = f[i];
  Q->noti = 1;
}
USA void fx_ridati(void) {
  if (!pronto() || !S->fx_salvo) return;
  Q->noti = S->fx_noti; Q->da_sub = S->fx_da; fx_copia(Q->fx, S->fx_altri); for (u32 i = 0; i < FX_N; i++) P_(fx_dove[i]) = S->fx_uso[i];
}
USA void fx_inizio(void) { if (pronto()) S->fx_salvo = 0; }
static void fx_scegli(u32 g, u32 sub) {
  static const u8 ordine[2][4] = { { 0x3b, 0x23, 0x24, 0 }, { 0x3c, 0x35, 0x36, 0x30 } };      /* come Korg quando carica un programma */
  if (!Q->noti || (Q->da_sub >> g & 1) == sub) return;
  for (u32 i = g ? FX_MOD : 0; i < (g ? FX_N : FX_MOD); i++) { u8 x = P_(fx_dove[i]); P_(fx_dove[i]) = Q->fx[i]; Q->fx[i] = x; }
  Q->da_sub ^= 1u << g; P_(69 + g) = sub ? 2 : 1;      /* vanno al timbro da cui vengono; Mod Effect e Delay/Reverb li allargano */
  for (u32 i = 0; i < 4; i++) if (ordine[g][i]) k_applica(0, ordine[g][i], 0);
}
USA s32 prog_leggi(u32 t, u32 v) { return v - FX_VOCE < 2 ? (pronto() ? Q->da_sub >> (v - FX_VOCE) & 1 : 0) : (s32)k_prog_leggi(t, v); }
USA u32 prog_min(u32 v) { return v - FX_VOCE < 2 ? 0 : k_prog_min(v); }
USA u32 prog_max(u32 v) { return v - FX_VOCE < 2 ? pronto() && Q->noti : k_prog_max(v); }
USA void prog_scrivi(u32 t, u32 v, u32 x) { if (v - FX_VOCE < 2) { if (pronto()) fx_scegli(v - FX_VOCE, x != 0); } else k_param(t, v, x); }
USA void prog_testo(char *d, s32 x) {
  if (MODO != 6 || MENU_PAGINA != 7 || MENU_VOCE - 4u > 1) k_numero(d, x);
  else metti(d, x > 1 ? "Sub" : pronto() && Q->noti ? "Main" : "Main only");
}
__attribute__((used, section(".rodata.nomi"))) const char nome_fx1[] = "MOD From";
__attribute__((used, section(".rodata.nomi"))) const char nome_fx2[] = "DL/RV From";

/* ---- editor: un parametro dalla pagina passa per la stessa strada del pannello, nel compito principale ---- */
/* ogni interruttore ha la sua finestra Korg; ottave, MOD e DELAY/REVERB ci arrivano con un altro numero */
static const u8 ed_tasti[][2] = { { 0x13, 0x13 }, { 0x49, 0x49 }, { 0x4a, 0x90 }, { 0x4d, 0x4d }, { 0x4f, 0x4f }, { 0x50, 0x91 }, { 0x53, 0x53 }, { 0x56, 0x56 }, { 0x57, 0x92 }, { 0x63, 0x63 }, { 0x64, 0x64 }, { 0x65, 0x65 },
                                  { 0x6f, 0x6f }, { 0x70, 0x70 }, { 0x73, 0x73 }, { 0x22, 0x94 }, { 0x3b, 0x94 }, { 0x34, 0x95 }, { 0x3c, 0x95 } };
/* chiamata da i_grafica prima di grafica(), fuori dal suo spazio di pila */
USA void editor(void) {
  if (!pronto()) return;
  for (u32 k = 0; k < 4 && S->ed_out != S->ed_in && !OCCUPATO; k++) {
    u32 i = S->ed_out; S->ed_out = (i + 1) & 31;       /* prima si toglie: da qui in poi un valore nuovo va in un altro posto */
    u32 id = S->ed_id[i], v = S->ed_v[i];
    if (id - FX_VOCE < 2) { fx_scegli(id - FX_VOCE, v != 0); continue; }
    if (id < 0x0d || id > 0x8f || !PAR[id].f) { if (id - 1 > 11 && id != 0x65 && id != 0x66 && id != 0x1e && id != 0x1a) continue; }
    if (PAR[id].timbro) k_pannello(id, v); else k_param(0, id, v);
    if (!SUONO || id == VM_DEPTH) continue;
    u32 m = 0, x = k_leggi(TIMBRO, id); while (m < 0x23 && B(MANOPOLE + m) != id) m++;
    if (id == 0x5c || id - 0x86 < 4) m = 13;           /* SHAPE del MULTI ENGINE: un parametro per ogni tipo */
    if (m < 0x23) { k_mostra(id, x, m, 0); continue; }
    for (m = 0; m < sizeof ed_tasti / 2; m++) if (ed_tasti[m][0] == id) { k_scatto(ed_tasti[m][1], x, 0, 0); break; }
  }
}
__attribute__((used, section(".rodata.nomi"))) const char nome_voce[] = "MIDI Rx StartStop";
__attribute__((used, section(".rodata.nomi"))) const char nome_voce2[] = "MIDI Tx Seq/Arp";
__attribute__((used, section(".rodata.nomi"))) const char nome_voce3[] = "MIDI Tx StartStop";

/* ---- HOLD: un solo punto, all'ingresso della tastiera, valido anche per l'arpeggiatore ---- */
static int suonata(u32 n) {
  for (u32 i = 0, m = ARP_N; i < m && i < 20; i++) if (B(ARP + i * 8) == n && (B(ARP + i * 8 + 3) & 1)) return 1;
  return 0;
}
USA void tasto_on(u32 n, u32 v) {
  if (pronto() && n < 128) {
    if (S->tenuto == 0x13) { S->usato = 1; S->split = n + 1; k_tasto_on(n, v); return; }      /* SHIFT + TEMPO e un tasto: punto di split */
    S->giu[n] = 1; S->via[n] = 0;
    if (S->hold) {
      int gia = S->tenuta[n] && suonata(n);
      if (gia && S->hold == 1) { togli(n); return; }
      S->tenuta[n] = 1; S->quando[n] = ++S->conto; sfoltisci();
      if (gia && ARP_PARTI) return;                    /* HOLD + in arpeggio: la nota c'e gia */
    }
  }
  k_tasto_on(n, v);
}
USA void tasto_off(u32 n) {
  if (pronto() && n < 128) { S->giu[n] = 0; if (S->tenuta[n]) { sfoltisci(); return; } }
  k_tasto_off(n);
}
USA void cambio_programma(u32 p) {
  if (!pronto()) return;
  S->hold = 0;                                         /* come il LATCH Korg */
  for (u32 n = 0; n < 128; n++) S->tenuta[n] = 0;
  u32 reg = S->rec || S->attesa || S->passi;
  S->rec = S->attesa = S->passi = 0; ricarica(p); if (reg) S->riparti = 0;      /* solo da PLAY, non da REC */
}
/* WRITE sul pannello: con il programma si salva la sequenza, nel posto scelto */
USA u32 scrivi(u32 posto, u32 tipo) {
  u32 r = k_scrivi_programma(posto, tipo);
  if (pronto() && r && tipo == 8 && !S->fermo) S->salva = posto + 1;
  return r;
}

/* ---- tipi di arpeggio 6-15. Risultato: posizione nella lista | ottava << 8 ---- */
static u32 converge(u32 p, u32 n) { return p & 1 ? n - 1 - p / 2 : p / 2; }
USA u32 arpeggio(u32 tipo) {
  u8 o[20]; u32 m = 0, n, k, p, r = ARP_RANGE + 1u;
  for (u32 i = 0; i < ARP_N && i < 20; i++) {
    if (!B(ARP + i * 8 + 5)) continue;
    u32 j = m++;
    while (j && B(ARP + o[j - 1] * 8) > B(ARP + i * 8)) { o[j] = o[j - 1]; j--; }
    o[j] = i;
  }
  if (!m) return 0;
  if (ARP_PRIMO) { S->arp_pos = 0; S->arp_k = 0; }
  n = m * r; p = S->arp_pos++;
  u32 giro = n > 1 ? 2 * n - 2 : 1, g = p % giro;
  switch (tipo) {
    case 6: k = g < n ? n - 1 - g : g - n + 1; break;                                /* Fall Rise */
    case 7: k = converge(p % n, n); break;                                           /* Converge */
    case 8: k = converge(n - 1 - p % n, n); break;                                   /* Diverge */
    case 9: k = g < n ? converge(g, n) : converge(giro - g, n); break;               /* Conv Div */
    case 10: k = g < n ? converge(n - 1 - g, n) : converge(g - n + 1, n); break;     /* Div Conv */
    case 11: {                                                                       /* Stochastic */
      if (p) { u32 c = caso() >> 8 & 3; S->arp_k += c < 2 ? 1 : c == 2 ? 0 : -1; }
      k = S->arp_k = (S->arp_k + (s32)n) % (s32)n; break;
    }
    case 12: k = 2 * p % n; break;                                                   /* Up 2 */
    case 13: k = p / 2 % n; break;                                                   /* Repeat */
    case 14: g = p % (2 * n); k = g < n ? g : 2 * n - 1 - g; break;                  /* Up Down, estremi ripetuti */
    default: k = p % r * m;                                                          /* Chord */
      for (u32 i = 1; i < m; i++) {
        u32 e = ARP + o[i] * 8, q = B(e + 5) & 3, x = B(e) + 12 * (k / m);
        while (x > 0x77) x -= 12;
        if (q & 1) k_voce_on(0, 0, x, B(e + 2));
        if (q & 2) k_voce_on(0, 1, x, B(e + 2));
        B(e + 1) = x; B(e + 6) = (B(e + 6) & ~6u) | q << 1 | 8;
        B(ARP_OUT + ARP_OUT_I) = x | 0x80; ARP_OUT_I = (ARP_OUT_I + 1) & 31;
      }
  }
  return o[k % m] | (k / m) << 8;
}
__attribute__((used, section(".rodata.nomi"))) const char *const nomi_tipi[16] = {
  (const char *)0x0806dfaf, (const char *)0x0806dfb6, (const char *)0x0806dfc0, (const char *)0x0806dfbb, (const char *)0x0806dfca, (const char *)0x0806dfc5,
  "Fall Rise", "Converge", "Diverge", "Conv-Div", "Div-Conv", "Stochastic", "Up 2", "Repeat", "Up/Down", "Chord" };

/* una volta, subito prima che Korg dichiari pronto lo strumento */
USA void avvio(void) {
  u8 *d = (u8 *)S;
  for (u32 i = 0; i < sizeof(struct stato); i++) ((volatile u8 *)d)[i] = 0;
  iniziale(&S->banco[0]); iniziale(&S->banco[1]); Q = &S->banco[0]; S->caso = 0x2545F491; S->letti = CODA_IN; S->arp_letti = ARP_USCITE; S->trasporto = 1; S->tenute = TENUTE;
  S->mt = S->azzera = 1; S->magia = MAGIA;
}

/* ---- misuratore di carico ---- */
#define BLOCCO_CICLI 240000u
USA void audio_inizio(void) { if (pronto()) S->au_da = CICLI; }
USA void audio_fine(void) {
  if (!pronto()) return;
  struct carico *c = &S->car; u32 d = CICLI - S->au_da, v = VUOTO_C, l = v - S->au_vuoto;
  S->au_vuoto = v;
  if (S->azzera) {
    for (u32 i = 0; i < sizeof *c / 4; i++) ((volatile u32 *)c)[i] = 0;
    c->da = ORA; S->azzera = 0; return;
  }
  c->libero += l; if (c->libero < l) c->libero_alto++;
  c->somma += d; if (c->somma < d) c->somma_alta++;
  if (d < 6000) return;                                /* risveglio senza un blocco da calcolare */
  c->blocchi++;
  if (d > c->picco) c->picco = d;
  if (d >= BLOCCO_CICLI) c->oltre++;
  d /= BLOCCO_CICLI / 20; c->fasce[d > 20 ? 20 : d]++;
}
/* un giro del compito di tasti, arpeggiatore e sequenza */
static void giro_tasti(void) {
  u32 o = ORA, d = o - S->t_suono;
  if (!S->azzera && d < 1000000 && d > S->car.tasti) S->car.tasti = d;
  S->t_suono = o;
}

/* ---- dialogo con la pagina, a blocchi da 128 byte. I messaggi lunghi arrivano spezzati al computer, questi no.
   Lettura: F0 42 3g 00 01 4B 7A cosa posizione blocco(7+7 bit) F7 -> stesso inizio con 7B, dati a 7 bit, somma(7+7 bit), F7.
     cosa 0: versione. 1-4: unita, con dimensione e codice di controllo come nel comando Korg 1A. 5: sequenza del programma
     posizione + 128 * (blocco >> 7), blocco di 7 bit. 6: programmi con sequenza, un bit ciascuno. 7: esito dell'ultima scrittura.
     8: posizione 0 il carico, 1 lo azzera, 2 nome ed effetti del programma in uso.
     9: posizione 0-2 il programma in uso, 3 stato per l'editor (impronta, programma, pagina, sequenza, effetti dell'altro timbro).
   Parametri dall'editor: 7E e gruppi di cinque byte, senza risposta.
   Scrittura di una sequenza: 7C posizione(7+7 bit) blocco, 128 byte a 7 bit, somma -> 7D con posizione, blocco, 1.
     Blocco 127 con due byte di lunghezza: controlla e salva. Lunghezza 0: toglie la sequenza. ---- */
#define BLOCCO 128
static void apri_messaggio(u32 comando) {
  static const u8 testa[6] = { 0xf0, 0x42, 0x30, 0x00, 0x01, 0x4b };
  for (u32 i = 0; i < 6; i++) k_usb(1, i == 2 ? 0x30 | k_canale() : testa[i]);
  k_usb(1, comando);
}
static void manda_blocco(const u8 *q) {
  static const u32 base[4] = { 0xc0692580, 0xc06b2580, 0xc06d2560, 0xc06f2540 };
  static const u16 passo[4] = { 0x2000, 0x3ffc, 0x3ffc, 0x8ffc };
  static const u8 posti[4] = { 16, 8, 8, 16 };
  u32 m = q[0], n = 0, a = 0, somma = 0, *b = S->uscita;
  if (m > 9) return;
  if (k_usb_libero() < 180) return;                    /* coda piena: nessuna risposta, la pagina ripete */
  if (!m) { b[0] = 7; a = (u32)b; }
  else if (m < 5) {
    if (q[1] >= posti[m - 1]) return;
    a = base[m - 1] + q[1] * passo[m - 1];
    u32 lun = W(a), da = (q[2] | q[3] << 7) * BLOCCO;
    if (lun - 1 >= passo[m - 1] - 12u || da >= lun + 8) return;
    n = lun + 8 - da; if (n > BLOCCO) n = BLOCCO;
    a += da;
  }
  else if (m == 8) {
    a = (u32)b; n = q[1] ? 80 : 4 * 30;
    if (q[1] == 2) for (u32 i = 0; i < 80; i++) ((u8 *)b)[i] = B(PROGRAMMA_ORA + i);
    else if (q[1] == 1) { S->azzera = 1; b[0] = 1; n = 1; }
    else {
      u32 k;                                           /* il compito audio puo interrompere: si copia finche il conto non cambia */
      do { k = S->car.blocchi; for (u32 i = 0; i < 30; i++) b[i] = ((volatile u32 *)&S->car)[i]; } while (k != ((volatile struct carico *)&S->car)->blocchi);
      b[0] = ORA - b[0];
    }
  }
  else if (m == 9) {
    if (q[1] > 6) return;
    a = (u32)b;
    if (q[1] > 3) { n = 128; for (u32 i = 0; i < 64; i++) { u32 id = (q[1] - 4u) * 64 + i; ((volatile u16 *)b)[i] = id < 0x9f ? PAR[id].max : 0; } }      /* massimi: alcuni dipendono dalle unita caricate */
    else
    if (q[1] < 3) { n = q[1] < 2 ? 128 : 336 - 256; for (u32 i = 0; i < n; i++) ((u8 *)b)[i] = B(PROGRAMMA_ORA + q[1] * 128 + i); }
    else {
      u32 h = 0; u8 *d = (u8 *)b; n = 16 + FX_N;
      for (u32 i = 0; i < 336; i += 4) h = (h << 5 | h >> 27) + W(PROGRAMMA_ORA + i) * 0x9e3779b1u;
      b[0] = h; d[4] = PROGRAMMA; d[5] = PROGRAMMA >> 8; d[6] = MODO; d[7] = S->play | S->seq << 1 | S->rec << 2 | S->sporca << 3;
      d[8] = Q->noti; d[9] = Q->da_sub; d[10] = Q->lun; d[11] = S->passo; d[12] = TIMBRO; d[13] = S->hold; d[14] = (S->ed_in - S->ed_out) & 31; d[15] = 0;
      for (u32 i = 0; i < FX_N; i++) d[16 + i] = Q->fx[i];
    }
  }
  else if (S->archivio != 1 || S->scrivendo) return;
  else if (m == 5) {
    u32 posto = q[1] | q[3] << 7, da = q[2] * BLOCCO;
    if (posto >= 500 || da >= POSTO) return;
    a = (u32)b;
    if (S->usati[posto >> 3] >> (posto & 7) & 1) {
      n = POSTO - da; if (n > BLOCCO) n = BLOCCO;
      if (k_leggi_flash(indirizzo(posto) + da, b, n) || S->scrivendo) return;
    }
  }
  else if (m == 6) { a = (u32)S->usati; n = 64; }
  else { a = (u32)&S->rx_esito; n = 1; }
  apri_messaggio(0x7b);
  for (u32 i = 0; i < 4; i++) { somma += q[i]; k_usb(1, q[i]); }
  if (!m) { somma += b[0]; k_usb(1, b[0]); }
  for (u32 i = 0; i < n; i += 7) {
    u32 k = n - i < 7 ? n - i : 7, alti = 0;
    for (u32 j = 0; j < k; j++) alti |= (u32)(B(a + i + j) >> 7) << j;
    somma += alti; k_usb(1, alti);
    for (u32 j = 0; j < k; j++) { u32 x = B(a + i + j) & 127; somma += x; k_usb(1, x); }
  }
  k_usb(1, somma & 127); k_usb(1, somma >> 7 & 127); k_usb(1, 0xf7);
}
static void ricevi_sequenza(const u8 *q, u32 n) {      /* q: dopo il comando; n: byte prima di F7 */
  u32 posto = q[0] | q[1] << 7, blocco = q[2], somma = 0;
  if (n < 5 || S->archivio != 1 || S->rx_chiedi || posto >= 500 || k_usb_libero() < 180) return;
  for (u32 i = 0; i < n - 2; i++) somma += q[i];
  if ((somma & 127) != q[n - 2] || (somma >> 7 & 127) != q[n - 1]) return;
  if (blocco == 127) {
    if (n != 7) return;
    S->rx_lun = q[3] | q[4] << 7; S->rx_posto = posto;
    if (S->rx_lun > POSTO) return;
    S->rx_esito = 0; S->rx_chiedi = 1;
  } else {
    u32 da = blocco * BLOCCO; const u8 *d = q + 3; u8 *r = (u8 *)S->rx;
    if (blocco > 10 || n != 3 + 147 + 2) return;
    for (u32 i = 0; i < BLOCCO; i++) {
      u32 g = i / 7 * 8;
      if (da + i < POSTO) r[da + i] = d[g + 1 + i % 7] | (d[g] >> i % 7 & 1) << 7;
    }
  }
  apri_messaggio(0x7d); k_usb(1, q[0]); k_usb(1, q[1]); k_usb(1, blocco); k_usb(1, 1); k_usb(1, 0xf7);
}
USA u32 sysex(u32 porta, u32 byte) {
  u32 mio_ = 0, r;
  if (porta == 1 && pronto()) {
    if (SYSEX_POS(1) == 1) S->sx_n = 0;
    if (byte == 0xf7) {
      const u8 *x = S->sx; u32 n = S->sx_n;
      if (n >= 6 && n < 180 && x[0] == 0x42 && x[1] == (0x30 | k_canale()) && !x[2] && x[3] == 1 && x[4] == 0x4b)
        mio_ = x[5] == 0x7a && n == 10 ? 1 : x[5] == 0x7c ? 2 : x[5] == 0x7e && n >= 11 ? 3 : x[5] == 0x79 && n == 30 ? 4 : 0;
    }
    else if (S->sx_n < 180) S->sx[S->sx_n++] = byte;
  }
  r = k_sysex(porta, byte);                            /* Korg riceve sempre tutto e ignora i comandi che non conosce */
  if (mio_ == 1) manda_blocco(S->sx + 6);
  if (mio_ == 2) ricevi_sequenza(S->sx + 6, S->sx_n - 6u);
  if (mio_ == 3) for (u32 i = 6; i + 5 <= S->sx_n; i += 5) {       /* parametri dall'editor: numero(7+7 bit), valore(7+7+7 bit) */
    const u8 *x = S->sx + i; u32 k = S->ed_in, id = x[0] | x[1] << 7;
    if (k != S->ed_out && S->ed_id[(k - 1) & 31] == id) k = (k - 1) & 31;      /* lo stesso di prima, non ancora usato: basta l'ultimo valore */
    else if (((k + 1) & 31) == S->ed_out) break;
    S->ed_id[k] = id; S->ed_v[k] = x[2] | x[3] << 7 | x[4] << 14; S->ed_in = (k + 1) & 31;
  }
  if (mio_ == 4) {                                     /* nome e valore per la riga in basso: parametri senza manopola ne interruttore */
    for (u32 i = 0; i < 24; i++) { u32 c = S->sx[6 + i]; if (c < 32 || c > 126) c = 0; if (i < 13) S->ed_a[i] = c; else S->ed_b[i - 13] = c; }
    S->t_ed = ORA;
  }
  if (mio_) S->sx_n = 180;
  return r;
}
