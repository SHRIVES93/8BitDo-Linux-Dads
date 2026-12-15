# Wake your PC from the couch

## Before you put the PC to sleep

The Xbox/Guide/Home tap refreshes the display once Linux is awake. If the PC is still asleep, wake it first with the power button or a wake-enabled keyboard.

**For controller wake, check your exact motherboard's USB-wake instructions.**
The firmware, receiver and USB port must support wake from the sleep state
you use. [Check the firmware and test USB wake](../wake.md#check-the-bios-or-uefi-first)
before relying on it from the couch.

## Choose another way to start

- **Wake-on-LAN** — Use the [hardware research prompt](../wake-on-lan-ai-prompt.md) to check your board, Ethernet adapter and sender. The [NetworkManager and Home Assistant walkthrough](../wake-on-lan.md) covers one setup. Test packet delivery and wake separately.
- **Physical remote** — If you prefer a button, [check the power-switch header, standby power and range](../wake-on-lan.md#physical-remote-power-button). I couldn’t get WOL working on my basement PC. I haven’t tested the remote yet.

## Power on after shutdown

[Check documented USB power-on support](../power-on.md#read-the-result) for your motherboard and BIOS. Test sleep and shutdown separately.

## What we tested

See the [reviewed hardware summary](../controllers/README.md#extended-family) for current observations and the [detailed wake evidence](../hardware-notes.md#usb-wake-observations) for the original ports and connection paths. A successful TV refresh is separate from a confirmed PC wake. Keep untested combinations unverified and [record your own trials](../hardware-notes.md#field-reports) before relying on controller wake.
