"""Pagina vera in Chrome vero <-> bootloader Korg vero in emulazione (ricezione USB a 64 byte)."""
import asyncio,json,os,sys,time,pathlib
R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'tools')); sys.path.insert(0,str(R/'tests'))
from playwright.async_api import async_playwright
from bootloader_virtuale import Boot,ORIG
T=(R/'build/prologue_MTLAB1.7_2.11.vsb').read_bytes(); K=ORIG[0x100:0x80100]
from finto_midi import FAKE,MAC,ALT
async def nuova(br,st,nomi=MAC,**kw):
    c=await br.new_context(locale='it-IT', viewport=kw.get('vp',{'width':900,'height':1100}),color_scheme=kw.get('cs','light')); pg=await c.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
    async def bm(cable,m):
        st['n']=st.get('n',0)+1
        if st.get('muto'): return []
        if len(m)>1000:
            i=m[7]<<21|m[8]<<14|m[9]<<7|m[10]
            if st.get('guasta')==i: m[300]^=1; st['guasta']=None
            if st.get('stacca')==i: st['stacca']=None; await pg.evaluate('__stacca()'); return []
            st['foto'] and i==st['foto'] and await pg.screenshot(path=str(R/'build/corso.png'))
        return [[c,list(b)] for c,b in st['dev'].midi(cable,m)]
    await pg.expose_function('bootMidi',bm); await pg.add_init_script('window.__nomi='+json.dumps(nomi)+';'+FAKE)
    await pg.goto((R/'build/Prologue-MT-Lab-1.7-personale.html').as_uri()); await pg.wait_for_function("document.querySelector('#m1').textContent.startsWith('File')",timeout=60000); await pg.click('#tf')
    st['sec']=await pg.evaluate('isSecureContext'); return pg,errs
async def verifica(pg):
    await pg.click('#link'); await pg.wait_for_function("!busy",timeout=60000); return await pg.text_content('#m2')
async def installa(pg,k):
    await pg.check(f'[value={k}]')
    for i in('#c1','#c2'):
        if not await pg.is_checked(i): await pg.check(i)
    await pg.click('#go'); await pg.wait_for_function("!busy && !document.querySelector('#m3').textContent.startsWith('Ult') && document.querySelector('#m3').textContent",timeout=900000); return await pg.text_content('#m3')
def ok(n,c): print(('OK   ' if c else 'ERRORE ')+n,flush=True); assert c
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        st=dict(dev=Boot(chunk=64),foto=300); e0=bytes(st['dev'].ext); t=time.time()
        pg,er=await nuova(br,st); ok('contesto sicuro da file locale',st['sec'])
        r=await verifica(pg); ok('verifica: '+r[:60],r.startswith('Prologue trovato, sistema 2.10')); ok('la sola verifica non scrive niente',st['dev'].flash()==K and not st['dev'].erased)
        await pg.screenshot(path=str(R/'build/pronto.png'))
        r=await installa(pg,'lab'); d=st['dev']; print('  ',r[:90],'| %.0f s'%(time.time()-t))
        ok('PROLOGUE LAB installato: flash identica al file',d.flash()==T[0x100:0x80100]); ok('bootloader mai cancellato',min(d.erased)>=4 and not d.bad)
        ok('memoria esterna: archivio corretto',bytes(d.ext[0x3c0000:])==T[0x80100:]); ok('programmi e unita: resto della memoria esterna intatto',bytes(d.ext[:0x3c0000])==e0[:0x3c0000])
        ok('display finale: '+d.display[-1],d.display[-1]=='Completed!'); await pg.screenshot(path=str(R/'build/fatto.png')); ok('nessun errore nella pagina',not er)
        fl=d.flash()
        # ritorno all'originale, nomi porte diversi
        st=dict(dev=Boot(flash=fl),foto=0); pg,er=await nuova(br,st,ALT); r=await verifica(pg); ok('nomi porte alternativi riconosciuti',r.startswith('Prologue trovato'))
        r=await installa(pg,'orig'); ok('ORIGINALE: identico a Korg 2.10',st['dev'].flash()==K and r.startswith('Fatto'))
        # blocco guasto
        st=dict(dev=Boot(),foto=0,guasta=333); pg,er=await nuova(br,st); await verifica(pg); r=await installa(pg,'lab'); ok('blocco guasto fermato: '+r[:70],'danneggiato' in r); await pg.screenshot(path=str(R/'build/errore.png'))
        fl=st['dev'].flash(); st['dev']=Boot(flash=fl); r=await verifica(pg); ok('dopo riaccensione: '+r[:50],r.startswith('Prologue trovato')); r=await installa(pg,'orig'); ok('recupero completo',st['dev'].flash()==K)
        # cavo staccato con firmware incompleto
        st=dict(dev=Boot(),foto=0,stacca=480); pg,er=await nuova(br,st); await verifica(pg); r=await installa(pg,'lab'); ok('cavo staccato: '+r[:40],'scollegato' in r)
        st['dev']=Boot(flash=st['dev'].flash()); await pg.evaluate('__attacca()'); r=await verifica(pg); ok('firmware incompleto riconosciuto: '+r[:60],'incompleto' in r)
        await pg.click('[value=lab]'); ok('con firmware incompleto solo originale',await pg.is_checked('[value=orig]')); r=await installa(pg,'orig'); ok('recupero completo',st['dev'].flash()==K)
        # acceso normalmente / versione vecchia
        st=dict(dev=None,foto=0,muto=True); pg,er=await nuova(br,st); r=await verifica(pg); ok('acceso normalmente: '+r[:70],'modalità aggiornamento' in r)
        o=bytearray(K); o[0x7fc0c:0x7fc0e]=b'\2\0'; st=dict(dev=Boot(flash=o),foto=0); pg,er=await nuova(br,st); r=await verifica(pg); ok('versione vecchia bloccata: '+r[:40],'2.00' in r and await pg.is_disabled('#go'))
        st=dict(dev=Boot(),foto=0); pg,er=await nuova(br,st,vp={'width':390,'height':800},cs='dark'); await pg.screenshot(path=str(R/'build/scuro.png'),full_page=True); ok('nessuno scorrimento orizzontale',await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        await br.close()
if __name__ == "__main__": asyncio.run(main())
