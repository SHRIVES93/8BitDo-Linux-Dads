<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="8BitDo Linux home"></a>
</p>

# Reference setup and hardware findings

These are observations from one CachyOS desktop, not universal controller guarantees.

## Reference environment

- CachyOS, KDE Plasma Wayland, systemd
- RTX 4090 and a 4K HDMI TV/display
- Steam running in the logged-in desktop session
- Host LAN interface `enp4s0`
- Steam Controller USB Puck seen as `28de:1304`
- 8BitDo receiver seen as `2dc8:3109`

## USB wake observations

- Enable firmware/BIOS USB wake before expecting controller wake. Check `/proc/acpi/wakeup` for the host USB controller (this system exposed `XHC`).
- For the Steam Controller Puck, the receiver's USB `power/wakeup` was enabled, but its parent Terminus hub's wake setting was disabled. Enabling that parent hub allowed the Steam Controller to wake the PC.
- The 8BitDo receiver was behind a Genesys Logic hub. Its parent hub setting could be enabled, but writing to the receiver's `power/wakeup` was rejected. Moving the receiver directly to the motherboard did not make controller-button wake work in this setup.
- A software package cannot manufacture missing hardware/firmware remote-wake support. Do not claim generic 8BitDo wake support based on one receiver ID.
- Sysfs writes such as `echo enabled > /sys/bus/usb/devices/.../power/wakeup` are temporary and paths change with USB topology. A future hardware-specific setup tool should discover devices by VID/PID, verify capabilities, and make persistent udev rules only after explicit opt-in.

## HDMI/display observations

- Disabling `HDMI-A-1` failed because it was the only active output.
- Switching `HDMI-A-1` from `3840x2160@60` to `1920x1080@60` and back made the TV reacquire the signal.
- PipeWire mute did not prevent a loud soundbar noise during HDMI renegotiation. Therefore resolution cycling is disabled by default and must carry a prominent warning. Software mute is not a reliable mitigation for hardware/link transients.
- Big Picture mode after resume may redraw the desktop UI, but it is not a proven replacement for a GPU modeset or HDMI link reset.
