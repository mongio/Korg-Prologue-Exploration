"""Scrive installer/parametri.json: posizione, limiti, nome e testi dei parametri mostrati dall'editor della pagina.

I testi dei valori sono quelli che il prologue mostra sul display, letti facendo girare le sue funzioni nell'emulatore
(tests/strumento_vero.py). Serve solo quando cambia l'elenco dei parametri."""
import json, pathlib, struct, sys
from itertools import groupby
R = pathlib.Path(__file__).resolve().parent.parent; sys.argv = sys.argv[:1] + ['nessuna']; sys.path.insert(0, str(R / 'tests'))
_n = {'__file__': str(R / 'tests/prova_1_7.py')}; exec((R / 'tests/prova_1_7.py').read_text().split('\nfor f in MIEI')[0], _n)
finti, Vero, EDIT = (_n[k] for k in ('finti', 'Vero', 'EDIT'))
s = finti(Vero()); s.libero = 383; s.menu = 1; s.w32(0x20012278, 0x08068d34); s.w8(0x2001227e, 8); par = lambda i: struct.unpack_from('<III4H4H', bytes(s.u.mem_read(0x20000388 + i * 28, 28)))
def z(a): return bytes(s.u.mem_read(a, 24)).split(b'\0')[0].decode('latin1') if 0x08050000 < a < 0x08080000 else ''
def scritte(): return [x for x in s.testi() if x.strip()]
def metti(i, v): s.f(0x080458d4, 0, i, v)

# ---- parametri: posizione nel programma, byte, minimo, massimo, valore iniziale, nome
P = {}
for i in range(0x0d, 0x90):
    w = par(i)
    if w[3] != 65535: P[i] = [w[3], 1 + (w[6] > 255), w[5], w[6], w[7], z(w[2]) or z(w[1])]

# ---- menu PROGRAM EDIT: pagine, voci, testi
menu, testi = [], {}; s.tasto(EDIT); s.tasto(0); s.tick(9)
def leggi_(g, i): s.testi(); s.w8(0x2001227c, g); s.w8(0x2001227d, i); s.f(0x0804bf50); s.f(0x08049908); s.tick(2); s.vedi(); return scritte()
for g in range(1, 6):
    a = 0x08068d34 + g * 0x8c; menu.append([z(s.r(a)), voci := []])
    for i in range(s.r(a + 4)):
        d = s.r(a + 0x38 + 2 * i, '<H'); nome = z(s.r(a + 8 + 4 * i)); w = par(d); voci.append(d); P[d][5] = nome
        t = []
        for v in range(w[5], w[6] + 1): metti(d, v); x = leggi_(g, i)[1:]; t.append(x[2 if d in (0x14, 0x15) else 1] + (' ' + x[-1] if x[-1] in ('Note', 'Cent', 'dB') else x[-1] if x[-1] == '%' else ''))
        if t != [str(v) for v in range(w[5], w[6] + 1)]: testi[d] = t
        metti(d, w[7])
assert menu[1][0] == 'TIMBRE'
testi[0x2a] = [t if v < 23 or v > 127 else '' for v, t in enumerate(testi[0x2a])]      # 23-127 non esistono

# ---- manopole
s.w8(0x200115a6, 1); tab = {}
def curva(nome, i, m, *prima):
    for a, b in prima: metti(a, b)
    t = []
    for v in range(1024): metti(i, v); s.testi(); s.f(0x08046ab0, i, v, m, 0); x = scritte(); t.append(x[0].split('\t')[1].strip().replace('HZ', ' Hz').replace('K Hz', ' kHz').replace('Ct', ' ct'))
    tab[nome] = t
curva('pitch', 0x4b, 7); curva('pitcheg', 0x4e, 11); curva('egint', 0x62, 19); curva('taglio', 0x5b, 13, (0x56, 0), (0x58, 0)); curva('banda', 0x5b, 13, (0x58, 2)); curva('frequenza', 0x5b, 13, (0x58, 3)); curva('percento', 0x5c, 13)
curva('vpm', 0x86, 13, (0x56, 1)); curva('rapporto', 0x87, 13)
for m in (0, 2, 3):
    metti(0x45, m); s.testi(); t = []
    for v in range(1024): metti(0x44, v); x = scritte(); x = ' '.join(x).replace('\t', ' ').split() if x else []; t.append(' '.join(x) if x else t[-1] if t else 'POLY')
    tab['vm%d' % m] = [x.replace('Detune ', '').replace('C', ' ct') if m == 2 else x for x in t]

# ---- tavole di nomi Korg
def nomi(a, n): return [z(s.r(a + 4 * i)) for i in range(n)]
fila = nomi(0x08068a30, 28); x = nomi(0x0806a020, 44); y = nomi(0x0806a0dc, 12)
otto, wave = fila[6:10], fila[19:22]
testi.update({0x49: wave, 0x4f: wave, 0x6f: wave, 0x4a: otto, 0x50: otto, 0x57: otto, 0x4d: fila[10:13], 0x53: fila[13:16], 0x63: fila[16:19], 0x65: fila[16:19], 0x70: fila[22:25], 0x73: fila[25:28], 0x64: ['OFF', 'ON'], 0x45: ['POLY', 'MONO', 'UNISON', 'CHORD'],
              0x56: y[9:12], 0x58: y[5:9], 0x59: x[28:44], 0x3b: ['OFF', 'ON'], 0x3c: ['OFF', 'ON'], 0x3d: ['OFF', 'ON'], 0x3e: nomi(0x08068898, 4), 0x39: ['Main+Sub', 'Main', 'Sub'], 0x3a: ['Main+Sub', 'Main', 'Sub']})
testi[0x3f] = nomi(_n['SIM'].get('nomi_tipi', 0), 16) if 'nomi_tipi' in _n['SIM'] else []
P[0x3f][3] = 15; testi[0x10] = ['Sub', 'Main+Sub', 'Main']; P[0x3e][5] = 'ARP RANGE'
json.dump({'par': P, 'menu': menu, 'testi': testi, 'curve': {k: [q for g, l in groupby(v) for q in (g, len(list(l)))] for k, v in tab.items()}},
          open(R / 'installer/parametri.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(P), 'parametri', (R / 'installer/parametri.json').stat().st_size, 'byte'); print({hex(k): v[:6] for k, v in testi.items()}); print({k: (v[0], v[512], v[-1]) for k, v in tab.items()}); print([(hex(k), v[5]) for k, v in P.items() if not v[5]])
