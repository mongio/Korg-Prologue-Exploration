#!/bin/bash
# Costruisce da Linux il programma per Mac Intel (gira anche su Apple Silicon con Rosetta) e lo mette in uno script
set -e; cd "$(dirname "$0")"; T=../build/mac; S=$T/sdk; mkdir -p $S/usr/lib $S/System/Library/Frameworks/{CoreMIDI,CoreFoundation}.framework
tbd() { printf -- "--- !tapi-tbd\ntbd-version: 4\ntargets: [ x86_64-macos ]\ninstall-name: '%s'\nexports:\n  - targets: [ x86_64-macos ]\n    symbols: [ %s ]\n...\n" "$1" "$2"; }
tbd /usr/lib/libSystem.B.dylib "dyld_stub_binder, _printf, _usleep, _fopen, _fwrite, _fclose, _fflush, _memcpy, _memset, _bzero" > $S/usr/lib/libSystem.tbd
tbd /System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation "_CFStringCreateWithCString, _CFStringGetCString" > $S/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation.tbd
tbd /System/Library/Frameworks/CoreMIDI.framework/Versions/A/CoreMIDI "_MIDIClientCreate, _MIDIInputPortCreate, _MIDIOutputPortCreate, _MIDIPortConnectSource, _MIDISend, _MIDIGetNumberOfSources, _MIDIGetNumberOfDestinations, _MIDIGetSource, _MIDIGetDestination, _MIDIObjectGetStringProperty" > $S/System/Library/Frameworks/CoreMIDI.framework/CoreMIDI.tbd
clang --target=x86_64-apple-macos10.15 -O1 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -c leggi_unita.c -o $T/leggi.o
PATH=$PATH:/usr/lib/llvm-18/bin; ld64.lld -arch x86_64 -platform_version macos 10.15 13.0 -syslibroot $S -L$S/usr/lib -F$S/System/Library/Frameworks -lSystem -framework CoreFoundation -framework CoreMIDI -no_fixup_chains $T/leggi.o -o $T/leggi_unita
H=$(sha256sum $T/leggi_unita | cut -d' ' -f1)
{ cat <<X
#!/bin/bash
# Legge le unita logue del Korg prologue e le salva in un file .syx nella cartella Download.
# Manda solo richieste di lettura. Sorgente: mac/leggi_unita.c nel repository Korg-Prologue-Exploration.
D=\$(mktemp -d) || exit 1; trap 'rm -rf "\$D"' EXIT
base64 -D > "\$D/leggi" <<'FINE'
X
base64 -w 76 $T/leggi_unita
cat <<X
FINE
[ "\$(shasum -a 256 "\$D/leggi" | cut -d' ' -f1)" = "$H" ] || { echo "Il file scaricato e rovinato: scaricalo di nuovo."; exit 1; }
chmod +x "\$D/leggi"; "\$D/leggi" "\$HOME/Downloads/Prologue_unita_\$(date +%Y-%m-%d_%H%M).syx"
X
} > ../build/Leggi-unita-prologue.command
ls -l $T/leggi_unita ../build/Leggi-unita-prologue.command
