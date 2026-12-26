"""Sequencer, motion, HOLD e arpeggi: codice nuovo provato dentro il firmware Korg vero (emulato)."""
import random, sys, time
from strumento import *
ESITI = []
def ok(nome, c, extra=''): ESITI.append(bool(c)); print('PASS' if c else 'FALLITO', nome, '' if c else extra, flush=True)
ST = 0xC07F0000
def accese(v):
    s = {}
    for e in v:
        if e[1] == 'tutte': s = {k: x and k[1] != e[3] for k, x in s.items()}; continue
        k = (e[2], e[3], e[4])
        s[k] = 1 if e[1] == 'on' else 0
    return [k for k in s if s[k]]
def soloon(v): return [(e[0], e[4]) for e in v if e[1] == 'on']

def identico():
    """funzioni nuove spente: stesse voci, stessi istanti, stessa memoria dell'originale"""
    for tipo in range(6):
        for latch in (0,):
            log = []
            for img in (KORG, LAB):
                s = Strumento(img); r = random.Random(tipo * 7 + latch); giu = set()
                for i in range(260):
                    if i == 20: s.w8(0x20007100 + 0xa9, tipo); s.w8(0x20007100 + 0xa8, tipo); s.tasto(ON)
                    if i in (90, 150): s.tasto(RANGE)
                    if i == 230: s.tasto(ON)
                    n = r.randrange(48, 72)
                    if n in giu: s.su(n); giu.discard(n)
                    elif len(giu) < 6: s.giu(n, r.randrange(1, 128)); giu.add(n)
                    s.tick(r.randrange(1, 40))
                for n in giu: s.su(n)
                s.tick(100)
                log.append((s.prendi(), bytes(s.u.mem_read(0x20007000, 0x200)), bytes(s.u.mem_read(0x200115d8, 0x2c0)), s.popup_()))
            a, b = log
            if latch == 0: ok('identico a Korg con arpeggio tipo %d (%d eventi)' % (tipo, len(a[0])), a == b and len(a[0]) > 100, [x == y for x, y in zip(a, b)])

def rec(s, seq=True):
    if seq and not s.u.mem_read(ST + OFF['seq'], 1)[0]: s.tasto(EDIT, True)
    s.tasto(EDIT)

import re, subprocess
from comune import BUILD
def offsets():
    """posizioni dei campi, chieste al compilatore: la prova legge la stessa struttura del firmware"""
    campi = 'magia seq play rec pagina scelta hold passo dopo t attesa q banco sporca passi qui usati archivio pieno colma fermo rx_esito salva pacco'.split(); dentro = 'lun ris dir swing gate dest morbido motion quant attivi p c'.split()
    src = '#include "%s"\n' % (R / 'firmware/prologue_lab.c') + ''.join('unsigned X_%s=__builtin_offsetof(struct stato,%s);' % (c, c) for c in campi) + ''.join('unsigned X_%s=__builtin_offsetof(struct seq,%s);' % (c, c) for c in dentro) + 'unsigned X__seq=sizeof(struct seq),X__passo=sizeof(struct passo),X__corsia=sizeof(struct corsia),X__stato=sizeof(struct stato);'
    from compila import FLAG
    out = subprocess.run(['clang'] + [f for f in FLAG if f != '-Werror'] + ['-S', '-xc', '-', '-o', '-'], input=src, capture_output=True, text=True, check=True).stdout
    d = {m[0]: int(m[1]) for m in re.findall(r'X_(\w+):\n\s+\.long\s+(\d+)', out)}
    for m in re.findall(r'\.comm\s+X_(\w+)|\bX_(\w+):\n\s+\.space', out): pass
    return {**{c: 0 for c in campi + dentro}, **d}, dentro
OFF, DENTRO = offsets()
def dove(s, c): return (s.r(ST + OFF['q']) if c in DENTRO else ST) + OFF[c]
g8 = lambda s, c: s.u.mem_read(dove(s, c), 1)[0]
def p8(s, c, v): s.w8(dove(s, c), v & 255)
assert OFF['_stato'] < 0x10000

def sequencer():
    s = Strumento(); rec(s); ok('REC da fermo: attende la prima nota', g8(s, 'rec') and not g8(s, 'play') and s.popup_() == ['SEQ ON', 'REC Ready'])
    s.tick(500); ok('nulla parte prima della nota', not g8(s, 'play'))
    # due battute: accordi e note fuori tempo
    t0 = s.t; eventi = [(0, 'g', 60), (30, 's', 60), (72 * 2 + 20, 'g', 64), (72 * 2 + 20, 'g', 67), (72 * 2 + 90, 's', 64), (72 * 2 + 180, 's', 67), (72 * 5 - 25, 'g', 72), (72 * 5 + 10, 's', 72)]
    for t, c, n in eventi: s.tick(t0 + t - s.t); (s.giu if c == 'g' else s.su)(n)
    s.tick(t0 + 72 * 16 - s.t); mie = s.prendi()
    ok('durante il primo giro si sentono solo le mie note', all(e[2] == 0 for e in mie) and len(soloon(mie)) == 4, mie)
    s.tick(72 * 16); v = s.prendi(); on = [(t - t0 - 72 * 16 - 1, n) for t, n in soloon(v)]
    ok('note sul passo piu vicino', on == [(0, 60), (144, 64), (144, 67), (360, 72)], on)
    off = {e[4]: e[0] - t0 - 72 * 16 - 1 for e in v if e[1] == 'off'}
    ok('durate suonate rispettate', all(abs(off[n] - x) <= 1 for n, x in ((60, 30), (64, 144 + 70), (67, 144 + 160), (72, 360 + 35))), off)
    s.giu(48); s.tick(20); s.su(48); s.tick(72 * 16 - 20); s.prendi(); s.tick(72 * 16)
    ok('sovraincisione: la nuova nota si aggiunge', sorted(n for _, n in soloon(s.prendi())) == [48, 60, 64, 67, 72])
    s.tasto(EDIT); s.giu(50); s.tick(9); s.su(50); s.tick(72 * 16); s.prendi(); s.tick(72 * 16)
    ok('REC spento: si suona sopra senza registrare', 50 not in [n for _, n in soloon(s.prendi())])
    s.tasto(0); s.tick(72 * 16); s.prendi(); s.tick(72 * 16); ok('tasto 1: il passo tace', 60 not in [n for _, n in soloon(s.prendi())]); s.tasto(0)
    s.tick(72 * 16); s.prendi(); s.tick(72 * 16); ok('tasto 1 di nuovo: il passo torna', 60 in [n for _, n in soloon(s.prendi())])
    s.popup_(); s.tasto(ON); s.suono(); ok('STOP: nessuna nota appesa', not accese(s.prendi()) and not g8(s, 'play') and s.popup_() == ['STOP'])
    s.tick(300); ok('da fermo silenzio', not s.prendi())
    t = s.t; s.tasto(ON); s.tick(72); ok('PLAY riparte dal passo 1', soloon(s.prendi())[0] == (t + 1, 60))
    # cancellazione tenendo TYPE
    s.tasto(EDIT); s.premi(TYPE); s.tick(72 * 16 + 5); s.lascia(TYPE); s.tick(72 * 16); s.prendi(); s.tick(72 * 16)
    ok('REST tenuto un giro: note cancellate', not s.prendi())
    # otto voci e nona rifiutata
    s = Strumento(); rec(s); [s.giu(60 + i) for i in range(9)]; s.tick(30); [s.su(60 + i) for i in range(9)]; s.tick(72 * 16 - 30); s.prendi(); s.tick(80)
    ok('otto note per passo', [n for _, n in soloon(s.prendi())] == list(range(60, 68)))
    # nota tenuta oltre il giro
    s = Strumento(); rec(s); s.giu(60); s.tick(72 * 40); s.su(60); s.tick(72 * 40); s.tasto(ON); s.suono(); ok('nota tenuta piu giri: nulla appeso', not accese(s.prendi()))

def pieno(s, lun=16):
    """sequenza di prova: una nota diversa per passo"""
    rec(s)
    for i in range(16): s.giu(48 + i); s.tick(30); s.su(48 + i); s.tick(42)
    s.tasto(EDIT); s.tasto(ON); s.suono(); s.prendi(); s.popup_(); p8(s, 'lun', lun)

def parametri():
    s = Strumento(); pieno(s)
    def gira(n):
        s.prendi(); t = s.t + 1; s.tasto(ON); s.tick(n); s.tasto(ON); s.suono(); v = s.prendi()
        return [(a - t, b - 48) for a, b in soloon(v)], v
    a, v = gira(72 * 32); ok('sequenza piena in ordine', [b for _, b in a] == list(range(16)) * 2, a)
    for sel, mossa, attesi in ((0, -8, 'Length 8'), (3, 5, 'Swing 5'), (4, -4, 'Gate 96'), (5, 2, 'Play Main'), (6, -1, 'Smooth OFF')):
        s.popup_(); s.tasto(sel, True); s.rotella(mossa); q = s.popup_(); ok('SHIFT+%d e manopola: %s' % (sel + 1, attesi), q[-1] == attesi, q)
    ok('valori scritti', (g8(s, 'lun'), g8(s, 'ris'), g8(s, 'swing'), g8(s, 'gate'), g8(s, 'dest'), g8(s, 'morbido')) == (8, 2, 5, 96, 1, 0))
    p8(s, 'ris', 4); p8(s, 'swing', 0); a, _ = gira(144 * 8); ok('1/8, 8 passi', a == [(i * 144, i) for i in range(8)], a)
    p8(s, 'ris', 2); p8(s, 'lun', 6)
    atteso = {0: [0, 1, 2, 3, 4, 5] * 3, 1: [5, 4, 3, 2, 1, 0] * 3, 2: ([0, 1, 2, 3, 4, 5, 4, 3, 2, 1] * 2)[:18]}
    for d, x in atteso.items(): p8(s, 'dir', d); a, _ = gira(72 * 18); ok('direzione %s' % ('Forward', 'Reverse', 'Bounce')[d], [b for _, b in a] == x, a)
    p8(s, 'dir', 3); a, _ = gira(72 * 400); q = [b for _, b in a]; z = [(y - x) % 6 for x, y in zip(q, q[1:])]; ok('Stochastic: va avanti, resta o torna', set(z) <= {0, 1, 5} and 120 < z.count(1) and z.count(5) > 30 and z.count(0) > 30, (z.count(1), z.count(0), z.count(5)))
    p8(s, 'dir', 4); a, _ = gira(72 * 300); q = [b for _, b in a]; ok('Random: tutti i passi', set(q) == set(range(6)) and len(q) == 300)
    p8(s, 'dir', 0); p8(s, 'lun', 8)
    for w in (50, 75, -50, -75):
        p8(s, 'swing', w); a, v = gira(72 * 24); o = int(72 * w / 100); x = [(i * 72 + (o if i & 1 else 0), i % 8) for i in range(24)]
        ok('swing %d%%' % w, a == x, a[:9])
    p8(s, 'swing', 0); p8(s, 'gate', 50); _, v = gira(72 * 8); d = [y[0] - x[0] for x in v if x[1] == 'on' for y in v if y[1] == 'off' and y[4] == x[4]]; ok('gate 50%', all(13 <= q <= 16 for q in d), d)
    p8(s, 'gate', 200); _, v = gira(72 * 32); ok('gate 200%: legature, nulla appeso', not accese(v))
    p8(s, 'gate', 100)
    # destinazioni
    s.w8(0x20007064 + 0x12, 1); s.w8(0x20007064 + 0x95, 2); s.w8(0x20007064 + 0x14, 52)
    for d in (0, 1, 2): p8(s, 'dest', d); _, v = gira(72 * 8); print('   destinazione', d, sorted({(e[3], e[4]) for e in v if e[1] == 'on'}))
    s.w8(0x20007064 + 0x12, 0)

def motion():
    s = Strumento(); f = s.r(0x20000388 + 0x60 * 28) & ~1; reg = []
    s.u.hook_add(UC_HOOK_CODE, lambda uc, a, n, _: reg.append((s.t, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R2))), begin=f, end=f)
    sub = s.r(0x20000388 + 0x60 * 28 + 14 - 2) & 0xffff
    solo = lambda: [(t, tb, v) for t, tb, q, v in reg if q == Q]
    Q = int.from_bytes(s.u.mem_read(0x20000388 + 0x60 * 28 + 14, 2), 'little')
    TAG = 17                                                              # knob che comanda il parametro 0x60 (CUTOFF)
    s.knob(TAG, 3000); s.tick(3); base = s.f(0x08044354, 0, 0x60); 
    pieno(s); s.knob(TAG, 3000); reg.clear(); s.tasto(ON); s.tick(72 * 16)
    ok('senza REC il knob non viene registrato', not g8(s, 'c') and not solo(), solo()[:4])
    s.tasto(EDIT); giro = 72 * 16; t0 = s.t; val = []
    for i in range(16): s.knob(TAG, 3000 + i * 800); val.append(s.f(0x08044354, 0, 0x60)); s.tick(72)
    prog = bytes(s.u.mem_read(0x200115d8, 0x150)); s.tick(giro + 40); reg.clear(); t1 = s.t
    s.tick(giro); x = solo(); ok('motion riprodotto', len(x) > 60, len(x))
    ok('il programma in memoria non cambia', prog == bytes(s.u.mem_read(0x200115d8, 0x150)))
    per_passo = {}
    for t, tb, v in x: per_passo.setdefault(((t - t0 - 1) // 72) % 16, []).append(v)
    ok('ogni passo rida i suoi valori', all(any(abs(q - val[i]) < 40 for q in per_passo.get(i, []) + per_passo.get(i - 1, [])) for i in range(16)), (val, {k: (min(v), max(v)) for k, v in per_passo.items()}))
    passi = [abs(b[2] - a[2]) for a, b in zip(x, x[1:])]; ok('smooth: salti piccoli tranne dove il giro ricomincia', sorted(passi)[-8] <= 60, sorted(passi)[-9:])
    s.tasto(TYPE, True); s.tick(60); ok('Motion OFF: torna il valore del programma', solo()[-1][2] == s.f(0x08044354, 0, 0x60) and s.popup_()[-1] == 'Motion OFF')
    reg.clear(); s.tick(300); ok('Motion OFF: piu nessuna scrittura', not solo()); s.tasto(TYPE, True); s.tick(200); ok('Motion ON: riprende', len(solo()) > 5)
    s.tasto(ON); s.tick(60); ok('STOP: torna il valore del programma', solo()[-1][2] == s.f(0x08044354, 0, 0x60)); s.popup_()
    # riscrittura mentre gira
    s.tasto(ON); s.tasto(EDIT); s.tick(100); 
    for i in range(20): s.knob(TAG, 14000 + i * 60); s.tick(72)
    alto = s.f(0x08044354, 0, 0x60); s.tick(giro + 90); reg.clear(); s.tick(giro); ok('il nuovo giro sostituisce il vecchio', all(v > 800 for _, _, v in solo()) , (alto, solo()[:5]))
    # quattro corsie, poi pieno
    for k in (13, 15, 16): s.knob(k, 9000); s.tick(20)
    s.popup_(); s.tick(20); ok('quattro parametri insieme', all(s.u.mem_read(dove(s, 'c') + i * OFF['_corsia'], 1)[0] for i in range(4)))
    B = lambda: [s.u.mem_read(dove(s, 'c') + i * OFF['_corsia'], 1)[0] for i in range(8)]; altri = []
    for k in range(4, 40):
        n = sum(B()); s.knob(k, 9000); s.tick(3); s.knob(k, 5000); s.tick(20)
        if sum(B()) > n: altri.append(k)
        if sum(B()) == 8: break
    ok('otto parametri insieme', sum(B()) == 8 and 'Motion Full' not in s.popup_(), altri); q = []
    for k in range(k + 1, 40): s.knob(k, 9000); s.tick(3); s.knob(k, 3000); s.tick(150); q += s.popup_()
    ok('nono parametro: Motion Full, una volta sola', q.count('Motion Full') == 1, q); s.knob(3, 9000); s.tick(150); ok('parametri non registrabili ignorati', 'Motion Full' not in s.popup_())
    s.tasto(7, True); [s.rotella(1) for _ in range(3)]; q = s.popup_(); V = [('Clr' in x or x[-1] == '?') and len(x) < 12 for x in q]; ok('SHIFT+8 elenca cosa cancellare', q[:3] == ['Clear All?', 'Clr Notes?', 'Clr Motion?'] and len(q) == 4 and all(V), q); s.tasto(7, True); s.tick(60); ok('cancella un solo motion', s.popup_() == ['Cleared'] and B() == [0] + [1] * 7)
    s.tasto(7, True); s.tasto(7, True); s.tick(60); s.prendi(); s.tick(giro); ok('Clear All', not s.prendi() and not any(B()))
    # due timbri
    s = Strumento(); pieno(s); reg2 = []
    s.u.hook_add(UC_HOOK_CODE, lambda uc, a, n, _: reg2.append((uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1))), begin=f, end=f)
    for uno, tim, x in ((0, 0, {0}), (0, 1, {1}), (1, 0, {0, 1})):
        s.w8(0x200115d8 + 0x164, tim); s.w8(0x200115d8 + 0x2b8, uno); s.tasto(ON); s.tasto(EDIT); s.tick(80); s.knob(TAG, 5000); s.tick(100); s.knob(TAG, 12000); s.tick(giro + 60); reg2.clear(); s.tick(giro)
        ok('motion sul timbro giusto %s' % x, {a for a, b in reg2 if b == Q} == x, {a for a, b in reg2 if b == Q}); s.tasto(ON); s.tasto(EDIT) if g8(s, 'rec') else None; s.suono(); s.tasto(7, True); s.tasto(7, True); s.tick(60)

def hold():
    for arp in (0, 1):
        A = ' (arpeggio)' if arp else ''
        def nuovo(m):
            s = Strumento()
            if arp: s.w8(0x20007100 + 0xa9, 1); s.w8(0x20007100 + 0xa8, 1); s.tasto(ON)
            for _ in range(m): s.tasto(ON, True)
            s.popup_ if 0 else None; return s
        suona = lambda s: sorted({n for _, n in soloon(s.prendi())}) if arp else None
        def attive(s, tot):
            if arp: s.tick(200); s.prendi(); s.tick(1200); return sorted({n for _, n in soloon(s.prendi())})
            s.tick(3); tot.extend(s.prendi()); return sorted({k[2] for k in accese(tot)})
        def colpo(s, n): s.giu(n); s.tick(5); s.su(n); s.tick(5)
        s = nuovo(1); T = []; ok('HOLD +/- si annuncia' + A, s.popup_()[-1] == 'HOLD +/-')
        colpo(s, 60); colpo(s, 64); colpo(s, 67); ok('+/-: le note restano' + A, attive(s, T) == [60, 64, 67])
        colpo(s, 64); q = attive(s, T); ok('+/-: ribattuta esce' + A, q == [60, 67], q)
        colpo(s, 64); ok('+/-: e rientra' + A, attive(s, T) == [60, 64, 67])
        s.giu(72); s.tasto(ON, True); s.tasto(ON, True); q = attive(s, T); ok('HOLD OFF: resta solo il tasto premuto' + A, s.popup_()[-1] == 'HOLD OFF' and q == [72], q)
        s.su(72); ok('e rilasciandolo silenzio' + A, attive(s, T) == [])
        s = nuovo(2); T = []; ok('HOLD + si annuncia' + A, s.popup_()[-1] == 'HOLD +')
        for n in (60, 64, 67, 64): colpo(s, n)
        q = attive(s, T); ok('+: ribattere non toglie' + A, q == [60, 64, 67], q)
        s.tasto(ON, True); ok('+: OFF spegne tutto' + A, attive(s, T) == [])
        s = nuovo(0); T = []; s.giu(60); s.giu(64); s.tasto(ON, True); s.su(60); s.su(64); q = attive(s, T); ok('HOLD acceso con tasti gia premuti: restano' + A, q == [60, 64], q)
        s.f(SIM['i_programma'], 0); ok('cambio programma: HOLD spento' + A, not g8(s, 'hold')); s.giu(60); s.su(60); s.giu(64); s.su(64); ok('dopo il cambio nulla appeso' + A, attive(s, T) == [])
    s = nuovo(1); T = []; [colpo(s, n) for n in range(40, 70)]; q = attive(s, T); ok('trenta note in HOLD: restano le ultime 14', q == list(range(56, 70)), q); s.tasto(ON, True); s.tasto(ON, True); ok('e si spengono tutte', attive(s, T) == [])
    # LATCH Korg e HOLD insieme
    s = Strumento(); s.w8(0x20007100 + 0xa9, 1); s.w8(0x20007100 + 0xa8, 1); s.tasto(ON); s.tasto(ON, True); s.giu(60); s.su(60); s.giu(64); s.su(64); s.tick(1000); s.tasto(ON); s.tick(500); v = s.prendi(); s.tasto(ON, True); s.tasto(ON, True); s.tick(300); ok('arpeggio spento con HOLD attivo: nulla appeso', not accese(v + s.prendi()))

NOMI = ['Manual', 'Rise', 'Fall', 'Rise Fall', 'Random', 'Poly Random', 'Fall Rise', 'Converge', 'Diverge', 'Conv-Div', 'Div-Conv', 'Stochastic', 'Up 2', 'Repeat', 'Up/Down', 'Chord']
def arpeggi():
    # il tasto TYPE li percorre tutti e sedici, con il nome
    s = Strumento(); s.popup_(); t = s.f(0x08044354, 0, 0x3f); vist = []
    for _ in range(17): s.tasto(TYPE); vist.append((s.popup_() or ['-'])[-1])
    i = NOMI.index(vist[0]) if vist[0] in NOMI else 0
    ok('TYPE percorre 16 tipi e ricomincia', vist == [NOMI[(i + k) % 16] for k in range(17)], vist)
    A = {6: 'DCBABC', 7: 'ADBC', 8: 'CBDA', 9: 'ADBCBD', 10: 'CBDADB', 12: 'AC', 13: 'AABBCCDD', 14: 'ABCDDCBA'}
    N = dict(zip('ABCD', (48, 52, 55, 60)))
    def suona(tipo, note, ottave=0, n=48, passo=72):
        s = Strumento(); s.f(0x08044534, 0x3f, 0, tipo, 1, 0); s.w8(0x20007100 + 0xa4, ottave); s.w8(0x20007100 + 0xa5, ottave); s.tasto(ON)
        for x in note: s.giu(x)
        s.tick(passo * n); return s, s.prendi()
    for t, giro in A.items():
        s, v = suona(t, (60, 48, 55, 52)); q = [n for _, n in soloon(v)][-40:]
        x = [N[c] for c in giro] * 12; bene = any(q[:24] == x[j:j + 24] for j in range(len(giro)))
        ok('%s con 4 note' % NOMI[t], bene, q[:14])
    s, v = suona(12, (48, 52, 55)); q = [n for _, n in soloon(v)][-20:]; ok('Up 2 con 3 note: 1 3 2', any(q[:9] == ([48, 55, 52] * 5)[j:j + 9] for j in range(3)), q)
    s, v = suona(6, (48, 52), 1); q = [n for _, n in soloon(v)][-30:]; x = [64, 60, 52, 48, 52, 60] * 6; ok('Fall Rise su due ottave', any(q[:18] == x[j:j + 18] for j in range(6)), q)
    s, v = suona(11, (48, 52, 55, 60), 0, 400); q = [(48, 52, 55, 60).index(n) for _, n in soloon(v)]; z = [(b - a) % 4 for a, b in zip(q, q[1:])]; ok('Stochastic: avanti, fermo, indietro', 0 < z.count(0) and 0 < z.count(3) and z.count(1) > z.count(3) and 2 not in z[8:], [z.count(i) for i in range(4)])
    s, v = suona(15, (48, 52, 55, 60)); g = {}; [g.setdefault(t, []).append(n) for t, n in soloon(v)]; ok('Chord: tutte insieme a ogni passo', all(sorted(x) == [48, 52, 55, 60] for x in list(g.values())[1:-1]) and len(g) > 20, list(g.items())[:4])
    ok('Chord: tasti rilasciati, nulla appeso', ([s.su(n) for n in (48, 52, 55, 60)], s.tick(400), not accese(v + s.prendi()))[2])
    for t in range(6, 16):
        s, v = suona(t, (50,)); ok('%s con una nota sola' % NOMI[t], {n for _, n in soloon(v)} == {50} and len(soloon(v)) > 20)
        s.su(50); s.tick(200); v += s.prendi(); s.tick(200); ok('%s: si ferma ai tasti rilasciati' % NOMI[t], not accese(v) and not s.prendi())
    # tipo cambiato, note aggiunte e tolte a caso
    for giro in range(6):
        r = random.Random(giro); s = Strumento(); s.tasto(ON); g = set(); v = []
        for _ in range(250):
            c = r.random(); n = r.randrange(36, 100)
            if c < .1: s.f(0x08044534, 0x3f, 0, r.randrange(16), 1, 0)
            elif c < .15: s.w8(0x20007100 + 0xa4, r.randrange(4)); s.w8(0x20007100 + 0xa5, s.u.mem_read(0x200071a4, 1)[0])
            elif n in g or len(g) > 9: n = r.choice(sorted(g)); g.discard(n); s.su(n)
            else: g.add(n); s.giu(n)
            s.tick(r.randrange(60)); v += s.prendi()
        for n in g: s.su(n)
        s.tick(400); v += s.prendi(); ok('arpeggi a caso %d: nulla appeso (%d eventi)' % (giro, len(v)), not accese(v), accese(v))

def pannello():
    s = Strumento(); visti = []
    s.u.hook_add(UC_HOOK_CODE, lambda uc, a, n, _: visti.append((uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R2))), begin=0x08040e34, end=0x08040e34)
    for c in range(0x18): s.premi(c); s.lascia(c)
    ok('fuori da SEQ ogni tasto arriva a Korg', visti == [(c, p) for c in range(0x18) for p in (1, 0)], visti); s.tick(100)
    s.w8(0x200115a6, 1); visti.clear(); led = lambda: bytes(s.u.mem_read(0x20012118, 16))
    s.tick(200); prima = led(); s.tasto(EDIT, True); ok('SHIFT+EDIT MODE non arriva a Korg', [x for x in visti if x[0] != SHIFT] == []); visti.clear()
    s.tick(400); ok('LED dei passi accesi', led() != prima)
    for c in list(range(9)) + [ON, TYPE, RANGE]: s.tasto(c)
    ok('in SEQ i tasti usati sono solo miei', visti == [], visti); s.tasto(TEMPO); s.tasto(0x16); s.tasto(0x17); ok('TEMPO e OCTAVE restano Korg', len(visti) == 6); visti.clear()
    if g8(s, 'play'): s.tasto(ON)
    s.w8(0x200115a6, 1); s.suono(); s.tick(200); s.tasto(EXIT); ok('EXIT esce e non arriva a Korg', not g8(s, 'seq') and not visti); s.tick(200); ok('LED come prima', led() == prima, (led().hex(), prima.hex()))
    s.tasto(EDIT, True); visti.clear(); s.premi(WRITE); ok('WRITE esce da SEQ e fa WRITE Korg', not g8(s, 'seq') and visti == [(WRITE, 1)], visti); s.lascia(WRITE); s.w8(0x200115a6, 1)
    # pagina di menu aperta: tutto a Korg
    s.tasto(EDIT, True); s.w8(0x200115a6, 5); s.tick(200); ok('menu Korg aperto: SEQ si chiude da sola', not g8(s, 'seq')); visti.clear(); s.premi(ON); ok('nei menu i tasti sono di Korg', visti == [(ON, 1)]); s.lascia(ON); s.w8(0x200115a6, 1)
    # tasto premuto fuori e lasciato dentro
    s.premi(3); s.w8(ST + OFF['seq'], 1); visti.clear(); s.lascia(3); ok('rilascio coerente con la pressione', visti == [(3, 0)]); s.w8(ST + OFF['seq'], 0)
    s.premi(SHIFT); visti.clear(); s.tasto(EXIT); s.lascia(SHIFT); ok('SHIFT+EXIT arriva a Korg (accordatura)', (EXIT, 1) in visti)

def caos():
    for giro in range(40):
        r = random.Random(100 + giro); s = Strumento(); g = set(); v = []; piu = 0; f = s.r(0x20000388 + 0x60 * 28)
        for _ in range(500):
            c = r.random(); n = r.randrange(36, 84)
            if c < .05: s.tasto(r.choice([ON, EDIT, RANGE, 0, 1, 2, 3, 4, 5, 6, 7]))
            elif c < .10: s.tasto(r.choice([EDIT, ON, TYPE, 0, 1, 2, 3, 4, 5, 6, 7]), True)
            elif c < .15: s.rotella(r.choice([-9, -2, -1, 1, 2, 9]))
            elif c < .25: s.knob(r.choice([4, 6, 13, 14, 15, 20]), r.randrange(16384))
            elif c < .27: s.premi(TYPE); s.tick(100); s.lascia(TYPE)
            elif c < .28: s.f(0x08044534, 0x3f, 0, r.randrange(16), 1, 0)
            elif c < .29: s.f(0x08017afc, r.randrange(500), 1)
            elif n in g or len(g) > 7: n = r.choice(sorted(g)); g.discard(n); s.su(n)
            else: g.add(n); s.giu(n)
            s.tick(r.randrange(50)); v += s.prendi()
        p = s.u.mem_read(ST, OFF['_stato'])
        for n in sorted(g): s.su(n)
        while g8(s, 'hold'): s.w8(0x200115a6, 1); s.tasto(ON, True)
        s.w8(ST + OFF['play'], g8(s, 'play'))
        if g8(s, 'play'):
            if not g8(s, 'seq'): s.tasto(EDIT, True)
            s.tasto(ON)
        s.tick(600); v += s.prendi(); a = accese(v); ok('caos %d: %d eventi, nulla appeso' % (giro, len(v)), not a, (a, g8(s, 'play'), g8(s, 'hold')))

for f in (sys.argv[1:] or ['identico', 'sequencer', 'parametri', 'motion', 'hold', 'arpeggi', 'pannello', 'caos']):
    t = time.time(); print('##', f); globals()[f](); print('   %.0f s' % (time.time() - t))
print('PROVE %d/%d' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
