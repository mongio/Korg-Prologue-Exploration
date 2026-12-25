/* Legge le unita logue del Korg prologue da macOS senza passare dal browser.
   Il Mac chiude i SysEx lunghi con F7 in piu; qui si tolgono, contando i byte attesi. Manda solo richieste di lettura.
   Le dichiarazioni sono scritte a mano, per poterlo costruire senza l'SDK Apple. */
typedef unsigned char u8; typedef unsigned int u32; typedef unsigned long ul; typedef unsigned short u16;
typedef const void *CF;
#pragma pack(push, 4)
struct pacchetto { unsigned long long t; u16 n; u8 d[256]; };
struct lista { u32 n; struct pacchetto p[1]; };
#pragma pack(pop)
int MIDIClientCreate(CF, void *, void *, u32 *);
int MIDIInputPortCreate(u32, CF, void (*)(const struct lista *, void *, void *), void *, u32 *);
int MIDIOutputPortCreate(u32, CF, u32 *);
int MIDIPortConnectSource(u32, u32, void *);
int MIDISend(u32, u32, const struct lista *);
ul MIDIGetNumberOfSources(void); ul MIDIGetNumberOfDestinations(void); u32 MIDIGetSource(ul); u32 MIDIGetDestination(ul);
int MIDIObjectGetStringProperty(u32, CF, CF *);
CF CFStringCreateWithCString(CF, const char *, u32); u8 CFStringGetCString(CF, char *, long, u32);
int printf(const char *, ...); int usleep(u32); void *fopen(const char *, const char *); ul fwrite(const void *, ul, ul, void *); int fclose(void *); int fflush(void *);
#define UTF8 0x08000100u

#define MAX 60000
static u8 anello[1 << 20]; static volatile u32 scritti; static u32 letti;
static u8 msg[MAX], prima[MAX], file[48 * 42000];
static u32 porta, dest, canale;

static void arriva(const struct lista *l, void *a, void *b) {
  (void)a; (void)b;
  const u8 *q = (const u8 *)l + 4;
  for (u32 i = 0; i < l->n; i++) {
    u32 n = q[8] | q[9] << 8, w = scritti;
    for (u32 k = 0; k < n; k++) if (q[10 + k] < 0xf8) anello[w++ & 0xfffff] = q[10 + k];   /* il clock arriva di continuo: si scarta qui */
    __atomic_store_n(&scritti, w, __ATOMIC_RELEASE);
    q += 10 + n;
  }
}
static int byte(int ms) {                 /* prossimo byte, o -1 se per ms millisecondi non arriva niente */
  for (int i = 0; __atomic_load_n(&scritti, __ATOMIC_ACQUIRE) == letti; i++) { if (i >= ms * 2) return -1; usleep(500); }
  return anello[letti++ & 0xfffff];
}
static void manda(const u8 *d, u32 n) {
  struct lista l; l.n = 1; l.p[0].t = 0; l.p[0].n = n;
  for (u32 i = 0; i < n; i++) l.p[0].d[i] = d[i];
  for (u32 i = 0; i < 200000 && byte(30) >= 0; i++) {}   /* si parte dal silenzio, ma senza aspettarlo per sempre */
  MIDISend(porta, dest, &l);
}
static u32 v32(const u8 *p) {             /* primi 4 byte, codificati a 7 bit */
  u32 v = 0; for (u32 i = 0; i < 4; i++) v |= (u32)(p[1 + i] | (p[0] >> i & 1) << 7) << 8 * i;
  return v;
}
static int inserti;
/* Chiede e riceve. Restituisce la lunghezza del messaggio ricomposto, F0 e F7 compresi; 0 se manca qualcosa. */
static u32 chiedi(u32 cmd, u32 m, u32 s) {
  u8 r[10] = { 0xf0, 0x42, (u8)(0x30 | canale), 0, 1, 0x4b, (u8)cmd, (u8)m, (u8)s, 0xf7 };
  u32 n = 0, attesi = 0; int b, dentro = 0;
  manda(r, 10); inserti = 0;
  for (u32 giri = 0; giri < 200000 && (b = byte(n ? 1000 : 2500)) >= 0; giri++) {
    if (b == 0xf0) { if (n) return 0; dentro = 1; msg[n++] = 0xf0; continue; }
    if (!dentro) continue;
    if (b == 0xf7) {
      if ((n == 9 || n == 10) && msg[6] == cmd + 0x30) { msg[n++] = 0xf7; return n; }          /* posizione vuota */
      if (cmd == 0x19) { msg[n++] = 0xf7; return n; }
      if (attesi && n == attesi) { msg[n++] = 0xf7; return n; }
      inserti++; continue;
    }
    if (b > 0x7f || n >= MAX - 1) return 0;                                       /* note o comandi in mezzo: si ripete */
    msg[n++] = b;
    if (n == 9) for (u32 i = 1; i < 9; i++) if (msg[i] != (i == 6 ? cmd + 0x30 : r[i])) { n = 0; dentro = 0; break; }
    if (n == 18 && cmd == 0x1a) { u32 t = v32(msg + 10) + 8; if (t < 1032 || t > 0x9000) return 0; attesi = 10 + t + (t + 6) / 7; }
    if (attesi && n > attesi) return 0;
  }
  return 0;
}
static void testo(u32 o, char *t, u32 n) {
  CF s = 0; t[0] = 0;
  if (!MIDIObjectGetStringProperty(o, CFStringCreateWithCString(0, "displayName", UTF8), &s) && s) CFStringGetCString(s, t, n, UTF8);
}
static int contiene(const char *a, const char *b) {
  for (; *a; a++) { u32 i = 0; while (b[i] && (a[i] | 32) == (b[i] | 32)) i++; if (!b[i]) return 1; }
  return 0;
}
static int identita(void) {
  static const u8 r[6] = { 0xf0, 0x7e, 0x7f, 6, 1, 0xf7 }; u8 q[15]; u32 n = 0; int b;
  manda(r, 6);
  for (u32 giri = 0; giri < 20000 && (b = byte(900)) >= 0; giri++) {
    if (b == 0xf0) n = 0;
    if (n < 15) q[n++] = b;
    if (n == 15 && q[0] == 0xf0 && q[1] == 0x7e && q[3] == 6 && q[4] == 2 && q[5] == 0x42 && q[6] == 0x4b && q[7] == 1) { canale = q[2] & 15; return 1; }
  }
  return 0;
}
int main(int argc, char **argv) {
  static const char *const nomi[5] = { "", "Modulazione", "Delay", "Riverbero", "Oscillatore" };
  static const u8 ordine[4] = { 4, 1, 2, 3 }, posti[5] = { 0, 16, 8, 8, 16 };
  u32 cli = 0, in = 0, tot = 0, unita = 0, male = 0; char t[200]; int trovato = 0;
  if (argc < 2) return 2;
  CF nome = CFStringCreateWithCString(0, "Prologue Lab", UTF8);
  if (MIDIClientCreate(nome, 0, 0, &cli) || MIDIInputPortCreate(cli, nome, arriva, 0, &in) || MIDIOutputPortCreate(cli, nome, &porta)) { printf("Il MIDI del Mac non risponde.\n"); return 1; }
  for (ul i = 0; i < MIDIGetNumberOfSources(); i++) { u32 o = MIDIGetSource(i); testo(o, t, 200); if (contiene(t, "prologue") && contiene(t, "kbd")) { printf("Ingresso: %s\n", t); MIDIPortConnectSource(in, o, 0); } }
  for (ul i = 0; i < MIDIGetNumberOfDestinations() && !trovato; i++) {
    dest = MIDIGetDestination(i); testo(dest, t, 200);
    if (contiene(t, "prologue") && contiene(t, "sound")) { printf("Uscita: %s\n", t); trovato = identita(); }
  }
  if (!trovato) { printf("\nNon trovo il prologue. Accendilo normalmente, collega l'USB, chiudi Chrome e il Librarian Korg, poi riprova.\n"); return 1; }
  printf("Prologue trovato. Leggo le unita, due volte ciascuna. Non suonare e non toccare i comandi.\n\n");
  for (u32 k = 0; k < 4; k++) for (u32 m = ordine[k], s = 0; s < posti[m]; s++) {
    u32 np = 0, n = 0, ok = 0, x = 0;
    for (u32 g = 0; g < 8 && !ok; g++) {
      n = chiedi(0x1a, m, s); x = inserti;
      if (n && n == np) { ok = 1; for (u32 i = 0; i < n; i++) if (msg[i] != prima[i]) { ok = 0; break; } }
      np = n; for (u32 i = 0; i < n; i++) prima[i] = msg[i];
    }
    if (!ok) { printf("%-12s %2u  NON LETTA\n", nomi[m], s + 1); male++; }
    else if (n <= 11) printf("%-12s %2u  vuota\n", nomi[m], s + 1);
    else {
      char q[15]; u32 j = 0;              /* nome: byte 18 dell'unita, dopo 8 di dimensione e controllo */
      for (; j < 14; j++) { u32 o = 26 + j, c = msg[10 + o / 7 * 8 + 1 + o % 7]; if (c < 32) break; q[j] = c; }
      q[j] = 0; printf("%-12s %2u  %-14s %6u byte   tolti %u F7\n", nomi[m], s + 1, q, n, x);
      for (u32 i = 0; i < n; i++) file[tot++] = msg[i];
      unita++;
    }
    fflush(0);
  }
  if (!unita) { printf("\nNessuna unita letta: non salvo niente.\n"); return 1; }
  void *f = fopen(argv[1], "wb");
  if (!f || fwrite(file, 1, tot, f) != tot || fclose(f)) { printf("\nNon riesco a scrivere il file %s\n", argv[1]); return 1; }
  if (male) printf("\nATTENZIONE: %u unita non lette. Copia tutto questo testo e mandalo a Claude.\n", male);
  else printf("\nTutto letto: %u unita, due letture identiche per ognuna.\n", unita);
  printf("File: %s\n", argv[1]);
  return male ? 3 : 0;
}
