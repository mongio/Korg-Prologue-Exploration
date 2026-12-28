#!/bin/sh
# Costruisce tutto e lancia le prove. Serve il VSB Korg: vedi korg/LEGGIMI.md
set -eu
cd "$(dirname "$0")"
python3 tools/costruisci.py
python3 tests/prova_guardiano.py
python3 tests/prova_avvio.py
python3 tests/prova_lab.py
python3 tests/prova_sequenze.py
python3 tests/prova_1_7.py
python3 tests/prova_display.py
python3 tests/prova_carico.py
python3 tests/prova_pagina_carico.py
python3 tests/prova_pagina_editor.py
python3 tests/prova_installer.py
python3 tests/prova_backup.py
python3 tests/prova_librarian.py
python3 tests/prova_blocchi.py
python3 tests/prova_pagina_sequenze.py
python3 tests/prova_pagina_pubblica.py
python3 tests/prova_inglese.py
python3 tests/prova_file_mac.py
for s in normale guasti assente; do python3 tests/prova_mac.py $s; done
