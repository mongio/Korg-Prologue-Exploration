"""Scheda Editor: pagina vera in Chrome <-> Prologue MT Lab emulato, nei due versi."""
import struct
from unicorn import UC_HOOK_CODE; from unicorn.arm_const import *
from prova_backup_comune import *
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
K = leggi_korg(); LAB = costruisci(K, modifiche(K)); SIM = compila()[1]; P0 = 0x200115d8
class Suona(Vivo):
    def pronto(s):
        """funzioni degli effetti e attesa di DRIVE: qui il compito audio non gira"""
        u = s.u; esci = lambda *_: (u.reg_write(UC_ARM_REG_R0, 1), u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1))
        for a in [s.r(0x20000388 + p * 28) & ~1 for p in (0x3b, 0x23, 0x24, 0x3c, 0x35, 0x36, 0x30, 0x37, 0x38)] + [0x08012cc8, 0x08046ab0, 0x08046d98, 0x08024b7c, 0x080248fc, 0x0800918e, 0x080495dc, 0x0801cce8, 0x08040a2c, 0x0801956e]: u.hook_add(UC_HOOK_CODE, esci, begin=a, end=a)
        u.ctl_flush_tb(); s.f(0x08044b90); s.w8(P0 + 109, 0); s.w16(0x2001220c, 11); s.nome(b'Prova Uno'); return s
    def nome(s, n): s.u.mem_write(P0 + 4, n.ljust(12))
    def par(s, i, t=0): v = s.f(0x08044354, t, i); return v - (1 << 32) if v >> 31 else v
    def gira(s, i, v, t=0): s.f(0x080458d4, t, i, v)
async def main():
    A, us = riempi(1, tolte=[], ogni=4); L = Suona(bytearray(A.ext), LAB, SIM).pronto(); vp = {'width': 1500, 'height': 1250}
    for i, v in ((0x22, 5), (0x25, 7), (0x26, 2), (0x27, 7), (0x28, 7), (0x29, 15), (0x5a, 15)): L.w16(0x20000388 + i * 28 + 18, v)        # massimi messi da Korg all'accensione
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None); st = dict(dev=L); pg, er = await nuova(br, st, vp=vp); T = lambda q: pg.text_content(q)
        J = pg.evaluate; att = lambda c, **k: pg.wait_for_function(c, timeout=20000)
        async def riposa(): await pg.wait_for_timeout(150); await att("!coda.length&&st&&!st.coda"); await pg.wait_for_timeout(450)
        K_ = lambda n: pg.locator('#ep [role=slider][aria-label="%s"]' % n); S_ = lambda g, n: pg.locator('#ep [role=radiogroup][aria-label="%s"]' % g).get_by_text(n, exact=True)
        await pg.click('#te'); await att("document.querySelectorAll('#ep [role=slider]').length>30"); await pg.screenshot(path=str(OUT / 'editor0.png'), full_page=True); await pg.click('#ec'); await att("document.querySelector('#em').textContent.startsWith('Collegato')"); await riposa()
        ok('programma e nome: ' + await T('#dn') + ' ' + await T('#da'), await T('#dn') == 'PROGRAM 012' and await T('#da') == 'Prova Uno' and await pg.input_value('#en') == 'Prova Uno'); ok('le altre schede sono ferme', await pg.is_disabled('#tb'))
        await pg.screenshot(path=str(OUT / 'editor1.png'), full_page=True)
        uno = bytes(L.u.mem_read(P0, 336))
        # dal prologue alla pagina
        for i, v, n, a, t in ((0x60, 300, 'CUTOFF', 'CUTOFF', '300'), (0x4b, 0, 'VCO 1 PITCH', 'VCO1 PITCH', '-1200 ct'), (0x62, 1023, 'FILTER EG INT', 'CUTOFF EG INT', '+100%'), (0x72, 600, 'LFO INT', 'LFO INT', '+88'), (0x71, 5, 'LFO RATE', 'LFO RATE', '5')):
            L.gira(i, v); await att("document.querySelector('#dn').textContent==='%s'" % a); x = await T('#da'); w = await K_(n).get_attribute('aria-valuetext'); ok('prologue -> pagina: %s %s' % (a, x), x == t == w)
        L.gira(0x49, 1); L.gira(0x73, 0); await att("document.querySelector('#dn').textContent==='LFO TARGET'"); ok('interruttori', await S_('VCO 1 WAVE', 'TRI').get_attribute('aria-checked') == 'true' and await S_('LFO TARGET', 'CUTOFF').get_attribute('aria-checked') == 'true')
        # dalla pagina al prologue
        await K_('CUTOFF').focus(); await pg.keyboard.press('ArrowUp'); await riposa(); ok('freccia: di uno', L.par(0x60) == 301); await pg.keyboard.press('End'); await riposa(); ok('fine corsa', L.par(0x60) == 1023)
        b = await K_('RESONANCE').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2; r0 = L.par(0x61); await pg.mouse.move(x, y); await pg.mouse.down()
        for k in range(30): await pg.mouse.move(x, y - 2 * k); await pg.wait_for_timeout(8)
        await pg.mouse.up(); await riposa(); v = L.par(0x61); ok('trascinata: %d -> %d' % (r0, v), 250 < v - r0 < 340 and await K_('RESONANCE').get_attribute('aria-valuenow') == str(v)); await K_('RESONANCE').dblclick(); await riposa(); ok('doppio clic: valore iniziale', L.par(0x61) == 0)
        for g, n, i, v in (('VCO 2 OCTAVE', "16'", 0x50, 0), ('SYNC/RING', 'SYNC', 0x53, 2), ('DRIVE', '100%', 0x63, 2), ('VOICE MODE', 'UNISON', 0x45, 2), ('MULTI ENGINE TYPE', 'VPM', 0x56, 1), ('LFO MODE', 'FAST', 0x70, 2), ('ARPEGGIATOR', 'ON', 0x3d, 1), ('DL/RV', 'REVERB', 0x34, 2)): await S_(g, n).click(); await riposa(); assert L.par(i) == v, (g, L.par(i))
        ok('interruttori dalla pagina', L.par(0x3c) == 1); await K_('VOICE MODE DEPTH').focus(); await pg.keyboard.press('End'); await riposa(); ok('testo di Detune: ' + await T('#da'), await T('#da') == '50 ct' and L.par(0x44) == 1023)
        await pg.select_option('[aria-label="MULTI ENGINE TYPE"]:is(select)', label='squ2'); await riposa(); ok('VPM squ2', L.par(0x59) == 7); await K_('MULTI ENGINE SHAPE').focus(); await pg.keyboard.press('End'); await riposa(); ok('SHAPE del VPM: ' + await T('#dn'), L.par(0x86) == 1023 and await T('#dn') == 'MOD DEPTH' and await T('#da') == '15.00')
        await S_('MULTI ENGINE TYPE', 'USR').click(); await riposa(); o = await J("[...document.querySelector('select[aria-label=\"MULTI ENGINE TYPE\"]').options].map(x=>x.textContent)"); ok('oscillatori caricati: ' + ', '.join(o), o == ['M4 S%d' % k for k in (1, 5, 9, 13)]); await pg.select_option('select[aria-label="MULTI ENGINE TYPE"]', label='M4 S9'); await riposa(); ok('oscillatore utente', L.par(0x5a) == 8 and L.par(0x56) == 2)
        await J("(()=>{const u=posti['4/8'];u[32]=2;[[36,-50,50,1,'Colore'],[52,0,7,2,'Forma']].forEach(([o,a,b,t,n])=>{u[o]=a&255;u[o+1]=b;u[o+2]=t;[...n].forEach((c,i)=>u[o+3+i]=c.charCodeAt(0))});rifai()})()"); L.w8(0x20000388 + 0x7e * 28 + 18, 200); L.w8(0x20000388 + 0x7f * 28 + 18, 7); await riposa()
        v = await J("[...document.querySelectorAll('#eo label')].filter(l=>l.offsetParent).map(l=>l.innerText.split('\\n')[0].trim())"); ok('parametri dell\'oscillatore: %s' % v[-6:-4], v[-6:-4] == ['Colore', 'Forma'])
        # fuori dal pannello
        for n, w, i, v in (('LFO Target OSC', 'Multi', 0x8d, 3), ('Portamento Mode', 'On', 0x1f, 1), ('M.Wheel Assign', 'RESONANCE', 0x74, 17), ('Microtuning', 'USER OCTAVE 2', 0x2a, 135), ('Sub Timbre', 'On', 0x0f, 1), ('Category', 'BASS', 0x1a, 1)): await pg.select_option('#eo select[aria-label="%s"]' % n, label=w); await riposa(); assert L.par(i) == v, (n, L.par(i))
        ok('voci fuori dal pannello', True); r = pg.locator('#eo label', has_text='Program Level').locator('input'); await r.evaluate("e=>{e.value=132;e.dispatchEvent(new Event('input'))}"); await riposa(); ok('Program Level: ' + await T('#da'), L.par(0x21) == 132 and await T('#da') == '+6.0 dB')
        # Main e Sub
        await S_('EDIT TIMBRE', 'SUB').click(); await riposa(); ok('timbro Sub sul display', await T('#ds1') == 'SUB'); m = L.par(0x60, 0); await K_('CUTOFF').focus(); await pg.keyboard.press('Home'); await riposa(); ok('si modifica solo il Sub', L.par(0x60, 1) == 0 and L.par(0x60, 0) == m)
        await S_('EDIT TIMBRE', 'MAIN+SUB').click(); await riposa(); await K_('CUTOFF').focus(); await pg.keyboard.press('End'); await pg.keyboard.press('PageDown'); await riposa(); ok('Main e Sub insieme: %d %d' % (L.par(0x60, 0), L.par(0x60, 1)), L.par(0x60, 0) == L.par(0x60, 1) == 959)
        await pg.fill('#en', 'Nuovo Nome'); await pg.press('#en', 'Enter'); await riposa(); ok('nome', bytes(L.u.mem_read(P0 + 4, 12)) == b'Nuovo Nome  ')
        ok('effetti del Sub: voce spenta finche non si sanno', await pg.is_disabled('#eo select[aria-label="MOD From"]')); L.u.mem_write(0xC079E6A0, bytes(L.u.mem_read(P0, 336))); L.w8(0xC079E6A0 + 41, 3); L.w16(0xC079E6A0 + 42, 77); L.w8(0xC079E6A0 + 62, 1); L.f(SIM['fx_inizio']); L.f(SIM['fx_presi'], 0xC079E6A0)
        await riposa(); await pg.select_option('#eo select[aria-label="MOD From"]', label='Sub'); await riposa(); ok('MOD From Sub', L.par(0x23) == 77 and L.par(0x22) == 3 and L.r(P0 + 69, '<B') == 2 and await K_('MOD EFFECT SPEED').get_attribute('aria-valuenow') == '77'); ok('il display lo dice', await T('#dn') == 'MOD FROM' and await T('#da') == 'Sub')
        await pg.screenshot(path=str(OUT / 'editor2.png'), full_page=True)
        await pg.click('#ea'); await pg.wait_for_timeout(2500); b = bytes(L.u.mem_read(P0, 336)); d = [(i, uno[i], b[i]) for i in range(336) if uno[i] != b[i]]; ok('torna al programma com\'era, con Main, Sub e origine degli effetti: %s' % d, not d)
        # cambio di programma: la pagina lo segue senza scrivere niente
        L.f(0x08044b90); L.w8(P0 + 109, 0); L.nome(b'Secondo'); L.w16(0x2001220c, 200); a = bytes(L.u.mem_read(P0, 336)); await att("document.querySelector('#da').textContent==='Secondo'"); await riposa(); ok('cambio di programma: ' + await T('#dn'), await T('#dn') == 'PROGRAM 201' and bytes(L.u.mem_read(P0, 336)) == a)
        # tutto a caso, poi si torna indietro
        for g in range(40):
            i = rn.choice([0x42, 0x44, 0x49, 0x4a, 0x4c, 0x51, 0x53, 0x5d, 0x61, 0x63, 0x67, 0x6b, 0x71, 0x73, 0x23, 0x30, 0x17, 0x3f, 0x8a, 0x76, 0x0f]); await J("([i,f])=>{const [a,b]=limiti(i);imposta(i,a+(b-a)*f)}", [i, rn.random()]); await pg.wait_for_timeout(rn.choice([0, 5, 40]))
        await pg.wait_for_timeout(1500); ok('40 modifiche veloci: pagina e prologue uguali', bytes(await J('[...prg]')) == bytes(L.u.mem_read(P0, 336))); ok('ed e cambiato qualcosa', bytes(L.u.mem_read(P0, 336)) != a); await pg.click('#ea'); await pg.wait_for_timeout(1500); b = bytes(L.u.mem_read(P0, 336)); ok('torna al programma com\'era: identico', [i for i in range(336) if a[i] != b[i]] == []) if [i for i in range(336) if a[i] != b[i]] == [] else ok('diversi in %s' % [(i, a[i], b[i]) for i in range(336) if a[i] != b[i]], 0)
        # sequencer e lingua
        L.f(SIM['i_grafica']); await pg.click('#ec'); await pg.wait_for_function('!busy'); ok('scollegato', await T('#em') == 'Editor scollegato.' and not await pg.is_disabled('#tb')); await pg.click('#len'); ok('inglese', await T('#ec') == 'Connect the editor' and 'Drag a knob' in await T('#pe')); await pg.click('#li')
        for w, n in ((1280, 'editor_1280'), (1000, 'editor_1000'), (390, 'editor_390')): await pg.set_viewport_size({'width': w, 'height': 1000}); await pg.wait_for_timeout(200); await pg.screenshot(path=str(OUT / (n + '.png')), full_page=True); z = await J('document.documentElement.scrollWidth-innerWidth'); ok('larghezza %d: niente fuori dal bordo (%d)' % (w, z), z <= 0)
        st['dev'] = A; await pg.click('#ec'); await pg.wait_for_function('!busy', timeout=60000); ok('firmware Korg: ' + await T('#em'), 'Serve Prologue MT Lab 1.7' in await T('#em')); ok('nessun errore nella pagina', not er) or print(er)
        await br.close()
rn = random.Random(12)
asyncio.run(main())
