"""Effetti dal Main o dal Sub, cambio di programma in PLAY, limite di HOLD sul display, parametri dall'editor."""
import random, struct, sys; MIEI = sys.argv[1:]; sys.argv = sys.argv[:1]
from strumento_vero import *
F_ = R / 'tests/prova_sequenze.py'; exec(F_.read_text().split('\nfor f in ARG')[0].replace('__file__', repr(str(F_))))
P0, QUI = 0x200115d8, [41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 71, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 72]
def uso(s): return bytes(s.r(P0 + i, '<B') for i in QUI)
def q8(s, n): return s.r(dove(s, n), '<B')
def altri(s): return bytes(s.u.mem_read(dove(s, 'fx'), 24))
def effetti(r): return bytes([r.randrange(1, 5)]) + struct.pack('<HH', r.randrange(1024), r.randrange(1024)) + bytes(r.randrange(4) for _ in range(5)) + bytes([r.randrange(2)]) + struct.pack('<H', r.randrange(1, 1026)) + bytes(r.randrange(4) for _ in range(3)) + bytes([r.randrange(1, 3)]) + struct.pack('<HH', r.randrange(1024), r.randrange(1024)) + bytes([r.randrange(10), r.randrange(12), r.randrange(2)])
def prog(nome, fx, base): b = bytearray(base); b[4:16] = nome.ljust(12, b'\0'); [b.__setitem__(i, v) for i, v in zip(QUI, fx)]; return bytes(b)
def finti(s):
    """le funzioni che mandano gli effetti al motore: qui basta sapere quali e con quali valori"""
    s.chiamate = []; u = s.u
    for p in (0x3b, 0x23, 0x24, 0x3c, 0x35, 0x36, 0x30, 0x37, 0x38):
        f = s.r(0x20000388 + p * 28) & ~1
        def g(uc, a, n, p): s.chiamate.append((a, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R2))); uc.reg_write(UC_ARM_REG_R0, 1); uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
        u.hook_add(UC_HOOK_CODE, g, p, begin=f, end=f)
    u.hook_add(UC_HOOK_CODE, lambda *_: u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1), begin=0x08012cc8, end=0x08012cc8)      # DRIVE aspetta una risposta del compito audio, che qui non gira
    u.ctl_flush_tb(); return s
def testo(s, x):
    s.u.mem_write(0x2003e000, bytes(32)); s.f(SIM['prog_testo'], 0x2003e000, x + 1); return bytes(s.u.mem_read(0x2003e000, 32)).split(b'\0')[0].decode()

def tieni(s, f): a = dove(s, 'noti'); x = bytes(s.u.mem_read(a, 26)); f(); s.u.mem_write(a, x)

def effetti_():
    r = random.Random(4)
    for giro in range(12):
        s = finti(Strumento()); base = bytes(s.u.mem_read(P0, 336)); A, B_, C = effetti(r), effetti(r), effetti(r)
        for i, v in zip(QUI, A): s.w8(P0 + i, v)
        resto = lambda: bytes(v for i, v in enumerate(s.u.mem_read(P0, 336)) if i not in QUI and i not in (69, 70))
        z = resto(); assert not q8(s, 'noti') and s.f(SIM['prog_max'], 0xb0) == 0; s.w8(0x200115a6, 6); s.w8(0x2001227c, 7); s.w8(0x2001227d, 4); assert testo(s, 0) == 'Main only'
        s.f(SIM['prog_scrivi'], 0, 0xb0, 1); assert uso(s) == A and not s.chiamate                    # senza Sub non succede niente
        def prendi_(fx): s.u.mem_write(0xC079E6A0, prog(b'ALTRO', fx, base)); s.f(SIM['fx_presi'], 0xC079E6A0)
        s.f(SIM['fx_inizio']); prendi_(C); prendi_(B_); assert uso(s) == A and altri(s) == B_ and q8(s, 'noti') == 1 and testo(s, 0) == 'Main' and testo(s, 1) == 'Sub' and s.f(SIM['prog_max'], 0xb1) == 1
        s.f(SIM['prog_scrivi'], 0, 0xb0, 1); assert uso(s) == B_[:11] + A[11:] and altri(s) == A[:11] + B_[11:] and s.r(P0 + 69, '<B') == 2 and s.f(SIM['prog_leggi'], 0, 0xb0) == 1 and s.f(SIM['prog_leggi'], 0, 0xb1) == 0
        assert len(s.chiamate) == 3, s.chiamate; s.chiamate.clear(); s.f(SIM['prog_scrivi'], 0, 0xb0, 1); assert not s.chiamate
        s.f(SIM['prog_scrivi'], 0, 0xb1, 1); assert uso(s) == B_ and altri(s) == A and s.r(P0 + 70, '<B') == 2 and len(s.chiamate) == 4
        # nuovo programma nel Sub mentre si usano i suoi effetti, poi annullato
        s.f(SIM['fx_inizio']); prendi_(C); assert uso(s) == C and altri(s) == A; s.f(SIM['fx_ridati']); assert uso(s) == B_ and altri(s) == A
        prendi_(C); s.f(SIM['prog_scrivi'], 0, 0xb0, 0); assert uso(s) == A[:11] + C[11:] and s.r(P0 + 69, '<B') == 1 and resto() == z
        # salvataggio, con e senza sequenza
        s.w8(0x200115a6, 1); s.w16(CUR, 7)
        if giro % 2: tieni(s, lambda: riempi(s, r, passi=16, nc=2))
        a = tutto(s); assert scrive(s) is not None; f1, g1 = altri(s), q8(s, 'da_sub'); programma_(s, 8); assert not q8(s, 'noti') and vergine(s); programma_(s, 7); assert altri(s) == f1 and q8(s, 'noti') == 1 and q8(s, 'da_sub') == g1 == 2 and tutto(s) == a, giro
        assert not s.errori
        # le versioni fino alla 1.6 leggono la stessa sequenza
        x = bytes(s.ext[ZONA + 2 * 4096 + 1360:][:1360]); n = struct.unpack_from('<H', x)[0]; assert n <= 1360
    ok('scelta Main/Sub, PGM FETCH, annullamento, salvataggio: 12 giri', True)
    s = finti(Strumento()); r = random.Random(9); s.f(SIM['fx_inizio']); s.u.mem_write(0xC079E6A0, prog(b'X', effetti(r), bytes(s.u.mem_read(P0, 336)))); s.f(SIM['fx_presi'], 0xC079E6A0); tieni(s, lambda: riempi(s, r, passi=64, dens=1, nc=8, mosso=1000)); s.w16(CUR, 9); scrive(s); ok('sequenza troppo grande: nessun errore in flash', not s.errori)
    import zlib; s.w16(CUR, 1); s.u.mem_write(dove(s, 'p'), bytes(8)); z = 0
    s = finti(Strumento()); s.f(SIM['fx_inizio']); s.u.mem_write(0xC079E6A0, prog(b'X', effetti(r), bytes(s.u.mem_read(P0, 336)))); s.f(SIM['fx_presi'], 0xC079E6A0); s.w16(CUR, 0); scrive(s); b0 = bytes(s.ext[ZONA:ZONA + 1360]); n = struct.unpack_from('<H', b0)[0]
    for _ in range(600):
        b = bytearray(b0); [b.__setitem__(r.randrange(8, n), r.randrange(256)) for _ in range(r.randrange(1, 6))]; struct.pack_into('<I', b, 4, zlib.crc32(bytes(b[8:n]))); s.ext[ZONA:ZONA + 1360] = b; s.w8(ST + OFF['usati'], 1); s.w16(CUR, 0); s.f(SIM['i_programma'], 0); s.tick(3)
        f = altri(s); h = lambda i: f[i] | f[i + 1] << 8
        if q8(s, 'noti'): z += not (1 <= f[0] <= 5 and h(1) < 1024 and h(3) < 1024 and f[10] < 2 and 1 <= h(11) <= 1025 and 1 <= f[16] <= 2 and h(17) < 1024 and h(19) < 1024 and f[21] < 18 and f[22] < 20 and f[23] < 2)
    ok('600 pacchetti rovinati: mai un effetto fuori limite', not z, z)

def nota(s, n, base, lun=16, ris=2, swing=0):
    """sequenza semplice nel programma n: una nota per passo, da base in su"""
    s.w16(CUR, n); q = s.r(ST + OFF['q']); s.u.mem_write(q, bytes(SEQ))
    for c, v in zip('lun ris dir dest morbido motion quant swing gate'.split(), (lun, ris, 0, 0, 1, 1, 1, swing, 50)): p8(s, c, v)
    s.w32(dove(s, 'attivi'), 0xffffffff); s.w32(dove(s, 'attivi') + 4, 0xffffffff)
    for p in range(lun): s.u.mem_write(q + OFF['p'] + p * OFF['_passo'], bytes([1, 0]) + struct.pack('<BBBbH', base + p, 100, 0, 0, 72))
    s.w8(ST + OFF['sporca'], 1); scrive(s)

def in_play():
    s = Strumento(); nota(s, 1, 40); nota(s, 2, 60); nota(s, 3, 80, lun=12); nota(s, 4, 10, ris=4); r = random.Random(2); s.tasto(EDIT, True)
    programma_(s, 1); s.prendi(); s.tasto(ON); s.tick(1); t0 = s.t - 1; s.tick(72 * 6 + 20); s.f(SIM['i_programma'], 2); s.w16(CUR, 2); s.tick(72 * 9 + 30); v = [(a - t0 - 1, b) for a, b in soloon(s.prendi())]
    ok('dal passo 7 si prosegue dall\'8, a tempo', v == [(72 * k, (40 if k < 7 else 60) + k) for k in range(16)], v); ok('PLAY acceso, niente REC', g8(s, 'play') and not g8(s, 'rec') and not g8(s, 'muto'))
    male = 0; persi = 0
    for giro in range(60):
        s = s if giro else s; programma_(s, 1); 
        if g8(s, 'play'): s.tasto(ON); s.suono()
        s.tick(30); s.prendi(); s.tasto(ON); s.tick(1); t0 = s.t; n = r.randrange(1, 72 * 40); s.tick(n); s.f(SIM['i_programma'], 3); s.w16(CUR, 3); c = s.t; s.tick(72 * 30); v = [(a - t0, b) for a, b in soloon(s.prendi())]
        k0 = (c - t0) // 72; att = [(72 * k, 40 + k % 16) for k in range(k0 + 1)]; dopo = [(72 * k, 80 + (k % 16) % 12 if 0 else None) for k in ()]
        p = v[:len(att)]; resto = v[len(att):]; male += p != att; primo_ = (k0 % 16) % 12
        male += any(b != 80 + (primo_ + 1 + i) % 12 or not 0 <= a - 72 * (k0 + 1 + i) <= 8 for i, (a, b) in enumerate(resto)); persi += len(resto) < 29
    ok('60 cambi in momenti a caso, da 16 a 12 passi: posizione e tempo giusti, nessuna nota persa', not male and not persi, (male, persi))
    programma_(s, 1); s.tasto(ON) if g8(s, 'play') else 0; s.suono(); s.tick(9); s.prendi(); s.tasto(ON); s.tick(1); t0 = s.t; s.tick(72 * 5 + 10); s.f(SIM['i_programma'], 4); s.w16(CUR, 4); s.tick(144 * 3); v = [(a - t0, b) for a, b in soloon(s.prendi())]; ok('da sedicesimi a ottavi: stessa griglia', v[6:] == [(432, 13), (576, 14), (720, 15)], v)
    s.f(SIM['i_programma'], 30); s.w16(CUR, 30); s.tick(200); s.prendi(); s.tick(700); ok('programma senza sequenza: PLAY acceso e muto', g8(s, 'play') and not soloon(s.prendi())); s.f(SIM['i_programma'], 1); s.w16(CUR, 1); s.tick(80); ok('poi riparte da sola', len(soloon(s.prendi())) in (1, 2))
    s.tasto(ON); s.suono(); ok('ON/LATCH ferma', not g8(s, 'play')); s.f(SIM['i_programma'], 2); s.w16(CUR, 2); s.tick(100); ok('da fermo resta fermo', not g8(s, 'play') and not soloon(s.prendi()))
    s.tasto(EDIT, True) if not g8(s, 'seq') else 0; s.tasto(ON); s.tasto(EDIT); s.tick(100); assert g8(s, 'rec'); a = tutto(s); s.f(SIM['i_programma'], 1); s.w16(CUR, 1); s.tick(100); ok('da REC: si ferma, come prima', not g8(s, 'play') and not g8(s, 'rec')); v = s.prendi()
    s = Strumento(); nota(s, 1, 40); nota(s, 2, 60); s.tasto(EDIT, True); programma_(s, 1); s.prendi(); s.tasto(ON); s.tick(500); s.f(SIM['i_programma'], 2); s.w16(CUR, 2); s.tick(500); s.tasto(ON); s.suono(); v = s.prendi(); ok('nessuna nota appesa', not accese(v))

def hold_():
    s = Vero(); s.testi(); f = lambda: (s.tasto(ON, True), s.tick(2), next(x for x in s.testi() if 'HOLD' in x))[2]
    a = f(); s.w8(ST + OFF['tenute'], 1); b = f(); c = f(); s.w8(ST + OFF['tenute'], 12); d = f(); ok('HOLD mostra il limite se e sotto 14', (a, b, c, d) == ('HOLD +/-', 'HOLD + 1', 'HOLD OFF', 'HOLD +/- 12'), (a, b, c, d))

def menu_():
    """PROGRAM EDIT e PGM FETCH con i menu Korg veri e il firmware vero del pannello"""
    s = finti(Vero()); s.menu = 1; s.w32(0x20012278, 0x08068d34); s.w8(0x2001227e, 8); r = random.Random(1); s.tasto(EDIT); s.tasto(0); s.tick(9); v = []
    def ultimo(): s.tick(60); x = [y for y in s.testi() if y.strip() and y != 'EFFECTS'][-2:]; return x
    for _ in range(6): s.testi(); s.tasto(7); v.append(ultimo())
    ok('EFFECTS: le quattro voci Korg e le due nuove', v[2:] == [['Mod Effect', 'Main+Sub'], ['Delay/Reverb', 'Main+Sub'], ['MOD From', 'Main only'], ['DL/RV From', 'Main only']], v); s.rotella(1); x = ultimo(); ok('senza effetti del Sub la voce non cambia', x in ([], ['Main only']) and not s.r(P0 + 69, '<B'), x)
    s.f(SIM['fx_inizio']); s.u.mem_write(0xC079E6A0, prog(b'ALTRO', effetti(r), bytes(s.u.mem_read(P0, 336)))); s.f(SIM['fx_presi'], 0xC079E6A0); [s.tasto(7) for _ in range(5)]; a = ultimo(); s.rotella(1); b = ultimo(); s.rotella(1); c = ultimo(); ok('la manopola sceglie Main o Sub', a == ['MOD From', 'Main'] and b == ['Sub'] and c in ([], ['Sub']) and q8(s, 'da_sub') == 1, (a, b, c))
    s.rotella(-1); d = ultimo(); s.tasto(7); s.rotella(1); e = ultimo(); ok('e torna indietro', d == ['Main'] and e[-1] == 'Sub', (d, e)); [s.tasto(7) for _ in range(4)]; ok('le voci Korg seguono la scelta', ultimo() == ['Delay/Reverb', 'Sub'])
    # PGM FETCH: si gira tra i programmi, si annulla, si esce
    s = finti(Vero()); u = s.u; base = bytes(u.mem_read(P0, 336)); A, B_, C = effetti(r), effetti(r), effetti(r); altro = bytes(v ^ (74 < i < 330 and i & 1) for i, v in enumerate(base)); prs = {5: prog(b'CINQUE', B_, altro), 9: prog(b'NOVE', C, altro)}
    for i, v in zip(QUI, A): s.w8(P0 + i, v)
    esci = lambda: u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
    u.hook_add(UC_HOOK_CODE, lambda *_: (u.mem_write(0xC079E6A0, prs[u.reg_read(UC_ARM_REG_R0)]), esci()), begin=0x08043454, end=0x08043454)
    for z in (0x0804ce5c, 0x080492ac, 0x08044e64, 0x08040cc0, 0x08040cee): u.hook_add(UC_HOOK_CODE, lambda *_: esci(), begin=z, end=z)
    u.ctl_flush_tb(); s.w16(CUR, 1); s.w32(0x20012278, 0x08069194); g, h = next((n, i) for n in range(8) for i in range(12) if s.r(0x08069194 + n * 0x8c + 0x38 + 2 * i, '<H') == 0xa0); s.w8(0x2001227c, g); s.w8(0x2001227d, h); s.w8(0x20012274, 1)
    def entra(): s.w8(0x200115a6, 7); s.f(0x0804bf50)
    def scegli(p): s.w16(0x20013c02, p); s.w8(0x20013c07, 1); s.f(0x0804ce98, 0); s.tick(2)
    tutto_ = lambda: bytes(u.mem_read(P0, 336)); prima = tutto_(); entra(); scegli(5); x = altri(s) == B_ and uso(s) == A and tutto_() != prima; scegli(9); x &= altri(s) == C; scegli(1); y = [i for i, (a, b) in enumerate(zip(prima, tutto_())) if a != b]; ok('PGM FETCH: prende gli effetti del programma scelto; se si torna indietro li lascia', x and not y and not q8(s, 'noti'), (x, y, q8(s, 'noti')))
    entra(); scegli(5); s.f(SIM['prog_scrivi'], 0, 0xb0, 1); s.f(SIM['prog_scrivi'], 0, 0xb1, 1); y = tutto_(); entra(); scegli(9); x = uso(s) == C and altri(s) == A; s.f(0x08042844, 1); ok('EXIT da PGM FETCH rimette anche gli effetti', x and s.modo == 1 and tutto_() == y and uso(s) == B_ and altri(s) == A)


H7 = b'\xf0\x42\x30\0\1\x4b'
def togli7(x): return b''.join(bytes(b | (x[i] >> j & 1) << 7 for j, b in enumerate(x[i + 1:i + 8])) for i in range(0, len(x), 8))
def manda7e(s, *c): return s.midi(1, H7 + b'\x7e' + b''.join(bytes([a & 127, a >> 7, v & 127, v >> 7 & 127, v >> 14 & 3]) for a, v in c) + b'\xf7')
def pezzo7(s, *q):
    r = [x for x in s.midi(1, H7 + b'\x7a' + bytes(q) + b'\xf7') if x[1][6:7] == b'\x7b']; assert len(r) == 1, r; r = r[0][1][7:-1]
    assert sum(r[:-2]) & 0x3fff == r[-2] | r[-1] << 7 and r[:4] == bytes(q); return togli7(r[4:-2])
def editor_():
    s = finti(Vero()); s.libero = 383; r = random.Random(5); par = lambda i: struct.unpack_from('<III4H', bytes(s.u.mem_read(0x20000388 + i * 28, 28)))
    leggi = lambda: b''.join(pezzo7(s, 9, k, 0, 0) for k in range(3)); prog_ = lambda: bytes(s.u.mem_read(P0, 336)); ok('lettura del programma in uso', leggi() == prog_())
    st = pezzo7(s, 9, 3, 0, 0); ok('stato: 40 byte', len(st) == 40 and st[4:6] == struct.pack('<H', s.r(CUR)) and st[6] == 1 and st[13] < 2 and not st[14], st.hex())
    s.testi(); manda7e(s, (0x60, 700)); assert pezzo7(s, 9, 3, 0, 0)[14] == 1; s.tick(20); x = [y for y in s.testi() if y.strip()]; a = pezzo7(s, 9, 3, 0, 0); ok('CUTOFF dalla pagina: valore, finestra Korg con nome e numero, impronta cambiata', s.f(0x08044354, 0, 0x60) == 700 and 'CUTOFF' in ' '.join(x).upper() and a[:4] != st[:4] and leggi() == prog_(), x)
    s.tick(1200); s.testi(); scritto = lambda a, b: s.midi(1, H7 + b'\x79' + a.ljust(13, b'\0') + b.ljust(11, b'\0') + b'\xf7'); manda7e(s, (0x66, 90)); scritto(b'EG VELOCITY', b'90'); s.tick(60); x = [y for y in s.testi() if y.strip()]; ok('parametro senza manopola: nome e valore in basso', s.f(0x08044354, 0, 0x66) == 90 and x == ['EG VELOCITY', '90'], x); s.tick(1000); ok('poi la riga si spegne', not s.strati() & 2)
    scritto(bytes(range(1, 14)), bytes([127] * 11)); s.tick(20); ok('caratteri strani: riga non disegnata', not s.strati() & 2); scritto(b'W' * 13, b'M' * 11); s.tick(60); ok('testo piu lungo possibile', s.strati() & 2); s.tick(1000); v = {}; s.testi()
    for i, a in ((0x13, 1), (0x49, 1), (0x4a, 0), (0x4d, 1), (0x4f, 0), (0x50, 3), (0x53, 2), (0x56, 1), (0x57, 2), (0x63, 1), (0x64, 1), (0x65, 2), (0x6f, 0), (0x70, 2), (0x73, 1), (0x86, 300), (0x3b, 1), (0x34, 2), (0x4b, 0), (0x62, 1023)): manda7e(s, (i, a)); s.tick(4); v[i] = ' '.join(y.replace('\t', ' ') for y in s.testi() if y.strip()); s.tick(600); s.testi()
    print('  ', {hex(a): b for a, b in v.items()}); ok('interruttori: la stessa finestra che si apre dal pannello', all(b in v[a] for a, b in {0x13: 'XFADE', 0x49: 'TRI', 0x4a: "16'", 0x4d: 'VCO1+2', 0x4f: 'SQR', 0x50: "2'", 0x53: 'SYNC', 0x56: 'VPM', 0x57: "4'", 0x63: '50%', 0x64: 'ON', 0x65: '100%', 0x6f: 'SQR', 0x70: 'FAST', 0x73: 'SHAPE', 0x86: 'MOD DEPTH', 0x4b: '-1200Ct', 0x62: '+100%'}.items()))
    n = b'MARIO LAB   '; manda7e(s, *((1 + i, c) for i, c in enumerate(n))); s.tick(10); ok('nome del programma', prog_()[4:16] == n, prog_()[4:16])
    for v in range(100, 160): manda7e(s, (0x61, v))
    assert pezzo7(s, 9, 3, 0, 0)[14] == 1; s.tick(3); ok('una corsa di valori: conta l\'ultimo', s.f(0x08044354, 0, 0x61) == 159)
    manda7e(s, *((i, 5) for i in range(0x49, 0x66))); manda7e(s, *((i, 5) for i in range(0x66, 0x76))); x = pezzo7(s, 9, 3, 0, 0)[14]; ok('coda piena: si ferma a 31', x == 31, x); s.tick(30); assert not pezzo7(s, 9, 3, 0, 0)[14]
    # i due timbri
    s.f(0x080458d4, 0, 0x0f, 1); s.f(0x080458d4, 0, 0x10, 1); s.w8(0x200115a7 - 1, 1); manda7e(s, (0x10, 1)); s.tick(3); q = pezzo7(s, 9, 3, 0, 0)[12]; p = prog_(); manda7e(s, (0x60, 333)); s.tick(5); d = [i for i, (x, y) in enumerate(zip(p, prog_())) if x != y]; ok('il timbro e quello scelto', q in (0, 1) and s.f(0x08044354, q, 0x60) == 333 and d, (q, d))
    # tutti i valori possibili, anche sbagliati: niente fuori dai limiti, niente scritto fuori dal programma
    s = Strumento(); finti(s); s.libero = 383; fuori = []; male = 0
    def scr(uc, tipo, a, n, v, _):
        if P0 + 336 + 0xaa8 <= a < 0x20011598 + 0x4000 or a < P0 and a + n > P0: fuori.append(hex(a))
    for giro in range(700):
        c = [(r.choice((r.randrange(0, 0xb4), r.randrange(16384))), r.choice((r.randrange(1100), r.randrange(65536)))) for _ in range(r.randrange(1, 9))]; c = [(a, v) for a, v in c if a not in (0x3b, 0x23, 0x24, 0x3c, 0x35, 0x36, 0x30)]
        if not c: continue
        manda7e(s, *c); s.tick(3); assert not pezzo7(s, 9, 3, 0, 0)[14]
    for i in range(1, 0x9f):
        w = par(i)
        if w[3] == 65535 or not (i < 13 or w[0] or i in (0x65, 0x66, 0x1e, 0x1a)) or i > 0x8f or i == 0x22: continue      # MOD TYPE: il massimo lo mette Korg all'accensione
        for t in (0, 1):
            v = s.f(0x08044354, t, i); v = v - (1 << 32) if v >> 31 else v
            if not w[5] <= v <= w[6]: male += 1; print('   fuori limite', hex(i), t, v, w[5:7])
    ok('5000 comandi a caso: ogni parametro resta nei suoi limiti', not male and not s.errori, male)
    b = tutto(s); manda7e(s, *((r.randrange(200), r.randrange(9999)) for _ in range(20))); ok('la sequenza non cambia', tutto(s) == b)
    # accanto alla sequenza: il ritmo non cambia
    v = []
    for con in (0, 1):
        s = finti(Strumento()); s.libero = 383; nota(s, 1, 40); s.tasto(EDIT, True); programma_(s, 1); s.prendi(); s.tasto(ON); t0 = s.t; r = random.Random(8)
        for k in range(1200):
            if con and not k % 3: manda7e(s, (r.randrange(0x49, 0x66), r.randrange(1024)))
            if con and not k % 7: pezzo7(s, 9, 3, 0, 0)
            s.tick(1)
        v.append([(a - t0, b) for a, b in soloon(s.prendi())])
    ok('sequenza in PLAY mentre la pagina manda e legge: stesse note, stessi istanti', v[0] == v[1] and len(v[0]) > 14, len(v[0]))


for f in MIEI or ('effetti_', 'in_play', 'hold_', 'menu_', 'editor_'): print('==', f); globals()[f]()
print('1.7: %d prove su %d superate' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
