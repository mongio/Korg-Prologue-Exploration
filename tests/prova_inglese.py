"""La pagina in inglese: stessi giri delle altre prove, raccogliendo ogni testo mostrato. Nessuna parola italiana deve restare."""
import re, sys
sys.argv = ['x']; import prova_backup_comune as C
from prova_backup_comune import *
from comune import leggi_korg; from guardiano import costruisci; from compila import modifiche, compila
K = leggi_korg(); LAB = costruisci(K, modifiche(K)); SIM = compila()[1]
import prova_installer as I
ITA = re.compile(r"[àèéìòùÈ«»]|\b(il|lo|gli|una|di|del|della|dei|dal|dai|nel|nella|sul|che|chi|con|per|non|sono|questo|questa|qui|ora|poi|già|anche|solo|senza|file di|programmi|programma|posizione|posizioni|sequenza|sequenze|modifica|modifiche|scambio|scrivo|leggo|letti|fatto|aperti|vuota|vuoto|prologue si|riprovo|oscillatore|oscillatori|modulazione|modulazioni|riverbero|riverberi|banco|tasto|errore)\b", re.I)
SPIA = """()=>{window.__testi=new Set;const v=()=>{for(const e of document.querySelectorAll('.msg,button,#rl,#bl,#vu,#vl,#tl2,#fwv,#log,h2,h3,p,td,label,summary,legend'))__testi.add(e.innerText);for(const e of document.querySelectorAll('[aria-label],[placeholder]'))__testi.add((e.getAttribute('aria-label')||'')+' '+(e.placeholder||''))};
 new MutationObserver(v).observe(document.body,{subtree:true,childList:true,characterData:true});v();const c=window.confirm;window.confirm=t=>{__testi.add(t);return true}}"""
ESCLUSI = re.compile(r'Lingua / Language|Prologue_unita_|M\d S\d+|S\d \d+')
async def inglese(pg):
    await pg.click('#len'); await pg.evaluate(SPIA)
async def italiano_rimasto(pg):
    t = await pg.evaluate('[...__testi]'); r = []
    for x in t:
        for riga in x.split('\n'):
            riga = ESCLUSI.sub('', riga)
            if ITA.search(riga): r.append(riga)
    return sorted(set(r)), len(t)
async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        # scelta della lingua
        u = (OUT / 'Prologue-MT-Lab-1.7.html').as_uri()
        for loc, giro, atteso in (('it-IT', '', 'it'), ('en-US', '', 'en'), ('de-DE', '', 'en'), ('it-IT', '?lang=en', 'en'), ('en-GB', '?lang=it', 'it')):
            c = await br.new_context(locale=loc); pg = await c.new_page(); await pg.goto(u + giro); ok('lingua %s%s: %s' % (loc, giro, atteso), await pg.evaluate('document.documentElement.lang') == atteso)
            if loc == 'de-DE': await pg.click('#li'); await pg.reload(); ok('la scelta resta', await pg.evaluate('document.documentElement.lang') == 'it')
            await c.close()
        c = await br.new_context(locale='it-IT'); pg = await c.new_page(); await pg.goto(u); await pg.wait_for_timeout(500); prima = await pg.inner_html('main'); await pg.click('#len'); mezzo = await pg.inner_html('main'); await pg.click('#li'); ok('IT, EN, IT: la pagina torna identica', await pg.inner_html('main') == prima != mezzo)
        n = await pg.evaluate("Object.entries(EN).filter(([a,b])=>/^\\s/.test(a)!==/^\\s/.test(b)&&!b.startsWith(',')||/\\s$/.test(a)!==/\\s$/.test(b)).map(x=>x[0])"); ok('spazi coerenti nelle frasi composte', n in ([], ['unità']) or print(n)); await c.close()
        # backup, confronto, ripristino
        A, ua = riempi(1, ogni=8); fa = None; L = Vivo(bytearray(A.ext), LAB, SIM); st = dict(dev=L, trucchi={60: 'bit', 90: 'perde'}); pg, er = await nuova(br, st); await inglese(pg)
        r = await premi(pg, 'bk', 'mb'); ok('backup: ' + r, r.startswith('Full backup: 500 programs and ') and 'is in your downloads folder' in r); fa = st['file'][-1]
        await pg.uncheck('#bp input[value=p]'); await pg.uncheck('#bp input[value="4"]'); r = await premi(pg, 'bk', 'mb'); ok('parziale: ' + r, r.startswith('Backup of modulations, delays and reverbs')); fp = st['file'][-1]
        h = H()
        for i in (5, 130): L.midi(1, h + bytes([0x4c, i & 127, i >> 7]) + pack(programma('CHANGED', i)) + b'\xf7')
        q = unita(4, 'OTHER', 3000, 9); L.midi(1, h + bytes([0x4a, 4, 2]) + pack(len(q).to_bytes(4, 'little') + b'\0' * 4 + q) + b'\xf7'); L.passa(400)
        async def conf(f):
            await pg.click('#tr'); await pg.set_input_files('#rf', str(f)); await pg.wait_for_function("/^(?!Checking)./.test(document.querySelector('#mr1').textContent)"); return await pg.text_content('#mr1'), await premi(pg, 'cf', 'mr2')
        a, b = await conf(fp); print('  ', a); ok('file parziale spiegato', 'partial backup' in a); a, b = await conf(fa); ok('confronto: ' + b, b.startswith('Comparison finished') and a.startswith('Intact file from'))
        r = await premi(pg, 'rg', 'mr3'); ok('ripristino: ' + r[:90], r.startswith('Done.') and programmi(L)[5] == programmi(A)[5])
        # librarian
        await pg.click('#tl'); r = await premi(pg, 'lr', 'ml'); ok('letto: ' + r, r.startswith('Read 500 programs and')); riga = lambda m, s: '#vu > div:nth-child(%d) li:nth-child(%d)' % ([4, 1, 2, 3].index(m) + 1, s + 1)
        await pg.click(riga(4, 0)); await pg.fill('#lq', '3'); await pg.click('#ls'); r = await pg.text_content('#ml'); ok('scambio: ' + r, r.startswith('Swapped Oscillator 1 and Oscillator 3.')); await pg.click(riga(2, 0)); await pg.click('#ld'); await pg.click('#gp'); await pg.click('#pl2 li:nth-child(3)'); await pg.fill('#lq', '9'); await pg.click('#lk'); ok('copia', (await pg.text_content('#ml')).startswith('Copied to slot 9')); await pg.click('#gl')
        await pg.fill('#lq', '9') if await pg.is_visible('#lq') else None; r = await premi(pg, 'lw', 'ml'); ok('scritto: ' + r, r.startswith('Done. Written and read back:') and 'programs' in r or 'program' in r)
        for n, d in (('x.prlgprog', b'PK' + bytes(100)), ('y.syx', b'\xf0\x42\xf7')): (OUT / n).write_bytes(d); await pg.set_input_files('#lfi', str(OUT / n)); await pg.wait_for_timeout(300); ok('rifiuto: ' + await pg.text_content('#ml'), 'Not opened' in await pg.text_content('#ml'))
        # cavo staccato: deve fermarsi subito, senza ritentare
        await pg.click('#tb'); st['trucchi'] = {st['n'] + 40: 'stacca'}; t = time.time(); r = await premi(pg, 'bk', 'mb'); ok('cavo staccato: ' + r, 'disconnected' in r and time.time() - t < 20); v, k = await italiano_rimasto(pg); ok('nessuna parola italiana in %d testi %s' % (k, v[:12]), not v and k > 200); ok('nessun errore nella pagina', not er); await pg.screenshot(path=str(OUT / 'en_backup.png'), full_page=True)
        # installazione, con un blocco guasto e recupero
        st = dict(dev=Boot(chunk=64), foto=0, guasta=20); pg, er = await I.nuova(br, st); await inglese(pg); r = await I.verifica(pg); ok('verifica: ' + r, r.startswith('Prologue found, system 2.10'))
        async def ins(k):
            await pg.check('[value=%s]' % k)
            for i in ('#c1', '#c2'):
                if not await pg.is_checked(i): await pg.check(i)
            await pg.click('#go'); await pg.wait_for_function("!busy", timeout=900000); return await pg.text_content('#m3')
        r = await ins('lab'); ok('blocco guasto: ' + r, 'damaged' in r and 'Don’t panic' in r); st['dev'] = Boot(flash=st['dev'].flash()); r = await I.verifica(pg); print('  ', r); r = await ins('orig'); ok('recupero: ' + r, r.startswith('Done.') and st['dev'].flash() == I.K)
        v, k = await italiano_rimasto(pg); ok('installer: nessuna parola italiana in %d testi %s' % (k, v[:12]), not v); ok('nessun errore nella pagina', not er)
        await br.close()
asyncio.run(main())
