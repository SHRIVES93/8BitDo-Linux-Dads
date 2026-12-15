# Wake your PC from the couch

## Before you put the PC to sleep

The Xbox/Guide/Home tap refreshes the display once Linux is awake. If the PC is still asleep, wake it first with the power button or a wake-enabled keyboard.

**For controller wake, check your exact motherboard's USB-wake instructions.**
The firmware, receiver and USB port must support wake from the sleep state
you use. [Check the firmware and test USB wake](../wake.md#check-the-bios-or-uefi-first)
before relying on it from the couch.

## Choose another way to start

**Wake-on-LAN is hardware dependent.** Start with the
[copyable AI research prompt](../wake-on-lan-ai-prompt.md) to identify your
board, Ethernet adapter, software and sender path. The
[NetworkManager/Home Assistant walkthrough](../wake-on-lan.md) is an optional
next step for matching setups. Enabled settings, packet delivery and actual
wake are separate results.

The maintainer did not get WOL working and has chosen a
[physical remote power button](../wake-on-lan.md#physical-remote-power-button)
for the basement PC and long HDMI run to the living-room TV. That remote has
**not been tested**. A compatible power-switch receiver needs the correct
header connection, standby power and reception through the actual rooms.
You can choose that route without continuing WOL troubleshooting.

## Power on after shutdown

The unreleased source after v0.32.0 checks your motherboard/system and BIOS
against manufacturer documentation automatically. Open **Show power-on
guidance** beside the USB wake controls for the assessment and available
firmware steps. Shutdown power-on and waking from sleep are separate
capabilities. [Read the assessment and testing limits](../power-on.md).

## What we tested

See the [reviewed hardware summary](../controllers/README.md#extended-family) for current observations and the [detailed wake evidence](../hardware-notes.md#usb-wake-observations) for the original ports and connection paths. A successful TV refresh is separate from a confirmed PC wake. Keep untested combinations unverified and [record your own trials](../hardware-notes.md#field-reports) before relying on controller wake.
