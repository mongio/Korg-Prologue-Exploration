"""Backup e ripristino: pagina vera in Chrome vero <-> funzioni SysEx originali Korg in emulazione."""
from prova_backup_comune import *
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
