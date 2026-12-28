"""La pagina da pubblicare: non contiene codice Korg e, con il file Korg di chi la usa, installa gli stessi byte."""
import base64, http.server, io, json, re, threading, zipfile
from prova_installer import *
from comune import leggi_korg

def codice_korg(pagina, korg):
    """tratti di almeno 16 byte, non ripetitivi, uguali al firmware Korg. Esclusi i sei indirizzi dei nomi degli arpeggi:
    la nuova tabella dei nomi deve puntare anche a quelli Korg"""
    patch = json.loads(re.search(r'PATCH=(\{.*?\});', pagina)[1]); trovati = []
    for nome, p in patch.items():
        for a, t in p:
            d = base64.b64decode(t)
            for i in range(0, len(d) - 15):
                w = d[i:i + 16]
                if len(set(w)) > 4 and w in korg and not any(w[k::4] == b'\x08' * len(w[k::4]) and w[(k - 1) % 4::4] == b'\x06' * 4 for k in range(4)): trovati.append((nome, hex(a + i), w.hex()))
    return trovati

async def principale():
    K_ = leggi_korg(); f = R / 'build/Prologue-MT-Lab-1.7.html'; t = f.read_text(encoding='utf-8')
    ok('nessun blocco di dati nella pagina', re.search(r'<script id="dati"[^>]*></script>', t) is not None and len(t) < 250000)
    v = codice_korg(t, K_); print('  ', len(v), v[:3]); ok('nessun tratto di codice Korg', not v)
    z = io.BytesIO(); w = zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED); w.writestr('prologue/leggimi.txt', 'x' * 99); w.writestr('__MACOSX/prologue/._a.vsb', b'no'); w.writestr('prologue/prologue_SYSTEM_ver0210.vsb', K_); w.close(); z = z.getvalue()
    s = io.BytesIO(); w = zipfile.ZipFile(s, 'w'); w.writestr('altro.txt', 'x'); w.close(); D = R / 'build/prove_web'; D.mkdir(exist_ok=True)
    rotto = bytearray(K_); rotto[5000] ^= 1
    for n, b in (('giusto.zip', z), ('giusto.vsb', K_), ('senza.zip', s.getvalue()), ('troncato.zip', z[:-300]), ('rotto.vsb', bytes(rotto)), ('lab.vsb', T), ('foto.vsb', b'ciao')): (D / n).write_bytes(b)
    class G(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a): super().__init__(*a, directory=str(R / 'build'))
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), G); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        async def apri(st, **kw):
            c = await br.new_context(locale='it-IT', viewport=kw.get('vp', {'width': 900, 'height': 1000}), color_scheme=kw.get('cs', 'light')); pg = await c.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            async def bm(cable, m): return [[c, list(b)] for c, b in st['dev'].midi(cable, m)]
            await pg.expose_function('bootMidi', bm); await pg.add_init_script('window.__nomi=' + json.dumps(MAC) + ';' + FAKE)
            await pg.goto('http://localhost:%d/Prologue-MT-Lab-1.7.html' % srv.server_port); await pg.wait_for_function("document.querySelector('#m1').textContent.startsWith('Librarian')"); await pg.click('#tf'); return pg, er
        async def scegli(pg, n):
            await pg.set_input_files('#ki', str(D / n)); await pg.wait_for_function("!/^(Controllo|Librarian)/.test(document.querySelector('#m1').textContent)", timeout=60000); r = await pg.text_content('#m1'); await pg.evaluate("say('m1','Controllo')") if not r.startswith('File') else None; return r
        st = dict(dev=Boot(chunk=64)); pg, er = await apri(st); ok('chiede il file', await pg.is_visible('#kb') and await pg.evaluate("document.querySelector('#s2').inert")); await pg.screenshot(path=str(D / 'prima.png'), full_page=True)
        for n, a in (('rotto.vsb', 'originale'), ('lab.vsb', 'originale'), ('foto.vsb', 'originale'), ('senza.zip', '.vsb'), ('troncato.zip', 'completo')):
            r = await scegli(pg, n); ok(n + ': ' + r[:70], a in r and await pg.evaluate("document.querySelector('#s2').inert"))
        r = await scegli(pg, 'giusto.zip'); ok('ZIP Korg: ' + r, r.startswith('File integri') and not await pg.is_visible('#kf')); await pg.screenshot(path=str(D / 'dopo.png'), full_page=True)
        r = await verifica(pg); ok(r[:50], r.startswith('Prologue trovato')); r = await installa(pg, 'lab'); ok('installato, identico al file costruito', st['dev'].flash() == T[0x100:0x80100] and bytes(st['dev'].ext[0x3c0000:]) == T[0x80100:]); fl = st['dev'].flash()
        st = dict(dev=Boot(flash=fl)); pg, e2 = await apri(st); r = await scegli(pg, 'giusto.vsb'); ok('file .vsb: ' + r, r.startswith('File integri')); await verifica(pg); r = await installa(pg, 'orig'); ok('ritorno all’originale Korg', st['dev'].flash() == K and not er and not e2)
        pg, er = await apri(st, vp={'width': 390, 'height': 800}, cs='dark'); await pg.screenshot(path=str(D / 'telefono.png'), full_page=True); ok('nessuno scorrimento orizzontale', await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        await br.close()
if __name__ == '__main__': asyncio.run(principale())
