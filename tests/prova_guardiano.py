"""Il guardiano accetta la build di prova e rifiuta le modifiche nelle zone protette o non dichiarate."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'tools'))
from comune import BASE, TESTA, leggi_korg
from guardiano import PROTETTE, Rifiutata, costruisci, verifica
from modifiche import PROVA

korg = leggi_korg()
prova = costruisci(korg, PROVA)
print('byte cambiati nella build di prova:', sum(a != b for a, b in zip(korg, prova)))
for lo, hi, nome in PROTETTE:
    for a in (lo, (lo + hi) // 2, hi - 1):
        o = a - BASE + TESTA
        try:
            costruisci(korg, [(a, korg[o:o + 1], bytes([korg[o] ^ 1]), nome)])
        except Rifiutata as e:
            assert 'ZONA PROTETTA' in str(e), e
        else:
            raise SystemExit('NON BLOCCATA: ' + nome)
    print('bloccata:', nome)
for quale, i in (('schede voce/pannello', 0x90000), ('intestazione', 0x40)):
    d = bytearray(prova); d[i] ^= 1
    try:
        verifica(korg, bytes(d), set())
    except Rifiutata as e:
        print('bloccata:', quale, '-', e)
    else:
        raise SystemExit('NON BLOCCATA: ' + quale)
print('OK guardiano')
