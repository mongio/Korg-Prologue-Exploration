"""Scheda Carico: pagina vera in Chrome <-> Prologue Lab emulato, con carichi decisi dalla prova."""
import struct
from prova_backup_comune import *
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
_n = {}; _f = R / 'tests/prova_sequenze.py'; exec(_f.read_text().split('\nfor f in ARG')[0].replace('__file__', repr(str(_f))), _n); CAR, AZZERA = (_n['ST'] + _n['OFF'][x] for x in ('car', 'azzera'))
K = leggi_korg(); LAB = costruisci(K, modifiche(K)); SIM = compila()[1]; PRG = 0x200115d8
class Carico(Vivo):
    """contatori scritti come farebbe il compito audio, un blocco ogni 1333 us di tempo vero"""
    lavoro, picco, liberi = 0, 0, .3
    def avvia(s): s.t0 = time.time(); s.fatti = 0; s.u.mem_write(CAR, bytes(120)); s.w32(CAR, s.ora & 0xffffffff)
    def conta(s):
        if s.r(AZZERA, '<B'): s.w8(AZZERA, 0); s.avvia()
        n = int((time.time() - s.t0) * 750 * s.veloce); us = n * 4000 // 3; s.w32(0x40000024, (s.r(CAR) + us) & 0xffffffff)
        f = [0] * 21; f[min(20, s.lavoro // 12000)] = max(n - 1, 0); f[min(20, s.picco // 12000)] += 1 if n else 0
        s.u.mem_write(CAR + 4, struct.pack('<IQIIQI21I', n, n * s.lavoro, s.picco, int(s.picco >= 240000), int(us * 180 * s.liberi), 2100, *f))
    veloce = 6
    def midi(s, *a, **k): s.conta(); return super().midi(*a, **k)
def prog(s, nome, mod=0, tipo=1, fx=0, sel=1, num=0, sub=0):
    b = bytearray(80); b[:4] = b'PROG'; b[4:16] = nome.encode().ljust(12, b'\0'); b[41] = tipo; b[71] = mod; b[62] = sel; b[72] = fx; b[67] = b[68] = num; b[17] = sub; s.u.mem_write(PRG, bytes(b))
async def main():
    A, _ = riempi(1, tolte=[], ogni=8); L = Carico(bytearray(A.ext), LAB, SIM); L.avvia()
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None); st = dict(dev=L); pg, er = await nuova(br, st); await pg.click('#tm'); T = lambda q: pg.text_content(q)
        prog(L, 'Pad Uno'); L.lavoro, L.picco = 36000, 60000; await pg.click('#ma'); await pg.wait_for_function("document.querySelector('#mn').textContent!=='–'", timeout=60000); await pg.wait_for_timeout(1500)
        v = [await T('#' + i) for i in ('mp', 'mn', 'me', 'mk', 'mf', 'mt')]; ok(' | '.join(v), v[0] == 'Pad Uno · effetti spenti' and v[1] == '15,0%' and v[2] == '15,0%' and v[3] == '25,0%' and v[4] == '30,0%' and v[5] == '2,1 ms'); ok('le altre schede sono ferme', await pg.is_disabled('#tb'))
        prog(L, 'Layer', mod=1, tipo=2, fx=1, sel=2, num=3, sub=1); L.lavoro, L.picco = 120000, 245000; await pg.wait_for_function("document.querySelector('#mp').textContent.startsWith('Layer')"); await pg.wait_for_timeout(2500)
        t = await T('#mr'); ok('la prova di prima e nell\'elenco', t.startswith('Pad Uno · effetti spenti\n   durata ') and 'media 15,0% · peggiore 25,0%' in t and 'oltre 0' in t, ) or print(t)
        await pg.click('#ma'); await pg.wait_for_function("!busy"); t = await T('#mr'); print(t); ok('ferma: seconda prova', 'Layer · MOD Ensemble STEREO + REVERB 4 · Main + Sub' in t and 'media 50,0%' in t and '99,9% sotto 55%' in t and 'oltre 1' in t); ok('schede di nuovo attive', not await pg.is_disabled('#tb'))
        await pg.click('#ma'); await pg.wait_for_function("document.querySelector('#mm').textContent.startsWith('Misura in corso')"); prog(L, 'Corto'); await pg.wait_for_timeout(300); await pg.click('#ma'); await pg.wait_for_function("!busy"); ok('prove brevi scartate', 'Corto' not in await T('#mr'))
        await pg.click('#mv'); ok('svuota', await T('#mr') == ''); await pg.click('#mc'); ok('niente da copiare: lo dice', 'nessuna prova' in await T('#mm'))
        await pg.click('#len'); ok('inglese', await T('#ma') == 'Start measuring' and await T('#tm') == 'Load'); await pg.click('#li')
        st['dev'] = A; await pg.click('#ma'); await pg.wait_for_function("!busy", timeout=60000); ok('firmware Korg: ' + await T('#mm'), 'Serve Prologue MT Lab 1.7' in await T('#mm')); ok('nessun errore nella pagina', not er) or print(er)
        await pg.screenshot(path=str(OUT / 'carico.png')); await br.close()
asyncio.run(main())
