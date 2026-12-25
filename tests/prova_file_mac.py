"""Il file .syx del programma per Mac completa backup e librarian quando le unità arrivano spezzate."""
from prova_backup_comune import *
async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        A, ua = riempi(1, ogni=5); z = bytearray(ua[4, 0]); z[1024:1028] = b'UOSC'; z = ua[4, 0] = bytes(z); A.midi(1, H() + bytes([0x4a, 4, 0]) + pack(len(z).to_bytes(4, 'little') + b'\0' * 4 + z) + b'\xf7'); st = dict(dev=A, spezza=True); pg, er = await nuova(br, st)
        # come il programma per Mac: la risposta 4A del prologue, ricomposta
        syx = b''.join(A.midi(1, H() + bytes([0x1a, m, k]) + b'\xf7')[0][1] for m, k in ua); f = OUT / 'unita_mac.syx'; f.write_bytes(syx)
        r = await premi(pg, 'bk', 'mb'); ok('senza file: ' + r[:45], r.startswith('Backup senza tutte'))
        await pg.evaluate("document.querySelector('#bm').open=true"); await pg.set_input_files('#bmf', str(f)); await pg.wait_for_function("document.querySelector('#mbm').textContent"); a = await pg.text_content('#mbm'); ok(a, 'per %d unità' % len(ua) in a)
        r = await premi(pg, 'bk', 'mb'); J = json.loads(st['file'][-1].read_text())['dati']; ok('con il file: ' + r[:70], r.startswith('Backup completo') and 'senzaCodice' not in J and {(u['modulo'], u['posizione']): D(u['dati']) for u in J['unita']} == ua)
        await pg.screenshot(path=str(OUT / 'b_mac.png'), full_page=True)
        # librarian: esporta, copia, scambia, sostituisce
        await pg.click('#tl'); r = await premi(pg, 'lr', 'ml'); ok('librarian: ' + r, 'spezzato' not in r); riga = lambda m, k: '#vu > div:nth-child(%d) li:nth-child(%d)' % ([4, 1, 2, 3].index(m) + 1, k + 1)
        await pg.click(riga(4, 0)); ok('esporta attivo', not await pg.is_disabled('#le')); await pg.click('#le'); await pg.wait_for_timeout(500); ok('esportata: ' + st['file'][-1].name, st['file'][-1].suffix == '.prlgunit')
        await pg.fill('#lq', '3'); await pg.click('#lk'); await pg.click(riga(1, 0)); await pg.fill('#lq', '9'); await pg.click('#ls'); await pg.click(riga(3, 0)); await pg.click('#ld'); r = await premi(pg, 'lw', 'ml')
        at = dict(ua); at[4, 2] = ua[4, 0]; at[1, 8] = at.pop((1, 0)); del at[3, 0]; ok('copia, spostamento e svuotamento: ' + r[:90], r.startswith('Fatto') and unita_flash(A) == at and not A.errori)
        r = await premi(pg, 'lr', 'ml'); ok('riletto: ' + r, 'spezzato' not in r)
        # file vecchio: intestazione diversa, codice non usato
        z = unita(4, 'NUOVA', 5000, 9); A.midi(1, H() + bytes([0x4a, 4, 0]) + pack(len(z).to_bytes(4, 'little') + b'\0' * 4 + z) + b'\xf7'); await pg.click('#tb'); await premi(pg, 'bk', 'mb'); J = json.loads(st['file'][-1].read_text())['dati']; ok('unità cambiata: il file vecchio non viene usato', [x['nome'] for x in J['senzaCodice']] == ['NUOVA'])
        g = OUT / 'rotto.syx'; g.write_bytes(syx[:3000] + b'\xf7' + syx[3000:]); await pg.set_input_files('#bmf', str(g)); await pg.wait_for_timeout(400); r = await pg.text_content('#mbm'); ok('file rovinato rifiutato: ' + r, 'Codice' not in r)
        # dal librarian
        st = dict(dev=A, spezza=True); pg, er2 = await nuova(br, st); await pg.click('#tl')
        async with pg.expect_file_chooser() as fc: await pg.click('#lf')
        await (await fc.value).set_files(str(f)); await pg.wait_for_timeout(400); r = await pg.text_content('#ml'); ok('aperto dal librarian: ' + r, 'Caricato il codice' in r); ok('nessun errore nella pagina', not er and not er2)
        await br.close()
asyncio.run(main())
