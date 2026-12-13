<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Findings from the reference setup

**Historical observations from the original personal setup.** For current supported behavior and test status, use the [hardware evidence](hardware-notes.md) and [user guide](user-guide.md). These notes are retained as evidence, not maintained as setup instructions.

This project grew out of a CachyOS living-room PC setup. These notes separate working observations from unresolved behavior so they do not become misleading product promises.

## What worked

- The Steam Controller Puck woke the PC after wake was enabled on its parent USB hub. The puck itself already reported wake enabled.
- The host USB controller (`XHC`) was enabled in `/proc/acpi/wakeup`.
- Cycling the only HDMI output from 3840×2160 at 60 Hz to 1920×1080 at 60 Hz and back caused the TV to reacquire the picture.
- The owner confirmed that [Xbox + X](display.md#map-a-controller-shortcut) sends a keyboard shortcut through Steam Input. Plasma runs `~/.local/bin/refresh-tv.sh` to turn the screens off for two seconds and back on. The owner no longer hears the soundbar pop reported in earlier HDMI tests.
- The Steam login entry starts the client with `/usr/bin/steam %U`. A separate `steam-bigpicture` hook handles the post-sleep phase of suspend, hibernate, hybrid sleep and suspend-then-hibernate. It waits five seconds, then requests `steam://open/bigpicture` as the desktop user. It does not call the TV script. See [how to keep an existing hook](display.md#keep-an-existing-big-picture-hook).

## What did not work or remains unresolved

- The 8BitDo Pro 3 receiver (`2dc8:3109`) did not wake this PC, including when connected directly to a motherboard USB port. Writing `enabled` to the receiver's `power/wakeup` failed with “Permission denied.” Enabling its parent hub did not fix that.
- Disabling the only active output with `kscreen-doctor` failed because KDE would not allow all outputs to be disabled.
- It is not established that opening Big Picture alone retriggers the TV's HDMI picture detection.

## Details useful for diagnosis

- The Steam Controller Puck was `28de:1304`, connected through a Terminus hub at `1-8.1`; the hub path `1-8` initially had wake disabled.
- The 8BitDo Pro 3 receiver was `2dc8:3109`, at `1-11.4` behind a Genesys Logic hub. USB paths are machine-specific and can change after reconnects.
- The machine used CachyOS, KDE Plasma Wayland, systemd, Steam, an RTX 4090, and a 4K HDMI display/soundbar chain.
- A previous SSH check showed `sshd` enabled and active, listening on `0.0.0.0:22` and `[::]:22` on Ethernet. That confirms the daemon was listening locally; the remote connection problem was not resolved in this workstream.

Mouse cursor hiding and SSH setup are separate desktop/network topics and are not part of this resume helper.
