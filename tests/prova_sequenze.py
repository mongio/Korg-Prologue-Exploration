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
    for i in range(8):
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
    voci = [(p, v) for p in range(8) for v in range(s.r(0x080695F4 + p * 0x8C + 4)) if (p, v) != (4, 4)]; ok('voci Korg: %d, tutte uguali' % len(voci), len(voci) == 24 and all((apri_(s, p, v), p and testo(s)) == (apri_(K, p, v), p and testo(K)) for p, v in voci), [(p, v, apri_(s, p, v), apri_(K, p, v)) for p, v in voci if apri_(s, p, v) != apri_(K, p, v)])
    for p, v in voci:
        if (p, v) in ((7, 0), (0, 0), (0, 1), (2, 0)): continue
        a, lo, hi = apri_(s, p, v)
        for z in (s, K): cambia(z, p, v, hi)
    ok('e si scrivono nello stesso modo', bytes(s.u.mem_read(0xc079fbf0, 32)) == bytes(K.u.mem_read(0xc079fbf0, 32)))
    ok('nome', bytes(s.u.mem_read(s.r(g + 0x18), 16)) == b'MIDI Start/Stop\0'); ok('voce nuova: ON, da 0 a 1', apri_(s, 4, 4) == (1, 0, 1) and testo(s) == b'On', (apri_(s, 4, 4), testo(s)))
    s = Strumento(); pieno(s); cambia(s, 4, 4, 0); ok('OFF', apri_(s, 4, 4) == (0, 0, 1) and testo(s) == b'Off'); G = bytes(s.u.mem_read(0xc079fbf0, 32)); ok('le impostazioni Korg non cambiano', G == bytes(Strumento(KORG).u.mem_read(0xc079fbf0, 32)))
    s.f(0x0801532c, 1, 0xFA); s.suono(); ok('OFF: Start ignorato', not g8(s, 'play')); s.w8(0x200115a6, 1); s.tick(10); z = Strumento(ext=bytearray(s.ext)); ok('resta dopo la riaccensione', apri_(z, 4, 4)[0] == 0 and not z.errori and z.popup_() == []); e = bytes(z.ext)
    cambia(z, 4, 4, 1); cambia(z, 4, 4, 0); z.w8(0x200115a6, 1); z.tick(10); cambia(z, 4, 4, 1); z.w8(0x200115a6, 1); z.tick(10); z = Strumento(ext=bytearray(z.ext)); ok('di nuovo ON', apri_(z, 4, 4)[0] == 1); riempi(z, random.Random(1)); a = tutto(z); z.w8(0x200115a6, 1); scrive(z, 499); z = Strumento(ext=bytearray(z.ext)); programma_(z, 499); ok('convive con la sequenza del programma 500', tutto(z) == a and apri_(z, 4, 4)[0] == 1)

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
    programma_(s, 0); s.tasto(ON); s.tick(500); assert g8(s, 'play'); programma_(s, 1); ok('se suonava, continua con la nuova', g8(s, 'play')); programma_(s, 5); ok('programma senza sequenza: si ferma', not g8(s, 'play'))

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
    r = sx(b'\x7a\0\0\0\0'); ok('versione 3', r == [bytes([0, 0, 0, 0, 3, 3, 0])], r)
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
    for m in (b'\x7c\x01', b'\x7c' + bytes(151) + b'\1', b'\x7a\x08\0\0\0', b'\x7a\x05\x7f\0\x03', b'\x7a\x05\0\x0b\0', b'\x7c' + bytes(200)): x, y = s.midi(1, H + m + b'\xf7'), K.midi(1, H + m + b'\xf7'); assert x == y, (m, x, y)
    ok('messaggi sbagliati: come Korg', True)

def mano(s, r):
    """comandi della 1.3 a caso: timbri, bilanciamento, limite di HOLD, sorgente della registrazione"""
    c = r.randrange(6)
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
for f in ARG or ['passi', 'libero', 'a_passi', 'uscite', 'display', 'tempo_midi', 'menu', 'salva', 'blocco', 'estraneo', 'formato', 'dialogo', 'corrente', 'caos2']:
    t = time.time(); print('##', f); globals()[f](); print('   %.0f s' % (time.time() - t), flush=True)
ok('nessuna scritta oltre 11 caratteri', all(len(x) < 12 for x in TUTTE), {x for x in TUTTE if len(x) > 11})
print('PROVE %d/%d' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
