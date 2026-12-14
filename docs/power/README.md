# Wake your PC from the couch

## Before you put the PC to sleep

The Xbox/Guide/Home tap refreshes the display once Linux is awake. If the PC is still asleep, wake it first with the power button or a wake-enabled keyboard.

**For controller wake, enable USB wake from sleep in your BIOS/UEFI** if your motherboard offers that setting. The receiver and USB port must also support wake. [Check the firmware and test USB wake](../../docs/wake.md#check-the-bios-or-uefi-first) before relying on it from the couch.

**We recommend enabling Wake-on-LAN** as a backup if your PC uses Ethernet. [Set up a Home Assistant wake button](../../docs/wake-on-lan.md) to wake the PC from your phone even if the receiver cannot.

## Power on after shutdown

The unreleased source after v0.32.0 checks your motherboard/system and BIOS
against manufacturer documentation automatically. Open **Show power-on
guidance** beside the USB wake controls for the assessment and available
firmware steps. Shutdown power-on and waking from sleep are separate
capabilities. [Read the assessment and testing limits](../power-on.md).

## What we tested

See the [reviewed hardware summary](../controllers/README.md#extended-family) for current observations and the [detailed wake evidence](../hardware-notes.md#usb-wake-observations) for the original ports and connection paths. A successful TV refresh is separate from a confirmed PC wake. Keep untested combinations unverified and [record your own trials](../hardware-notes.md#field-reports) before relying on controller wake.
