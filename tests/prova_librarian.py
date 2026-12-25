"""Librarian: pagina vera in Chrome <-> funzioni SysEx originali Korg in emulazione."""
import asyncio, io, json, os, re, struct, sys, time, zipfile
sys.argv = ['x']; import prova_backup_comune as C
from prova_backup_comune import *

def prlgunit(nome, modulo='osc', n=5000, param=(('Forma', 0, 100, '%'), ('Tono', -100, 100, '%'), ('Tipo', 0, 9, '')), piatt='prologue', api='1.1-0'):
    cod = {'osc': b'UOSC', 'modfx': b'UMOD', 'delfx': b'UDEL', 'revfx': b'UREV'}[modulo] + bytes((i * 7) & 255 for i in range(n - 4))
    h = dict(platform=piatt, module=modulo, api=api, dev_id=0x4D415249, prg_id=7, version='1.2-3', name=nome, num_param=len(param), params=[list(p) for p in param])
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED); z.writestr(nome + '/', ''); z.writestr(nome + '/manifest.json', json.dumps({'header': h})); z.writestr(nome + '/payload.bin', cod); z.close()
    # intestazione attesa, scritta qui in modo indipendente dalla pagina
    t = struct.pack('<HIIII14sI', {'prologue': 1, 'minilogue-xd': 2, 'nutekt-digital': 3}[piatt] << 8 | {'modfx': 1, 'delfx': 2, 'revfx': 3, 'osc': 4}[modulo], 0x010100, 0x4D415249, 7, 0x010203, nome.encode()[:13], len(param))
    for a, lo, hi, u in param: t += struct.pack('<bbB13s', lo, hi, 2 if u == '' else 1 if lo < 0 else 0, a.encode()[:13])
    return b.getvalue(), t.ljust(1020, b'\0') + struct.pack('<I', n) + cod + bytes(132)
def prlgprog(progs):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED); z.writestr('FileInformation.xml', '<x/>')
    for i, p in enumerate(progs): z.writestr('Prog_%03d.prog_info' % i, '<x/>'); z.writestr('Prog_%03d.prog_bin' % i, p)
    z.close(); return b.getvalue()
def usa(p, osc=None, sub=None, mod=None, dl=None, rv=None):
    d = bytearray(p); d[109] = d[235] = 0; d[41] = 1; d[62] = 1; d[67] = d[68] = 0
    if osc is not None: d[109] = 2; d[113] = osc
    if sub is not None: d[235] = 2; d[239] = sub
    if mod is not None: d[41] = 5; d[50] = mod
    if dl is not None: d[62] = 1; d[68] = 12 + dl
    if rv is not None: d[62] = 2; d[67] = 10 + rv
    return bytes(d)
async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        A, ua = riempi(1, ogni=3); h = H()
        base = [bytearray(p) for p in programmi(A)]
        for i in range(500): base[i] = usa(bytes(base[i]))
        base[0] = usa(base[0], osc=0); base[1] = usa(base[1], osc=3, sub=0); base[2] = usa(base[2], mod=3); base[3] = usa(base[3], dl=0); base[4] = usa(base[4], rv=6); base[5] = usa(base[5], osc=9)
        for i in range(500): A.midi(1, h + bytes([0x4c, i & 127, i >> 7]) + pack(base[i]) + b'\xf7', 1)
        A.passa(400); assert programmi(A) == base; A.scritte.clear(); A.cancellate.clear(); e0 = bytes(A.ext); cal = ultimo(A, b'CALB')
        st = dict(dev=A); pg, er = await nuova(br, st); await pg.click('#tl'); await pg.screenshot(path=str(OUT / 'l_inizio.png'))
        r = await premi(pg, 'lr', 'ml'); ok('lettura: ' + r, r.startswith('Letti 500 programmi e %d' % len(ua))); ok('la lettura non scrive', bytes(A.ext) == e0 and not A.cancellate)
        await pg.screenshot(path=str(OUT / 'l_unita.png'), full_page=True)
        J = lambda x: pg.evaluate(x); riga = lambda m, s: '#vu > div:nth-child(%d) li:nth-child(%d)' % ([4, 1, 2, 3].index(m) + 1, s + 1)
        ok('uso delle unita', 'in 2 programmi' in await pg.text_content(riga(4, 0)) and 'in 1 programma' in await pg.text_content(riga(1, 3)) and 'in 1 programma' in await pg.text_content(riga(2, 0)) and 'in 1 programma' in await pg.text_content(riga(3, 6)))
        # file: unita nuova in posizione scelta, intestazione identica a quella Korg
        fu = OUT / 'prova.prlgunit'; b, atteso = prlgunit('Nuova Onda'); fu.write_bytes(b)
        async def file(btn, *ff):
            async with pg.expect_file_chooser() as fc: await pg.click('#' + btn)
            await (await fc.value).set_files([str(x) for x in ff]); await pg.wait_for_timeout(400); return await pg.text_content('#ml')
        await pg.click(riga(4, 1)); r = await file('lc', fu); ok('unita caricata nella posizione 2: ' + r, 'Nuova Onda in Oscillatore 2' in r)
        ok('intestazione identica a quella inviata da Korg', D(await J("lib.u['4/1'].dati")) == atteso)
        ok('finora niente sullo strumento', bytes(A.ext) == e0)
        # rifiuti
        cattivi = [('api.prlgunit', prlgunit('X', api='2.0-0')[0], 'versione diversa'), ('mk2.prlgunit', prlgunit('X')[0].replace(b'x', b'x'), None), ('grande.prlgunit', prlgunit('X', 'modfx', 9000, ())[0], 'troppo grande'), ('rotto.prlgprog', b'PK' + bytes(100), 'non è un file Korg'), ('minilogue.prlgprog', prlgprog([bytes(1024)]), 'non contiene un programma')]
        for n, d, a in cattivi:
            if a is None: continue
            (OUT / n).write_bytes(d); r = await file('lf', OUT / n); ok('rifiutato %s: %s' % (n, r), a in r and await pg.is_hidden('#lt'))
        z = bytearray(b); i = z.index(b'payload.bin') + 60; z[i] ^= 255; (OUT / 'guasto.prlgunit').write_bytes(z); r = await file('lf', OUT / 'guasto.prlgunit'); ok('unita danneggiata rifiutata: ' + r[:70], 'Non aperti' in r)
        # xd e NTS-1 compatibili
        b2, at2 = prlgunit('Riv XD', 'revfx', 7000, (), 'minilogue-xd'); (OUT / 'riv.mnlgxdunit').write_bytes(b2); r = await file('lf', OUT / 'riv.mnlgxdunit'); ok('unita xd aperta: ' + r, 'Aperti: 1 unità' in r); await pg.click('#tp'); r = await pg.text_content('#ml'); ok('messa nel primo posto libero: ' + r, 'Riverbero 2' in r); ok('identica', D(await J("lib.u['3/1'].dati")) == at2); await pg.click('#tc')
        # scambio con programmi al seguito
        await pg.click(riga(4, 0)); await pg.fill('#lq', '6'); await pg.click('#ls'); r = await pg.text_content('#ml'); ok('spostata: ' + r, 'Aggiornati 2 programmi' in r)
        atte = list(base); atte[0] = usa(base[0], osc=5); atte[1] = usa(base[1], osc=3, sub=5); P = lambda: J('lib.p')
        ok('programmi aggiornati, gli altri intatti', [D(x) for x in await P()] == atte)
        await pg.click('#lu'); ok('annulla', [D(x) for x in await P()] == base and '4/0' in await J('Object.keys(lib.u)')); await pg.click(riga(4, 0)); await pg.fill('#lq', '6'); await pg.click('#ls')
        await pg.click(riga(2, 0)); await pg.click('#ld'); r = await pg.text_content('#ml'); ok('svuota avvisa: ' + r[:80], '1 programma la usa' in r)
        # programmi
        await pg.click('#gp'); await pg.screenshot(path=str(OUT / 'l_programmi.png')); q = lambda i: '#pl2 li:nth-child(%d)' % (i + 1)
        await pg.click(q(10)); await pg.fill('#lq', '400'); await pg.click('#ls'); atte[10], atte[399] = atte[399], atte[10]; ok('scambio programmi', [D(x) for x in await P()] == atte)
        np = [programma('Nuovo %d' % i, 900 + i) for i in range(3)]; (OUT / 'tre.prlglib').write_bytes(prlgprog(np)); await pg.click(q(20)); r = await file('lc', OUT / 'tre.prlglib'); atte[20:23] = np; ok('tre programmi da file: ' + r, '21–23' in r and [D(x) for x in await P()] == atte)
        sy = OUT / 'uno.syx'; sy.write_bytes(H(3) + bytes([0x40]) + pack(np[1]) + b'\xf7' + H() + bytes([0x4c, 5, 0]) + pack(np[2]) + b'\xf7'); r = await file('lf', sy); ok('SysEx: ' + r, '2 programmi' in r); await pg.click(q(498)); await pg.click('#tp'); atte[498:500] = np[1:]; ok('messi in fondo', [D(x) for x in await P()] == atte); await pg.click('#tc')
        pg.remove_listener if 0 else None
        await J("window.prompt=()=>'Mio Suono'"); await pg.click(q(30)); await pg.click('#ln'); d = bytearray(atte[30]); d[4:16] = b'Mio Suono\0\0\0'; atte[30] = bytes(d); ok('rinomina', [D(x) for x in await P()] == atte)
        await pg.fill('#lh', 'mio'); ok('ricerca', await pg.locator('#pl2 li').count() == 1); await pg.fill('#lh', '')
        await pg.click(q(20)); await pg.click(q(22), modifiers=['Shift']); await pg.click('#le'); await pg.wait_for_timeout(500); f = st['file'][-1]; z = zipfile.ZipFile(f); ok('esportati tre: ' + f.name, [z.read('Prog_%03d.prog_bin' % i) for i in range(3)] == np and z.testzip() is None and b'NumProgramData="3"' in z.read('FileInformation.xml'))
        await pg.click(q(30)); await pg.click('#le'); await pg.wait_for_timeout(500); f = st['file'][-1]; ok('esportato uno: ' + f.name, f.name == 'Mio Suono.prlgprog' and zipfile.ZipFile(f).read('Prog_000.prog_bin') == atte[30])
        # trascinamento
        await pg.drag_and_drop(q(1), q(3)); atte[1], atte[3] = atte[3], atte[1]; ok('trascinare scambia', [D(x) for x in await P()] == atte)
        # live set
        await pg.click('#gl'); await pg.screenshot(path=str(OUT / 'l_live.png')); i = '#vl > div:nth-child(2) label:nth-of-type(3) input'; await pg.fill(i, '123'); await pg.press(i, 'Enter'); await pg.wait_for_timeout(100); ok('live set', (await J('refLS()'))[1][2] == 122)
        # unita esportata e riletta da Python
        await pg.click('#gu'); await pg.click(riga(4, 1)); await pg.click('#le'); await pg.wait_for_timeout(500); f = st['file'][-1]; z = zipfile.ZipFile(f); m = json.loads(z.read('Nuova Onda/manifest.json'))['header']; ok('.prlgunit esportata: ' + f.name, m['params'] == [['Forma', 0, 100, '%'], ['Tono', -100, 100, '%'], ['Tipo', 0, 9, '']] and m['version'] == '1.2-3' and z.read('Nuova Onda/payload.bin') == atteso[1024:-132])
        ok('ancora niente sullo strumento', bytes(A.ext) == e0); await pg.screenshot(path=str(OUT / 'l_modifiche.png'), full_page=True)
        # lo strumento cambia di nascosto: ci si ferma
        orig30 = programmi(A)[30]; A.midi(1, h + bytes([0x4c, 30, 0]) + pack(programma('ALTRO', 5)) + b'\xf7'); A.passa(400); e1 = bytes(A.ext); r = await premi(pg, 'lw', 'ml'); ok('strumento cambiato: ' + r[:60], 'è cambiato dopo la lettura' in r and bytes(A.ext) == e1)
        A.midi(1, h + bytes([0x4c, 30, 0]) + pack(orig30) + b'\xf7'); A.passa(400); A.scritte.clear(); A.cancellate.clear()
        L = await J('lib.l'); r = await premi(pg, 'lw', 'ml'); print('  ', r); ok('scrittura completata', r.startswith('Fatto') and await pg.is_disabled('#lw'))
        at = dict(ua); at[4, 5] = at.pop((4, 0)); at[4, 1] = atteso; at[3, 1] = at2; del at[2, 0]
        ok('programmi in memoria', programmi(A) == atte); ok('unita in memoria', unita_flash(A) == at); ok('nessuna scrittura irregolare', not A.errori); ok('calibrazione intatta', ultimo(A, b'CALB') == cal)
        bk = [f for f in st['file'] if 'prima_del_librarian' in f.name]; J1 = json.loads(bk[-1].read_text())['dati']; ok('backup di prima scaricato', len(bk) == 1 and [D(x) for x in J1['programmi']] == base and len(J1['unita']) == len(ua))
        r = await premi(pg, 'lr', 'ml'); ok('riletto: Live Set e contenuti coincidono', await J('lib.l') == L and [D(x) for x in await P()] == atte); ok('nessun errore nella pagina', not er)
        # guasto a meta
        await pg.click('#gp'); await pg.click(q(40)); await pg.fill('#lq', '60'); await pg.click('#ls'); st['trucchi'] = {st['n'] + 9: 'stacca'}; r = await premi(pg, 'lw', 'ml'); ok('cavo staccato: ' + r[:90], 'scollegato' in r)
        # unita spezzate dal sistema MIDI: si lavora lo stesso, solo il codice manca
        await pg.evaluate('__attacca()'); st['spezza'] = True; r = await premi(pg, 'lr', 'ml'); ok('codice spezzato: ' + r[:120], 'arriva spezzato' in r and 'Letti 500' in r); await pg.click('#gu'); ok('nomi presenti, codice no', 'solo nome' in await pg.text_content(riga(4, 1)) and 'Nuova Onda' in await pg.text_content(riga(4, 1)))
        # spostare senza codice: scambio fatto dal prologue
        prima = unita_flash(A); pp = programmi(A); await pg.uncheck('#suc')
        for x, y in (((4, 1), 9), ((4, 9), 4), ((3, 6), 3)): await pg.click(riga(*x)); await pg.fill('#lq', str(y + 1)); await pg.click('#ls')
        r = await premi(pg, 'lw', 'ml'); att = dict(prima)
        for m, a_, b_ in ((4, 1, 9), (4, 9, 4), (3, 6, 3)):
            xx, yy = att.pop((m, a_), None), att.pop((m, b_), None)
            if xx: att[m, b_] = xx
            if yy: att[m, a_] = yy
        ok('spostate senza leggere il codice: ' + r, r.startswith('Fatto') and unita_flash(A) == att and programmi(A) == pp and not A.errori)
        for x, y in (((3, 3), 6), ((4, 4), 9), ((4, 9), 1)): await pg.click(riga(*x)); await pg.fill('#lq', str(y + 1)); await pg.click('#ls')
        r = await premi(pg, 'lw', 'ml'); ok('e rimesse com’erano', unita_flash(A) == prima)
        await pg.click(riga(4, 1)); ok('esporta e copia spenti', await pg.is_disabled('#le') and await pg.is_disabled('#lk')); await pg.click(riga(4, 2)); await file('lc', fu); r = await premi(pg, 'lw', 'ml'); ok('installazione possibile lo stesso: ' + r[:150], r.startswith('Fatto') and 'solo l’intestazione' in r and unita_flash(A)[4, 2] == atteso)
        await pg.screenshot(path=str(OUT / 'l_spezzate.png'), full_page=True); await pg.click('#tb'); r = await premi(pg, 'bk', 'mb'); ok('backup dichiarato incompleto: ' + r[:60], r.startswith('Backup senza tutte le unità'))
        st['spezza'] = False; ok('nessun errore nella pagina', not er)
        st = dict(dev=A); pg, er = await nuova(br, st, vp={'width': 390, 'height': 800}, cs='dark'); await pg.click('#tl'); await premi(pg, 'lr', 'ml'); await pg.screenshot(path=str(OUT / 'l_scuro.png')); ok('nessuno scorrimento orizzontale', await pg.evaluate('document.documentElement.scrollWidth<=innerWidth') and not er)
        await br.close()
asyncio.run(main())
