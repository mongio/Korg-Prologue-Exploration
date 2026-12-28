# Full backup from a Mac, before changing firmware

*[Italiano](../BACKUP_DAL_MAC.md)*

> Tested on one prologue-8 with Korg system 2.10 and an Intel iMac running macOS Ventura.

## Why it is needed

With the stock firmware the prologue sends each logue unit as a single SysEx message, which can exceed 37,000 bytes. Its USB queue holds about 1,500: when it runs empty halfway through a message, an extra `F7` reaches the Mac. Chrome treats the message as finished and discards the rest.

Programs, Live Sets and settings are short messages and Chrome reads them correctly. For units, use [`mac/Leggi-unita-prologue.command`](../../mac/Leggi-unita-prologue.command), which receives MIDI without going through the browser and removes the extra `F7` bytes. It works with the stock firmware and sends **read requests only**.

If Prologue Lab 1.1 or later is already installed you can skip this: units arrive in blocks and the page reads them by itself.

## 1. Reading the units

The program speaks Italian. The messages that matter are translated below.

1. Turn the prologue on normally and connect the USB cable. Close Chrome, the Korg Librarian and any other MIDI software.
2. Download `Leggi-unita-prologue.command`. Do not double-click it: macOS may block it.
3. Open **Terminal**, type `bash` and a space, drag the file into the window and press Enter. If macOS asks for access to the Downloads folder, allow it.
4. Wait for the line **«Tutto letto»** ("everything read"). Each unit is read twice and accepted only if the two readings match.

The result is `Prologue_unita_YYYY-MM-DD_HHMM.syx` in your Downloads folder. Keep it: it holds the code of all your units.

If you see «NON LETTA» ("not read"), repeat without playing or touching the controls. Press Ctrl + C to stop the program.

## 2. Creating the full backup

1. Open the [Prologue MT Lab page](https://mongio.github.io/Editor-Lab/prologue-mt-lab/1.7/?lang=en) in Chrome, **Backup** tab.
2. Open “If units arrive split” and choose the `.syx` file.
3. Press **Create the full backup**. The final message must begin with “Full backup”.

The page only uses the code in the file for units whose header matches the one on the prologue. The same file, opened in the **Librarian** before “Read from the prologue”, lets you export and copy units.

## 3. Before updating

1. Copy the `.prologuelab` and `.syx` files to another disk as well.
2. In the **Restore** tab choose the `.prologuelab` file: “Intact file” must appear, with the right number of programs and units.
3. Go on to [Installation and recovery](INSTALLATION.md).

## About the program

The source is [`mac/leggi_unita.c`](../../mac/leggi_unita.c). The `.command` file contains the program already compiled for Intel Macs, with its SHA-256 checked at every start. On Apple Silicon it should run under Rosetta, but this has not been tested.
