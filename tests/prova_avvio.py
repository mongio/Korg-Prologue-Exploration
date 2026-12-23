"""Avvio dal reset con il bootloader Korg vero: con i tasti giusti si entra in aggiornamento
anche se il programma principale e cancellato o azzerato."""
import struct,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'))
from comune import leggi_korg
from unicorn import *
from unicorn.arm_const import *
IMG=leggi_korg()[0x100:0x80100]
def run(app,keys,label,maxins=6_000_000):
    fl=bytearray(IMG)
    if app=='erased': fl[0x8000:0x80000]=b'\xff'*(0x80000-0x8000)
    if app=='zero':   fl[0x8000:0x80000]=b'\0'*(0x80000-0x8000)
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
    u.mem_map(0x08000000,0x100000); u.mem_write(0x08000000,bytes(fl)+b'\xff'*0x80000)
    u.mem_map(0x20000000,0x40000); u.mem_map(0x10000000,0x10000)
    u.mem_map(0x40000000,0x10000000); u.mem_map(0x50000000,0x1000000); u.mem_map(0xe0000000,0x100000)
    st={'t':0,'tx':[],'q':[],'n':0,'end':None,'polls':0}
    def rd(uc,acc,a,sz,v,_):
        if a==0x40000c24: st['t']+=0x60; uc.mem_write(a,struct.pack('<I',st['t']&0xffffffff))
        elif a==0x40011400: uc.mem_write(a,struct.pack('<I',0xffffffff))
        elif a==0x40011404:
            b=st['q'].pop(0) if st['q'] else 0x87
            uc.mem_write(a,struct.pack('<I',b))
        elif a==0x40023800:
            r=struct.unpack('<I',uc.mem_read(a,4))[0]; r|=(r&0x15010001)<<1; uc.mem_write(a,struct.pack('<I',r))
        elif a==0x40023808:
            r=struct.unpack('<I',uc.mem_read(a,4))[0]; r=(r&~0xc)|((r&3)<<2); uc.mem_write(a,struct.pack('<I',r))
        elif a==0x40007004: uc.mem_write(a,struct.pack('<I',0xffffffff))
        elif a in(0x42410210,0x42410214): uc.mem_write(a,b'\x01')
        elif a==0x40023874: uc.mem_write(a,struct.pack('<I',3))
        elif a==0x40020810: uc.mem_write(a,struct.pack('<I',0))
    def wr(uc,acc,a,sz,v,_):
        if a==0x40011404: st['tx'].append(v&0xff)
    u.hook_add(UC_HOOK_MEM_READ,rd,begin=0x40000000,end=0x5fffffff)
    u.hook_add(UC_HOOK_MEM_WRITE,wr,begin=0x40000000,end=0x5fffffff)
    # RDR (0x40011404): risposta del pannello decisa da keys
    def code(uc,a,s,_):
        if a in(0x080000da,): st['end']='-> avvio normale (entra nel programma principale)'; uc.emu_stop()
        elif a==0x200001c0: st['end']='-> MODALITA AGGIORNAMENTO, r0=%d'%uc.reg_read(UC_ARM_REG_R0); uc.emu_stop()
        elif 0x08008000<=a<0x08080000: st['end']='!! ha usato codice del programma a %08x'%a; uc.emu_stop()
        elif a==0x08000928: uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
        elif a==0x08000748: st['t']+=0x100000
        elif a==0x08000624:   # lettura messaggio dal pannello: buffer r0, lung r1
            buf=uc.reg_read(UC_ARM_REG_R0); n=uc.reg_read(UC_ARM_REG_R1); st['polls']+=1
            if n==5:  m=bytes([0x86,3,0x10,0x10,2])
            else:     m=bytes([0x86,13,0x11])+bytes((int.from_bytes(keys,'little')>>(7*i))&0x7f for i in range(10))
            uc.mem_write(buf,m); uc.reg_write(UC_ARM_REG_R0,1); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    for x,y in ((0x080000da,0x080000da),(0x08000624,0x08000624),(0x08000928,0x08000928),(0x08000748,0x08000748),(0x200001c0,0x200001c0),(0x08008000,0x0807ffff)): u.hook_add(UC_HOOK_CODE,code,begin=x,end=y)
    def inv(uc,acc,a,sz,v,_): st['end']='mem non valida %08x pc=%08x'%(a,uc.reg_read(UC_ARM_REG_PC)); return False
    u.hook_add(UC_HOOK_MEM_INVALID,inv)
    u.reg_write(UC_ARM_REG_SP,0x20015bdc)
    try: u.emu_start(0x08000051,0,count=maxins)
    except UcError as e: st['end']=(st['end'] or '')+' err %s pc=%08x'%(e,u.reg_read(UC_ARM_REG_PC))
    r=st['end'] or 'timeout'
    print('%-44s %s  (letture pannello %d)'%(label,st['end'] or 'timeout pc=%08x'%u.reg_read(UC_ARM_REG_PC),st['polls']))
    return r
if __name__=='__main__':
    no=bytes(8); a=bytes([2,0,2,0,0,0,0,0]); b=bytes([8,8,2,0,0,0,0,0])
    for app in ('ok','erased','zero'):
        assert 'AGGIORNAMENTO' not in run(app,no,app+' / nessun tasto')
        for k,n in ((a,'A'),(b,'B')): assert 'AGGIORNAMENTO' in run(app,k,app+' / combinazione '+n)
    print('OK avvio')
