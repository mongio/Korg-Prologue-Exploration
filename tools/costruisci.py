"""Costruisce in build/ i VSB e l'installer HTML, partendo dal VSB Korg dell'utente."""
import base64, gzip, hashlib, json
from comune import BUILD, RADICE, leggi_korg
from guardiano import costruisci
from modifiche import PROVA


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    korg = leggi_korg()
    prova = costruisci(korg, PROVA)
    ritorno = costruisci(korg, [])          # per l'updater Korg, che rifiuta di ricaricare la stessa versione
    diff = [[i, prova[i]] for i in range(len(korg)) if korg[i] != prova[i]]
    pagina = (RADICE / 'installer' / 'modello.html').read_text(encoding='utf-8')
    for segno, valore in (('@@DATI@@', base64.b64encode(gzip.compress(korg, 9, mtime=0)).decode()),
                          ('@@SHA_ORIG@@', sha(korg)), ('@@SHA_PROVA@@', sha(prova)), ('@@PATCH@@', json.dumps(diff))):
        assert pagina.count(segno) == 1, segno
        pagina = pagina.replace(segno, valore)
    BUILD.mkdir(exist_ok=True)
    for nome, dati in (('prologue_PROVA_2.11.vsb', prova), ('prologue_ORIGINALE_2.11.vsb', ritorno),
                       ('Prologue-Lab-Installer.html', pagina.encode('utf-8'))):
        (BUILD / nome).write_bytes(dati)
        print(sha(dati), nome)


if __name__ == '__main__':
    main()
