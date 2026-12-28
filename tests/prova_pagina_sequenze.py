"""Sequenze salvate nei programmi: pagina vera in Chrome <-> Prologue Lab emulato. Backup, ripristino e librarian le portano con sé."""
import json, struct, zlib
from prova_backup_comune import *
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
K = leggi_korg(); LAB = costruisci(K, modifiche(K)); SIM = compila()[1]; ZONA = 0x310000
def seq(seme):
    """sequenza valida: impostazioni, qualche nota, un movimento"""
    r = random.Random(seme); b = ''; m = lambda v, n: format(v & (1 << n) - 1, '0%db' % n)
    b += m(r.randrange(1, 65), 7) + m(2, 4) + m(0, 3) + m(0, 2) + '111' + m(0, 8) + m(100, 8) + m(0, 3) + m(~0, 32) * 2
    for p in range(64):
        k = r.randrange(9) if r.random() < .4 else 0; b += '1' + m(k - 1, 3) if k else '0'
        for _ in range(k): b += m(r.randrange(128), 7) + m(r.randrange(1, 128), 7) + m(36, 7) + m(54, 13)
    b += m(1, 4) + m(0x60, 8) + m(3, 2) + '110' + m(500, 10); b += ('10' + m(20, 5) + '10' + m(11, 5)) * 60 + '00' * 16 + '01' * 7
    b += '0' * (-len(b) % 8); d = bytes(int(b[i:i + 8], 2) for i in range(0, len(b), 8))      # il bit piu importante del numero va per primo
    d = bytes(int(format(x, '08b')[::-1], 2) for x in d); return struct.pack('<HHI', len(d) + 8, 1, zlib.crc32(d)) + d
def in_flash(p):
    q = {}
    for i in range(500):
        x = p.ext[ZONA + i // 3 * 4096 + i % 3 * 1360:][:1360]; n = struct.unpack_from('<H', x)[0]
        if n != 0xffff: q[i] = bytes(x[:n])
    return q
def metti(p, q):
    for i, d in q.items():
        a = ZONA + i // 3 * 4096; s = p.ext[a:a + 4096]; o = i % 3 * 1360; s[o:o + 1360] = d.ljust(1360, b'\xff')
        s[4080:] = struct.pack('<4I', 0x32514553, zlib.crc32(bytes(s[:4080])), i // 3, 0x32514553 ^ 0xffffffff); p.ext[a:a + 4096] = s
async def main():
    A, ua = riempi(1, ogni=8); q0 = {i: seq(i) for i in (0, 1, 2, 5, 77, 130, 299, 499)}; metti(A, q0); L = Vivo(bytearray(A.ext), LAB, SIM); ok('sequenze di prova valide', in_flash(L) == q0)
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None); st = dict(dev=L, spezza=True); pg, er = await nuova(br, st); pr0 = programmi(L); e0 = bytes(L.ext)
        r = await premi(pg, 'bk', 'mb'); f0 = st['file'][-1]; J = json.loads(f0.read_text())['dati']; ok('backup: ' + r[:90], r.startswith('Backup completo: 500 programmi con 8 sequenze')); ok('sequenze identiche', {int(k): D(v) for k, v in J['sequenze'].items()} == q0 and bytes(L.ext) == e0 and not L.cancellate)
        st['trucchi'] = {st['n'] + 48 + 300: 'bit', st['n'] + 48 + 1040: 'muto', st['n'] + 1100: 'perde'}; r = await premi(pg, 'bk', 'mb'); J = json.loads(st['file'][-1].read_text())['dati']; ok('con disturbi: uguale', {int(k): D(v) for k, v in J['sequenze'].items()} == q0)
        # librarian: la sequenza segue il programma
        await pg.click('#tl'); r = await premi(pg, 'lr', 'ml'); ok('letto: ' + r, r.startswith('Letti')); await pg.click('#gp'); riga = lambda n: '#pl2 li:nth-child(%d)' % n
        ok('l’elenco segnala le sequenze', 'sequenza' in await pg.text_content(riga(78)) and 'sequenza' not in await pg.text_content(riga(79)))
        await pg.click(riga(78)); await pg.fill('#lq', '301'); await pg.click('#ls'); await pg.click(riga(1)); await pg.fill('#lq', '10'); await pg.click('#lk'); await pg.click(riga(6)); await pg.fill('#lq', '6'); await pg.fill('#lq', '131'); await pg.click('#ls')
        q = dict(q0); q[300] = q.pop(77); q[9] = q[0]; q[5], q[130] = q[130], q[5]; r = await premi(pg, 'lw', 'ml'); print('  ', r); L.passa(400); ok('scritte sul prologue', r.startswith('Fatto') and '5 sequenze' in r and in_flash(L) == q and not L.errori)
        pp = list(pr0); pp[77], pp[300] = pp[300], pp[77]; pp[9] = pp[0]; pp[5], pp[130] = pp[130], pp[5]; ok('programmi al loro posto', programmi(L) == pp)
        r = await premi(pg, 'lr', 'ml'); ok('riletto', {int(k): D(v) for k, v in (await pg.evaluate('lib.q')).items()} == q)
        t = await pg.text_content('#fwv'); ok(t, t == 'Firmware sul prologue: Prologue MT Lab 1.7 di prova.')
        # confronto e ripristino
        a, b = await confronta(pg, f0); t = await pg.text_content('#rl'); print('  ', t[:200]); ok('confronto: sequenze diverse', 'Sequenze' in t and '(da togliere)' in t); r = await premi(pg, 'rg', 'mr3'); L.passa(400); ok('ripristino: ' + r[:90], r.startswith('Fatto') and in_flash(L) == q0 and programmi(L) == pr0 and not L.errori)
        a, b = await confronta(pg, f0); ok('ora identico: ' + b[:60], 'identici' in b)
        # file aperto nel librarian: porta la sequenza
        await pg.click('#tl'); await premi(pg, 'lr', 'ml'); await pg.click('#gp'); await pg.set_input_files('#lfi', str(f0)); await pg.wait_for_selector('#tl2 li'); await pg.wait_for_function("document.querySelectorAll('#tl2 li').length===%d" % (len(ua) + 500)); await pg.click(riga(400)); n = len(ua) + 1; await pg.click('#tl2 li:nth-child(%d)' % n); r = await pg.text_content('#ml'); await pg.click('#tp'); r = await premi(pg, 'lw', 'ml'); L.passa(400); q = dict(q0); q[399] = q0[0]; ok('programma dal file con la sua sequenza: ' + r[:60], r.startswith('Fatto') and in_flash(L) == q)
        # memoria occupata da altro: lo dice e non tocca
        L.ext[ZONA + 100 * 4096] = 1; await pg.click(riga(1)); await pg.fill('#lq', '302'); await pg.click('#lk'); r = await premi(pg, 'lw', 'ml'); ok('zona occupata: ' + r[:110], 'occupata da altri dati' in r and L.ext[ZONA + 100 * 4096] == 1); ok('nessun errore nella pagina', not er)
        L.ext[ZONA + 100 * 4096] = 255
        # firmware 1.1 o Korg: il file con le sequenze si apre lo stesso
        st = dict(dev=A); pg, er = await nuova(br, st); a, b = await confronta(pg, f0); print('  ', a, '|', b); ok('firmware senza sequenze: lo spiega', '8 sequenze' in b and '1.2' in b and not er); t = await pg.text_content('#fwv'); ok('la pagina dice quale firmware trova: ' + t, 'Prologue Lab 1.5' not in t and t.startswith('Firmware sul prologue'))
        # file con sequenze rovinate
        o = json.loads(f0.read_text())['dati']; x = bytearray(D(o['sequenze']['5'])); x[30] ^= 1; o['sequenze']['5'] = base64.b64encode(bytes(x)).decode(); t = json.dumps(o, separators=(',', ':'), ensure_ascii=False); import hashlib; g = OUT / 'rotto.prologuelab'; g.write_text(json.dumps({'sha256': hashlib.sha256(t.encode()).hexdigest(), 'dati': o}, separators=(',', ':'), ensure_ascii=False)); a, _ = await confronta(pg, g); ok('sequenza rovinata nel file: ' + a, 'Sequenze non valide' in a)
        await br.close()
asyncio.run(main())
