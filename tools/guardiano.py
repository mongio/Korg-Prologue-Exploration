"""Guardiano delle build: accetta solo modifiche dichiarate e mai nelle zone protette."""
import struct
from comune import BASE, TESTA, INTERNA, TOTALE

SOMMA = 0x0807FD00     # parola che compensa la somma a 16 bit dell'immagine interna

PROTETTE = [
    (0x08000000, 0x08008000, 'bootloader e modalita aggiornamento'),
    (0x080239B2, 0x08023B00, 'lettura archivio schede, chiamata dal bootloader'),
    (0x0802862C, 0x08031B00, 'menu di servizio, test e calibrazione'),
    (0x08065DEC, 0x08066F00, 'tabelle del menu di servizio e calibrazione'),
    (0x0806C808, 0x0806D2F0, 'testi di servizio, aggiornamento schede voce/pannello'),
    (0x0807B000, 0x0807CAB0, 'tabelle logue SDK v1'),
    (0x0807FC00, 0x0807FC10, 'versione di sistema'),
]


class Rifiutata(Exception):
    pass


def esige(ok, perche):
    if not ok:
        raise Rifiutata(perche)


def somma16(b):
    return sum(struct.unpack('<%dH' % (len(b) // 2), b)) & 0xFFFF


def costruisci(orig, modifiche, versione=(2, 11)):
    """modifiche: elenco di (indirizzo, byte attesi, byte nuovi, motivo)."""
    d, lecite = bytearray(orig), set()
    for a, prima, dopo, perche in modifiche:
        o = a - BASE + TESTA
        esige(len(prima) == len(dopo), 'lunghezza diversa: ' + perche)
        esige(d[o:o + len(prima)] == prima, 'contenuto inatteso: ' + perche)
        d[o:o + len(dopo)] = dopo
        lecite |= set(range(a, a + len(dopo)))
    d[0x2A:0x2C] = bytes(versione)
    k = SOMMA - BASE + TESTA
    d[k:k + 2] = b'\0\0'
    d[k:k + 2] = struct.pack('<H', -somma16(bytes(d[TESTA:TESTA + INTERNA])) & 0xFFFF)
    d = bytes(d)
    verifica(orig, d, lecite)
    return d


def verifica(orig, d, lecite):
    fine = TESTA + INTERNA
    esige(len(d) == len(orig) == TESTA + TOTALE, 'dimensione')
    esige(d[:0x2A] == orig[:0x2A] and d[0x2C:TESTA] == orig[0x2C:TESTA], 'intestazione alterata')
    esige(d[fine:] == orig[fine:], 'firmware delle schede voce o pannello alterato')
    esige(somma16(d[TESTA:fine]) == 0 and somma16(d[fine:]) == 0, 'somma di controllo')
    for i in range(TESTA, fine):
        if d[i] != orig[i]:
            a = i - TESTA + BASE
            for lo, hi, n in PROTETTE:
                esige(not lo <= a < hi, 'ZONA PROTETTA %08x: %s' % (a, n))
            esige(a in lecite or a in (SOMMA, SOMMA + 1), 'modifica non dichiarata %08x' % a)
