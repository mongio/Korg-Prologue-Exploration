"""Strumenti comuni alle prove di backup e librarian: pagina vera in Chrome vero <-> funzioni SysEx originali Korg in emulazione."""
import asyncio, base64, json, os, pathlib, random, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'tools')); sys.path.insert(0, str(R / 'tests'))
from playwright.async_api import async_playwright
from prologue_virtuale import Prologue, programma, unita, MODULI
from bootloader_virtuale import Boot
from finto_midi import FAKE, MAC
class Vivo(Prologue):
    """prologue con Prologue Lab acceso: oltre al MIDI girano il compito principale e quello del suono"""
    def __init__(s, ext, img, sim):
        s.sim = None; super().__init__(ext=ext, immagine=img); s.w8(0x20000088, 3); s.w8(0x200115a6, 1); s.ora = 1000000; s.w32(0x40000024, s.ora)
        s.f(sim['i_avvio'], 3); s.w8(0x20000088, 3); s.sim = sim; s.libero = 383; s.passa(6); s.scritte.clear(); s.cancellate.clear()
    def giro(s):
        super().giro()
        if s.sim: s.f(s.sim['editor']); s.f(s.sim['grafica']); s.f(s.sim['suono'])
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
    c = await br.new_context(locale='it-IT', viewport=kw.get('vp', {'width': 900, 'height': 1100}), color_scheme=kw.get('cs', 'light'), accept_downloads=True); pg = await c.new_page(); errs = []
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
        r = d.midi(cavo, m)
        if st.get('spezza'): r = [(c, b[:700] + b'\xf7' if len(b) > 700 and b[6] == 0x4a else b) for c, b in r]
        disturbo = [[1, [0xB0, 74, 3]], [1, [0xF0, 0x7E, 0, 9, 1, 0xF7]]] if st['n'] % 97 == 0 else []
        return disturbo + [[c, list(b)] for c, b in r]
    await pg.expose_function('bootMidi', bm); await pg.add_init_script('window.__nomi=' + json.dumps(MAC) + ';' + FAKE)
    await pg.goto((OUT / 'Prologue-MT-Lab-1.7-personale.html').as_uri()); await pg.wait_for_function("document.querySelector('#m1').textContent.startsWith('File')", timeout=60000); await pg.click('#tb')
    return pg, errs
async def premi(pg, b, m, fine=600000):
    await pg.click('#' + b); await pg.wait_for_function('!busy', timeout=fine); await pg.wait_for_timeout(150); return await pg.text_content('#' + m)
async def confronta(pg, f):
    await pg.click('#tr'); await pg.set_input_files('#rf', str(f)); await pg.wait_for_function("/^(?!Controllo)./.test(document.querySelector('#mr1').textContent)"); a = await pg.text_content('#mr1')
    return a, (await premi(pg, 'cf', 'mr2') if a.startswith('File integro') else '')
def ok(n, c): print(('OK   ' if c else 'ERRORE ') + n, flush=True); assert c
D = base64.b64decode
