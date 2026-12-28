"""Prologue virtuale acceso normalmente: esegue in Unicorn le funzioni SysEx originali Korg 2.10.

Ricezione, controlli, CRC, risposte e scrittura in flash sono codice Korg. Sono finti: USB elettrico,
display, suono, sistema operativo e chip della memoria esterna. Il tempo scorre con le chiamate a passa().
"""
import struct, zlib
from unicorn import *
from unicorn.arm_const import *
from comune import leggi_korg
CH = 0x20014638
MODULI = {1: (0x1E0000, 0x2000, 16), 2: (0x210000, 0x4000, 8), 3: (0x240000, 0x4000, 8), 4: (0x280000, 0x9000, 16)}   # inizio, passo, posizioni


def programma(nome, seme=0):
    b = bytearray((i * 7 + seme * 13) & 0xff for i in range(336))
    b[:4] = b'PROG'; b[4:16] = nome.encode('latin1')[:12].ljust(12, b'\0'); b[332:] = b'PRED'
    return bytes(b)


def unita(modulo, nome, n, seme=1):
    """unita logue finta, con intestazione da 1 KB valida e n byte di codice"""
    h = bytearray(1024)
    struct.pack_into('<HIIII14sI', h, 0, 1 << 8 | modulo, 0x010100, 0x4d415249, seme, 0x010000, nome.encode(), 0)
    struct.pack_into('<I', h, 0x3fc, n)
    return bytes(h) + bytes((i * i + seme * 31) >> 3 & 0xff for i in range(n))


class Prologue:
    def __init__(s, ext=None, base_programmi=0, immagine=None):
        s.tx = []; s.scritte = []; s.cancellate = []; s.errori = []; s.popup = []; s.out = {}; s.lento = 0; s.libero = 120
        s.ext = ext if ext is not None else bytearray(b'\xff' * 0x400000)
        P = (immagine or leggi_korg())[0x100:0x80100]
        u = s.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
        u.mem_map(0x08000000, 0x100000); u.mem_write(0x08000000, P + b'\xff' * 0x80000)
        u.mem_map(0x20000000, 0x40000); u.mem_map(0x40000000, 0x100000); u.mem_map(0x42000000, 0x2000000)
        u.mem_map(0xe0000000, 0x100000); u.mem_map(0xc0000000, 0x1000000)
        u.mem_write(0x20000000, P[0x6EE68:0x6EE68 + 0x3C50])       # dati iniziali, come li copia il bootloader
        u.reg_write(UC_ARM_REG_CONTROL, 0)
        # coprocessore matematico attivo
        u.mem_write(0xE000ED88, struct.pack('<I', 0xF << 20)); u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        s.w32(CH + 0xc, 0x40000000)                                 # contatore da 1 MHz
        s.w8(0x20005c28 + 0x82c, 1)                                 # cavo USB collegato
        R = u.reg_read
        def ret(v=0): u.reg_write(UC_ARM_REG_R0, v & 0xffffffff); u.reg_write(UC_ARM_REG_PC, R(UC_ARM_REG_LR) | 1)
        def a3(): return R(UC_ARM_REG_R0), R(UC_ARM_REG_R1), R(UC_ARM_REG_R2)
        def legge(uc, a, n, _): x, b, k = a3(); uc.mem_write(b, bytes(s.ext[x:x + k])); ret(0)
        def scrive(uc, a, n, _):
            x, b, k = a3(); d = uc.mem_read(b, k); s.scritte.append((x, k))
            if any(o & v != v for o, v in zip(s.ext[x:x + k], d)): s.errori.append('scrittura su area non cancellata %x' % x)
            if getattr(s, 'guasto', None) and s.guasto(x): ret(1); return
            s.ext[x:x + k] = d; ret(0)
        def cancella(uc, a, n, _): x = R(UC_ARM_REG_R0) << 12; s.cancellate.append(x); s.ext[x:x + 4096] = b'\xff' * 4096; ret(0)
        def manda(uc, a, n, _):
            c, b, _x = a3(); q = s.out.setdefault(c, bytearray())
            if b & 255 == 0xf0 and q: s.tx.append((c, bytes(q))); q.clear()      # prima c'era un messaggio breve: un CC, per esempio
            q.append(b & 255)
            if b & 255 == 0xf7: s.tx.append((c, bytes(q))); q.clear()
            ret(1)
        def scritta(uc, a, n, _):
            s.popup.append(bytes(uc.mem_read(R(UC_ARM_REG_R1), 24)).split(b'\0')[0].decode('latin1')); ret(0)
        zero = lambda *_: ret(0)
        def vuoto(v): return lambda *_: ret(v)
        H = {0x080170e0: legge, 0x080171a8: scrive, 0x08017264: cancella, 0x080172d0: zero, 0x08016b58: manda, 0x08047da0: scritta,
             0x08016f3c: lambda *_: ret(s.libero), 0x080167e4: vuoto(120), 0x0801680c: vuoto(1), 0x08016864: vuoto(1)}
        for a in (0x0804c088, 0x0804cf98, 0x0804cdf4, 0x0804cda4, 0x08008f30, 0x08008f74, 0x08008ebc, 0x08008a3a, 0x08045efc, 0x08049f68, 0x08049f8c, 0x08017b5c, 0x0804791c, 0x0804160c,
                  0x0804d0a6, 0x080547ac, 0x0804c34a, 0x0804fc24, 0x0804fc64, 0x080416d0, 0x0804ddcc, 0x08042844, 0x08022bdc): H[a] = zero
        s.finti = H
        for a, f in H.items(): u.hook_add(UC_HOOK_CODE, f, begin=a, end=a)
        # periferica CRC dello STM32
        s.crc = 0xffffffff
        T = []
        for i in range(256):
            c = i << 24
            for _ in range(8): c = (c << 1 ^ 0x04C11DB7 if c & 0x80000000 else c << 1) & 0xffffffff
            T.append(c)
        def crcw(uc, acc, a, z, v, _):
            if a == 0x40023008: s.crc = 0xffffffff
            else:
                c = s.crc ^ (v & 0xffffffff)
                for _i in range(4): c = (c << 8 & 0xffffffff) ^ T[c >> 24]
                s.crc = c
        u.hook_add(UC_HOOK_MEM_WRITE, crcw, begin=0x40023000, end=0x4002300b)
        u.hook_add(UC_HOOK_MEM_READ, lambda uc, acc, a, z, v, _: uc.mem_write(0x40023000, struct.pack('<I', s.crc)), begin=0x40023000, end=0x40023003)
        s.w16(0x200115bc + 2, base_programmi)
        s.ora = 0
        s.f(0x0801341e)                                             # carica le unita dalla flash
        if s.f(0x080430a8) & 1:                                     # impostazioni: se mancano le crea, come al primo avvio
            for a in (0x080439f0, 0x08043a60, 0x08043a8c): s.f(a)
            for a, n, testa, coda in ((0x08043b30, 0x20, b'PDSH', b'PDSF'), (0x08043b28, 0x20, b'CALB', b'CALE'), (0x0804efc8, 0x9f0, b'TUNE', b'TUNF')):
                p = s.f(a); u.mem_write(p, testa); u.mem_write(p + n - 4, coda)
                if testa == b'CALB': u.mem_write(p + 4, bytes(range(0xA0, 0xB8)))          # calibrazione riconoscibile
            s.w8(0x200115bc + 0x18, 0); s.f(0x08043258)
            assert not s.f(0x080430a8) & 1
        else: s.f(0x08043420)
        s.w8(0x200115bc + 0x18, 0); s.w32(0x200115bc + 4, 4); s.w16(0x200115bc + 8, 0xffff)
        s.w16(0x20000380, 0xffff)
        s.scritte.clear(); s.cancellate.clear()

    def w8(s, a, v): s.u.mem_write(a, bytes([v]))
    def w16(s, a, v): s.u.mem_write(a, struct.pack('<H', v))
    def w32(s, a, v): s.u.mem_write(a, struct.pack('<I', v))
    def r(s, a, f='<I'): return struct.unpack(f, bytes(s.u.mem_read(a, struct.calcsize(f))))[0]

    def f(s, a, *arg):
        u = s.u
        for q, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), arg): u.reg_write(q, v)
        u.reg_write(UC_ARM_REG_SP, 0x2003f000); u.reg_write(UC_ARM_REG_LR, 0x080FF001)
        u.emu_start(a | 1, 0x080FF000)
        return u.reg_read(UC_ARM_REG_R0)

    def giro(s):
        """un giro dei due compiti Korg: MIDI e salvataggi"""
        s.ora += 200; s.w32(0x40000024, s.ora)
        s.f(0x080158e0); s.f(0x0804375c)
        if s.r(0x2001149c + 6, '<B') in (3, 4):                     # schermata di trasferimento: si chiude da sola
            n = s.r(0x2001149c + 0xf0, '<H')
            if n: s.w16(0x2001149c + 0xf0, n - 1)
            else: s.w8(0x2001149c + 6, 0)

    def passa(s, n):
        for _ in range(n): s.giro()

    def midi(s, cavo, msg, giri=4):
        for b in bytes(msg):
            for _ in range(50):
                if s.f(0x0801532c, cavo, b) & 0xff: break
                s.giro()
            else: raise RuntimeError('byte mai accettato')
        quiete = 0
        while quiete < giri:
            n = sum(map(len, s.out.values())) + len(s.tx); s.giro()
            occupato = any(s.r(0x20005680 + 0x58 + 16 * p) & 0xffff or s.r(0x20005680 + 0x64 + 16 * p, '<H') for p in (0,)) or s.r(0x20005680 + 0x79, '<B')
            quiete = 0 if occupato or n != sum(map(len, s.out.values())) + len(s.tx) else quiete + 1
        t, s.tx = s.tx, []
        return t


if __name__ == '__main__':
    p = Prologue(); H = b'\xf0\x42\x30\x00\x01\x4b'
    for n, m in (('identita', b'\xf0\x7e\x7f\x06\x01\xf7'), ('API', H + b'\x17\xf7'), ('generali', H + b'\x0e\xf7'), ('live set', H + b'\x16\xf7'),
                 ('moduli', H + b'\x18\x04\xf7'), ('slot vuoto', H + b'\x19\x04\x00\xf7'), ('scala', H + b'\x14\x00\xf7'), ('ottava', H + b'\x15\x00\xf7'), ('programma', H + b'\x1c\x00\x00\xf7')):
        for c, r in p.midi(1, m): print(n, 'cavo', c, len(r), r[:24].hex(' '))
    print(p.popup, p.scritte, p.cancellate, p.errori)
