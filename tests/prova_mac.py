"""Esegue il vero programma per Mac (Mach-O x86_64) dentro Linux, con CoreMIDI finto collegato al prologue virtuale.
Il CoreMIDI finto aggiunge F7 dopo 512 pacchetti e poi in punti variabili, come nel registro di Mario."""
import ctypes as C, lief, mmap, os, random, subprocess, sys, time, queue, threading
from prova_backup_comune import *
subprocess.run(['bash', str(R / 'mac/costruisci.sh')], check=True, stdout=subprocess.DEVNULL)
scenario = sys.argv[1] if len(sys.argv) > 1 else 'normale'; USCITA = str(OUT / ('mac_%s.syx' % scenario))
if os.path.exists(USCITA): os.remove(USCITA)
A, ua = riempi(1, tolte={(2, 3), (4, 15)}); st = {'dev': A}; e0 = bytes(A.ext); rn = random.Random(5); MIO = {'cb': None, 'n': 0, 'richieste': []}
libc = C.CDLL(None); tieni = []; stringhe = {}; coda = queue.Queue()
def cf(t): b = C.create_string_buffer(t); tieni.append(b); stringhe[C.addressof(b)] = t; return C.addressof(b)
def pezzi(m):
    """messaggio -> pacchetti CoreMIDI, con F7 in piu nei messaggi lunghi"""
    if len(m) > 1536 and m[6] == 0x4a:
        o = bytearray(m[:1536]); i = 1536
        while i < len(m): o.append(0xf7); k = rn.randrange(500, 900); o += m[i:i + k]; i += k
        m = bytes(o)
    if len(m) > 40: j = rn.randrange(5, len(m)); m = m[:j] + b'\xf8' + m[j:]            # clock MIDI in mezzo
    MIO['n'] += 1
    if scenario == 'guasti' and MIO['n'] % 11 == 0 and len(m) > 40: j = rn.randrange(20, len(m) - 5); m = m[:j] + (b'' if MIO['n'] % 2 else b'\x90\x3c\x40') + m[j + 1:]
    p = []; i = 0
    while i < len(m): k = rn.choice((3, 48, 48, 96, 256, 700)); p.append(m[i:i + k]); i += k
    return p
def consegna():
    while True:
        p = coda.get()
        # uno, due o tre pacchetti per lista, impacchettati senza allineamento come su Intel
        while p:
            g, p = p[:rn.randrange(1, 4)], p[rn.randrange(0, 1):] if False else p
            p = p[len(g):]; b = len(g).to_bytes(4, 'little') + b''.join((0).to_bytes(8, 'little') + len(x).to_bytes(2, 'little') + x for x in g)
            q = C.create_string_buffer(b, len(b)); MIO['cb'](C.addressof(q), None, None)
threading.Thread(target=consegna, daemon=True).start()
def clock():
    """il prologue manda sempre il clock MIDI, anche da fermo; nello scenario guasti anche knob mossi"""
    while True:
        time.sleep(.02)
        if MIO['cb'] and coda.empty(): coda.put([b'\xf8']); 
        if MIO['cb'] and scenario == 'guasti' and rn.random() < .02: coda.put([b'\xb0\x4a\x11'])
threading.Thread(target=clock, daemon=True).start()
P, I, L, V = C.c_void_p, C.c_uint32, C.c_ulong, C.POINTER(C.c_uint32)
CB = C.CFUNCTYPE(None, P, P, P)
def porta_in(cl, nome, f, rc, out): MIO['cb'] = CB(f); out[0] = 7; return 0
def manda(porta, dest, l):
    b = C.string_at(l, 14); n = int.from_bytes(b[12:14], 'little'); m = C.string_at(l + 14, n); assert int.from_bytes(b[:4], 'little') == 1; MIO['richieste'].append(m)
    if dest == 21 and scenario != 'assente':
        for c, r in A.midi(1, m):
            if c == 1: coda.put(pezzi(r))
    return 0
def stringa(o, prop, out):
    assert stringhe.get(prop) == b'displayName'; out[0] = cf({10: 'IAC Driver Bus 1', 11: 'prologue MIDI IN', 12: 'prologue KBD/KNOB', 20: 'prologue MIDI OUT', 21: 'prologue SOUND'}[o].encode()); return 0
def cstr(s, b, n, e): t = stringhe[s] + b'\0'; C.memmove(b, t, len(t)); return 1
F = {'_MIDIClientCreate': (C.c_int, [P, P, P, V], lambda a, b, c, o: o.__setitem__(0, 5) or 0), '_MIDIInputPortCreate': (C.c_int, [I, P, P, P, V], porta_in), '_MIDIOutputPortCreate': (C.c_int, [I, P, V], lambda a, b, o: o.__setitem__(0, 8) or 0),
     '_MIDIPortConnectSource': (C.c_int, [I, I, P], lambda a, s, c: MIO.setdefault('fonti', []).append(s) or 0), '_MIDISend': (C.c_int, [I, I, P], manda), '_MIDIGetNumberOfSources': (L, [], lambda: 3), '_MIDIGetNumberOfDestinations': (L, [], lambda: 2 if scenario != 'assente' else 0),
     '_MIDIGetSource': (I, [L], lambda i: 10 + i), '_MIDIGetDestination': (I, [L], lambda i: 20 + i), '_MIDIObjectGetStringProperty': (C.c_int, [I, P, C.POINTER(P)], stringa), '_CFStringCreateWithCString': (P, [P, C.c_char_p, I], lambda a, s, e: cf(s)), '_CFStringGetCString': (C.c_ubyte, [P, P, C.c_long, I], cstr)}
b = lief.MachO.parse(str(OUT / 'mac/leggi_unita')).at(0); segs = [s for s in b.segments if s.name != '__PAGEZERO']
libc.mmap.restype = P; libc.mmap.argtypes = [P, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_long]
base = segs[0].virtual_address; fine = segs[-1].virtual_address + segs[-1].virtual_size
assert libc.mmap(base, fine - base + 4095 & ~4095, 7, 0x32, -1, 0) == base
for s in segs: C.memmove(s.virtual_address, bytes(s.content), len(s.content))
for x in b.bindings:
    n = x.symbol.name
    if n in F: r, a, f = F[n]; g = C.CFUNCTYPE(r, *a)(f); tieni.append(g); v = C.cast(g, P).value
    elif n == 'dyld_stub_binder': v = 0
    else: v = C.cast(getattr(libc, n[1:]), P).value
    C.memmove(x.address, C.byref(C.c_uint64(v)), 8)
av = (C.c_char_p * 3)(b'leggi', USCITA.encode(), None); print('punto di ingresso', hex(b.entrypoint)); t = time.time()
r = C.CFUNCTYPE(C.c_int, C.c_int, P)(b.entrypoint)(2, C.addressof(av)); libc.fflush(None); print('uscita', r, '%.0f s' % (time.time() - t))
ok('solo richieste di lettura', all(m[6:7] in (b'\x1a',) or m == b'\xf0\x7e\x7f\x06\x01\xf7' for m in MIO['richieste']) and bytes(A.ext) == e0)
if scenario == 'assente': ok('prologue assente: nessun file', r == 1 and not os.path.exists(USCITA)); sys.exit()
d = open(USCITA, 'rb').read(); tr = {}
for m in d.split(b'\xf0')[1:]:
    assert m[-1] == 0xf7 and m.count(b'\xf7') == 1; q = m[9:-1]; o = bytearray()
    for i in range(0, len(q), 8): o += bytes(q[i + 1 + k] | (q[i] >> k & 1) << 7 for k in range(len(q[i + 1:i + 8])))
    assert int.from_bytes(o[:4], 'little') == len(o) - 8; tr[m[6], m[7]] = bytes(o[8:])
ok('%d unità identiche alla memoria del prologue' % len(tr), tr == ua and r == 0); ok('collegato solo KBD/KNOB', MIO['fonti'] == [12])
