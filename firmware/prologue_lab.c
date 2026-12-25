/* Prologue Lab: sequencer in tempo reale con motion, HOLD +/- e HOLD +, tipi di arpeggio aggiunti.
   Gira accanto al firmware Korg 2.10. Tutto lo stato sta nella SDRAM non usata da Korg.
   Compiti: suono (tick, suono), pannello (pannello, rotella, param) e principale (grafica). */
#include "korg.h"
#define STEP 16
#define NOTE 8
#define CORSIE 4
#define SUBS 4
#define PUNTI (STEP * SUBS)
#define MAGIA 0x31514553u
#define USA __attribute__((used, noinline))

struct nota { u8 n, v, salta; u16 gate; };
struct passo { u8 num; struct nota n[NOTE]; };
struct corsia { volatile u8 usata, par, timbri, calda, via; u8 applicata, resto; u16 vivo, ultimo; volatile u32 valido[2]; volatile u16 v[PUNTI]; };
struct evento { u8 par, timbri; u16 v; };
struct suona { u8 on, n, parti; u32 fine; };
struct aperta { u8 on, n, passo; u32 da; };

struct stato {
  u32 magia;
  /* comandi e impostazioni, scritti dal pannello */
  volatile u8 seq, play, rec, attesa, pagina, cancella, scelta, conferma, bersaglio;
  volatile u8 lun, ris, dir, dest, morbido, motion;
  volatile s8 swing; volatile u8 gate; volatile u16 attivi;
  volatile u8 c_play, c_stop, c_note, c_motion;      /* richieste al compito del suono; c_motion: corsia+1, 9 = tutte */
  volatile u8 pieno, avvisa_rec;
  u32 mangiati, t_scelta, t_led, t_motion, led_prima; u8 tick_grafica;
  /* posizione, scritta dal compito del suono */
  volatile u8 passo, dopo; volatile u16 t; u8 verso; volatile u8 avviato; u32 orologio, caso; u8 letti;
  struct passo p[STEP]; struct suona s[24]; struct aperta a[24];
  /* motion */
  struct corsia c[CORSIE]; struct evento e[16]; volatile u8 e_in, e_out;
  /* hold */
  volatile u8 hold; volatile u8 giu[128], tenuta[128]; u32 quando[128], conto;
  /* arpeggio */
  u32 arp_pos; s32 arp_k;
  char testo[24];
  /* SysEx ricevuto */
  u8 sx[12], sx_n;
};
#define S ((struct stato *)0xC07F0000)
static inline int pronto(void) { return STATO == 3 && S->magia == MAGIA; }

/* ---- testo ---- */
static char *metti(char *d, const char *s) { while (*s) *d++ = *s++; *d = 0; return d; }
static char *numero(char *d, s32 v) {
  if (v < 0) { *d++ = '-'; v = -v; }
  if (v >= 100) *d++ = '0' + v / 100;
  if (v >= 10) *d++ = '0' + v / 10 % 10;
  *d++ = '0' + v % 10; *d = 0; return d;
}
static void mostra(const char *s) {
  k_scritta(5, s, 0, 0);
  if (POPUP_MS == 1000) POPUP_MS = 1500;
}

/* ---- parti suonate da una nota del sequencer: le stesse che suonerebbe la tastiera, o una fissa ---- */
static u32 parti(u32 n) {
  if (!SUB_ON || S->dest == 1) return 1;
  if (S->dest == 2) return 2;
  if (TIPO_SUB != 2) return 3;
  return (n < SPLIT) == !SUB_ALTO ? 2 : 1;
}
#define PORTA 2      /* priorita piu bassa: la tastiera puo sempre prendere le voci */
static void zitta(struct suona *x) {
  if (x->parti & 1) k_voce_off(PORTA, 0, x->n);
  if (x->parti & 2) k_voce_off(PORTA, 1, x->n);
  x->on = 0;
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
  x->n = n; x->parti = q; x->fine = S->orologio + (dura ? dura : 1); x->on = 1;
}

/* ---- sequenza ---- */
static inline u32 durata(void) { return 72u << S->ris; }     /* tick per passo: 72 = un sedicesimo */
static u32 caso(void) { u32 x = S->caso; x ^= x << 13; x ^= x >> 17; x ^= x << 5; return S->caso = x; }
static s32 scarto(u32 p) { return p & 1 ? (s32)durata() * S->swing / 100 : 0; }
static int aperta(u32 n) { for (u32 i = 0; i < 24; i++) if (S->a[i].on && S->a[i].n == n) return 1; return 0; }

static void suona_passo(u32 p) {
  struct passo *q = &S->p[p];
  if (S->rec && S->cancella) { q->num = 0; return; }
  for (u32 i = 0; i < q->num; i++) {
    struct nota *x = &q->n[i];
    if (x->salta) { x->salta = 0; continue; }          /* appena suonata a mano, un attimo prima del passo */
    if (!(S->attivi >> p & 1) || (S->rec && aperta(x->n))) continue;
    accendi(x->n, x->v, ((u32)x->gate << S->ris) * S->gate / 100);
  }
}
static u32 prossimo(u32 p) {
  u32 n = S->lun;
  if (n < 2) return 0;
  switch (S->dir) {
    case 1: return p == 0 || p >= n ? n - 1 : p - 1;
    case 2:
      if (p >= n - 1) S->verso = 1; else if (p == 0) S->verso = 0;
      return S->verso ? (p >= n ? n - 1 : p - 1) : p + 1;
    case 3: { u32 r = caso() >> 8 & 3; return r < 2 ? (p + 1) % n : r == 2 ? p % n : (p + n - 1) % n; }
    case 4: return caso() % n;
  }
  return p + 1 >= n ? 0 : p + 1;
}

static u32 primo(void) { return S->dir == 1 && S->lun ? S->lun - 1u : 0; }

/* ---- motion: scrittura, nel compito del suono ---- */
static void segna(struct corsia *c, u32 k) { c->v[k] = c->vivo; c->valido[k >> 5] |= 1u << (k & 31); }
static u32 punto(u32 p, u32 t) { u32 q = durata() / SUBS; t /= q; return p * SUBS + (t < SUBS ? t : SUBS - 1); }
static void punto_motion(void) {
  u32 k = punto(S->passo, S->t);
  for (u32 i = 0; i < CORSIE; i++) {
    struct corsia *c = &S->c[i];
    if (!c->calda) continue;
    segna(c, k);
    if (!S->rec || !--c->resto) c->calda = 0;          /* finito: la corsia suona da sola */
  }
}
static void evento_motion(struct evento e) {
  struct corsia *c = 0;
  for (u32 i = 0; i < CORSIE; i++) {
    struct corsia *x = &S->c[i];
    if (x->via) continue;
    if (x->usata && x->par == e.par && x->timbri == e.timbri) { c = x; break; }
    if (!x->usata && !c) c = x;
  }
  if (!c) { S->pieno = 1; return; }
  if (!c->usata) { c->par = e.par; c->timbri = e.timbri; c->valido[0] = c->valido[1] = 0; c->usata = 1; }
  /* un giro intero dal primo tocco; chi continua a muovere riscrive solo finche muove */
  if (!c->calda) c->resto = S->lun * SUBS; else if (c->resto < SUBS) c->resto = SUBS;
  c->vivo = e.v; c->calda = 1;
  segna(c, punto(S->passo, S->t));
}

/* ---- registrazione delle note, nel compito del suono ---- */
static void registra(u32 n, u32 v) {
  u32 d = durata(), p = S->passo; s32 t = S->t, s; u8 salta;
  if (!S->avviato) { p = primo(); salta = 1; }
  else if (t >= (s32)d / 2) { p = S->dopo; s = scarto(p); salta = s >= 0 || t < (s32)d + s; }
  else { s = scarto(p); salta = t < s; }
  struct passo *q = &S->p[p]; struct nota *x = 0;
  for (u32 i = 0; i < q->num; i++) if (q->n[i].n == n) x = &q->n[i];
  if (!x) { if (q->num == NOTE) return; x = &q->n[q->num++]; }
  x->n = n; x->v = v; x->salta = salta; x->gate = 54;
  S->attivi |= 1u << p;
  for (u32 i = 0; i < 24; i++) if (!S->a[i].on) {
    S->a[i].n = n; S->a[i].passo = p; S->a[i].da = S->orologio; S->a[i].on = 1; break;
  }
}
static void chiudi(u32 n) {
  for (u32 i = 0; i < 24; i++) {
    struct aperta *a = &S->a[i];
    if (!a->on || a->n != n) continue;
    u32 g = (S->orologio - a->da) >> S->ris, m = 72u * S->lun; struct passo *q = &S->p[a->passo];
    g = g < 1 ? 1 : g > m ? m : g;
    for (u32 j = 0; j < q->num; j++) if (q->n[j].n == n) q->n[j].gate = g;
    a->on = 0;
  }
}
static void ferma(void) {
  zitte(); S->play = S->rec = S->attesa = S->avviato = S->cancella = 0; S->passo = S->t = 0;
  for (u32 i = 0; i < 24; i++) if (S->a[i].on) chiudi(S->a[i].n);
  for (u32 i = 0; i < CORSIE; i++) S->c[i].calda = 0;
}

/* chiamata a ogni giro del compito del suono */
USA void suono(void) {
  if (!pronto()) return;
  if (S->c_stop) { S->c_stop = 0; ferma(); }
  if (S->c_play) { S->c_play = 0; zitte(); S->avviato = 0; S->attesa = 0; S->play = 1; }
  if (S->c_note) { S->c_note = 0; for (u32 i = 0; i < STEP; i++) S->p[i].num = 0; S->attivi = 0xffff; }
  if (S->c_motion) {
    u32 m = S->c_motion; S->c_motion = 0;
    for (u32 i = 0; i < CORSIE; i++) if (S->c[i].usata && (m == 9 || m == i + 1)) { S->c[i].calda = 0; S->c[i].via = 1; }
  }
  while (S->letti != CODA_IN) {
    u32 w = CODA(S->letti), n = w >> 7 & 127, v = w & 127;
    S->letti = (S->letti + 1) & 127;
    if (w >> 14 == 3) continue;
    if (!v) { chiudi(n); continue; }
    if (!S->rec) continue;
    if (S->attesa) { S->attesa = 0; S->avviato = 0; S->play = 1; }     /* la prima nota fa partire la sequenza */
    if (S->play) registra(n, v);
  }
  while (S->e_out != S->e_in) {
    struct evento e = S->e[S->e_out];
    S->e_out = (S->e_out + 1) & 15;
    if (S->play && S->avviato && S->rec) evento_motion(e);
  }
}
/* chiamata da Korg 72 volte per sedicesimo, con clock interno, MIDI o SYNC */
USA void tick(void) {
  if (!pronto() || !S->play) return;
  s32 d = durata(), s; int primo_tick = 0;
  S->orologio++;
  for (u32 i = 0; i < 24; i++) if (S->s[i].on && (s32)(S->orologio - S->s[i].fine) >= 0) zitta(&S->s[i]);
  if (!S->avviato) {
    S->verso = 0; S->passo = primo(); S->t = 0; S->dopo = prossimo(S->passo); S->avviato = 1; primo_tick = 1;
  } else if (S->t + 1 >= d) { S->t = 0; S->passo = S->dopo; S->dopo = prossimo(S->passo); }
  else S->t++;
  s = scarto(S->passo);
  if (s >= 0 ? S->t == s : primo_tick) suona_passo(S->passo);
  s = scarto(S->dopo);
  if (s < 0 && S->t == d + s) suona_passo(S->dopo);
  if (!(S->t % (u32)(d / SUBS))) punto_motion();
}

/* ---- motion: lettura dei knob e riproduzione. Il programma in memoria non viene mai modificato ---- */
static int registrabile(u32 p) {
  return p == 0x23 || p == 0x24 || p == 0x35 || p == 0x36 || (p >= 0x42 && p <= 0x44) || (p >= 0x49 && p <= 0x55) || p == 0x57 ||
         (p >= 0x5b && p <= 0x64) || (p >= 0x67 && p <= 0x73) || (p >= 0x86 && p <= 0x89);
}
USA void param(u32 p, u32 da, u32 v, u32 applica, u32 timbro) {
  if (!pronto() || !S->rec || !S->play || da != 1 || !applica || !registrabile(p)) return;
  u32 q = 1, i = S->e_in, j = (i + 1) & 15;
  if (PAR[p].timbro) q = timbro <= 1 ? 1u << timbro : UN_TIMBRO ? 3 : 1u << (TIMBRO & 1);
  if (j == S->e_out) return;
  v = v < PAR[p].min ? PAR[p].min : v > PAR[p].max ? PAR[p].max : v;
  S->e[i].par = p; S->e[i].timbri = q; S->e[i].v = v; S->e_in = j;
}
static void manda(struct corsia *c, int base, u32 v) {
  const volatile struct par *p = &PAR[c->par];
  for (u32 t = 0; t < 2; t++) if (c->timbri >> t & 1)
    ((void (*)(u32, u32, u32))p->f)(t, p->sub, base ? k_leggi(t, c->par) : v);
}
static void motion(void) {
  u32 p, t, dopo, q = durata() / SUBS;
  do { p = S->passo; dopo = S->dopo; t = S->t; } while (p != S->passo);
  u32 k = punto(p, t), sub = k % SUBS, k2 = sub < SUBS - 1 ? k + 1 : dopo * SUBS;
  for (u32 i = 0; i < CORSIE; i++) {
    struct corsia *c = &S->c[i];
    if (!c->usata) continue;
    if (c->via || c->calda || !S->play || !S->avviato || !S->motion) {
      if (c->applicata && !c->calda) manda(c, 1, 0);     /* torna al valore del programma */
      c->applicata = 0;
      if (c->via) { c->usata = 0; c->via = 0; }
      continue;
    }
    if (!(c->valido[k >> 5] >> (k & 31) & 1)) continue;
    s32 x = c->v[k];
    if (S->morbido && PAR[c->par].max > 127 && (c->valido[k2 >> 5] >> (k2 & 31) & 1)) x += ((s32)c->v[k2] - x) * (s32)(t % q) / (s32)q;
    if (c->applicata && x == c->ultimo) continue;
    manda(c, 0, x); c->ultimo = x; c->applicata = 1;
  }
}

/* ---- pagina SEQ ---- */
enum { L_REC = 8, L_PLAY = 0x13, L_TIPO = 0x14, L_RANGE = 0x15 };
static void luci(void) {
  u32 lampo = ORA >> 17 & 1, o = S->pagina * 8;
  for (u32 i = 0; i < 8; i++) {
    u32 p = o + i, on = p < S->lun && (S->attivi >> p & 1);
    if (S->play && S->avviato && p == S->passo) on = !on;
    k_led_tasto(0, i, on);
  }
  k_led(0, L_PLAY, S->play); k_led(0, L_REC, S->rec && (S->play || lampo));
  k_led(0, L_RANGE, S->pagina); k_led(0, L_TIPO, S->motion);
}
static void entra(void) {
  S->led_prima = LED_BASE; S->scelta = S->conferma = 0;
  if (ARP_LATCH) k_led(2, L_PLAY, 0);
  S->seq = 1; mostra("SEQ ON");
}
static void esci(void) {
  S->seq = 0; S->scelta = S->cancella = 0;
  for (u32 i = 0; i < 8; i++) k_led_tasto(0, i, S->led_prima >> (B(0x08068b48 + i) & 31) & 1);
  k_led(0, L_REC, 0); k_led(0, L_RANGE, 0); k_led(0, L_TIPO, 0);
  if (ARP_LATCH) k_led_latch(1); else k_led(0, L_PLAY, k_leggi(0, 0x3d) != 0);
}
static void mostra_scelta(void) {
  static const char dir[5][11] = { "Forward", "Reverse", "Bounce", "Stochastic", "Random" };
  char *d = S->testo;
  switch (S->scelta) {
    case 1: numero(metti(d, "Length "), S->lun); break;
    case 2: numero(metti(d, "Step 1/"), 16 >> S->ris); break;
    case 3: metti(d, dir[S->dir]); break;
    case 4: numero(metti(d, "Swing "), S->swing); break;
    case 5: numero(metti(d, "Gate "), S->gate); break;
    case 6: metti(d, S->dest == 1 ? "Play Main" : S->dest == 2 ? "Play Sub" : "Play Keys"); break;
    case 7: metti(d, S->morbido ? "Smooth ON" : "Smooth OFF"); break;
    case 8:
      if (S->bersaglio < 3) metti(d, S->bersaglio == 0 ? "Clear All?" : S->bersaglio == 1 ? "Clr Notes?" : "Clr Motion?");
      else { char *e = metti(d, "Clr "); const char *n = (const char *)PAR[S->c[S->bersaglio - 3].par].nome2; for (u32 i = 0; i < 11 && n[i]; i++) *e++ = n[i]; *e++ = '?'; *e = 0; }
      break;
  }
  mostra(d); S->t_scelta = ORA;
}
static s32 entro(s32 v, s32 a, s32 b) { return v < a ? a : v > b ? b : v; }
/* 1 = movimento usato qui, 0 = lo gestisce Korg */
USA u32 rotella(u32 r, u32 quale, u32 mossa) {
  (void)r; s32 m = entro((s16)mossa, -8, 8);
  if (!pronto() || !S->seq || !S->scelta || quale || MODO != 1 || OCCUPATO || !m) return 0;
  switch (S->scelta) {
    case 1: S->lun = entro(S->lun + m, 1, STEP); break;
    case 2: S->ris = entro(S->ris - (m > 0 ? 1 : -1), 0, 4); break;
    case 3: S->dir = entro(S->dir + (m > 0 ? 1 : -1), 0, 4); break;
    case 4: S->swing = entro(S->swing + m, -75, 75); break;
    case 5: S->gate = entro(S->gate + m * (S->gate + (m < 0 ? -1 : 0) >= 100 ? 5 : 1), 5, 200); break;
    case 6: S->dest = entro(S->dest + (m > 0 ? 1 : -1), 0, 2); break;
    case 7: S->morbido = m > 0; break;
    case 8: {
      s32 b = S->bersaglio;
      do { b += m > 0 ? 1 : -1; } while (b >= 3 && b < 3 + CORSIE && !S->c[b - 3].usata);
      if (b >= 0 && b < 3 + CORSIE) S->bersaglio = b;
    }
  }
  mostra_scelta(); return 1;
}
static void ciclo_hold(void) {
  u32 h = S->hold == 2 ? 0 : S->hold + 1;
  if (h == 1) for (u32 n = 0; n < 128; n++) if (S->giu[n]) S->tenuta[n] = 1;
  S->hold = h;
  if (!h) for (u32 n = 0; n < 128; n++) if (S->tenuta[n]) { S->tenuta[n] = 0; if (!S->giu[n]) k_tasto_off(n); }
  mostra(h == 1 ? "HOLD +/-" : h == 2 ? "HOLD +" : "HOLD OFF");
}
static void tasto_seq(u32 c) {
  if (c < 8 && SHIFT) {
    if (c == 7 && S->scelta == 8) {
      u32 b = S->bersaglio;
      if (b != 2 && b < 3) S->c_note = 1;
      if (b != 1) S->c_motion = b < 3 ? 9 : b - 2;
      S->scelta = 0; mostra("Cleared"); return;
    }
    S->scelta = c + 1; S->bersaglio = 0; mostra_scelta(); return;
  }
  S->scelta = 0;
  if (c < 8) { S->attivi ^= 1u << (S->pagina * 8 + c); return; }
  switch (c) {
    case 0x10: if (S->play) { S->c_stop = 1; mostra("STOP"); } else { S->c_play = 1; mostra(S->rec ? "REC" : "PLAY"); } break;
    case 0x08:
      if (S->rec) { S->rec = S->attesa = S->cancella = 0; mostra("REC OFF"); }
      else if (S->play) { S->rec = 1; mostra("REC"); }
      else { S->attesa = 1; S->rec = 1; mostra("REC Ready"); }
      break;
    case 0x12: S->pagina ^= 1; mostra(S->pagina ? "Step 9-16" : "Step 1-8"); break;
    case 0x11:
      if (SHIFT) { S->motion ^= 1; mostra(S->motion ? "Motion ON" : "Motion OFF"); }
      else if (S->rec && S->play) { S->cancella = 1; mostra("REST"); }
      break;
  }
}
/* 1 = tasto usato qui, 0 = lo gestisce Korg */
USA u32 pannello(u32 r, u32 c, u32 premuto) {
  (void)r;
  if (!pronto() || c > 31) return 0;
  u32 b = 1u << c;
  if (!premuto) {
    if (!(S->mangiati & b)) return 0;
    S->mangiati &= ~b; if (c == 0x11) S->cancella = 0;
    return 1;
  }
  if (MODO != 1 || OCCUPATO || k_bloccato() || k_live() || k_dialogo(0x20012278)) return 0;
  if (SHIFT && c == 0x10) ciclo_hold();
  else if (SHIFT && c == 0x08) { if (S->seq) { esci(); mostra("SEQ OFF"); } else entra(); }
  else {
    if (SHIFT && c == 0x0a) { S->c_stop = 1; if (S->seq) esci(); return 0; }   /* accordatura Korg: silenzio */
    if (!S->seq) return 0;
    if (c == 0x09) { esci(); return 0; }                                       /* WRITE resta quello di Korg */
    if (c == 0x0a) { esci(); mostra("SEQ OFF"); }
    else if (c < 9 || (c >= 0x10 && c <= 0x12)) tasto_seq(c);
    else return 0;
  }
  S->mangiati |= b; return 1;
}
/* chiamata a ogni giro del compito principale */
USA void grafica(void) {
  if (!pronto()) return;
  u32 o = ORA;
  if (o - S->t_motion >= 4000) { S->t_motion = o; motion(); }
  if (o - S->t_led < 15000) return;
  S->t_led = o;
  if (S->pieno) { S->pieno = 0; if (MODO == 1 && !OCCUPATO) mostra("Motion Full"); }
  if (!S->seq) return;
  if (MODO != 1) { S->seq = 0; return; }
  if (S->scelta && o - S->t_scelta > 5000000) S->scelta = 0;
  luci();
}

/* ---- HOLD: un solo punto, all'ingresso della tastiera, valido anche per l'arpeggiatore ---- */
static int suonata(u32 n) {
  for (u32 i = 0, m = ARP_N; i < m && i < 20; i++) if (B(ARP + i * 8) == n && (B(ARP + i * 8 + 3) & 1)) return 1;
  return 0;
}
#define TENUTE 14    /* l'elenco note Korg ha 20 posti: oltre questo numero esce la nota tenuta da piu tempo */
static void sfoltisci(void) {
  u32 q = 0, v = 128;
  for (u32 i = 0; i < 128; i++) if (S->tenuta[i]) {
    q++;
    if (!S->giu[i] && (v == 128 || (s32)(S->quando[i] - S->quando[v]) < 0)) v = i;
  }
  if (q > TENUTE && v < 128) { S->tenuta[v] = 0; k_tasto_off(v); }
}
USA void tasto_on(u32 n, u32 v) {
  if (pronto() && n < 128) {
    S->giu[n] = 1;
    if (S->hold) {
      int gia = S->tenuta[n] && suonata(n);
      if (gia && S->hold == 1) { S->tenuta[n] = 0; k_tasto_off(n); return; }
      S->tenuta[n] = 1; S->quando[n] = ++S->conto; sfoltisci();
      if (gia && ARP_PARTI) return;                    /* HOLD + in arpeggio: la nota c'e gia */
    }
  }
  k_tasto_on(n, v);
}
USA void tasto_off(u32 n) {
  if (pronto() && n < 128) { S->giu[n] = 0; if (S->tenuta[n]) return; }
  k_tasto_off(n);
}
USA void cambio_programma(void) {
  if (!pronto()) return;
  S->hold = 0;                                         /* come il LATCH Korg */
  for (u32 n = 0; n < 128; n++) S->tenuta[n] = 0;
  for (u32 i = 0; i < CORSIE; i++) S->c[i].ultimo = 0xffff;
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
  S->lun = STEP; S->gate = 100; S->motion = S->morbido = 1; S->attivi = 0xffff; S->caso = 0x2545F491; S->letti = CODA_IN;
  S->magia = MAGIA;
}

/* ---- lettura delle unita a blocchi da 128 byte. I messaggi lunghi arrivano spezzati al computer, questi no.
   F0 42 3g 00 01 4B 7A modulo posizione blocco(7+7 bit) F7 -> stesso inizio con 7B, dati a 7 bit, somma(7+7 bit), F7.
   Dati: dimensione, codice di controllo e unita, come nel comando Korg 1A. Modulo 0: versione. Sola lettura. ---- */
#define BLOCCO 128
static void manda_blocco(const u8 *q) {
  static const u32 base[4] = { 0xc0692580, 0xc06b2580, 0xc06d2560, 0xc06f2540 };
  static const u16 passo[4] = { 0x2000, 0x3ffc, 0x3ffc, 0x8ffc };
  static const u8 posti[4] = { 16, 8, 8, 16 };
  static const u8 testa[6] = { 0xf0, 0x42, 0x30, 0x00, 0x01, 0x4b };
  u32 m = q[0], n = 0, a = 0, somma = 0;
  if (m) {
    if (m > 4 || q[1] >= posti[m - 1]) return;
    a = base[m - 1] + q[1] * passo[m - 1];
    u32 lun = W(a), da = (q[2] | q[3] << 7) * BLOCCO;
    if (lun - 1 >= passo[m - 1] - 12u || da >= lun + 8) return;
    n = lun + 8 - da; if (n > BLOCCO) n = BLOCCO;
    a += da;
  }
  if (k_usb_libero() < 180) return;                    /* coda piena: nessuna risposta, la pagina ripete */
  for (u32 i = 0; i < 6; i++) k_usb(1, i == 2 ? 0x30 | k_canale() : testa[i]);
  k_usb(1, 0x7b);
  for (u32 i = 0; i < 4; i++) { somma += q[i]; k_usb(1, q[i]); }
  if (!m) { somma += 2; k_usb(1, 2); }
  for (u32 i = 0; i < n; i += 7) {
    u32 k = n - i < 7 ? n - i : 7, alti = 0;
    for (u32 j = 0; j < k; j++) alti |= (u32)(B(a + i + j) >> 7) << j;
    somma += alti; k_usb(1, alti);
    for (u32 j = 0; j < k; j++) { u32 x = B(a + i + j) & 127; somma += x; k_usb(1, x); }
  }
  k_usb(1, somma & 127); k_usb(1, somma >> 7 & 127); k_usb(1, 0xf7);
}
USA u32 sysex(u32 porta, u32 byte) {
  u32 mio = 0, r;
  if (porta == 1 && pronto()) {
    if (SYSEX_POS(1) == 1) S->sx_n = 0;
    if (S->sx_n < 12) S->sx[S->sx_n++] = byte;
    mio = byte == 0xf7 && S->sx_n == 11 && S->sx[0] == 0x42 && S->sx[1] == (0x30 | k_canale()) && !S->sx[2] && S->sx[3] == 1 && S->sx[4] == 0x4b && S->sx[5] == 0x7a;
    if (byte == 0xf7) S->sx_n = 12;
  }
  r = k_sysex(porta, byte);                            /* Korg riceve sempre tutto e ignora i comandi che non conosce */
  if (mio) manda_blocco(S->sx + 6);
  return r;
}
