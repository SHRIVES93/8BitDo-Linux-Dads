<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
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
- USB port paths can change and direct sysfs writes are temporary. Use the [wake guide](wake.md) to preview the exact path and create a reversible rule for a supported receiver.

## HDMI/display observations

- Disabling `HDMI-A-1` failed because it was the only active output.
- Switching `HDMI-A-1` from `3840x2160@60` to `1920x1080@60` and back made the TV reacquire the signal.
- After the PC wakes, the owner presses [Xbox + X](display.md#map-a-controller-shortcut) to refresh the TV on demand. Steam Input sends the keyboard shortcut that runs `refresh-tv.sh` in Plasma.
- The owner reports that **the current setup no longer produces the HDMI soundbar pop**. The script runs `kscreen-doctor --dpms off`, waits two seconds and runs `kscreen-doctor --dpms on`. It requests no resolution or volume change. The helper's [screen refresh](display.md#refresh-all-screens-for-two-seconds) reproduces that sequence. The packaged version still needs a hardware test.
- During earlier mode changes, the soundbar popped even when PipeWire was muted. Resolution cycling remains opt-in. See the [display guide](display.md#optional-hdmi-mode-cycle) for precautions.
- Big Picture mode after resume may redraw the desktop UI, but it is not a proven replacement for a GPU modeset or HDMI link reset.
