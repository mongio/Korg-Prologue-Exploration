"""Misuratore di carico e MT sul logo, con il codice compilato e il firmware vero del pannello."""
import random, struct, sys; MIEI = sys.argv[1:]; sys.argv = sys.argv[:1]
from strumento_vero import *
F_ = R / 'tests/prova_sequenze.py'; exec(F_.read_text().split('\nfor f in ARG')[0].replace('__file__', repr(str(F_))))
DWT, VUOTO, AT = 0xE0001004, 0xC07F8000, 0x080091F2
REG = [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11] + [UC_ARM_REG_D0 + i for i in range(16)]

class Audio:
    """fa girare il raccordo dell'attesa con durate decise da noi"""
    def __init__(a, s):
        a.s = s; a.c = 0xffff0000; a.libera = 0; u = s.u
        u.hook_add(UC_HOOK_MEM_READ, lambda uc, *x: uc.mem_write(DWT, struct.pack('<I', a.c & 0xffffffff)), begin=DWT, end=DWT + 3)
        def attesa(uc, *x):
            a.c += a.pausa; a.libera += a.pausa // 2; uc.mem_write(VUOTO, struct.pack('<I', a.libera & 0xffffffff)); a.chiesto = uc.reg_read(UC_ARM_REG_R0); uc.reg_write(UC_ARM_REG_R0, 4); uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
        u.hook_add(UC_HOOK_CODE, attesa, begin=AT, end=AT); u.ctl_flush_tb(); a.pausa = 0
    def giro(a, lavoro, pausa):
        a.c += lavoro; a.pausa = pausa; r = a.s.f(SIM['i_audio'], 0x3f); assert r == 4 and a.chiesto == 0x3f

def leggi(s):
    b = bytes(s.u.mem_read(dove(s, 'car'), 120)); w = struct.unpack('<30I', b); return dict(blocchi=w[1], somma=w[2] | w[3] << 32, picco=w[4], oltre=w[5], libero=w[6] | w[7] << 32, tasti=w[8], fasce=list(w[9:]))
def dove(s, n): return ST + OFF[n]

def contatori():
    s = Strumento(); a = Audio(s); r = random.Random(5); u = s.u
    a.giro(0, 1000); v = []; lib = a.libera
    for i in range(45000):
        d = r.choice((800, 2500, r.randrange(20000, 230000), r.randrange(20000, 230000), 239999, 240000, 251234)) if i else 90000
        v.append(d); p = r.randrange(500, 90000); a.giro(d, p)
    k = leggi(s); g = [x for x in v if x >= 6000]; f = [0] * 21
    for x in g: f[min(20, x // 12000)] += 1
    ok('blocchi, somma, picco, oltre', (k['blocchi'], k['somma'], k['picco'], k['oltre']) == (len(g), sum(v), max(v), sum(x >= 240000 for x in v)), k); ok('fasce', k['fasce'] == f, k['fasce']); ok('la somma ha passato i 32 bit e il contatore ha fatto il giro', sum(v) > 1 << 32)
    ok('tempo libero', abs(k['libero'] - (a.libera - a.pausa // 2 - lib)) <= 1000, (k['libero'], a.libera - lib))
    for n, x in enumerate(REG): u.reg_write(x, 0x1234567 * (n + 3) & 0xffffffff)
    prima = [u.reg_read(x) for x in REG]; sp = u.reg_read(UC_ARM_REG_SP); a.giro(50000, 100); ok('registri interi e in virgola mobile intatti', prima == [u.reg_read(x) for x in REG])
    s.w8(dove(s, 'azzera'), 1); a.giro(200000, 100); k = leggi(s); ok('azzeramento', not any(k['fasce']) and not k['blocchi'] and not s.r(dove(s, 'azzera'), '<B')); a.giro(60000, 100); ok('e riparte', leggi(s)['blocchi'] == 1 and leggi(s)['picco'] == 60000)
    x = Strumento(); x.w8(0x20000088, 0); b = Audio(x); p = bytes(x.u.mem_read(ST, 20000)); b.giro(50000, 100); b.giro(50000, 100); ok('prima dell\'accensione non scrive niente', bytes(x.u.mem_read(ST, 20000)) == p)
    s = Strumento(); s.w8(dove(s, 'azzera'), 0); s.tick(50); m = leggi(s)['tasti']; ok('attesa di tasti e sequenza: un giro ogni %d us' % m, 1700 <= m <= 1800); s.tick(1, 9000); s.tick(2); ok('un ritardo si vede', leggi(s)['tasti'] >= 9000, leggi(s)['tasti'])

def compito_vuoto():
    s = Strumento(); u = s.u; r = random.Random(3); st = dict(c=0, libero=0, n=0, scritte=set()); st['prob'] = 0
    def tempo(uc, *x):
        k = r.randrange(15, 40)
        if r.random() < st['prob']: st['c'] += r.randrange(400, 300000)
        else: st['libero'] += k * (st['n'] > 0); st['c'] += k
        st['n'] += 1; uc.mem_write(DWT, struct.pack('<I', st['c'] & 0xffffffff))
    u.hook_add(UC_HOOK_MEM_READ, tempo, begin=DWT, end=DWT + 3); u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, acc, ad, *x: st['scritte'].add(ad)); u.ctl_flush_tb()
    def gira(n, stato):
        st.update(c=0, libero=0, n=0); st['scritte'].clear(); s.w8(0x20000088, stato); st['scritte'].clear(); s.w32(VUOTO, 0xAAAAAAAA); st['scritte'].clear()
        sp = 0x2003f000; u.reg_write(UC_ARM_REG_SP, sp); u.emu_start(SIM['vuoto'] | 1, 0, count=n); return u.reg_read(UC_ARM_REG_SP) == sp
    ok('la tabella Korg porta qui', struct.unpack('<I', LAB[0x100 + 0x57f18:][:4])[0] == SIM['vuoto'] | 1)
    ok('pila mai usata', gira(200000, 3)); e = st['libero'] - s.r(VUOTO); ok('tutto libero: misura giusta, scritture solo nella sua cella', st['scritte'] == {VUOTO} and 0 <= e < 256 * 45, (st['scritte'], e))
    st['prob'] = .05; gira(400000, 3); e = st['libero'] - s.r(VUOTO); ok('con interruzioni il tempo degli altri non conta', 0 <= e < 256 * 45, e); gira(100000, 0); ok('prima dell\'accensione non scrive', not st['scritte'])

def logo():
    MT = {(x, y) for x in range(99, 119) for y in range(31, 45)}
    def avvia(img, stato=0, annullato=0, guasto=0, pieno=0):
        s = Vero(img); s.p = Pannello(BLOB); s.com = []; P = s.p; s.w8(0x20000088, stato); s.w8(0x2000008a, annullato); s.pieno = 0; o = []; foto = lambda: (P.gira(40), o.append(bytes(P.oled)))
        P.manda(bytes.fromhex('85040400')); s.f(0x08049b4c, 0); foto()
        if guasto: s.f(SIM['i_errore'] if img is LAB else 0x08048d16); foto(); return o, s
        s.pieno = pieno; s.f(SIM['mt_togli']) if pieno else 0; s.pieno = 0; s.f(SIM['i_prima'] if img is LAB and not pieno else 0x0804aeb0); foto(); s.w8(0x20000088, 3); s.w8(0x200115a6, 1); s.w8(dove(s, 'mt'), 1) if img is LAB else None
        s.tick(5); s.f(0x08040a2c); foto(); return o, s
    d = lambda a, b: {(x, y) for y in range(64) for x in range(128) if (a[(y >> 3) * 128 + x] ^ b[(y >> 3) * 128 + x]) >> (y & 7) & 1}
    k, _ = avvia(KORG); l, s = avvia(LAB); x = d(k[0], l[0]); ok('MT accanto al logo: %d punti, nessuno del logo cancellato' % len(x), len(x) == 102 and x <= MT and not any(k[0][(y >> 3) * 128 + a] >> (y & 7) & 1 for a, y in x)); s.p.oled[:] = l[0]; s.p.png(str(R / 'build/logo_mt.png'), 5)
    ok('il logo Korg c\'e davvero', sum(bin(b).count('1') for b in k[0]) > 1200); ok('prima pagina: MT sparita, schermo identico', k[1] == l[1] and k[2] == l[2], (len(d(k[1], l[1])), len(d(k[2], l[2])))); ok('nessuno strato acceso', not s.strati() & 2 and not s.r(dove(s, 'mt'), '<B'))
    l, s = avvia(LAB, pieno=1); ok('coda piena alla prima pagina: la toglie il giro dopo', not s.strati() & 2 and k[2] == l[2], len(d(k[2], l[2])))
    for n, a in (('menu di servizio', dict(stato=2)), ('avvio interrotto', dict(annullato=1)), ('aggiornamento schede', dict(stato=4))): l, s = avvia(LAB, **a); ok(n + ': niente MT', l[0] == k[0])
    a, _ = avvia(KORG, guasto=1); b, _ = avvia(LAB, guasto=1); ok('pagina di errore: identica a Korg', a[1] == b[1])

for f in MIEI or ('contatori', 'compito_vuoto', 'logo'): print('==', f); globals()[f]()
print('CARICO E LOGO: %d prove su %d superate' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
