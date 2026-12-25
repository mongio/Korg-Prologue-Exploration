"""Costruisce in build/ i VSB e l'installer HTML, partendo dal VSB Korg dell'utente."""
import base64, gzip, hashlib, json
import compila
from comune import BUILD, RADICE, leggi_korg
from guardiano import costruisci
from modifiche import PROVA


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tratti(a, b):
    """differenze come [posizione, base64], unendo quelle vicine"""
    t = []
    for i in range(len(a)):
        if a[i] != b[i]:
            if t and i - t[-1][1] < 16: t[-1][1] = i + 1
            else: t.append([i, i + 1])
    return [[x, base64.b64encode(b[x:y]).decode()] for x, y in t]


def main():
    korg = leggi_korg()
    prova = costruisci(korg, PROVA)
    ritorno = costruisci(korg, [])          # per l'updater Korg, che rifiuta di ricaricare la stessa versione
    lab = costruisci(korg, compila.modifiche(korg))
    pagina = (RADICE / 'installer' / 'modello.html').read_text(encoding='utf-8')
    for segno, valore in (('@@DATI@@', base64.b64encode(gzip.compress(korg, 9, mtime=0)).decode()),
                          ('@@SHA@@', json.dumps({'orig': sha(korg), 'prova': sha(prova), 'lab': sha(lab)})),
                          ('@@PATCH@@', json.dumps({'prova': tratti(korg, prova), 'lab': tratti(korg, lab)}, separators=(',', ':')))):
        assert pagina.count(segno) == 1, segno
        pagina = pagina.replace(segno, valore)
    BUILD.mkdir(exist_ok=True)
    for nome, dati in (('prologue_LAB1.1_2.11.vsb', lab), ('prologue_PROVA_2.11.vsb', prova), ('prologue_ORIGINALE_2.11.vsb', ritorno),
                       ('Prologue-Lab-0.4.html', pagina.encode('utf-8'))):
        (BUILD / nome).write_bytes(dati)
        print(sha(dati), nome)


if __name__ == '__main__':
    main()
