"""Backup e ripristino: pagina vera in Chrome vero <-> funzioni SysEx originali Korg in emulazione."""
import asyncio, base64, json, os, pathlib, random, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'tools')); sys.path.insert(0, str(R / 'tests'))
from playwright.async_api import async_playwright
from prologue_virtuale import Prologue, programma, unita, MODULI
from bootloader_virtuale import Boot
from finto_midi import FAKE, MAC
H = lambda c=0: bytes([0xF0, 0x42, 0x30 | c, 0, 1, 0x4B]); OUT = R / 'build'
def pack(d):
    o = bytearray()
    for i in range(0, len(d), 7):
        g = d[i:i + 7]; o.append(sum((x >> 7) << k for k, x in enumerate(g))); o += bytes(x & 127 for x in g)
    return bytes(o)
def riempi(seme, tolte=(), ogni=1):
    """prologue con 500 programmi e unita di ogni tipo e misura"""
    p = Prologue(); rn = random.Random(seme)
    for i in range(500): assert p.midi(1, H() + bytes([0x4c, i & 127, i >> 7]) + pack(programma('S%d %03d' % (seme, i), seme * 1000 + i)) + b'\xf7', 1)[0][1][6] == 0x23
    p.passa(400); mx = {1: 0x1800, 2: 0x3000, 3: 0x3000, 4: 0x8000}; us = {}
    for m, (_, _, n) in MODULI.items():
        for k in range(0, n, ogni):
            if (m, k) in tolte: continue
            size = mx[m] - (0 if k in (0, n - 1) else rn.randrange(mx[m] - 200))
            if 1024 + size > {1: 0x1ff4, 2: 0x3ff0, 3: 0x3ff0, 4: 0x8ff0}[m]: size = {1: 0x1ff4, 2: 0x3ff0, 3: 0x3ff0, 4: 0x8ff0}[m] - 1024
            u = unita(m, 'M%d S%d' % (m, k + 1), size, seme * 100 + k); us[m, k] = u
            assert p.midi(1, H() + bytes([0x4a, m, k]) + pack(len(u).to_bytes(4, 'little') + b'\0' * 4 + u) + b'\xf7')[0][1][6] == 0x23
    p.scritte.clear(); p.cancellate.clear(); assert not p.errori
    return p, us
def programmi(p):
    b = p.r(0x200115be, '<H'); return [bytes(p.ext[(b + i // 12) * 4096 + i % 12 * 336:][:336]) for i in range(500)]
def unita_flash(p):
    r = {}
    for m, (a, passo, n) in MODULI.items():
        for k in range(n):
            x = p.ext[a + k * passo:]; z = int.from_bytes(x[:4], 'little')
            if 0 < z < passo: r[m, k] = bytes(x[8:8 + z])
    return r
def ultimo(p, t):
    i = max(i for i in range(0x160000, 0x162000, 16) if p.ext[i:i + 4] == t); return bytes(p.ext[i:i + 32])
async def nuova(br, st, **kw):
    c = await br.new_context(viewport=kw.get('vp', {'width': 900, 'height': 1100}), color_scheme=kw.get('cs', 'light'), accept_downloads=True); pg = await c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept())); st['file'] = []; st['t'] = time.time()
    async def dl(d): f = OUT / d.suggested_filename; await d.save_as(f); st['file'].append(f)
    pg.on('download', lambda d: asyncio.ensure_future(dl(d)))
    async def bm(cavo, m):
        m = bytes(m); st['n'] = st.get('n', 0) + 1; d = st['dev']
        if isinstance(d, Prologue): g = time.time(); d.passa(min(400, int((g - st['t']) * st.get('giri', 1000)))); st['t'] = g
        for k, v in list(st.get('trucchi', {}).items()):
            if k == st['n']:
                st['trucchi'].pop(k)
                if v == 'stacca': await pg.evaluate('__stacca()'); return []
                if v == 'muto': return []
                if v == 'occupato': return [[1, list(H() + b'\x24\xf7')]]
                r = [[c, bytearray(b)] for c, b in d.midi(cavo, m)]
                if v == 'bit': r[0][1][len(r[0][1]) // 2] ^= 1
                if v == 'perde': del r[0][1][len(r[0][1]) // 2]
                return [[c, list(b)] for c, b in r]
        disturbo = [[1, [0xB0, 74, 3]], [1, [0xF0, 0x7E, 0, 9, 1, 0xF7]]] if st['n'] % 97 == 0 else []
        return disturbo + [[c, list(b)] for c, b in d.midi(cavo, m)]
    await pg.expose_function('bootMidi', bm); await pg.add_init_script('window.__nomi=' + json.dumps(MAC) + ';' + FAKE)
    await pg.goto((OUT / 'Prologue-Lab-0.2.html').as_uri()); await pg.wait_for_function("document.querySelector('#m1').textContent.startsWith('File')", timeout=60000)
    return pg, errs
async def premi(pg, b, m, fine=600000):
    await pg.click('#' + b); await pg.wait_for_function('!busy', timeout=fine); await pg.wait_for_timeout(150); return await pg.text_content('#' + m)
async def confronta(pg, f):
    await pg.click('#tr'); await pg.set_input_files('#rf', str(f)); await pg.wait_for_function("/^(?!Controllo)./.test(document.querySelector('#mr1').textContent)"); a = await pg.text_content('#mr1')
    return a, (await premi(pg, 'cf', 'mr2') if a.startswith('File integro') else '')
def ok(n, c): print(('OK   ' if c else 'ERRORE ') + n, flush=True); assert c
async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        A, ua = riempi(1); pa = programmi(A); ea = bytes(A.ext)
        st = dict(dev=A, trucchi={60: 'bit', 90: 'perde', 130: 'muto', 170: 'occupato', 400: 'bit', 700: 'perde'}); pg, er = await nuova(br, st); t = time.time()
        await pg.screenshot(path=str(OUT / 'b_inizio.png'))
        r = await premi(pg, 'bk', 'mb'); print('  ', r[:110], '| %.0f s, %d messaggi' % (time.time() - t, st['n']))
        ok('backup creato, con disturbi e risposte guaste corrette da sole', r.startswith('Backup completo: 500 programmi e 48 unit') and not st['trucchi'])
        ok('durante il backup nessuna scrittura e nessuna cancellazione', A.ext == ea and not A.scritte and not A.cancellate)
        fa = st['file'][0]; J = json.loads(fa.read_text())['dati']; D = base64.b64decode
        ok('programmi nel file identici alla memoria', [D(x) for x in J['programmi']] == pa); ok('unita nel file identiche alla memoria', {(u['modulo'], u['posizione']): D(u['dati']) for u in J['unita']} == ua == unita_flash(A))
        print('   file', fa.name, fa.stat().st_size // 1024, 'KB'); await pg.screenshot(path=str(OUT / 'b_fatto.png'), full_page=True)
        a, r = await confronta(pg, fa); ok('confronto con se stesso: ' + r[:50], 'identici' in r and await pg.is_hidden('#r3')); ok('nessun errore nella pagina', not er)
        # un secondo prologue con altri contenuti e posizioni vuote: ripristino completo, scrittura ritardata
        B, ub = riempi(2, ogni=3); eb = bytes(B.ext); pb = programmi(B); cal = ultimo(B, b'CALB'); glob = ultimo(B, b'GLOB')
        ls = B.f(0x08043b38); B.u.mem_write(ls + 8, b'\x11\x01\x22\x01')
        st = dict(dev=B, giri=60); pg, er = await nuova(br, st); a, r = await confronta(pg, fa); print('  ', r[:80])
        ok('il confronto non scrive', B.ext == eb and not B.scritte); ok('elenco: 48 unita, programmi, Live Set', await pg.locator('#rl li').count() == 50); await pg.screenshot(path=str(OUT / 'b_confronto.png'), full_page=True)
        t = time.time(); r = await premi(pg, 'rg', 'mr3'); print('  ', r[:70], '…', r[-120:], '| %.0f s' % (time.time() - t)); ok('ripristino completo', r.startswith('Fatto'))
        ok('programmi identici in memoria', programmi(B) == pa); ok('unita identiche in memoria', unita_flash(B) == ua); ok('nessuna scrittura irregolare', not B.errori)
        ok('calibrazione e impostazioni generali intatte', ultimo(B, b'CALB') == cal and ultimo(B, b'GLOB') == glob)
        fuori = sorted({hex(x) for x in B.cancellate if not (x < 0x160000 or 0x160000 <= x < 0x162000 or 0x1E0000 <= x < 0x310000)}); ok('cancellazioni solo nelle aree di programmi, unita e salvataggi', not fuori)
        pr = [f for f in st['file'] if 'prima' in f.name][0]; JB = json.loads(pr.read_text())['dati']; ok('stato precedente salvato', [D(x) for x in JB['programmi']] == pb and len(JB['unita']) == len(ub))
        await pg.screenshot(path=str(OUT / 'b_ripristino.png'), full_page=True)
        # riaccensione e ritorno allo stato precedente
        B2 = Prologue(ext=B.ext, base_programmi=B.r(0x200115be, '<H')); st['dev'] = B2; a, r = await confronta(pg, fa); ok('dopo riaccensione ancora identico', 'identici' in r)
        a, r = await confronta(pg, pr); ok('unita in piu segnalate: ' + r[-50:], 'non le tocco' in r); r = await premi(pg, 'rg', 'mr3'); ok('ritorno allo stato precedente', programmi(B2) == pb and all(unita_flash(B2)[k] == v for k, v in ub.items()))
        ok('unita non presenti nel file lasciate al loro posto', all(unita_flash(B2)[k] == v for k, v in ua.items() if k not in ub)); ok('nessun errore nella pagina', not er)
        # una sola unita e pochi programmi: il resto non si muove
        C, uc = riempi(1); C.f(0x08043ba8, 0xd, 6, 0); h = H(6)
        for i in (5, 130, 499): C.midi(1, h + bytes([0x4c, i & 127, i >> 7]) + pack(programma('CAMBIATO', i)) + b'\xf7')
        for m, k in ((4, 2), (1, 7)): u = unita(m, 'ALTRA', 3000, 9); C.midi(1, h + bytes([0x4a, m, k]) + pack(len(u).to_bytes(4, 'little') + b'\0' * 4 + u) + b'\xf7')
        C.passa(400); C.scritte.clear(); st = dict(dev=C); pg, er = await nuova(br, st); a, r = await confronta(pg, fa); n = await pg.locator('#rl li').all_text_contents(); print('  ', n)
        ok('canale MIDI 7, solo le differenze', len(n) == 3 and '3 diversi' in n[2]); await pg.click('#rl li:nth-child(2) input'); r = await premi(pg, 'rg', 'mr3'); f = unita_flash(C)
        ok('ripristinata solo la scelta', f[4, 2] == ua[4, 2] and f[1, 7] != ua[1, 7] and programmi(C) == pa and sum(1 for x, _ in C.scritte if 0x1E0000 <= x) == 1)
        a, r = await confronta(pg, fa); ok('resta solo la voce esclusa', await pg.locator('#rl li').count() == 1)
        # guasti durante il ripristino
        C, _ = riempi(2, ogni=8); st = dict(dev=C); pg, er = await nuova(br, st); a, r = await confronta(pg, fa); st['trucchi'] = {st['n'] + 60: 'stacca'}; r = await premi(pg, 'rg', 'mr3'); ok('cavo staccato: ' + r[:60], 'scollegato' in r and 'ripeti il confronto' in r); await pg.screenshot(path=str(OUT / 'b_errore.png'), full_page=True)
        await pg.evaluate('__attacca()'); a, r = await confronta(pg, fa); n = await pg.locator('#rl li').count(); r = await premi(pg, 'rg', 'mr3'); ok('ripresa: restavano %d voci su 50' % n, n < 50 and programmi(C) == pa and unita_flash(C) == ua and r.startswith('Fatto'))
        C, _ = riempi(1, tolte={(2, 3)}); C.guasto = lambda x: x == 0x210000 + 3 * 0x4000; st = dict(dev=C); pg, er = await nuova(br, st); await confronta(pg, fa); r = await premi(pg, 'rg', 'mr3'); ok('memoria difettosa: ' + r[:70], 'errore di scrittura' in r)
        # file rovinati
        t0 = fa.read_text()
        for nome, testo, atteso in (('con una lettera cambiata', t0.replace('"programmi":["U', '"programmi":["V'), 'danneggiato'), ('troncato', t0[:200000], 'non è leggibile'), ('estraneo', '{"a":1}', 'non è un backup')):
            g = OUT / ('rovinato_%d.prologuelab' % len(testo)); g.write_text(testo); assert testo != t0; a, r = await confronta(pg, g); ok('file %s: %s' % (nome, a[:50]), atteso in a and await pg.evaluate("document.querySelector('#r2').inert"))
        # strumento nella modalita sbagliata e versione diversa
        st = dict(dev=Boot(chunk=64)); pg, er = await nuova(br, st); r = await premi(pg, 'bk', 'mb'); ok('acceso con 6 + 8: ' + r[:60], '6 + 8' in r and not st['dev'].erased)
        C.u.mem_write(0x0807fc0d, b'\x09'); st = dict(dev=C); pg, er = await nuova(br, st); r = await premi(pg, 'bk', 'mb'); ok('versione diversa: ' + r[:40], '2.09' in r)
        st = dict(dev=A); pg, er = await nuova(br, st, vp={'width': 390, 'height': 800}, cs='dark'); await confronta(pg, pr); ok('nessuno scorrimento orizzontale', await pg.evaluate('document.documentElement.scrollWidth<=innerWidth')); await pg.screenshot(path=str(OUT / 'b_scuro.png'), full_page=True)
        await br.close()
asyncio.run(main())
