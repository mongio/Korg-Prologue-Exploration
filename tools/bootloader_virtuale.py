"""Prologue virtuale in modalita aggiornamento.

Esegue in Unicorn il bootloader Korg preso dal VSB dell'utente, ciclo USB-MIDI compreso.
Flash interna ed esterna sono simulate. USB elettrico, alimentazione e pannello non lo sono.
"""
import struct
from unicorn import *
from unicorn.arm_const import *
from comune import leggi_korg
ORIG=leggi_korg()
SEC=[0,0x4000,0x8000,0xc000,0x10000,0x20000,0x40000,0x60000,0x80000]
class Boot:
    def __init__(s,flash=None,ext=None,chunk=0x4000):
        s.chunk=chunk; s.rx=bytearray(); s.tx=[]; s.empty=0; s.display=[]; s.erased=[]; s.exter=[]; s.bad=0
        s.ext=ext if ext is not None else bytearray(b'\xAA'*0x400000)
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
        fl=bytes(flash) if flash is not None else ORIG[0x100:0x80100]
        u.mem_map(0x08000000,0x100000); u.mem_write(0x08000000,fl+b'\xff'*0x80000)
        u.mem_map(0x20000000,0x40000); u.mem_map(0x40000000,0x100000); u.mem_map(0x42000000,0x2000000); u.mem_map(0xe0000000,0x100000); u.mem_map(0x60000000,0x2000)
        u.mem_write(0x20000000,fl[0xc00:0x8000])       # il bootloader copia se stesso dalla flash
        u.mem_write(0x60000000,struct.pack('<16I',*[0x60000101+0x10*i for i in range(16)])); u.mem_write(0x200057b8,struct.pack('<I',0x60000000))
        u.mem_write(0x60001000,struct.pack('<16I',*[0x60001101+0x10*i for i in range(16)])); u.mem_write(0x2000ddf0,struct.pack('<I',0x60001000))
        R=u.reg_read
        def ret(v=None):
            if v is not None: u.reg_write(UC_ARM_REG_R0,v)
            u.reg_write(UC_ARM_REG_PC,R(UC_ARM_REG_LR)|1)
        def hk(uc,a,n,_):
            if a==0x20002c00:
                p=R(UC_ARM_REG_R1); t=bytes(uc.mem_read(p,24)).split(b'\0')[0]
                s.display.append(t.decode('latin1')); ret(0)
            elif a==0x60000170: x=R(UC_ARM_REG_R1); s.exter.append(x); s.ext[x:x+0x10000]=b'\xff'*0x10000; ret(0)
            elif a==0x60000140:
                x,b,n=R(UC_ARM_REG_R1),R(UC_ARM_REG_R2),R(UC_ARM_REG_R3); s.ext[x:x+n]=uc.mem_read(b,n); ret(0)
            elif a==0x60001100+0x10*7:                 # ricezione USB
                n=min(len(s.rx),s.chunk)
                if n: uc.mem_write(R(UC_ARM_REG_R1),bytes(s.rx[:n])); del s.rx[:n]; s.empty=0; ret(n)
                else:
                    s.empty+=1
                    if s.empty>4: uc.emu_stop()
                    else: ret(0)
            elif a==0x60001100:                        # trasmissione USB
                b=bytes(uc.mem_read(R(UC_ARM_REG_R1),R(UC_ARM_REG_R2))); s.tx.append(b); ret(0)
            else: ret(0)
        for a in (0x20001160,0x20002c00,0x20003ed8,0x20003f50,0x20003d1c,0x20003bc0): u.hook_add(UC_HOOK_CODE,hk,begin=a,end=a)
        u.hook_add(UC_HOOK_CODE,hk,begin=0x60000100,end=0x60001fff)
        def cr(uc,acc,a,z,v,_):
            if v&0x10000 and not v&0x80000000:
                n=(v>>3)&0x1f; s.erased.append(n); uc.mem_write(0x08000000+SEC[n],b'\xff'*(SEC[n+1]-SEC[n]))
        u.hook_add(UC_HOOK_MEM_WRITE,cr,begin=0x40023c10,end=0x40023c13)
        u.hook_add(UC_HOOK_MEM_READ,lambda uc,acc,a,z,v,_:uc.mem_write(0x40023c0c,b'\0'*4),begin=0x40023c0c,end=0x40023c0f)
        def fw(uc,acc,a,z,v,_):
            if uc.mem_read(a,z)!=b'\xff'*z: s.bad+=1
        u.hook_add(UC_HOOK_MEM_WRITE,fw,begin=0x08000000,end=0x080fffff)
        u.reg_write(UC_ARM_REG_SP,0x20038000); u.reg_write(UC_ARM_REG_R4,0x20005500); u.reg_write(UC_ARM_REG_R5,0x2001f000)
        u.mem_write(0x20005500+0x2bc,b'\0'); s.pc=0x200047c4; s.run()
    def run(s):
        s.empty=0; s.u.emu_start(s.pc|1,0xffffffff)
        s.pc=0x200048c2                                # riprende dal ciclo principale
    def flash(s): return bytes(s.u.mem_read(0x08000000,0x80000))
    def midi(s,cable,msg):
        """messaggio SysEx dal computer sul cavo indicato -> risposte [(cavo,bytes)]"""
        b=bytearray(); m=bytes(msg)
        for i in range(0,len(m),3):
            g=m[i:i+3]; last=i+3>=len(m)
            cin=(4+len(g)) if last else 4
            b+=bytes([cable<<4|cin])+g+b'\0'*(3-len(g))
        s.rx+=b; s.tx.clear(); s.run(); out={}
        res=[]
        for t in s.tx:
            for i in range(0,len(t)-3,4):
                h=t[i]; n={4:3,5:1,6:2,7:3}.get(h&15,0)
                if n:
                    out.setdefault(h>>4,bytearray()).extend(t[i+1:i+1+n])
                    if h&15!=4: res.append((h>>4,bytes(out.pop(h>>4))))
        return res
if __name__=='__main__':
    b=Boot(chunk=64); H=b'\xf0\x42\x23\x00\x01\x4b'
    print(b.display)
    for n,m in (('id',b'\x10\0'),('versione',b'\2\0'),('parametri',b'\0')): print(n,[(c,r.hex(' ')) for c,r in b.midi(1,H+m+b'\xf7')])
    print('cavo 0',b.midi(0,H+b'\2\0\xf7'))
