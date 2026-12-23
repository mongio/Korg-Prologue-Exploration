"""Percorsi e lettura del firmware Korg fornito dall'utente."""
import hashlib, os, pathlib

RADICE = pathlib.Path(__file__).resolve().parent.parent
BUILD = RADICE / 'build'
SHA_KORG = '989b5b580f86e69433826296034b5aea073249eb7f11c01ba362d9483cdbdeb8'
BASE = 0x08000000      # indirizzo di partenza della flash interna
TESTA = 0x100          # byte di intestazione del file VSB
INTERNA = 0x80000      # immagine della flash interna
TOTALE = 0xC0000       # interna + archivio delle schede


def leggi_korg():
    p = pathlib.Path(os.environ.get('PROLOGUE_VSB', RADICE / 'korg' / 'prologue_SYSTEM_ver0210.vsb'))
    if not p.is_file():
        raise SystemExit(f'Manca il firmware Korg: {p}\nVedi korg/LEGGIMI.md, oppure indica il file con PROLOGUE_VSB.')
    d = p.read_bytes()
    if hashlib.sha256(d).hexdigest() != SHA_KORG:
        raise SystemExit('Il file non e il firmware Korg prologue 2.10 atteso.')
    return d
