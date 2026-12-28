"""Il firmware del pannello Korg 1.04 in emulazione: riceve i comandi del sistema e restituisce l'immagine del display."""
import struct, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'tools'))
from unicorn import *; from unicorn.arm_const import *
def firmware_pannello():
    """estrae dal file Korg dell'utente il programma del pannello, con la funzione Korg che lo decomprime"""
    from prologue_virtuale import Prologue
    p = Prologue(); CTX, OUT, LUN = 0xC0900000, 0xC0910000, 0xC0920000; o = b''
    assert p.f(0x080239b2, CTX, 0x0805D5F0)
    while len(o) < 44868:
        p.f(0x08023a10, CTX, OUT, LUN); n = p.r(LUN, '<H'); assert n; o += bytes(p.u.mem_read(p.r(OUT), n))
    return o


class Pannello:
    def __init__(s, blob):
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M0)
        u.mem_map(0x08000000,0x10000); u.mem_write(0x08000000,blob)
        u.mem_map(0x20000000,0x4000); u.mem_map(0x40000000,0x30000); u.mem_map(0x48000000,0x2000); u.mem_map(0xe0000000,0x10000)
        u.mem_write(0x20000000,blob[0xaf10:0xaf10+0x30])
        s.oled=bytearray(1024); s.pag=0; s.trasm=0
        R=u.reg_read
        def ret(v=0): u.reg_write(UC_ARM_REG_R0,v); u.reg_write(UC_ARM_REG_PC,R(UC_ARM_REG_LR)|1)
        def cmd(uc,a,n,_):
            b=R(UC_ARM_REG_R0)&255
            if b&0xf0==0xb0: s.pag=b&7
            ret()
        def pagina(uc,a,n,_):
            s.oled[s.pag*128:s.pag*128+128]=uc.mem_read(R(UC_ARM_REG_R0),256)[::2]; s.trasm+=1
            uc.mem_write(0x20000ec8+0xff+8,b'\1'); ret()
        H={0x080031a8:cmd,0x08003278:pagina,0x080033f8:lambda *_:ret(),0x08000544:lambda *_:ret(),0x080032f4:lambda *_:ret(1),0x08003310:lambda *_:ret(),0x080030f8:lambda *_:ret(1)}
        for a,f in H.items(): u.hook_add(UC_HOOK_CODE,f,begin=a,end=a)
        s.f(0x08003820); s.f(0x08003634); s.f(0x08003492,0x20000ec8); s.f(0x08003ca0)
        u.mem_write(0x20000001,b'\1')
        s.byte=0
    def f(s,a,*x):
        u=s.u; u.mem_write(0x20003f00,bytes(16))
        for i,v in enumerate(x): u.reg_write((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)[i],v&0xffffffff)
        u.reg_write(UC_ARM_REG_SP,0x20003f00); u.reg_write(UC_ARM_REG_LR,0x0800fff1); u.emu_start(a|1,0x0800fff0); return u.reg_read(UC_ARM_REG_R0)
    def manda(s,b):
        for x in b: s.f(0x080029d4,x if x<128 else x-256); s.byte+=1
    def gira(s,n=24):
        for _ in range(n): s.f(0x0800350c,0x20000ec8)
    def testo(s):
        """due righe del display per ogni riga di caratteri"""
        P=lambda x,y: s.oled[(y>>3)*128+x]>>(y&7)&1
        return '\n'.join(''.join(' ▀▄█'[P(x,y)|P(x,y+1)<<1] for x in range(128)) for y in range(0,64,2))
    def png(s,nome,k=5):
        from PIL import Image
        im=Image.new('L',(128,64)); im.putdata([255*(s.oled[(y>>3)*128+x]>>(y&7)&1) for y in range(64) for x in range(128)]); im.resize((128*k,64*k),0).save(nome)
