"""Prologue virtuale con il firmware modificato: tasti, knob, tastiera e clock passano dal codice Korg."""
import sys, pathlib; R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'tools'))
from unicorn import *; from unicorn.arm_const import *
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
from prologue_virtuale import Prologue
KORG = leggi_korg(); LAB = costruisci(KORG, modifiche(KORG)); SIM = compila()[1]
ON, TYPE, RANGE, TEMPO, SHIFT, EDIT, WRITE, EXIT = 0x10, 0x11, 0x12, 0x13, 0x0B, 0x08, 0x0A, 0x09
CUTOFF, RESO = 0x11, 0x12


class Strumento(Prologue):
    def __init__(s, img=LAB, vero=False, ext=None, elenco=False):      # elenco: la pagina SHIFT COMMANDS si apre davvero
        super().__init__(immagine=img, ext=ext); s.lab = img is LAB; s.menu = 0      # menu: tutti i tasti arrivano ai menu Korg
        s.voci = []; s.motore = []; s.scritte_popup = []; s.t = 0; s.led = {}
        u = s.u; R_ = u.reg_read
        def ret(v=0): u.reg_write(UC_ARM_REG_R0, v & 0xffffffff); u.reg_write(UC_ARM_REG_PC, R_(UC_ARM_REG_LR) | 1)
        a = lambda: [R_(q) for q in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        def on(*_): x = a(); s.voci.append((s.t, 'on') + tuple(x)); vero or ret(0)
        def off(*_): x = a(); s.voci.append((s.t, 'off') + tuple(x[:3])); vero or ret(0)
        def pop(*_): s.scritte_popup.append(bytes(u.mem_read(R_(UC_ARM_REG_R1), 24)).split(b'\0')[0].decode('latin1')); ret(0)
        def mot(uc, ad, n, _): x = a(); s.motore.append((s.t, ad, x[0], x[2])); ret(0)
        def tutte(*_): x = a(); s.voci.append((s.t, 'tutte', x[0], x[0], -1)); vero or ret(0)
        H = {0x0801c388: tutte, 0x0801b21c: on, 0x0801b7c0: off, 0x080479d4: pop}
        # menu, ordinamento programmi e scrittura Korg: fuori da questa prova, serve solo sapere che il tasto ci arriva
        def tasti(*_):
            if R_(UC_ARM_REG_R1) not in (ON, TYPE, RANGE, SHIFT) and not s.menu: ret(0)
        H[0x08040e34] = tasti
        for z in (0x0801cce8, 0x08040a2c, 0x0801956e, 0x0804293c, 0x08046ab0, 0x080495dc, 0x0804e6a8, 0x0800ffe4, 0x08040e18, 0x08041ca6, 0x08043718, 0x0804e65e, 0x080157dc, 0x0804ad42,
                  0x080421a0, 0x08046728, 0x0804670c, 0x080467d8, 0x0804731c, 0x08047298, 0x08024b7c, 0x080248fc, 0x0800918e, 0x0804b548): H[z] = lambda *_: ret(0)
        H[0x08040fbc] = lambda *_: s.menu or ret(0)
        if elenco:
            del H[0x0804293c]; s.pagine = []
            def pag(*_): m = 12 if R_(UC_ARM_REG_LR) & ~1 == 0x08047e82 else 1; s.pagine.append(m); s.w8(0x200115a6, m); ret(0)
            H[0x08042844] = pag; H[0x08048644] = lambda *_: ret(0)
        s.elenco = elenco
        for z, g in H.items(): u.hook_add(UC_HOOK_CODE, g, begin=z, end=z)
        s.w8(0x20000088, 3); s.w8(0x200115a6, 1); s.w8(0x20009000 + 0x790, 0); s.w8(0x20009000 + 0x791, 0)
        s.w8(0x20007064 + 0x10, 1); s.w8(0x20007064 + 0x11, 8); s.f(0x0801acb0, 0)
        s.f(0x08044b90)                                                     # programma iniziale Korg
        u.mem_write(0x20011740, bytes(u.mem_read(0x200115d8, 0x150)))       # copia salvata, per il confronto dei knob
        s.w16(0x20007100 + 0xac, 72); s.w16(0x20007100 + 0xae, 72); s.w8(0x20007100 + 0xaa, 50)
        s.f(0x0801ad90, 0, 0, 3)                                            # arpeggio su entrambi i timbri, come da programma
        s.ora = 1000000; s.w32(0x40000024, s.ora)
        if s.lab:
            s.f(SIM['i_avvio'], 3)
            for _ in range(4): s.f(SIM['i_grafica']); s.f(SIM['i_suono'])     # apre l'archivio e carica la sequenza del programma
            s.voci.clear(); s.scritte_popup.clear()

    def pannello(s, tipo, *b): s.u.mem_write(0x2003f800, bytes((tipo,) + b)); s.f(0x08022d88, 0x2003f800, 0, 0, tipo)
    def premi(s, c): s.pannello(0, c, 1)
    def lascia(s, c): s.pannello(0, c, 0)
    def tasto(s, c, shift=False):
        if shift: s.premi(SHIFT)
        s.premi(c); s.lascia(c)
        if shift: s.lascia(SHIFT)
    def rotella(s, n): s.pannello(1, 0, n & 0x7f)
    def knob(s, k, v): s.pannello(2, k, v >> 7, v & 127)
    def giu(s, n, v=100): s.f(SIM['tasto_on'] if s.lab else 0x080197ec, n, v); s.suono()
    def su(s, n): s.f(SIM['tasto_off'] if s.lab else 0x080197fa, n); s.suono()
    def suono(s):
        s.f(0x08019be4)
        if s.lab: s.f(SIM['i_suono'])
    def tick(s, n=1, us=1736):
        for _ in range(n):
            s.t += 1; s.ora += us; s.w32(0x40000024, s.ora); s.suono(); s.f(0x0801abf4)
            if s.elenco: s.f(0x08047da8)
            if s.lab: s.f(SIM['i_grafica'])
    def prendi(s): v, s.voci = s.voci, []; return v
    def popup_(s): v, s.scritte_popup = s.scritte_popup, []; return v
