# Wake your PC from the couch

## Before you put the PC to sleep

The Xbox tap refreshes the display once Linux is awake. If the PC is still asleep, wake it first with the power button or a wake-enabled keyboard.

**For controller wake, enable USB wake from sleep in your BIOS/UEFI** if your motherboard offers that setting. The receiver and USB port must also support wake. [Check the firmware and test USB wake](../../docs/wake.md#check-the-bios-or-uefi-first) before relying on it from the couch.

**We recommend enabling Wake-on-LAN** as a backup if your PC uses Ethernet. [Set up a Home Assistant wake button](../../docs/wake-on-lan.md) to wake the PC from your phone even if the receiver cannot.

## What we tested

- **Controller and receiver** — 8BitDo Ultimate 3 with an 8BitDo USB receiver (`2dc8:3109`)
- **Graphics and display** — NVIDIA GeForce RTX 4090 connected to a 4K TV over HDMI
- **Desktop** — CachyOS running KDE Plasma on Wayland with Steam open

On this desktop, the owner reported that tapping Xbox after the receiver connected brought the picture back. The v0.21.0 watcher still needs a hardware trial. In [earlier USB wake tests](../../docs/hardware-notes.md#usb-wake-observations), the Steam Controller Puck woke the PC after we enabled wake on its hub. The 8BitDo receiver didn’t wake it from suspend.
