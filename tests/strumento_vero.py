"""Strumento virtuale con tasti WRITE ed EXIT, menu e finestre Korg veri, collegato al firmware vero del pannello."""
import math, pathlib, sys, types
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'tools'), str(R / 'tests')]
from pannello import Pannello, firmware_pannello
BLOB = firmware_pannello()
def senza(testo, *tolti):
    for a, b in tolti: assert a in testo, a; testo = testo.replace(a, b)
    return testo
def modulo(nome, file, testo): m = types.ModuleType(nome); m.__file__ = str(file); sys.modules[nome] = m; exec(compile(testo, str(file), 'exec'), m.__dict__)
# gli stessi strumenti delle altre prove, ma con le funzioni Korg al posto dei finti
f = R / 'tools/prologue_virtuale.py'; modulo('prologue_virtuale', f, senza(f.read_text(), (', 0x08047da0: scritta', ''), ('0x0804791c, ', ''), (', 0x08042844', ''), ('0x0804d0a6, ', '')))
f = R / 'tests/strumento.py'; modulo('strumento', f, senza(f.read_text(), (', 0x080479d4: pop}', '}'), (' 0x0804293c,', ''), ('not in (ON, TYPE, RANGE, SHIFT)', 'not in (ON, TYPE, RANGE, SHIFT, WRITE, EXIT)'),
                                                          *((q + ', ', '') for q in ('0x08046ab0', '0x08046728', '0x0804670c', '0x080467d8', '0x0804731c', '0x08047298'))))
from strumento import *


class Vero(Strumento):
    def __init__(s, *a, osc=1, disp=2, **k):
        s.p = Pannello(BLOB); s.com = []; s.pieno = 0
        super().__init__(*a, **k); u = s.u; R_ = u.reg_read
        def manda(uc, ad, n, _):
            b = bytes(uc.mem_read(R_(UC_ARM_REG_R1), R_(UC_ARM_REG_R2) & 255)); ok = not s.pieno
            if ok: s.com.append((s.t, b)); s.p.manda(b)
            u.reg_write(UC_ARM_REG_R0, int(ok)); u.reg_write(UC_ARM_REG_PC, R_(UC_ARM_REG_LR) | 1)
        u.hook_add(UC_HOOK_CODE, manda, begin=0x080217c0, end=0x080217c0); u.ctl_flush_tb()
        s.p.manda(bytes.fromhex('85040401')); s.fase = 0; s.onda()
        s.f(0x08043ba8, 4, osc, 0); s.f(0x08043ba8, 0x14, disp, 0); s.w8(0x20013df0, 1)        # Oscilloscope, Parameter Disp, finestre permesse
    def onda(s, f=2):
        s.fase += .4; d = bytes(int(64 + 44 * math.sin(i * f * 2 * math.pi / 128 + s.fase) * math.cos(i * .02)) for i in range(128))
        for k in range(0, 128, 32): s.p.manda(bytes([0x85, 37, 3, k, 31]) + d[k:k + 32] + b'\0')
    def tick(s, n=1, us=1736):
        for _ in range(n):
            super().tick(1, us)
            if not s.elenco: s.f(0x08047da8)
    def vedi(s, nome=None):
        s.onda(); s.p.gira(40)
        if nome: s.p.png(nome, 3)
        return s.p.testo()
    def testi(s):
        """scritte mandate al display dall'ultima volta"""
        v = []
        for _, b in s.com:
            while len(b) > 3 and b[0] == 0x85 and b[1] > 3:
                m, b = b[:b[1]], b[b[1]:]
                if m[0] == 0x85 and m[2] == 0: v.append(m[8:].split(b'\0')[0].decode('latin1'))
        s.com.clear(); return v
    modo = property(lambda s: s.r(0x200115a6, '<B'))
    def strati(s): return s.p.u.mem_read(0x20001705, 1)[0]             # strati accesi nel pannello: 1 finestre, 2 riga di stato
