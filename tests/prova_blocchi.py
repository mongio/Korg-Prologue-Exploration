"""Lettura delle unità a blocchi: firmware Prologue Lab nel prologue virtuale, pagina vera in Chrome.
Il computer finto consegna spezzato ogni messaggio oltre 700 byte, come succede sul prologue di Mario."""
import json
from prova_backup_comune import *
import prova_backup_comune as C
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
K = leggi_korg(); LAB = costruisci(K, modifiche(K)); SIM = compila()[1]
async def main():
    A, ua = riempi(1, ogni=5); L = Prologue(ext=bytearray(A.ext), immagine=LAB); L.w8(0x20000088, 3); L.f(SIM['i_avvio'], 3); L.w8(0x20000088, 3); L.scritte.clear(); L.cancellate.clear()
    ok('coda USB piena: nessuna risposta', not L.midi(1, H() + b'\x7a\x04\x00\x00\x00\xf7')); L.libero = 383      # coda Korg vuota: 511 pacchetti da 3 byte su 4
    # stesse risposte di Korg a tutto il resto
    U = Prologue(ext=bytearray(A.ext)); 
    for m in (b'\x16', b'\x0e', b'\x18\x04', b'\x19\x04\x00', b'\x1a\x04\x00', b'\x1a\x01\x03', b'\x1c\x05\x00', b'\x14\x00', b'\x7c\x01', b'\x7a', b'\x7a\x01\x01', b'\x7a\x05\x00\x00\x00', b'\x7a\x01\x10\x00\x00', b'\x7a\x01\x00\x7f\x7f', b'\x7a\x01\x01\x00\x00\x00'):
        a, b = L.midi(1, H() + m + b'\xf7'), U.midi(1, H() + m + b'\xf7'); assert a == b, (m, a, b)
    ok('comandi Korg e richieste sbagliate: risposte identiche', True)
    ok('altro canale ignorato', not L.midi(1, H(3) + b'\x7a\x04\x00\x00\x00\xf7')); r = L.midi(1, H() + b'\x7a\x04\x00\x00\x00\xf7'); ok('blocco: %d byte' % len(r[0][1]), len(r) == 1 and r[0][0] == 1 and len(r[0][1]) < 170)
    ok('porte MIDI diverse ignorate', all(not [x for x in L.midi(c, H() + b'\x7a\x04\x00\x00\x00\xf7', 2) if x[1][6:7] == b'\x7b'] for c in (0, 2)))
    e = bytes(L.ext)
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        st = dict(dev=L, spezza=True); pg, er = await nuova(br, st); t = time.time(); r = await premi(pg, 'bk', 'mb'); ok('backup con i messaggi lunghi spezzati: ' + r[:80], r.startswith('Backup completo: 500 programmi e %d' % len(ua))); print('   %d messaggi, %.0f s' % (st['n'], time.time() - t))
        J = json.loads(st['file'][-1].read_text())['dati']; ok('tutte le unità identiche', {(u['modulo'], u['posizione']): D(u['dati']) for u in J['unita']} == ua and 'senzaCodice' not in J); ok('niente scritto', bytes(L.ext) == e and not L.cancellate)
        st['trucchi'] = {st['n'] + 20: 'bit', st['n'] + 31: 'perde', st['n'] + 45: 'muto'}; r = await premi(pg, 'bk', 'mb'); J = json.loads(st['file'][-1].read_text())['dati']; ok('blocchi guasti ripetuti', r.startswith('Backup completo') and {(u['modulo'], u['posizione']): D(u['dati']) for u in J['unita']} == ua)
        await pg.click('#tl'); await premi(pg, 'lr', 'ml'); await pg.click('#vu > div:nth-child(1) li:nth-child(1)'); await pg.fill('#lq', '6'); await pg.click('#ls'); r = await premi(pg, 'lw', 'ml'); ok('scambio scritto e riletto per intero: ' + r, r.startswith('Fatto') and 'intestazione' not in r); f = unita_flash(L); ok('unità scambiate in memoria', f[4, 0] == ua[4, 5] and f[4, 5] == ua[4, 0] and not L.errori and not er)
        # backup a scelta
        await pg.click('#tb'); fl = unita_flash(L); pr = programmi(L)
        for v, m, nome in (('4', 4, 'oscillatori'), ('1', 1, 'modulazioni'), ('2', 2, 'delay'), ('3', 3, 'riverberi')):
            await pg.click('#bpn'); assert await pg.is_disabled('#bk'); await pg.check('#bp input[value="%s"]' % v); r = await premi(pg, 'bk', 'mb'); f = st['file'][-1]; J = json.loads(f.read_text())['dati']
            ok('solo %s: %s' % (nome, r[:70]), f.name.startswith('Prologue_' + nome) and J['parti'] == [v] and not J['programmi'] and {(u['modulo'], u['posizione']): D(u['dati']) for u in J['unita']} == {k: x for k, x in fl.items() if k[0] == m})
            if m == 2: solo_delay = f
        await pg.click('#bpn'); await pg.check('#bp input[value=p]'); r = await premi(pg, 'bk', 'mb'); f = st['file'][-1]; J = json.loads(f.read_text())['dati']; ok('solo programmi: ' + r[:70], [D(x) for x in J['programmi']] == pr and not J['unita'] and 'unità' not in r and len(D(J['liveset'])) == 128); solo_prog = f
        await pg.screenshot(path=str(OUT / 'b_scelta.png'))
        # ripristino di un backup parziale: cambia solo quella parte
        z = unita(2, 'ALTRO', 3000, 77); w = unita(4, 'MIO', 3000, 78)
        for m, k, u in ((2, 0, z), (4, 1, w)): L.midi(1, H() + bytes([0x4a, m, k]) + pack(len(u).to_bytes(4, 'little') + b'\0' * 4 + u) + b'\xf7')
        L.midi(1, H() + bytes([0x4c, 9, 0]) + pack(programma('MIO', 3)) + b'\xf7'); L.passa(400)
        a, b = await confronta(pg, solo_delay); print('  ', a, '|', b); ok('confronto parziale: una sola differenza', 'parziale' in a and await pg.locator('#rl li').count() == 1)
        r = await premi(pg, 'rg', 'mr3'); g = unita_flash(L); ok('ripristinato solo il delay: ' + r[:60], r.startswith('Fatto') and g[2, 0] == fl[2, 0] and g[4, 1] == w and programmi(L)[9][4:7] == b'MIO')
        a, b = await confronta(pg, solo_prog); r = await premi(pg, 'rg', 'mr3'); L.passa(400); ok('ripristinati solo i programmi: ' + r[:60], r.startswith('Fatto') and programmi(L) == pr and unita_flash(L)[4, 1] == w and not L.errori and not er)
        # senza il nuovo firmware resta il comportamento di prima
        st = dict(dev=A, spezza=True); pg, er = await nuova(br, st); r = await premi(pg, 'bk', 'mb'); ok('firmware Korg: ' + r[:60], r.startswith('Backup senza tutte') and '1.1' in r and not er)
        await br.close()
asyncio.run(main())
