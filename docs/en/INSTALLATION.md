# Installation and recovery

*[Italiano](../INSTALLAZIONE.md)*

> Done successfully on one prologue-8, from a Mac running Chrome.

Open the [Prologue MT Lab page](https://mongio.github.io/Editor-Lab/prologue-mt-lab/1.7/?lang=en) in **Chrome** on a Mac or PC. You can also download it and use it offline. The IT/EN switch is at the top right.

The page contains no Korg firmware. To install, download “System Updater 2.10” for Windows from the [Korg site](https://www.korg.com/us/support/download/product/0/778/), even if you use a Mac, and choose the ZIP in the **Firmware** tab. The page only accepts the original file, recognised by its SHA-256 checksum, and applies the changes in your browser. **Keep the ZIP**: you also need it to go back to the original.

## Before you start

1. With the prologue turned on normally, back up your programs and logue units. With the stock Korg firmware and a Mac, follow [Full backup from a Mac](BACKUP_FROM_MAC.md).
2. Turn the prologue on holding **[8]**. System must read 2.10, with no "-" next to panel and voice. Otherwise complete Korg's official update first.
3. On macOS Catalina or later do not use the KORG USB-MIDI Driver: Apple's own is enough.

## Installation

In the **Firmware** tab:

1. Close any other MIDI software and connect the USB cable directly to the computer.
2. Turn the prologue on holding **[6] + [8]**. "Version Up Mode" must appear.
3. Press **Check the connection**. This step only reads.
4. Choose Prologue MT Lab 1.7 and install. Do not turn the prologue off or unplug the cable.
5. When the display shows "Completed!", turn it off and on again.

## If something goes wrong

Turn the prologue off, turn it on holding **[6] + [8]**, choose the Korg file again if you closed the page, repeat the check and install **Korg original 2.10**. If the firmware is incomplete, the page allows nothing else.

Do not use [5] or [6] together with [EXIT] + [SHIFT]: they start the voice and panel updates, for which no recovery has been verified.

## What has been tested

On a real prologue-8: installing Prologue Lab 1.1 from Korg 2.10, then 1.2, 1.3, 1.4, 1.5, a 1.6 test build and Prologue MT Lab 1.7. These installations used the author's personal copy of the page, which already contains the Korg file. Choosing the Korg file yourself has been tested in Chrome and in emulation only.

In emulation, against Korg's own bootloader: installation, return to the original, damaged block, unplugged cable and recovery. Not covered: USB electrical behaviour, power supply, real memory and panel.
