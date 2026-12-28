"""Compila firmware/ con clang e produce l'elenco delle modifiche per il guardiano."""
import struct, subprocess
from comune import BASE, BUILD, INTERNA, RADICE, TESTA
FLAG = '--target=armv7em-none-eabi -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -ffreestanding -fno-builtin -Os -Wall -Wextra -Werror -fno-jump-tables -fno-pic -mno-unaligned-access'.split()
INIZIO = 0x08072AC0


def salto(da, a, collega):
    """istruzione Thumb-2 a 4 byte: BL se collega, altrimenti B.W"""
    o = (a & ~1) - (da + 4)
    assert -(1 << 24) <= o < 1 << 24 and not o & 1
    s = o >> 31 & 1; j1 = 1 ^ (o >> 23 & 1) ^ s; j2 = 1 ^ (o >> 22 & 1) ^ s
    return struct.pack('<HH', 0xF000 | s << 10 | o >> 12 & 0x3FF, (0xD000 if collega else 0x9000) | j1 << 13 | j2 << 11 | o >> 1 & 0x7FF)


def compila():
    BUILD.mkdir(exist_ok=True); F = RADICE / 'firmware'; run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True).stdout
    run('clang', *FLAG, '-c', F / 'prologue_lab.c', '-o', BUILD / 'lab.o'); run('clang', *FLAG, '-c', F / 'innesti.S', '-o', BUILD / 'inn.o')
    run('ld.lld', '-T', F / 'lab.ld', BUILD / 'inn.o', BUILD / 'lab.o', '-o', BUILD / 'lab.elf'); run('llvm-objcopy', '-O', 'binary', '-j', '.lab', BUILD / 'lab.elf', BUILD / 'lab.bin')
    simboli = {r.split()[2]: int(r.split()[0], 16) for r in run('llvm-nm', BUILD / 'lab.elf').splitlines()}
    return (BUILD / 'lab.bin').read_bytes(), simboli


def modifiche(korg):
    codice, S = compila(); codice += b'\xff' * (-len(codice) % 4)
    orig = lambda a, n: korg[a - BASE + TESTA:][:n]
    m = [(INIZIO, b'\xff' * len(codice), codice, 'codice aggiunto')]
    # (indirizzo, destinazione Korg attuale, destinazione nuova, BL?)
    for a, prima, nome, bl in ((0x0801ABF6, 0x08027578, 'i_tick', 1), (0x08017814, 0x0801CCE8, 'i_suono', 1), (0x08050FD4, 0x08040A2C, 'i_grafica', 1),
                               (0x08050FAE, 0x0800FFE4, 'i_avvio', 1), (0x08022DD2, 0x08040E34, 'i_tasti', 0), (0x08022E1A, 0x08040FBC, 'i_rotella', 0), (0x080156F6, 0x08014C0C, 'sysex', 0),
                               (0x08017B0C, 0x08040E18, 'i_programma', 1), (0x08017926, 0x080197EC, 'tasto_on', 1), (0x0801795A, 0x080197FA, 'tasto_off', 1),
                               (0x0801796A, 0x080197FA, 'tasto_off', 1), (0x08017972, 0x080197FA, 'tasto_off', 1),
                               (0x08042678, 0x080429A2, 'scegli', 1), (0x08042344, 0x08041BCC, 'preferito', 1), (0x0804243E, 0x08041BCC, 'preferito', 1), (0x0804AF5C, 0x08043644, 'scrivi', 1),
                               (0x0804C048, 0x08043B88, 'voce_leggi', 1), (0x0804C050, 0x08043B58, 'voce_min', 1), (0x0804C058, 0x08043B70, 'voce_max', 1), (0x0804BE6C, 0x08043BA8, 'voce_scrivi', 0), (0x0804BCB4, 0x080418F4, 'voce_testo', 1),
                               (0x080178F0, 0x08016462, 'midi_on', 1), (0x08017916, 0x08016462, 'midi_on', 1), (0x08017872, 0x0801651C, 'midi_off', 1),
                               (0x080178C6, 0x0801651C, 'midi_off', 1), (0x08017934, 0x0801651C, 'midi_off', 1),
                               (0x080120E0, 0x080091F2, 'i_audio', 1), (0x0804CED2, 0x0804361C, 'i_prendi', 1), (0x0804CEF2, 0x08045FB0, 'i_ridai', 1), (0x0804CD38, 0x08045FB0, 'i_ridai', 1), (0x0804C01E, 0x0804CD18, 'i_entra', 1),
                               (0x0804BFAA, 0x080455C8, 'prog_leggi', 1), (0x0804BFB2, 0x0804560C, 'prog_min', 1), (0x0804BFBA, 0x080455F0, 'prog_max', 1), (0x0804BE20, 0x080458D4, 'prog_scrivi', 1), (0x0804BB78, 0x080418F4, 'prog_testo', 1), (0x08049B88, 0x080227E4, 'i_logo', 0), (0x080409F0, 0x0804AEB0, 'i_prima', 1), (0x08050E00, 0x08048D16, 'i_errore', 1)):
        m.append((a, salto(a, prima, bl), salto(a, S[nome], bl), 'raccordo ' + nome))
    m += [(0x08044534, bytes.fromhex('2de9f04f'), salto(0x08044534, S['i_param'], 0), 'raccordo i_param'),
          (0x0801F29C, bytes.fromhex('2de9f84f'), salto(0x0801F29C, S['i_piega'], 0), 'raccordo i_piega'),
          (0x0804596C, bytes.fromhex('2de9f04f'), salto(0x0804596C, S['i_modula'], 0), 'raccordo i_modula'),
          (0x0801A1AA, orig(0x0801A1AA, 6), salto(0x0801A1AA, S['i_tipo'], 0) + b'\x00\xbf', 'raccordo i_tipo'),
          (0x0801AD52, b'\x05\x2a', b'\x0f\x2a', 'ultimo tipo di arpeggio: 15'),
          (0x0804CF1E, b'\x05\x2b', b'\x0f\x2b', 'ultimo tipo nel giro del tasto TYPE'),
          (0x0804CF22, orig(0x0804CF22, 2), b'\x00\x23', 'dopo l\'ultimo tipo si torna al primo'),
          (0x08046624, struct.pack('<I', 0x08068898), struct.pack('<I', S['nomi_tipi'] - 0x10), 'nomi dei tipi')]
    m.append((0x0804110E, bytes.fromhex('93f86450'), salto(0x0804110E, S['i_knob'], 1), 'raccordo i_knob'))
    for a in (0x08015698, 0x080156AE, 0x080156C2):         # Start, Continue, Stop MIDI: ldrb.w r3, [r6, #0x8d]
        m.append((a, bytes.fromhex('96f88d30'), salto(a, S['i_midi'], 1), 'raccordo i_midi'))
    g = 0x080695F4 + 4 * 0x8C                              # GLOBAL 5: da quattro a sette voci
    m += [(g + 4, b'\x04\0\0\0', b'\x07\0\0\0', 'GLOBAL 5: numero di voci'), (g + 0x18, b'\0' * 12, struct.pack('<III', S['nome_voce'], S['nome_voce2'], S['nome_voce3']), 'GLOBAL 5: nomi delle voci aggiunte'),
          (g + 0x40, b'\0' * 6, b'\x19\0\x1a\0\x1b\0', 'GLOBAL 5: numeri delle voci aggiunte')]
    e = 0x08068D34 + 7 * 0x8C                              # PROGRAM EDIT, EFFECTS: da quattro a sei voci
    m += [(e + 4, b'\x04\0\0\0', b'\x06\0\0\0', 'EFFECTS: numero di voci'), (e + 0x18, b'\0' * 8, struct.pack('<II', S['nome_fx1'], S['nome_fx2']), 'EFFECTS: nomi delle voci aggiunte'),
          (e + 0x40, b'\0' * 4, b'\xb0\0\xb1\0', 'EFFECTS: numeri delle voci aggiunte')]
    p = 0x0806EE68 + 0x388 + 0x3F * 28 + 0x12
    m.append((p, b'\x05\x00', b'\x0f\x00', 'valore massimo del parametro tipo'))
    m.append((0x08057F18, struct.pack('<I', 0x08008345), struct.pack('<I', S['vuoto'] | 1), 'compito a vuoto, che misura il tempo libero'))
    assert orig(0x0801A1AA, 2) == b'\x05\x2b' and orig(0x0804CF22, 2) == b'\x53\x1f', (orig(0x0801A1AA, 6).hex(), orig(0x0804CF22, 2).hex())
    return m


if __name__ == '__main__':
    from comune import leggi_korg
    from guardiano import costruisci
    k = leggi_korg(); l = modifiche(k); d = costruisci(k, l)
    for a, p, n, w in l: print('%08x %5d byte  %s' % (a, len(n), w))
    (BUILD / 'prologue_LAB_2.11.vsb').write_bytes(d); print('diversi', sum(x != y for x, y in zip(k, d)))
