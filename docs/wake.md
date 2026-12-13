<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Wake from suspend over USB

The PC must receive a hardware wake signal before a desktop action can run. A light or vibration confirms that the controller has responded, but the host can still be asleep. Keep an alternative wake method available while setting this up.

## Check the BIOS or UEFI first

1. Restart the PC and enter firmware setup using the key shown at startup (often **Delete** or **F2**). Note the original settings before changing anything.
2. Under **Power Management**, **ACPI** or **Wake Up Event Setup**, enable **Wake from USB**, **Resume by USB Device** or the equivalent for sleep. Some boards handle this automatically. Check your motherboard manual for the supported sleep states and ports.
3. Use a USB port that keeps standby power during sleep. Try a rear motherboard port directly while testing. If the manual says **ErP** or **Deep Sleep** cuts power in the state you need, disable that option only if necessary. Standby power consumption may increase.
4. Save and restart. Follow the Linux checks below, then test from suspend. A powered receiver can still lack wake support. If a USB keyboard wakes the PC on the same port but the controller does not, check the receiver's wake capability before changing more settings.

**Xbox + X** runs through Steam Input once Linux is awake. If the PC resumes but the TV stays blank, [refresh the display](display.md) instead of changing wake settings.

**We recommend enabling Wake-on-LAN** as a backup if your PC uses Ethernet. [Set up a Home Assistant wake button](wake-on-lan.md) to wake the PC from your phone even if the receiver cannot.

## Inspect the connection

Run `button-buddy devices` to find the [USB port](usb.md). The command shows the receiver and its path through hubs to the host. Substitute your own receiver port for `1-8.1` in the commands below.

| State | Meaning |
| --- | --- |
| `enabled` | The kernel has enabled wake policy for this device. The receiver still needs to signal a wake event. |
| `disabled` | Linux exposes a setting that can be changed. |
| `unsupported` or `unavailable` | The flag is empty or absent. Check pairing, controller mode, firmware, USB port and standby power. |
| `unreadable` | The kernel value could not be read. Recheck the device and system permissions. |

The helper refuses to enable a receiver with no usable wake flag. Enabling a parent hub alone cannot supply that missing capability. In the [reference setup](hardware-notes.md), enabling a hub helped the Steam puck. The 8BitDo receiver did not wake the machine in the recorded configuration.

## Try a temporary change

```sh
button-buddy wake 1-8.1
button-buddy wake 1-8.1 --parents
```

Both commands only show a plan. Use `--parents` when the path includes a disabled USB hub that should also wake the computer. This option can affect other devices connected to those hubs. Root hubs, host controller and firmware settings are display-only. Check your motherboard's USB wake and standby power options if necessary.

Apply your chosen plan as your regular user. Only `--apply` requests elevated permissions through `sudo`. The system utilities come from GNU coreutils. Persistence also uses `udevadm`. To install missing utilities, run `button-buddy deps --features usb --apply`.

```sh
button-buddy wake 1-8.1 --parents --apply
button-buddy devices
```

Save work, suspend the PC and try waking it with the controller. Compare the system journal and the power indicator if the display stays black. A working USB wake path and a blank HDMI screen can occur together.

Linux can reset temporary settings after a disconnect, mode change or reboot. The recovery record in `/run/8bitdo-linux-1-8.1.wake` lasts until reboot or undo. Use the original port to undo the temporary plan before enabling persistence.

## Keep the setting across boots

```sh
button-buddy wake 1-8.1 --undo --apply
button-buddy wake 1-8.1 --parents --persist
button-buddy wake 1-8.1 --parents --persist --apply
```

The preview prints the complete rule file. Installation writes `/etc/udev/rules.d/91-8bitdo-linux-1-8.1.rules`, applies the current settings and reloads udev. On future USB add events, each rule matches one kernel port and one vendor/product ID. A hub rule matches the hub even while the receiver is absent. The rule can match another unit of the same model in that port. Moving the receiver, changing modes or renumbering buses may require a new plan. Rerun `devices` after reboot to confirm the current path.

## Remove a plan

```sh
button-buddy wake 1-8.1 --undo
button-buddy wake 1-8.1 --undo --apply
```

The first command previews the rollback. The second removes the managed record and restores flags that were originally disabled on matching hardware. It skips empty ports and changed IDs. It refuses to remove an edited rule. If the original device is unplugged, its live flag disappears on disconnect. If another configuration tool manages the same path, review the preview before restoring it.

Undo each plan before uninstalling. User-level uninstallers cannot remove system udev rules. If you already uninstalled, run the same command from a source checkout using `./bin/8bitdo-linux`.

See [Linux USB power management](https://docs.kernel.org/driver-api/usb/power-management.html), [udev rule matching](https://www.freedesktop.org/software/systemd/man/latest/udev.html) and [udevadm control](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html).
