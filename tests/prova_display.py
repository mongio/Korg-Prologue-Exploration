"""Riga di stato sul display, tasti WRITE ed EXIT veri, ritorno in SEQ dopo il salvataggio."""
import re, sys; MIEI = sys.argv[1:]; sys.argv = sys.argv[:1]
from strumento_vero import *
F_ = R / 'tests/prova_sequenze.py'; exec(F_.read_text().split('\nfor f in ARG')[0].replace('__file__', repr(str(F_))))      # solo le funzioni, senza ripetere quelle prove
OCC, FATTO = 0x200114a2, 0x200115bc + 0x18
def nuovo(**k):
    s = Vero(**k); s.tasto(EDIT, True); s.tasto(EDIT)
    for i in range(16): s.giu(48 + i); s.tick(30); s.su(48 + i); s.tick(42)
    s.tasto(EDIT); s.tick(700); s.testi(); s.prendi(); return s
def riga(s): return bytes(s.u.mem_read(dove(s, 'riga_a'), 14)).split(b'\0')[0].decode(), bytes(s.u.mem_read(dove(s, 'riga_b'), 12)).split(b'\0')[0].decode()

def stati_tasti():
    for img, n in ((KORG, 'firmware Korg'), (LAB, 'Prologue Lab, fuori da SEQ')):
        s = Vero(img); s.tasto(WRITE); a = s.modo, s.testi(); s.tasto(EXIT); b = s.modo, s.testi()
        ok(n + ': WRITE apre la scrittura, EXIT la annulla', a[0] == 10 and 'PROGRAM WRITE' in a[1] and 'Where to write?' in a[1] and b[0] == 1 and 'Canceled' in b[1], (a, b))
    s = nuovo(); s.tasto(EXIT); ok('EXIT in SEQ: esce, continua', not g8(s, 'seq') and g8(s, 'play') and 'SEQ Playing' in s.testi() and s.modo == 1)
    s.tasto(EDIT, True); ok('si rientra e suona ancora', g8(s, 'seq') and g8(s, 'play'))
    s = nuovo(); s.premi(SHIFT); s.tasto(EXIT); s.suono(); ok('SHIFT + EXIT (accordatura): la sequenza si ferma', not g8(s, 'play')); s.lascia(SHIFT)

def scrittura():
    A, B = nuovo(), nuovo()
    B.tasto(WRITE); ok('WRITE da SEQ apre la scrittura', B.modo == 10 and 'PROGRAM WRITE' in B.testi() and g8(B, 'play'))
    A.tick(200); B.tick(200); ok('in WRITE la riga di stato non si vede', not B.strati() & 2); a = tutto(A)
    B.tasto(EXIT); A.tick(300); B.tick(300); ok('EXIT: di nuovo in SEQ, sequenza mai interrotta', B.modo == 1 and g8(B, 'seq') and g8(B, 'play') and A.prendi() == B.prendi() and tutto(B) == a)
    ok('LED di PLAY acceso', all((x.r(0x20012118) >> 0x13 & 1) == 1 for x in (A, B)), hex(B.r(0x20012118)))
    B.tasto(WRITE); B.tick(5); B.tasto(WRITE); B.testi(); B.w8(FATTO, 0); B.f(SIM['scrivi'], 0, 8); B.w8(FATTO, 0); B.w8(OCC, 0); B.f(0x08042844, 1); B.tick(60)
    ok('salvataggio: SEQ Saved e di nuovo in SEQ', 'SEQ Saved' in B.testi() and g8(B, 'seq') and g8(B, 'play') and not g8(B, 'sporca'))
    s = nuovo(); s.tasto(EDIT); s.tasto(WRITE); s.tick(5); s.tasto(EXIT); s.tick(5); ok('WRITE spegne la registrazione', not g8(s, 'rec') and g8(s, 'play') and g8(s, 'seq'))
    s = nuovo(); s.tasto(WRITE); s.w8(0x200115a6, 8); s.tick(3); s.w8(0x200115a6, 1); s.tick(400); ok('da un altro menu non si rientra da soli', not g8(s, 'seq'))
    s = nuovo(); s.tasto(EXIT); s.tasto(WRITE); s.tick(5); s.tasto(EXIT); s.tick(400); ok('WRITE fuori da SEQ: si resta fuori', not g8(s, 'seq') and g8(s, 'play'))

def avviso():
    s = nuovo(); a = tutto(s); s.f(SIM['scegli'], 1); s.tick(3); t = s.testi(); ok('SEQ Unsaved con le istruzioni', 'SEQ Unsaved' in t and 'WRITE SAVE' in t and 'EXIT LOSE' in t, t)
    s.tasto(WRITE); ok('WRITE porta a salvare, mai a scartare', s.modo == 10 and 'Discard?' not in s.testi() and tutto(s) == a); s.tasto(WRITE); s.tick(5); ok('seconda pressione: sequenza intatta', tutto(s) == a and 'Discarded' not in s.testi())
    s = nuovo(); a = tutto(s); s.f(SIM['scegli'], 1); s.tasto(EXIT); s.tick(60); t = s.testi(); ok('EXIT chiede conferma', 'Discard?' in t and 'EXIT AGAIN' in t and tutto(s) == a, t)
    s.tick(3000); ok('passati 5 secondi torna lo stato', riga(s)[0].startswith('PLAY'), riga(s)); s.f(SIM['scegli'], 1); s.tasto(EXIT); s.tick(3); s.tasto(EXIT); s.tick(5); ok('EXIT due volte: scartata', vergine(s) and 'Discarded' in s.testi())
    s = nuovo(); s.tasto(EXIT); s.f(SIM['scegli'], 1); s.tick(50); ok('avviso anche fuori da SEQ', s.strati() & 2); s.tick(3200); ok('poi sparisce', not s.strati() & 2)

def stati():
    s = Vero(); ok('fuori da SEQ nessuna riga', not s.strati()); s.tasto(EDIT, True); s.tick(60); ok('ferma', riga(s) == ('STOP 1/16', '120.0'), riga(s))
    s.tasto(EDIT); s.tick(60); ok('pronta', riga(s)[0] == 'READY 1/16'); s.tasto(EDIT); s.tick(60); ok('a passi', riga(s)[0] == 'STEP 1/16'); s.giu(60); s.su(60); s.tick(60); ok('a passi: avanza', riga(s)[0] == 'STEP 2/16')
    s.tasto(EDIT); s.tasto(ON); s.tick(72 * 3 + 50); ok('in marcia', riga(s)[0] in ('PLAY 3/16', 'PLAY 4/16'), riga(s)); s.tasto(EDIT); s.tick(60); ok('in registrazione', riga(s)[0].startswith('REC '), riga(s))
    p8(s, 'lun', 64); s.tick(60); ok('lunghezza', riga(s)[0].endswith('/64'))
    s.f(0x08044534, 0x17, 0, 1385, 1, 0); s.tick(60); ok('tempo', riga(s)[1] == '138.5', riga(s))
    s.w8(0x20006f11, 2); s.tick(60); ok('clock MIDI', riga(s)[1] == 'MIDI', riga(s)); s.w8(0x20006f11, 0); s.w8(0x20006f10, 2); s.tick(60); ok('SYNC', riga(s)[1] == 'SYNC', riga(s)); s.w8(0x20006f10, 0); s.tick(60)
    ok('ultimo passo mostrato', max(int(re.search(r' (\d+)/', x)[1]) for x in [riga(s)[0] for _ in range(70) if not s.tick(72)]) == 64)
    p8(s, 'ris', 0); s.f(0x08044534, 0x17, 0, 3000, 1, 0); s.com.clear(); t = s.t; s.tick(576); mie = [b for _, b in s.com if b[0] == 0x85 and b[2] in (0x0b, 8) and b[3] == 1]
    ok('al massimo 13 aggiornamenti al secondo (%d in un secondo, %d byte)' % (len(mie), sum(map(len, mie))), 5 < len(mie) <= 13 and sum(map(len, mie)) < 900)
    s.tasto(EDIT, True); s.tick(30); ok('uscita: riga spenta', not s.strati() & 2)

def finestre():
    s = nuovo(); buone = {1, 2, 6}; s.tick(800); u = s.u; st = 0x2003e800; u.mem_write(st, b'PROVA\0'); esiti = {}
    for tipo in range(1, 19):
        if tipo in (3, 14): continue                       # aprono pagine loro
        s.f(0x080479d4, tipo, st, st, 0); s.tick(2); stile = s.r(0x08068adc + tipo - 1, '<B'); v = s.strati()
        esiti[tipo] = v == (3 if stile in buone or stile == 7 else 2 if tipo == 15 else 1); s.tick(2600) if s.r(0x2001220c + 0xc) < 10000 else s.f(0x0804791c, 0); s.tick(60)
        if s.strati() != 2: esiti[tipo] = 'non torna', s.strati()
    ok('finestre Korg di ogni tipo: la riga cede il posto solo in basso e poi torna', all(x is True for x in esiti.values()), esiti)
    s.knob(CUTOFF, 2000); s.tick(2); s.knob(CUTOFF, 9000); s.tick(2); ok('un knob: si vede il parametro', s.strati() == 1); s.tick(800); ok('poi torna la riga', s.strati() == 2)
    s.pieno = 1; s.tick(200); s.pieno = 0; s.tick(60); a = riga(s)[0]; ok('coda piena: si riprende', s.strati() == 2 and int(a.split()[1].split('/')[0]) in (g8(s, 'passo') + 1, g8(s, 'passo') or 16), a)
    s.w8(0x200115a6, 8); s.tick(2); ok('nei menu la riga sparisce', not s.strati() & 2)
    s = nuovo(osc=2); s.tick(100); ok('con Oscilloscope spento nessun errore', g8(s, 'seq')); s.vedi()

def pixel():
    """riga disegnata davvero, solo nelle ultime 12 righe"""
    s = nuovo(); s.tick(700); s.onda(); s.p.gira(40); con = bytes(s.p.oled); s.f(0x080228dc, 0, 2); s.p.gira(40); senza_ = bytes(s.p.oled)
    ok('sopra la riga la forma d\'onda e intatta', con[:6 * 128] == senza_[:6 * 128] and con[6 * 128:] != senza_[6 * 128:] and all((x ^ y) & 15 == 0 for x, y in zip(con[6 * 128:7 * 128], senza_[6 * 128:7 * 128])))

for f in MIEI or ('stati_tasti', 'scrittura', 'avviso', 'stati', 'finestre', 'pixel'): print('==', f); globals()[f]()
print('DISPLAY E TASTI: %d prove su %d superate' % (sum(ESITI), len(ESITI))); sys.exit(not all(ESITI))
