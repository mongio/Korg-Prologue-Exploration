"""Prologue Lab: 64 passi, senza quantizzazione, registrazione a passi e una sequenza salvata per ogni programma.
Codice nuovo dentro il firmware Korg vero, con una memoria esterna finta che rispetta le regole del chip."""
import random, struct, sys, time
sys.argv, ARG = sys.argv[:1] + ['nulla'], sys.argv[1:]
import builtins; builtins.nulla = lambda: None
exec(open(__file__.replace('prova_sequenze', 'prova_lab')).read().split('\nfor f in (sys.argv')[0])
CUR = 0x2001220c; ZONA = 0x310000; GIRO = 72 * 16; SEQ = OFF['_seq']; TAG = 17
def zona(s): return bytes(s.ext[ZONA:0x3B8000])
def fuori(s): return bytes(s.ext[:ZONA]) + bytes(s.ext[0x3B8000:])
def programma_(s, n): s.w16(CUR, n); s.f(SIM['i_programma'], n); s.tick(6)
def korg_scrive(s, n): s.w8(0x200115bc + 0x18, 0); r = s.f(SIM['scrivi'], n, 8); s.w8(0x200115bc + 0x18, 0); return r      # il giro Korg che chiude la scrittura qui e finto
def scrive(s, n=None): r = korg_scrive(s, s.r(CUR, '<H') if n is None else n); s.tick(20); return r
def note(s):
    q = s.r(ST + OFF['q']); r = {}
    for p in range(64):
        b = bytes(s.u.mem_read(q + OFF['p'] + p * OFF['_passo'], OFF['_passo']))
        if b[0]: r[p] = sorted((b[o], b[o + 1], struct.unpack_from('<b', b, o + 3)[0], struct.unpack_from('<H', b, o + 4)[0]) for o in range(2, 2 + 6 * b[0], 6))
    return r
def corsie(s):
    q = s.r(ST + OFF['q']); r = {}
    for i in range(10):
        b = bytes(s.u.mem_read(q + OFF['c'] + i * OFF['_corsia'], OFF['_corsia'])); n = OFF['_corsia'] - 512; val = struct.unpack_from('<8I', b, n - 32)
        if b[0] and not b[4]: r[b[1], b[2]] = [struct.unpack_from('<H', b, n + 2 * k)[0] if val[k >> 5] >> (k & 31) & 1 else None for k in range(256)]
    return r
def imposta(s): return tuple(g8(s, c) for c in 'lun ris dir dest morbido motion quant swing gate'.split()) + (s.r(dove(s, 'attivi')), s.r(dove(s, 'attivi') + 4))
def tutto(s): return note(s), corsie(s), imposta(s)
def vergine(s): return note(s) == {} and corsie(s) == {} and imposta(s) == (16, 2, 0, 0, 1, 1, 1, 0, 100, 2**32 - 1, 2**32 - 1)
def riempi(s, r, passi=64, dens=.5, nc=3, mosso=20):
    """scrive a caso nella sequenza in uso"""
    q = s.r(ST + OFF['q']); s.u.mem_write(q, bytes(SEQ)); 
    for c, v in zip('lun ris dir dest morbido motion quant swing gate'.split(), (passi, r.randrange(9), r.randrange(5), r.randrange(3), r.randrange(2), r.randrange(2), r.randrange(2), r.randrange(-75, 76), r.randrange(5, 201))): p8(s, c, v)
    s.w32(dove(s, 'attivi'), r.getrandbits(32)); s.w32(dove(s, 'attivi') + 4, r.getrandbits(32))
    for p in range(passi):
        if r.random() < dens:
            k = r.randrange(1, 9); b = bytes([k, 0]) + b''.join(struct.pack('<BBBbH', n, r.randrange(1, 128), 0, r.randrange(-36, 37), r.randrange(1, 72 * 64 + 1)) for n in r.sample(range(128), k))
            s.u.mem_write(q + OFF['p'] + p * OFF['_passo'], b)
    for i, par in enumerate(r.sample([0x23, 0x35, 0x42, 0x4b, 0x4c, 0x5d, 0x5e, 0x60, 0x61, 0x67, 0x71], nc)):
        mx = struct.unpack('<H', s.u.mem_read(0x20000388 + par * 28 + 18, 2))[0]; v = r.randrange(mx); vs = []; ok_ = []
        for k in range(256):
            if r.random() < .1: v = r.randrange(mx + 1)
            elif r.random() < .7: v = max(0, min(mx, v + r.randrange(-mosso, mosso + 1)))
            vs.append(v); ok_.append(r.random() < .97 if mosso > 50 else not 60 < k < 90)
        n = OFF['_corsia'] - 512
        b = bytearray(OFF['_corsia']); b[0] = 1; b[1] = par; b[2] = r.randrange(1, 4)
        for k in range(256):
            if ok_[k]: b[n - 32 + k // 8] |= 1 << k % 8; struct.pack_into('<H', b, n + 2 * k, vs[k])
        s.u.mem_write(q + OFF['c'] + i * OFF['_corsia'], bytes(b))
    s.w8(ST + OFF['sporca'], 1)
def suona_(s, n):
    s.prendi(); t = s.t + 1; s.tasto(ON); s.tick(n); s.tasto(ON); s.suono(); return [(a - t, b) for a, b in soloon(s.prendi())]

def passi():
    s = Strumento(); s.tasto(EDIT, True); s.popup_(); s.tasto(0, True)
    for _ in range(8): s.rotella(8)
    ok('lunghezza fino a 64', s.popup_()[-1] == 'Length 64' and g8(s, 'lun') == 64)
    s.tick(4000); s.popup_(); v = [(s.tasto(RANGE), s.popup_()[-1])[1] for _ in range(8)]; ok('RANGE: otto pagine', v == ['Step 9-16', 'Step 17-24', 'Step 25-32', 'Step 33-40', 'Step 41-48', 'Step 49-56', 'Step 57-64', 'Step 1-8'], v)
    s.tasto(EDIT); t0 = s.t
    for i in range(64): s.giu(30 + i); s.tick(40); s.su(30 + i); s.tick(32)
    s.tasto(EDIT); s.tasto(ON); s.tick(3); a = suona_(s, 72 * 128); ok('64 passi in fila, due giri', a == [(i * 72, 30 + i % 64) for i in range(128)], a[:5])
    p8(s, 'lun', 32); a = suona_(s, 72 * 64); ok('32 passi', a == [(i * 72, 30 + i % 32) for i in range(64)], a[:5]); s.tick(3000)
    s.popup_(); v = [(s.tasto(RANGE), s.popup_()[-1])[1] for _ in range(4)]; ok('con 32 passi le pagine sono quattro', v[-1] == 'Step 1-8' and len(set(v)) == 4, v)
    s.tasto(1, True); s.popup_(); [s.rotella(9) for _ in range(9)]; v = s.popup_(); [s.rotella(-9) for _ in range(9)]; v += s.popup_()
    ok('durate con terzine', list(dict.fromkeys(v)) == ['Step 1/16T', 'Step 1/32', 'Step 1/16', 'Step 1/8T', 'Step 1/8', 'Step 1/4T', 'Step 1/4', 'Step 1/2', 'Step 1/1'], v)
    for i, d in enumerate((36, 48, 72, 96, 144, 192, 288, 576, 1152)):
        p8(s, 'ris', i); a = suona_(s, d * 6 + 1); ok('passo di %d tick' % d, a == [(k * d, 30 + k) for k in range(7)], a)
    s.tick(3000); s.tasto(1, True); s.tasto(1, True); s.rotella(-1); s.rotella(1); s.rotella(-1); v = s.popup_(); ok('SHIFT+2 due volte: quantizzazione', v[-4:] == ['Quant ON', 'Quant OFF', 'Quant ON', 'Quant OFF'] and not g8(s, 'quant'), v)
    ok('nessuna scritta oltre 11 caratteri', all(len(x) < 12 for x in TUTTE), {x for x in TUTTE if len(x) > 11})

def libero():
    """senza quantizzazione le note tornano dove sono state suonate, a ogni durata di passo"""
    for ris, d in ((2, 72), (3, 96), (4, 144), (6, 288)):
        for sw in (0, 40, -40):
            r = random.Random(ris * 100 + sw); s = Strumento(); p8(s, 'ris', ris); p8(s, 'quant', 0); p8(s, 'swing', sw); s.tasto(EDIT, True); s.tasto(ON); s.tasto(EDIT); s.tick(1); t0 = s.t; giro = d * 16; ist = []
            for i in range(30):
                t = giro * i // 30 + r.randrange(giro // 60) + 1; n = 40 + i; s.tick(t0 + t - s.t); s.giu(n); ist.append((t, n)); s.tick(3); s.su(n)
            s.tick(t0 + giro - s.t - 1 if s.t < t0 + giro else 0); s.tick(giro - (s.t - t0) % giro if (s.t - t0) % giro else 0); s.tasto(EDIT); s.prendi(); a = sorted(((t - t0) % giro, n) for t, n in soloon((s.tick(giro), s.prendi())[1])); b = dict((n, t) for t, n in a)
            e = [min((b[n] - t) % giro, (t - b[n]) % giro) if n in b else 999 for t, n in ist]; ok('Quant OFF, passo %d, swing %d: errore massimo %d tick su %d note' % (d, sw, max(e), len(a)), max(e) <= max(2, d // 60) and len(a) == 30, (e, a[:4]))
    # la stessa registrazione, quantizzata dopo
    s = Strumento(); p8(s, 'ris', 4); p8(s, 'quant', 0); s.tasto(EDIT, True); s.tasto(EDIT); s.giu(60); s.tick(100); s.su(60); s.giu(62); s.tick(200); s.su(62); s.tick(144 * 16 - 300); s.tasto(EDIT); s.tasto(ON); s.suono()
    a = suona_(s, 144 * 4); p8(s, 'quant', 1); b = suona_(s, 144 * 4); ok('Quant si cambia anche dopo', abs(a[1][0] - 99) <= 2 and b == [(0, 60), (144, 62)], (a, b))
    # mentre si registra niente doppioni
    for q in (0, 1):
        r = random.Random(q); s = Strumento(); p8(s, 'quant', q); p8(s, 'ris', 4); s.tasto(EDIT, True); s.tasto(ON); s.tasto(EDIT); s.prendi(); m = 0; n = 30
        for _ in range(40): s.giu(n); m += 1; s.tick(r.randrange(5, 40)); s.su(n); s.tick(r.randrange(5, 15)); n += 1
        v = soloon(s.prendi()); ok('appena suonate non si ripetono (quant %d)' % q, len(v) == m or s.t > 144 * 16, (len(v), m))

def a_passi():
    s = Strumento(); s.tasto(EDIT, True); s.popup_(); v = [(s.tasto(EDIT), s.popup_()[-1])[1] for _ in range(4)]; ok('REC da fermo: tempo reale, a passi, spento', v == ['REC Ready', 'Step REC', 'REC OFF', 'REC Ready'], v); s.tasto(EDIT)
    def acc(*n, lega=0):
        [s.giu(x, 90) for x in n]; s.tick(5)
        for _ in range(lega): s.tasto(TYPE); s.tick(20)
        [s.su(x) for x in n]; s.tick(20)
    s.popup_(); acc(60, 64, 67); ok('accordo, poi passo 2', s.popup_() == ['Step 2'] and [x[0] for x in note(s)[0]] == [60, 64, 67]); s.tasto(TYPE); s.tick(20); ok('TYPE: pausa', s.popup_() == ['Step 3'] and 1 not in note(s))
    acc(50, lega=3); ok('TYPE con i tasti giu: legatura', s.popup_()[-1] == 'Step 7' and note(s)[2] == [(50, 90, 0, 54 + 216)], note(s)); acc(72); s.tasto(0); s.tick(20); acc(61); ok('tasto 1: riscrive il passo 1', [x[0] for x in note(s)[0]] == [61])
    s.giu(40); s.tick(5); s.su(40); s.giu(41); s.giu(42); s.su(41); s.tick(9); ok('si avanza solo a tutti i tasti rilasciati', [x[0] for x in note(s)[2]] == [41, 42]); s.su(42); s.tick(20)
    s.popup_(); s.tasto(RANGE); s.tasto(7); s.tick(20); acc(80); ok('ultimo passo: fine', s.popup_()[-1] == 'REC End' and not g8(s, 'rec') and not g8(s, 'passi') and [x[0] for x in note(s)[15]] == [80])
    s.prendi(); a = suona_(s, GIRO - 1); ok('riascolto', a == [(0, 61), (72, 40), (144, 41), (144, 42), (432, 72), (1080, 80)], a)
    s.tasto(EDIT); s.tasto(EDIT); s.tasto(ON); s.tick(5); ok('ON in Step REC: suona e non registra', g8(s, 'play') and not g8(s, 'rec') and not g8(s, 'passi')); s.tasto(ON); s.suono()
    s.tasto(EDIT); s.tasto(EDIT); s.giu(70); s.tasto(EDIT, True); s.su(70); s.tick(50); ok('uscita a meta di un passo: nulla resta attivo', not g8(s, 'passi') and not g8(s, 'rec') and not accese(s.prendi()))
    s = Strumento(); s.tasto(ON, True); s.giu(60); s.su(60); s.tasto(EDIT, True); s.tasto(EDIT); s.tasto(EDIT); s.tick(5); ok('Step REC spegne HOLD', not g8(s, 'hold') and not accese(s.prendi()))

def uscite():
    def nuovo():
        s = Strumento(); s.tasto(EDIT, True); s.tasto(EDIT); s.giu(60); s.tick(9); s.su(60); s.tick(100); s.popup_(); return s
    s = nuovo(); s.tasto(EDIT, True); s.tick(3); ok('SHIFT+EDIT MODE: esce e si ferma', not g8(s, 'seq') and not g8(s, 'play') and not g8(s, 'rec') and s.popup_() == ['SEQ OFF'] and not accese(s.prendi()))
    s = nuovo(); s.tasto(EXIT); s.tick(3); ok('EXIT: esce, continua, non registra', not g8(s, 'seq') and g8(s, 'play') and not g8(s, 'rec') and s.popup_() == ['SEQ Playing'])
    n = note(s); c = corsie(s); s.giu(90); s.knob(TAG, 9000); s.tick(300); s.su(90); s.tick(50); ok('dopo EXIT nulla entra nella sequenza', note(s) == n and corsie(s) == c)
    s = nuovo(); s.premi(WRITE); s.lascia(WRITE); s.tick(3); ok('WRITE: esce e non registra', not g8(s, 'seq') and not g8(s, 'rec') and g8(s, 'play'))
    s = nuovo(); s.w8(0x200115a6, 5); s.tick(100); s.w8(0x200115a6, 1); ok('menu Korg: non registra piu', not g8(s, 'rec') and not g8(s, 'seq'))
    # LATCH e HOLD
    s = Strumento(); s.w8(0x200071a9, 1); s.w8(0x200071a8, 1); s.tasto(ON); s.f(0x0801adf8, 1); [s.giu(n) for n in (60, 64)]; [s.su(n) for n in (60, 64)]; [s.tasto(ON, True) for _ in range(3)]; s.prendi(); s.tick(900)
    ok('HOLD OFF non tocca LATCH', s.u.mem_read(0x200071a1, 1)[0] == 3 and {n for _, n in soloon(s.prendi())} == {60, 64})
    # motion spento: nulla
    s = nuovo(); s.tasto(TYPE, True); s.popup_(); s.knob(TAG, 3000); 
    for i in range(60): s.knob(TAG, 3000 + i * 100); s.knob(13 + i % 4, i * 200); s.tick(20)
    ok('Motion OFF: non registra e non avvisa', corsie(s) == {} and not s.popup_())
    # memoria piena: un solo avviso
    s = nuovo(); kk = [k for k in range(0, 60)]; r = random.Random(3)
    for i in range(1500): s.knob(r.choice(kk), r.randrange(16384)); s.tick(2)
    v = s.popup_(); ok('tanti knob insieme: %d corsie, un solo Motion Full' % len(corsie(s)), v.count('Motion Full') == 1, v)
    s.tasto(EDIT); s.tasto(EDIT); s.popup_(); s.knob(TAG, 100); [(s.knob(r.choice(kk), r.randrange(16384)), s.tick(2)) for _ in range(400)]; v = s.popup_(); ok('nuova registrazione: di nuovo un solo avviso', v.count('Motion Full') <= 1, v)
    s.tasto(EDIT); s.tick(400); ok('quello che c\'e si puo salvare', scrive(s) & 1 and not g8(s, 'sporca') and s.popup_()[-1] == 'SEQ Saved')

def display():
    """nessun parametro in motion apre finestre, in nessun modo voce; girando il knob la finestra Korg c'e ancora"""
    par = [p for p in range(0x23, 0x8a) if p in (0x23, 0x24, 0x35, 0x36, 0x57) or 0x42 <= p <= 0x44 or 0x49 <= p <= 0x55 or 0x5b <= p <= 0x64 or 0x67 <= p <= 0x73 or 0x86 <= p <= 0x89]
    for modo, nome in enumerate(('POLY', 'MONO', 'UNISON', 'CHORD')):
        s = Strumento(); s.w8(0x20013cdc, 0); finto = [0]
        # la funzione di DRIVE aspetta la dissolvenza audio, che qui non c'e
        s.u.hook_add(UC_HOOK_CODE, lambda uc, *_: (finto.__setitem__(0, 1), uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)), begin=0x08012cc8, end=0x08012cc8)
        s.f(0x08044534, 0x45, 0, modo, 1, 0); s.w8(0x200115d8 + 0x2b8, 1); s.tasto(EDIT, True); s.popup_(); tot = []; q = s.r(ST + OFF['q']); n = OFF['_corsia'] - 512
        for i in range(0, len(par), 8):
            for j, x in enumerate(par[i:i + 8]):
                mx = struct.unpack('<H', s.u.mem_read(0x20000388 + x * 28 + 18, 2))[0]; b = bytearray(OFF['_corsia']); b[0] = 1; b[1] = x; b[2] = 3; b[n - 32:n] = b'\xff' * 32
                for k in range(256): struct.pack_into('<H', b, n + 2 * k, (k * 97) % (mx + 1))
                s.u.mem_write(q + OFF['c'] + j * OFF['_corsia'], bytes(b))
            s.tasto(ON); s.popup_(); s.tick(GIRO + 10); tot += s.popup_(); s.tasto(ON); s.tick(20); v = s.popup_(); tot += [x for x in v if x != 'STOP']; s.u.mem_write(q + OFF['c'], bytes(8 * OFF['_corsia']))
        s.f(0x08044534, 0x44, 0, 300, 1, 0); a = s.popup_(); s.f(0x08044534, 0x44, 0, 700, 1, 0); a += s.popup_(); ok('%s: motion su %d parametri, nessuna finestra; col knob si' % (nome, len(par)), not tot and a, (tot[:6], a))

def tempo_midi():
    """Start, Stop e Continue passano dalla ricezione MIDI Korg vera"""
    def m(s, b, cavo=1): s.f(0x0801532c, cavo, b); s.suono()
    def nuova(orologio=0): s = Strumento(); s.w8(0x20005680 + 0x83, orologio); pieno(s); s.tick(40); s.prendi(); return s
    for cavo in (1, 2):
        s = nuova(); m(s, 0xFA, cavo); t = s.t; s.tick(72 * 5 + 20); a = [(x - t - 1, n) for x, n in soloon(s.prendi())]; ok('Start (cavo %d): dal passo 1' % cavo, a == [(i * 72, 48 + i) for i in range(6)], a)
        m(s, 0xFC, cavo); s.tick(200); v = s.prendi(); ok('Stop: tace, nulla appeso', not soloon(v) and not g8(s, 'play')); m(s, 0xFB, cavo); s.tick(72 * 2); a = [n for _, n in soloon(s.prendi())]; ok('Continue: riprende da dove era', a == [54, 55], a)
        m(s, 0xFA, cavo); s.tick(3); a = [n for _, n in soloon(s.prendi())]; ok('Start mentre suona: ricomincia', a == [48], a); s.tasto(ON); s.suono(); m(s, 0xFB, cavo); s.tick(3); a = [n for _, n in soloon(s.prendi())]; ok('Continue dopo STOP a mano: dal passo 1', a == [48], a); s.tasto(ON); s.suono()
    s = Strumento(); m(s, 0xFA); ok('sequenza vuota: Start non fa niente', not g8(s, 'play')); s.tasto(EDIT, True); s.tasto(EDIT); m(s, 0xFA); s.tick(72 * 3 + 5); s.giu(60); s.tick(5); s.su(60); ok('REC armato: parte registrando', g8(s, 'rec') and list(note(s)) == [3], note(s))
    s = nuova(2); m(s, 0xFA); ok('clock interno: Start ignorato', not g8(s, 'play'))
    s = nuova(); s.tasto(EDIT); s.tasto(EDIT); m(s, 0xFA); m(s, 0xFC); ok('Step REC non viene disturbato', g8(s, 'passi') and not g8(s, 'play'))

def menu():
    """la voce aggiunta in GLOBAL 5, letta, scritta e mostrata dalle funzioni Korg del menu"""
    g = 0x080695F4 + 4 * 0x8C; U = 0x2001220C; M = 0x20012278; K = Strumento(KORG); s = Strumento()
    def apri_(s, p, v): s.w8(0x200115a6, 8); s.w8(M + 4, p); s.w8(M + 5, v); s.f(0x0804bf50); return tuple(s.r(U + o, '<h') for o in (0x2c, 0x32, 0x30))
    def testo(s): s.u.mem_write(0x2003e000, bytes(40)); s.f(0x0804b94c, 0x2003e000, 0); return bytes(s.u.mem_read(0x2003e000, 40)).split(b'\0')[0]
    def cambia(s, p, v, x): apri_(s, p, v); s.w16(U + 0x2c, x & 0xffff); s.f(0x0804bde4)
    voci = [(p, v) for p in range(8) for v in range(s.r(0x080695F4 + p * 0x8C + 4)) if p != 4 or v < 4]; ok('voci Korg: %d, tutte uguali' % len(voci), len(voci) == 24 and all((apri_(s, p, v), p and testo(s)) == (apri_(K, p, v), p and testo(K)) for p, v in voci), [(p, v, apri_(s, p, v), apri_(K, p, v)) for p, v in voci if apri_(s, p, v) != apri_(K, p, v)])
    for p, v in voci:
        if (p, v) in ((7, 0), (0, 0), (0, 1), (2, 0)): continue
        a, lo, hi = apri_(s, p, v)
        for z in (s, K): cambia(z, p, v, hi)
    ok('e si scrivono nello stesso modo', bytes(s.u.mem_read(0xc079fbf0, 32)) == bytes(K.u.mem_read(0xc079fbf0, 32)))
    ok('nome', bytes(s.u.mem_read(s.r(g + 0x18), 18)) == b'MIDI Rx StartStop\0'); ok('voce nuova: ON, da 0 a 1', apri_(s, 4, 4) == (1, 0, 1) and testo(s) == b'On', (apri_(s, 4, 4), testo(s)))
    s = Strumento(); pieno(s); cambia(s, 4, 4, 0); ok('OFF', apri_(s, 4, 4) == (0, 0, 1) and testo(s) == b'Off'); G = bytes(s.u.mem_read(0xc079fbf0, 32)); ok('le impostazioni Korg non cambiano', G == bytes(Strumento(KORG).u.mem_read(0xc079fbf0, 32)))
    s.f(0x0801532c, 1, 0xFA); s.suono(); ok('OFF: Start ignorato', not g8(s, 'play')); s.w8(0x200115a6, 1); s.tick(10); z = Strumento(ext=bytearray(s.ext)); ok('resta dopo la riaccensione', apri_(z, 4, 4)[0] == 0 and not z.errori and z.popup_() == []); e = bytes(z.ext)
    cambia(z, 4, 4, 1); cambia(z, 4, 4, 0); z.w8(0x200115a6, 1); z.tick(10); cambia(z, 4, 4, 1); z.w8(0x200115a6, 1); z.tick(10); z = Strumento(ext=bytearray(z.ext)); ok('di nuovo ON', apri_(z, 4, 4)[0] == 1); riempi(z, random.Random(1)); a = tutto(z); z.w8(0x200115a6, 1); scrive(z, 499); z = Strumento(ext=bytearray(z.ext)); programma_(z, 499); ok('convive con la sequenza del programma 500', tutto(z) == a and apri_(z, 4, 4)[0] == 1)

def rotelle_korg():
    """i miei calcoli per un timbro solo danno gli stessi valori delle funzioni Korg, per ogni parametro che la rotella puo muovere"""
    r = random.Random(4); prove = 0; no = []; s = Strumento(KORG); z = Strumento(LAB); PB = 0x200115d8; C = {}
    for x in (s, z):
        C[id(x)] = []; ind = {}
        for p in range(0x9f):
            f = x.r(0x20000388 + p * 28)
            if f: ind.setdefault(f & ~1, p)
        def g(u, a, _, y): C[y].append((a,) + tuple(u.reg_read(q) for q in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)[:2 if a == 0x0801ae48 else 3])); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        for f in list(ind) + [0x0801ae48]: x.u.hook_add(UC_HOOK_CODE, g, begin=f, end=f, user_data=id(x))
        x.w8(0x20007714, 2)
    ass = [p for p in range(1, 0x9f) if s.r(0x20000388 + p * 28) and p != 0x3f] + [0x9e]
    for giro in range(900):
        p, q = r.choice(ass), r.choice(ass); q = p if giro % 3 == 0 else q; v = r.choice([0, 1, 0x3fff, 0x2000, r.randrange(0x4000)]); b = bytes(r.randrange(256) for _ in range(0x150)); rg = r.randrange(201)
        for x in (s, z):
            x.u.mem_write(PB, b); x.w8(0x2001172c, p); x.w8(0x20011734, q)
            for t in (0, 1):
                a = x.r(0x200012a0 + 12, '<H') + (t * (x.r(0x20000388 + 0xfb0, '<H') - x.r(0x20000388 + 0x744, '<H') + 6)); x.w8(PB + a, rg)
                for pp in {p, q}:                      # valore di partenza valido, come in un programma vero
                    d = 0x20000388 + pp * 28; off = x.r(d + 12, '<H'); mn, mx = struct.unpack('<hh', x.u.mem_read(d + 16, 4)); i = off + (t * (x.r(0x20000388 + 0xfb0, '<H') - x.r(0x20000388 + 0x744, '<H') + 6) if x.r(d + 24, '<B') else 0); w = mn + (giro * 7919 + t * 31) % (max(mx - mn, 0) + 1)
                    if off != 0xffff: x.w8(PB + i, w & 255); mx > 255 and x.w8(PB + i + 1, w >> 8)
            C[id(x)].clear()
        s.f(0x0804596c, v, 0, 0)
        for t in (0, 1): z.f(SIM['modula'], t, v)
        a, c = list(C[id(s)]), list(C[id(z)]); prove += len(a)
        if a != c or s.r(0x20011728) != z.r(0x20011728): no.append((hex(p), hex(q), v, hex(s.r(0x20011728)), hex(z.r(0x20011728)), a, c))
    ok('modulation: %d valori su %d parametri, identici a Korg' % (prove, len(ass)), not no and prove > 900, no[:2])
    no = []; K = {}
    for x in (s, z):
        K[id(x)] = []; x.u.hook_add(UC_HOOK_CODE, lambda u, a, _, y: K[y].append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))), begin=0x08025fe2, end=0x08025fe2, user_data=id(x))
    for giro in range(400):
        v = r.choice([0, 0x2000, 0x3fff, r.randrange(0x4000)]); su, giu = r.randrange(13), r.randrange(13)
        for x in (s, z):
            x.w8(0x20007714, 1 + giro % 2); x.w8(0x20007714 + 0x5a4, 8 if giro % 2 == 0 else 4)
            x.w16(0x20007714 + 0x7c0, 0x7ffe)          # Korg non ricalcola se la rotella non si e mossa
            for t in (0, 1): x.w8(0x20007714 + 0x7c6 + t, su + t); x.w8(0x20007714 + 0x7c8 + t, giu + t)
        s.f(0x0801f29c, 0, v, 1)
        for t in (0, 1): z.f(SIM['piega'], t, (v - 0x2000) & 0xffffffff)
        m = [bytes(x.u.mem_read(0x20007ee0, 8)) + bytes(x.u.mem_read(0x20007714 + 0x7c2, 4)) + bytes(x.u.mem_read(0x2000771c, 0x580)) for x in (s, z)]
        if m[0] != m[1] or K[id(s)] != K[id(z)]: no.append((v, su, giu, K[id(s)][-2:], K[id(z)][-2:]))
    ok('bend: 400 posizioni, stessa memoria e stessi messaggi alle voci', not no and len(K[id(s)]) > 300, no[:2])

def rotelle_libere(s):
    """la taratura delle rotelle qui e vuota: la posizione passa com'e"""
    for a in (0x08043f48, 0x08043fb4): s.u.hook_add(UC_HOOK_CODE, lambda u, *_: u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1), begin=a, end=a)
    return s

def rotelle():
    """bend e modulation registrati, riprodotti sul timbro giusto, salvati, cancellati"""
    BEND, MW, GIU_, SU_ = 0, 1, 0x16, 0x17
    bend = lambda s: [struct.unpack('<i', s.u.mem_read(0x20007ee0 + 4 * t, 4))[0] for t in (0, 1)]
    def nuovo(sub=0, dest=0, mw=0x61):
        s = rotelle_libere(Strumento()); s.L = L = []; f = s.r(0x20000388 + 0x61 * 28) & ~1; s.u.hook_add(UC_HOOK_CODE, lambda u, *_: L.append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R2))), begin=f, end=f); s.w8(0x20007714, 2 if sub else 1); [s.w8(0x20007714 + 0x7c6 + i, 2 if i < 2 else 2) for i in range(4)]
        s.f(0x0801f29c, 0, 0x2000, 1)
        if sub: s.tasto(GIU_, True)
        for t in (0, 1): s.w8(0x2001172c + 8 * t, mw); s.w8(0x200115d8 + s.r(0x200012a0 + 12, '<H') + t * (s.r(0x20000388 + 0xfb0, '<H') - s.r(0x20000388 + 0x744, '<H') + 6), 200)
        s.tasto(EDIT, True); p8(s, 'dest', dest); s.popup_(); return s
    def mossa(s):
        s.tasto(EDIT); s.giu(60); s.tick(5); s.su(60); s.tick(200)
        for i in range(20): s.knob(BEND, 8192 + i * 400); s.tick(5)
        s.tick(80); s.knob(BEND, 16383); s.tick(30); s.knob(BEND, 8192); s.tick(300); s.tasto(EDIT); s.tick(GIRO)
    for sub, dest, chi in ((0, 0, (1, 0)), (1, 0, (1, 1)), (1, 1, (1, 0)), (1, 2, (0, 1))):
        s = nuovo(sub, dest); mossa(s); v = []
        for _ in range(GIRO): s.tick(1); v.append(bend(s))
        m = [max(x[t] for x in v) for t in (0, 1)]; zero = [sum(x[t] == 0 for x in v) for t in (0, 1)]; pieno_ = 0x1fff * 2 >> 5
        ok('bend registrato, Sub %d destinazione %d: timbri %s' % (sub, dest, chi), all(m[t] == (pieno_ if chi[t] else 0) for t in (0, 1)) and all(z > 300 for z in zero), (m, zero))
        a = [x[chi.index(1)] for x in v]; salti = max(abs(p - q) for p, q in zip(a, a[1:])); ok('sale con continuita', salti <= 90, salti)
        s.tasto(ON); s.tick(5); ok('allo Stop torna al centro', bend(s) == [0, 0], bend(s))
    # la rotella dal vivo durante la riproduzione
    s = nuovo(1, 1); mossa(s); s.tick(300); s.knob(BEND, 0); b = bend(s); ok('dal vivo: piega il Sub, il Main resta alla sequenza', b[1] == -0x2000 * 2 >> 5 and b[0] != b[1], b); s.tasto(ON); s.tick(5); ok('allo Stop il Main prende la posizione vera', bend(s)[0] == bend(s)[1] != 0, bend(s)); s.knob(BEND, 8192)
    # senza corsia tutto resta di Korg
    a = []
    for img in (KORG, LAB):
        s = rotelle_libere(Strumento(img)); r = random.Random(3); s.w8(0x20007714, 2); s.w8(0x2001172c, 0x61); s.w8(0x20011734, 0x4b)
        for i in range(120): s.knob(r.randrange(2), r.randrange(16384)); r.random() < .3 and [s.f(0x0801532c, 1, x) for x in ((0xe0, r.randrange(128), r.randrange(128)) if r.random() < .5 else (0xb0, 1, r.randrange(128)))]
        a.append(bytes(s.u.mem_read(0x20007714, 0x7d8)) + bytes(s.u.mem_read(0x20007ee0, 8)) + bytes(s.u.mem_read(0x200115d8, 0x8e0)))
    ok('rotelle senza sequenza: memoria identica a Korg', a[0] == a[1], [hex(i) for i, (x, y) in enumerate(zip(*a)) if x != y][:9])
    # modulation, dal pannello e dal MIDI
    for nome, muovi in (('pannello', lambda s, v: s.knob(MW, v << 7 | v)), ('MIDI', lambda s, v: [s.f(0x0801532c, 1, x) for x in (0xb0, 1, v)])):
        s = nuovo(1, 1); L = s.L
        s.tasto(EDIT); s.giu(60); s.tick(5); s.su(60); s.tick(100)
        for v in list(range(0, 128, 8)) + [127]: muovi(s, v); s.tick(6)
        s.tick(60); muovi(s, 0); s.tick(200); s.tasto(EDIT); s.tick(GIRO); L.clear(); s.tick(GIRO); t = {x for x, _ in L}; v = [y for x, y in L if x == 0]
        ok('modulation da %s: riprodotta solo sul Main' % nome, t == {0} and len(v) > 20 and max(v) == struct.unpack('<h', s.u.mem_read(0x20000388 + 0x61 * 28 + 18, 2))[0], (t, len(v), v[:5])); base = s.f(0x08044354, 0, 0x61); L.clear(); s.tasto(ON); s.tick(5); ok('e allo Stop torna il valore del programma', L and L[-1] == (0, base), (L[-3:], base))
    # spenta, salvata, cancellata
    s = nuovo(); s.tasto(TYPE, True); mossa(s); ok('Motion OFF: le rotelle non si registrano', not corsie(s))
    s = nuovo(); mossa(s); c = corsie(s); ok('una corsia dedicata, fuori dalle otto dei knob', list(c) == [(0xf0, 3)] and s.u.mem_read(dove(s, 'c') + 8 * OFF['_corsia'], 1) == b'\1', list(c)); n = tutto(s); s.tasto(ON); ok('si salva', scrive(s) & 1); z = Strumento(ext=bytearray(s.ext)); ok('e si ritrova uguale', tutto(z) == n)
    s.tasto(ON); s.tick(5); s.tasto(7, True); s.popup_(); [s.rotella(1) for _ in range(3)]; v = s.popup_(); ok('CLEAR la nomina', v[-1] == 'BEND?', v); s.tasto(7, True); s.tick(20); ok('e la cancella', not corsie(s) and bend(s) == [0, 0])
    s = nuovo(); mossa(s); s.tick(700); s.tasto(TYPE, True); s.tick(5); ok('Motion OFF durante il suono: bend al centro', bend(s) == [0, 0]); s.tasto(TYPE, True); programma_(s, 5); ok('cambio programma: bend al centro', bend(s) == [0, 0] and not corsie(s))
    # otto knob e due rotelle insieme
    s = nuovo(); s.tasto(EDIT); s.giu(60); s.tick(5); s.su(60)
    for k in (4, 6, 13, 14, 15, 16, 17, 18, 0, 1): s.knob(k, 3000); s.tick(6); s.knob(k, 12000); s.tick(6)
    c = corsie(s); ok('otto knob e due rotelle insieme', len(c) == 10 and {(0xf0, 3), (0xf1, 3)} <= set(c), list(c))

def uscita():
    """note di sequenza e arpeggiatore in uscita: ordine, chiusure, nessun effetto su quello che si suona"""
    def orecchio(s):
        s.fuori_ = []
        def m(u, a, *_):
            x, y = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1); s.fuori_.append((s.t, 1, x, y) if a == 0x08016462 else (s.t, 0, x, 0) if a == 0x0801651c else (s.t, 'rt', x, 0)); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        for a in (0x08016462, 0x0801651c, 0x08015720): s.u.hook_add(UC_HOOK_CODE, m, begin=a, end=a)
        return s
    def giu(s, n, v=100): s.f(SIM['midi_on'], n, v); s.giu(n, v)      # l'ordine della scansione Korg: prima l'uscita, poi la voce
    def su(s, n): s.f(SIM['midi_off'], n); s.su(n)
    def rimaste(e):
        a = {}
        for _, k, n, _v in e:
            if k == 1: a[n] = a.get(n, 0) + 1
            elif k == 0: a[n] = 0
        return [n for n in a if a[n]], max(list(a.values()) + [0])
    note_ = lambda e: [(t, n, v) for t, k, n, v in e if k == 1]
    s = orecchio(Strumento()); pieno(s); s.tasto(ON); s.tick(GIRO); ok('spenta: la sequenza non manda nulla', not note_(s.fuori_) and s.voci != [], s.fuori_[:3])
    for seme in range(6):
        a = []
        for tx in (0, 3):                                  # stesse voci negli stessi istanti
            s = orecchio(Strumento()); r = random.Random(seme); p8(s, 'tx', tx); p8(s, 'tx_start', tx & 1); s.tick(2); riempi(s, r, 32, .6, 2); p8(s, 'ris', seme % 5); p8(s, 'dir', seme % 3); s.w8(0x200071a9, seme); s.w8(0x200071a8, seme); seme % 2 and s.tasto(0x16, True); s.tasto(ON); s.tasto(EDIT, True); s.tasto(ON); s.tasto(EXIT); g = set(); v = []
            for i in range(500):
                n = r.randrange(40, 80)
                if n in g: g.discard(n); su(s, n)
                elif len(g) < 6: g.add(n); giu(s, n, r.randrange(1, 128))
                s.tick(r.randrange(20)); v += s.prendi()
            a.append(v); e = s.fuori_
            for n in sorted(g): su(s, n)
            s.tasto(EDIT, True); s.tasto(EDIT, True); s.tasto(ON); s.tick(300); f = rimaste(s.fuori_); ok('uscita %s: niente resta acceso fuori' % ('spenta', 'accesa')[tx > 0], not f[0] and f[1] <= 1, f)
        ok('voci interne identiche con uscita accesa e spenta (%d eventi)' % len(a[0]), a[0] == a[1] and len(a[0]) > 200, next(((x, y) for x, y in zip(*a) if x != y), None))
    s = orecchio(Strumento()); p8(s, 'tx', 1); pieno(s); s.tasto(ON); s.tick(GIRO + 3); s.fuori_.clear(); s.prendi(); s.tick(GIRO); e = note_(s.fuori_); d = [(t, x[4], x[5]) for x in s.prendi() if x[1] == 'on' for t in (x[0],)]; ok('stesse note, stessa forza, stesso istante delle voci', e == d and len(e) > 8, (e[:4], d[:4]))
    # sequenza e tasto sulla stessa nota
    s = orecchio(Strumento()); p8(s, 'tx', 1); s.tick(1); s.tasto(EDIT, True); s.tasto(EDIT); giu(s, 60); s.tick(30); su(s, 60); s.tick(20); s.tasto(EDIT); s.tick(GIRO - 60); giu(s, 60); s.fuori_.clear(); s.tick(200); x = s.fuori_[:]; su(s, 60); s.tick(5); ok('la sequenza non spegne la nota che tieni', [k for _, k, *_ in x] == [0, 1] and s.fuori_[-1][1] == 0 and not rimaste(s.fuori_)[0], (x, s.fuori_))
    # arpeggiatore
    def arp(tx, sub=0, tipo=0, latch=0):
        s = orecchio(Strumento()); p8(s, 'tx', tx); s.w8(0x200071a9, 1); s.w8(0x200071a8, 1); s.tick(1)
        if sub: s.tasto(0x16, True)
        s.tasto(ON); latch and s.f(0x0801adf8, 1); s.fuori_.clear(); s.prendi(); return s
    for tx in (0, 1): s = arp(tx); [giu(s, n) for n in (60, 64, 67)]; s.tick(400); [su(s, n) for n in (60, 64, 67)]; s.tick(200); ok('arpeggio con uscita %s: escono i tasti, come Korg' % ('spenta', 'solo SEQ')[tx], [n for _, n, _v in note_(s.fuori_)] == [60, 64, 67], s.fuori_)
    s = arp(2); [giu(s, n, 70) for n in (60, 64, 67)]; s.tick(500); [su(s, n) for n in (60, 64, 67)]; s.tick(200); e = note_(s.fuori_); d = [(x[0], x[4], x[5]) for x in s.prendi() if x[1] == 'on']; ok('uscita ARP: le note dell\'arpeggio, non i tasti', [x[1:] for x in e] == [x[1:] for x in d] and len(e) > 5 and all(0 <= p[0] - q[0] <= 1 for p, q in zip(e, d)), (e[:4], d[:4])); ok('e si chiudono tutte', rimaste(s.fuori_) == ([], 1) or not rimaste(s.fuori_)[0], rimaste(s.fuori_))
    s = arp(2); [giu(s, n) for n in (60, 64)]; s.tick(200); s.tasto(ON); s.tick(3); f = rimaste(s.fuori_); [su(s, n) for n in (60, 64)]; ok('spegnendo ARP a tasti premuti nulla resta fuori', not f[0], f)
    s = arp(2, latch=1); [giu(s, n) for n in (60, 64)]; [su(s, n) for n in (60, 64)]; s.tick(300); p8(s, 'tx', 0); s.tick(3); ok('spegnendo l\'uscita con LATCH nulla resta fuori', not rimaste(s.fuori_)[0] and accese(list(s.voci)) != [], rimaste(s.fuori_)); s.fuori_.clear(); s.tick(300); ok('e non esce piu nulla', not s.fuori_, s.fuori_[:3])
    s = arp(2, sub=1); s.f(0x0801ad90, 0, 0, 1); s.w8(0x200071c2, 1); giu(s, 60); s.tick(2); ok('arpeggio sul solo Main in Layer: il tasto suona il Sub ed esce', (60 in [n for _, n, _v in note_(s.fuori_)]) and s.f(0x08044354, 0, 0xf) == 1, s.fuori_[:4])
    s = arp(2); s.tasto(ON); giu(s, 60); s.tick(5); su(s, 60); s.tick(5); ok('arpeggiatore spento: i tasti escono', [(k, n) for _, k, n, _v in s.fuori_] == [(1, 60), (0, 60)], s.fuori_)
    # byte veri sul cavo
    s = Strumento(); p8(s, 'tx', 1); B_ = []
    def by(u, a, *_): B_.append((a == 0x08016b58, u.reg_read(UC_ARM_REG_R1 if a == 0x08016b58 else UC_ARM_REG_R0) & 255)); u.reg_write(UC_ARM_REG_R0, 1); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
    s.u.hook_add(UC_HOOK_CODE, by, begin=0x08016b58, end=0x08016b58); [s.u.hook_add(UC_HOOK_CODE, lambda u, *_: B_.append((0, u.reg_read(UC_ARM_REG_R0) & 255)), begin=x, end=x) for x in (0x08016360, 0x08016366, 0x0801636c, 0x080163fc, 0x08016402, 0x08016408)]      # le chiamate alla presa MIDI, che nel prologue virtuale e finta
    for a, v in ((0x08016f3c, 99), (0x080167e4, 99), (0x08041630, 0), (0x08015768, 1)): s.u.hook_add(UC_HOOK_CODE, lambda u, _a, _s, v: (u.reg_write(UC_ARM_REG_R0, v), u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)), begin=a, end=a, user_data=v)
    s.w8(0x20005724 + 0x1c0, 1); s.w8(0x20005724 + 0x1c1, 0); s.tasto(EDIT, True); s.tasto(EDIT); s.giu(60, 90); s.tick(30); s.su(60); s.tasto(EDIT); s.tick(GIRO); s.tick(100); ch = s.f(0x08043cb8); usb = [x for k, x in B_ if k]; din = [x for k, x in B_ if not k]; ok('USB: nota sul canale del prologue, poi chiusura', usb[:6] == [0x90 | ch, 60, 90, 0x80 | ch, 60, 0x40], (ch, usb[:9])); ok('presa MIDI: gli stessi byte', din == usb, din[:9])
    # opzioni salvate
    s = Strumento(); p8(s, 'tx', 2); p8(s, 'tx_start', 1); p8(s, 'tenute', 6); p8(s, 'opzioni', 1); s.tick(20); z = Strumento(ext=bytearray(s.ext)); ok('le scelte restano dopo lo spegnimento', (g8(z, 'tx'), g8(z, 'tx_start'), g8(z, 'tenute'), g8(z, 'trasporto')) == (2, 1, 6, 1))

def start_uscita():
    """Start e Stop in uscita: insieme al primo passo, e il clock Korg in fase"""
    CK = 0x20006f10
    def nuovo(acceso=1):
        s = Strumento(); s.rt = []; s.w8(CK, 0); s.w8(CK + 1, 0); s.w8(CK + 0x45, 7); s.w8(CK + 0x46, 12); p8(s, 'tx_start', acceso)
        def m(u, *_): s.rt.append((s.t, u.reg_read(UC_ARM_REG_R0))); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        s.u.hook_add(UC_HOOK_CODE, m, begin=0x08015720, end=0x08015720); s.clock = 0; return s
    def tk(s, n):                                       # il giro Korg: tick, poi il contatore del clock
        for _ in range(n):
            s.tick(1); c = s.r(CK + 0x45, '<B') - 1
            if not c: s.rt.append((s.t, 0xf8)); c = 12
            s.w8(CK + 0x45, c)
    for acceso in (0, 1):
        s = nuovo(acceso); pieno(s); s.suono(); s.rt.clear(); tk(s, 40); s.rt.clear(); t = s.t; s.tasto(ON); tk(s, 60); on = [e[0] for e in s.prendi() if e[1] == 'on' and e[0] > t][0]; s.tasto(ON); s.suono(); r = s.rt
        if not acceso: ok('spento: solo il clock Korg, mai spostato', {x for _, x in r} == {0xf8} and all(b[0] - a[0] == 12 for a, b in zip(r, r[1:])), r); continue
        i = [k for k, x in enumerate(r) if x[1] == 0xfa]; ok('Start insieme alla prima nota, clock un tick dopo, poi regolare', len(i) == 1 and r[i[0]][0] == on and [x[0] - on for x in r[i[0] + 1:-1]] == [1 + 12 * k for k in range(len(r) - i[0] - 2)], (on, r)); ok('Stop in fondo, uno solo', r[-1][1] == 0xfc and sum(x == 0xfc for _, x in r) == 1, r[-3:])
    s = nuovo(); s.tasto(EDIT, True); s.tasto(EDIT); s.tick(50); ok('REC in attesa: ancora niente Start', not s.rt); s.giu(60); s.tick(3); s.su(60); ok('parte con la prima nota', [x for _, x in s.rt] == [0xfa], s.rt); s.tasto(EXIT); s.tick(5); s.tasto(EDIT, True); s.tasto(EDIT, True); s.tick(5); ok('Stop uscendo con SHIFT+EDIT MODE', [x for _, x in s.rt] == [0xfa, 0xfc], s.rt)
    s = nuovo(); s.w8(CK + 1, 2); pieno(s); s.tasto(ON); s.tick(20); s.tasto(ON); s.suono(); ok('con il clock MIDI non si manda nulla', not s.rt, s.rt)
    s = nuovo(); s.w8(CK, 3); s.w8(CK + 0x45, 7); pieno(s); s.rt.clear(); s.tasto(ON); s.tick(20); ok('con SYNC: Start si, clock non spostato', [x for _, x in s.rt] == [0xfa] and s.r(CK + 0x45, '<B') == 7, s.rt)

def accensione():
    """avvio e schermata iniziale: identici a Korg, salvo i tre punti di MT; ad avvio finito anche i comandi al display sono gli stessi"""
    div = lambda a, n: {a + i & ~3 for i in range(n) if KORG[a - 0x08000000 + 0x100 + i] != LAB[a - 0x08000000 + 0x100 + i]}; ok('schermata iniziale: cambia solo il salto di MT', div(0x08049b4c, 0x100) == {0x08049b88}); ok('prima pagina: cambia solo la chiamata che toglie MT', div(0x080409d4, 0x60) == {0x080409f0})
    a = 0x08050bb0 - 0x08000000 + 0x100; d = [hex(0x08050bb0 + i) for i in range(0x450) if KORG[a + i] != LAB[a + i]]; ok('nel programma principale cambiano solo i due agganci di sempre e la pagina di errore', {int(x, 16) & ~3 for x in d} <= {0x08050e00, 0x08050fac, 0x08050fb0, 0x08050fd4}, d)
    T_ = {}
    for img in (KORG, LAB):
        s = Strumento(img); T_[img is LAB] = v = []; s.u.hook_add(UC_HOOK_CODE, lambda u, *_: (v.append(bytes(u.mem_read(u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2) & 255))), u.reg_write(UC_ARM_REG_R0, 1), u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)), begin=0x080217c0, end=0x080217c0); s.u.ctl_flush_tb()
        for m in (0, 6, 0x15): s.f(0x08049b4c, m)
    ok('stessi comandi al display', T_[0] == T_[1] and len(T_[0]) > 4, T_)

def salva():
    s = Strumento(); s.w16(CUR, 7); base = fuori(s); riempi(s, random.Random(1)); a = tutto(s)
    ok('WRITE salva il programma e la sequenza', scrive(s) & 1 and s.popup_() == ['SEQ Saved'] and not g8(s, 'sporca') and not s.errori); t = Strumento(ext=bytearray(s.ext)); ok('altro programma: vuota', vergine(t)); programma_(t, 7); ok('dopo la riaccensione torna identica', tutto(t) == a, [x == y for x, y in zip(tutto(t), a)])
    programma_(t, 8); ok('programma 9: vuota', vergine(t)); programma_(t, 7); ok('di nuovo il programma 8: c\'e', tutto(t) == a)
    # accensione con quel programma
    t.w16(CUR, 7); t.w8(ST + OFF['archivio'], 0); t.tick(5); ok('all\'accensione carica quella del programma corrente', tutto(t) == a)
    # copia in un altro posto, vicini intatti
    seqs = {7: a}
    for n in (6, 8, 499, 0, 1, 2, 498, 250): riempi(t, random.Random(n), 64, .35, 2); seqs[n] = tutto(t); scrive(t, n); ok('scritta nel posto %d' % n, not t.errori and not g8(t, 'sporca'))
    z = Strumento(ext=bytearray(t.ext)); ok('nove sequenze, tutte giuste', all((programma_(z, n), tutto(z) == q)[1] for n, q in seqs.items())); programma_(z, 3); ok('posto mai scritto: vuota', vergine(z)); ok('usati', sorted(i for i in range(500) if z.u.mem_read(ST + OFF['usati'] + i // 8, 1)[0] >> i % 8 & 1) == sorted(seqs))
    # nessuna scrittura inutile
    programma_(z, 7); z.scritte.clear(); scrive(z); ok('WRITE senza modifiche: la zona sequenze non si riscrive', not [x for x in z.scritte if x[0] >= ZONA]); z.popup_()
    # cancellare
    z.tasto(EDIT, True); z.tasto(7, True); z.tasto(7, True); z.tick(30); scrive(z); programma_(z, 8); programma_(z, 7); ok('cancellata e salvata: vuota', vergine(z)); programma_(z, 6); ok('la vicina resta', tutto(z) == seqs[6])
    prog = 336 * 500; ok('fuori dalla zona cambia solo quello che scrive Korg', all(x < 0x162000 for x in range(0, len(base), 4096) if x < ZONA and base[x:x + 4096] != fuori(t)[x:x + 4096]))
    ok('mai toccate le aree dopo la zona', bytes(t.ext[0x3B8000:]) == b'\xff' * 0x48000 and not any(ZONA > c >= 0x162000 or c >= 0x3B8000 for c in t.cancellate))
    # tutte e 500
    s = Strumento(); q = {}
    for n in range(500): riempi(s, random.Random(n), 16, .3, 1); q[n] = tutto(s); s.f(SIM['scrivi'], n, 8) if 0 else (s.w16(ST + OFF['salva'], n + 1), s.f(SIM['i_grafica']))
    z = Strumento(ext=bytearray(s.ext)); ok('500 sequenze su 500', all((programma_(z, n), tutto(z) == q[n])[1] for n in range(500)) and not s.errori)

def blocco():
    s = Strumento(); s.w16(CUR, 7); mosse = []; prefe = []
    s.u.hook_add(UC_HOOK_CODE, lambda uc, *_: (mosse.append(1), uc.reg_write(UC_ARM_REG_R0, 0), uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)), begin=0x080429a2, end=0x080429a2)
    s.u.hook_add(UC_HOOK_CODE, lambda uc, *_: (prefe.append(1), uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)), begin=0x08041bcc, end=0x08041bcc)
    gira = lambda: (s.f(0x0804260c, 1), s.tick(3)); gira(); ok('manopola programmi Korg: passa', len(mosse) == 1 and not s.popup_())
    p8(s, 'gate', 90); s.w8(ST + OFF['sporca'], 1); gira(); ok('sequenza vuota: passa anche se toccata', len(mosse) == 2)
    riempi(s, random.Random(4)); a = tutto(s); gira(); ok('non salvata: bloccato', len(mosse) == 2 and s.popup_() == ['SEQ Unsaved'])
    elenco = 0x2003e000; s.u.mem_write(elenco, struct.pack('<8H', 3, 9, 7, 11, 2, 1, 0, 4)); s.w32(0x20013c8c + 0x10, elenco); s.w16(0x20013c8c + 0x16, 8); s.w16(0x20013c8c + 0x14, 5); s.tick(300); s.f(SIM['preferito']); s.tick(3); ok('tasti programma: bloccati, l\'elenco resta sul corrente', not prefe and s.r(0x20013c8c + 0x14, '<H') == 2 and s.popup_() == ['SEQ Unsaved'])
    s.tasto(EXIT); ok('EXIT chiede conferma', s.popup_() == ['Discard?'] and tutto(s) == a); s.tick(4000); s.tasto(EXIT); s.tick(5); ok('dopo cinque secondi EXIT torna di Korg', tutto(s) == a and not s.popup_())
    gira(); s.popup_(); s.tasto(EXIT); s.tasto(3); s.tasto(EXIT); s.tick(5); ok('un altro tasto annulla', tutto(s) == a and 'Discarded' not in s.popup_())
    s.tick(300); gira(); scrive(s); s.popup_(); gira(); ok('dopo WRITE il cambio e libero', len(mosse) == 3); riempi(s, random.Random(5)); s.tick(300); gira(); s.tasto(EXIT); s.tasto(EXIT); s.tick(9); ok('EXIT due volte: torna quella salvata', tutto(s) == a and s.popup_()[-1] == 'Discarded'); gira(); ok('e il cambio e libero', len(mosse) == 4)
    # motion dopo il cambio: valori ripetuti poche volte, anche se fermi, e poi basta
    s = Strumento(); f = s.r(0x20000388 + 0x60 * 28) & ~1; Q = int.from_bytes(s.u.mem_read(0x20000388 + 0x60 * 28 + 14, 2), 'little'); reg = []; s.u.hook_add(UC_HOOK_CODE, lambda uc, *_: reg.append(s.t) if uc.reg_read(UC_ARM_REG_R1) == Q else None, begin=f, end=f); pieno(s); s.tasto(ON); s.tasto(EDIT); s.tick(5); s.knob(TAG, 9000); s.tick(GIRO + 20); s.tasto(EDIT); s.w16(CUR, 1); scrive(s, 1)
    reg.clear(); programma_(s, 1); s.tick(500); a = len(reg); s.tick(500); ok('dopo il cambio il motion si riapplica %d volte e poi tace' % a, 4 <= a <= 8 and len(reg) == a, (a, len(reg)))
    # dal MIDI passa comunque, e nulla resta appeso
    r = random.Random(0); v = []
    s = Strumento(vero=False)
    for n in range(4): pieno(s) if n == 0 else riempi(s, random.Random(n), 16, .8, 2); s.w16(CUR, n); scrive(s, n)
    s.tasto(ON); s.prendi()
    for _ in range(60): programma_(s, r.randrange(6)); s.tick(r.randrange(300)); v += s.prendi(); g8(s, 'play') or (g8(s, 'seq') or s.tasto(EDIT, True), s.tasto(ON), s.tick(1))
    g8(s, 'play') and s.tasto(ON); s.tick(20); v += s.prendi(); ok('60 cambi programma mentre suona: nulla appeso (%d eventi)' % len(v), not accese(v), accese(v))
    programma_(s, 0); s.tasto(ON); s.tick(500); assert g8(s, 'play'); programma_(s, 1); ok('se suonava, continua con la nuova', g8(s, 'play')); programma_(s, 5); ok('programma senza sequenza: PLAY resta acceso', g8(s, 'play')); s.tasto(ON)

def corrente():
    """la corrente manca a ogni singola operazione sulla memoria: alla riaccensione vecchia o nuova, mai rotta, vicine intatte"""
    s = Strumento()
    for n in (30, 31, 32): riempi(s, random.Random(n), 64, .4, 3); s.w16(ST + OFF['salva'], n + 1); s.f(SIM['i_grafica']); 
    vecchie = {}; 
    for n in (30, 31, 32): programma_(s, n); vecchie[n] = tutto(s)
    e0 = bytes(s.ext); programma_(s, 31); riempi(s, random.Random(99), 64, .4, 3); nuova = tutto(s); mem = bytes(s.u.mem_read(ST, 0xC000))
    s.scritte.clear(); s.cancellate.clear(); s.w16(ST + OFF['salva'], 32); s.f(SIM['i_grafica']); buona = bytes(s.ext); ops = []
    class Stop(Exception): pass
    # registra la successione vera delle operazioni
    L = []; import prologue_virtuale as V; u = s.u; s.ext[:] = e0; s.u.mem_write(ST, mem)
    h = [u.hook_add(UC_HOOK_CODE, lambda uc, *_: L.append(('w', uc.reg_read(UC_ARM_REG_R0), bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R2))))), begin=0x080171a8, end=0x080171a8), u.hook_add(UC_HOOK_CODE, lambda uc, *_: L.append(('e', uc.reg_read(UC_ARM_REG_R0) << 12, None)), begin=0x08017264, end=0x08017264)]
    s.w16(ST + OFF['salva'], 32); s.f(SIM['i_grafica']); [u.hook_del(x) for x in h]; assert bytes(s.ext) == buona and L
    punti = []
    for i, (c, a, d) in enumerate(L):
        for frac in (0, .3, .7) if c == 'e' else sorted({0, min(16, len(d)), min(400, len(d)), len(d) // 2 & ~15, max(0, len(d) - 16)}): punti.append((i, frac))
    r = random.Random(1); esiti = []; z = None
    for i, frac in punti:
        e = bytearray(e0)
        for c, a, d in L[:i]:
            if c == 'e': e[a:a + 4096] = b'\xff' * 4096
            else: e[a:a + len(d)] = bytes(x & y for x, y in zip(e[a:a + len(d)], d))
        c, a, d = L[i]
        if c == 'e': k = [j for j in range(4096) if r.random() < frac]; [e.__setitem__(a + j, e[a + j] | r.randrange(256)) for j in k]
        else: e[a:a + frac] = bytes(x & y for x, y in zip(e[a:a + frac], d[:frac]))
        z = Strumento(ext=e); q = {}
        for n in (30, 31, 32): programma_(z, n); q[n] = tutto(z)
        riempi(z, random.Random(7), 16, .5, 1); w = tutto(z); z.w16(CUR, 31); scrive(z); programma_(z, 30); programma_(z, 31)
        esiti.append((q[31] == nuova or q[31] == vecchie[31], q[30] == vecchie[30] and q[32] == vecchie[32], tutto(z) == w, not z.errori))
    ok('corrente tolta in %d punti: vecchia o nuova, vicine intatte, si puo riscrivere' % len(punti), all(all(x) for x in esiti), [(punti[i], x) for i, x in enumerate(esiti) if not all(x)][:6])
    # un errore del chip si dice e non si perde niente
    s.guasto = lambda x: 0x3b7000 <= x; riempi(s, random.Random(98)); s.popup_(); scrive(s); ok('errore di scrittura: avvisa, resta da salvare, la vecchia c\'e', s.popup_()[-1] == 'SEQ Error' and g8(s, 'sporca')); s.guasto = None; programma_(s, 31); ok('la vecchia si rilegge', tutto(s) == nuova)

def estraneo():
    s = Strumento(ext=bytearray(b'\xff' * ZONA + bytes(random.Random(1).randbytes(0xA8000)) + b'\xff' * 0x48000)) if 0 else None
    e = bytearray(b'\xff' * 0x400000); e[ZONA:0x3B8000] = random.Random(1).randbytes(0xA8000); c = bytes(e); s = Strumento(ext=e); s.cancellate.clear(); riempi(s, random.Random(2)); s.popup_(); scrive(s); ok('zona piena di dati non miei: non si tocca', s.popup_()[-1] == 'SEQ No Mem' and bytes(s.ext[ZONA:0x3B8000]) == c[ZONA:0x3B8000] and not [x for x in s.cancellate if x >= ZONA] and g8(s, 'sporca'))
    e = bytearray(b'\xff' * 0x400000); e[ZONA + 100] = 5; s = Strumento(ext=e); riempi(s, random.Random(2)); s.w16(CUR, 0); scrive(s); ok('un solo settore occupato: rifiuta quello', s.popup_()[-1] == 'SEQ No Mem' and s.ext[ZONA + 100] == 5 and s.ext[ZONA + 101] == 255); scrive(s, 10); ok('gli altri funzionano', s.popup_()[-1] == 'SEQ Saved')

def formato():
    s = Strumento(); peso = []; persi = 0; r = random.Random(5); male = 0
    for i in range(300):
        g = random.Random(i); riempi(s, g, g.choice((8, 16, 32, 64)), g.random() * .5, g.randrange(6), g.choice((2, 10, 20))); a = tutto(s); s.popup_()
        if not a[0] and not a[1]: continue
        s.w16(ST + OFF['salva'], 1 + i % 500); s.f(SIM['i_grafica'])
        if g8(s, 'sporca'): persi += 1; continue
        programma_(s, i % 500); b = tutto(s)
        if b[0] != a[0] or b[2] != a[2]: male += 1; continue
        k = max([abs(x - y) if None not in (x, y) else 0 if x is y else 99 for c in a[1] for x, y in zip(a[1][c], b[1].get(c, [None] * 256))] or [0]); peso.append(k)
    ok('andata e ritorno: %d identiche, %d arrotondate (al massimo %d su 1023), %d troppo grandi' % (peso.count(0), len(peso) - peso.count(0), max(peso), persi), male == 0 and max(peso) < 16 and peso.count(0) > 200, (male, persi))
    # pacchetti rovinati con il controllo rifatto: mai fuori dai limiti, mai una sequenza storta
    import zlib; b0 = bytes(s.u.mem_read(SIM_PACCO(s), 1360)); n0 = struct.unpack_from('<H', b0)[0]; strane = 0
    for i in range(1500):
        b = bytearray(b0); n = n0 if r.random() < .7 else r.randrange(8, 1361)
        for _ in range(r.randrange(1, 12)): b[r.randrange(8, max(9, n))] = r.randrange(256)
        if r.random() < .2: b[8:] = r.randbytes(1352)
        struct.pack_into('<HHI', b, 0, n, 1, zlib.crc32(bytes(b[8:n]))); x = 1360 * 1; s.ext[ZONA + x:ZONA + x + 1360] = b; s.w8(ST + OFF['usati'], 2); s.w16(CUR, 1); s.f(SIM['i_programma'], 1); s.tick(3)
        nn, cc, im = tutto(s); strane += not (1 <= im[0] <= 64 and im[1] <= 8 and im[2] <= 4 and im[3] <= 2 and 5 <= im[8] <= 200 and all(v and -36 <= d <= 36 and 1 <= g <= 4608 for q in nn.values() for _, v, d, g in q) and all(v is None or v <= 1023 for q in cc.values() for v in q))
        assert s.u.mem_read(ST, 4) == b'\x53\x45\x51\x31'
    ok('1500 pacchetti rovinati: nessun valore fuori limite', not strane, strane)
SIM_PACCO = lambda s: ST + OFF['pacco']

def dialogo():
    H = b'\xf0\x42\x30\x00\x01\x4b'; im = LAB; s = Strumento(); s.libero = 383
    pack = lambda b: b''.join(bytes([sum((x >> 7) << j for j, x in enumerate(b[i:i + 7]))]) + bytes(x & 127 for x in b[i:i + 7]) for i in range(0, len(b), 7))
    def spacca(m): q = m[:-2]; assert sum(q) & 16383 == m[-2] | m[-1] << 7; o = b''; d = q[4:]; return q[:4], b''.join(bytes(x | (d[i] >> j & 1) << 7 for j, x in enumerate(d[i + 1:i + 8])) for i in range(0, len(d), 8))
    def sx(m, giri=4):
        r = [x[7:-1] for c, x in s.midi(1, H + m + b'\xf7', giri) if c == 1 and x[6:7] in (b'\x7b', b'\x7d')]; return r
    r = sx(b'\x7a\0\0\0\0'); ok('versione 7', r == [bytes([0, 0, 0, 0, 7, 7, 0])], r)
    riempi(s, random.Random(1)); a = tutto(s); s.w16(CUR, 200); scrive(s); p = 200; dati = b''.join(spacca(sx(bytes([0x7a, 5, p & 127, k, p >> 7]))[0])[1] for k in range(11)); n = struct.unpack_from('<H', dati)[0]; ok('sequenza letta a blocchi: %d byte' % n, len(dati) == 1360 and dati == bytes(s.ext[0x310000 + 66 * 4096 + 2 * 1360:][:1360]))
    u = spacca(sx(b'\x7a\x06\0\0\0')[0])[1]; ok('elenco dei programmi con sequenza', [i for i in range(500) if u[i // 8] >> i % 8 & 1] == [200])
    def manda(p, d, guasta=None):
        lun = len(d); d = d.ljust(1408, b'\xff')
        for k in range((lun + 127) // 128):
            m = bytes([p & 127, p >> 7, k]) + pack(d[k * 128:k * 128 + 128]); q = sum(m) & 16383; m += bytes([q & 127, q >> 7]); m = m if guasta != k else m[:50] + bytes([m[50] ^ 1]) + m[51:]; r = sx(b'\x7c' + m)
            if r != [bytes([p & 127, p >> 7, k, 1])]: return ('blocco', k, r)
        m = bytes([p & 127, p >> 7, 127, lun & 127, lun >> 7]); q = sum(m); r = sx(b'\x7c' + m + bytes([q & 127, q >> 7])); s.tick(20); return spacca(sx(b'\x7a\x07\0\0\0')[0])[1][0]
    e = manda(33, dati[:n]); ok('sequenza scritta dal computer', e == 1, e); programma_(s, 33); ok('ed e identica', tutto(s) == a); b = bytearray(dati[:n]); b[20] ^= 1; e = manda(34, bytes(b)); ok('dati rovinati: rifiutati', e == 2, e); ok('blocco rovinato: nessuna conferma', manda(35, dati[:n], 2)[1] == 2)
    s.w16(CUR, 33); e = manda(33, b''); s.tick(10); ok('tolta dal computer: sparisce anche da quella in uso', e == 1 and vergine(s)); programma_(s, 200); ok('le altre restano', tutto(s) == a)
    riempi(s, random.Random(8)); c = tutto(s); manda(200, b''); ok('modifiche non salvate: il computer non le butta', tutto(s) == c)
    K = Strumento(KORG); K.libero = 383
    for m in (b'\x7c\x01', b'\x7c' + bytes(151) + b'\1', b'\x7a\x0a\0\0\0', b'\x7a\x05\x7f\0\x03', b'\x7a\x05\0\x0b\0', b'\x7c' + bytes(200)): x, y = s.midi(1, H + m + b'\xf7'), K.midi(1, H + m + b'\xf7'); assert x == y, (m, x, y)
    ok('messaggi sbagliati: come Korg', True)

def mano(s, r):
    """comandi della 1.3 a caso: timbri, bilanciamento, limite di HOLD, sorgente della registrazione"""
    c = r.randrange(9)
    if c == 6: s.knob(r.randrange(2), r.choice([0, 8192, 16383, r.randrange(16384)])); return
    if c == 7: p8(s, 'tx', r.randrange(4)); return
    if c == 8: p8(s, 'tx_start', r.randrange(2)); return
    if c == 0: s.tasto(r.choice([0x16, 0x17, TEMPO]), True)
    elif c == 1: s.premi(SHIFT); s.knob(5, r.randrange(16384)); s.lascia(SHIFT)
    elif c == 2: s.premi(SHIFT); s.premi(ON); [s.rotella(r.choice([-1, 1])) for _ in range(r.randrange(12))]; s.lascia(ON); s.lascia(SHIFT)
    elif c == 3: s.tasto(5, True); s.tasto(5, True); s.rotella(r.choice([-1, 1]))
    elif c == 4: n = r.randrange(36, 84); s.premi(SHIFT); s.premi(TEMPO); s.giu(n); s.tick(2); s.su(n); s.lascia(TEMPO); s.lascia(SHIFT)
    else: s.f(0x0801adf8, r.randrange(2))

def caos2():
    for giro in range(25):
        r = random.Random(500 + giro); s = Strumento(); g = set(); v = []; s.w16(CUR, 0)
        for _ in range(450):
            c = r.random(); n = r.randrange(36, 84)
            if c < .06: s.tasto(r.choice([ON, EDIT, EDIT, RANGE, TYPE, EXIT, 0, 1, 2, 3, 4, 5, 6, 7]))
            elif c < .13: s.tasto(r.choice([EDIT, ON, TYPE, 0, 1, 1, 2, 3, 4, 5, 6, 7]), True)
            elif c < .19: s.rotella(r.choice([-9, -2, -1, 1, 2, 9]))
            elif c < .28: s.knob(r.choice([4, 6, 13, 14, 15, 20]), r.randrange(16384))
            elif c < .30: s.premi(TYPE); s.tick(100); s.lascia(TYPE)
            elif c < .32: q = r.randrange(6); s.w16(CUR, q); s.f(0x08017afc, q, 1)
            elif c < .34: scrive(s, r.randrange(6))
            elif c < .35: s.f(SIM['scegli'], 1) if not s.w8(0x200115a6, 1) and 0 else None
            elif n in g or len(g) > 7: n = r.choice(sorted(g)); g.discard(n); s.su(n)
            else: g.add(n); s.giu(n)
            if r.random() < .06: mano(s, r)
            s.tick(r.randrange(60)); v += s.prendi()
        for n in sorted(g): s.su(n)
        while g8(s, 'hold'): s.w8(0x200115a6, 1); s.tasto(ON, True)
        if g8(s, 'play'): g8(s, 'seq') or s.tasto(EDIT, True); s.tasto(ON)
        s.tick(900); v += s.prendi(); a = accese(v); ok('caos %d: %d eventi, nulla appeso, memoria sana' % (giro, len(v)), not a and not s.errori and not [x for x in s.cancellate if 0x162000 <= x < ZONA], (a, g8(s, 'play'), s.errori))
TUTTE = set(); _p = Strumento.popup_
def popup_(s): v = _p(s); TUTTE.update(v); return v
Strumento.popup_ = popup_
for f in ARG or ['passi', 'libero', 'a_passi', 'uscite', 'display', 'tempo_midi', 'menu', 'rotelle_korg', 'rotelle', 'uscita', 'start_uscita', 'accensione', 'salva', 'blocco', 'estraneo', 'formato', 'dialogo', 'corrente', 'caos2']:
    t = time.time(); print('##', f); globals()[f](); print('   %.0f s' % (time.time() - t), flush=True)
ok('nessuna scritta oltre 11 caratteri', all(len(x) < 12 for x in TUTTE), {x for x in TUTTE if len(x) > 11})
print('PROVE %d/%d' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
