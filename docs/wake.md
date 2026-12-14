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

Open **Home → USB wake** and select a controller or receiver. The same controls
are available later under **Customize → USB & receiver**. The list shows each
USB port separately, including receivers with the same vendor/product ID.
**Show other USB devices too** exposes unfamiliar devices without calling them
confirmed controllers. Connected Bluetooth pads point to their USB adapter
when one exists; that adapter's policy applies to its Bluetooth devices together.

The current kernel flag and Button Buddy's saved preference are separate.
`button-buddy devices` shows the [USB inventory](usb.md) from a terminal.

| State | Meaning |
| --- | --- |
| `enabled` | The kernel has enabled wake policy for this device. The receiver still needs to signal a wake event. |
| `disabled` | Linux exposes a setting that can be changed. |
| `unsupported` or `unavailable` | The flag is empty or absent. Check pairing, controller mode, firmware, USB port and standby power. |
| `unreadable` | The kernel value could not be read. Recheck the device and system permissions. |

The app keeps unsupported or unreadable devices visible but cannot enable a
missing wake capability. Enabling a parent hub alone cannot supply it. In the
[reference setup](hardware-notes.md), enabling a hub helped the Steam puck.
The 8BitDo receiver did not wake the machine in that recorded configuration.

## Change wake in the app

1. Select the device and review its current flag, saved preference and path.
   Each row identifies one USB port, even when receivers share the same ID.
2. Keep **Remember after restart** selected for a persistent choice. Clear it
   for a temporary trial. **Save current choice** can save an already-enabled
   or already-disabled setting without toggling it first.
3. To enable external hubs in the displayed path, select **Also enable the
   external USB hubs shown above** before turning wake on or saving the on
   choice. This can affect other devices sharing those hubs. Root hubs and
   the host controller remain visible for diagnosis; their settings and
   firmware settings are not changed.
4. Choose **Turn USB wake on**, **Turn USB wake off** or **Save current choice**,
   then approve the operating system's administrator prompt. The list is read
   again afterward, including after a failed or cancelled operation.

The desktop uses polkit for authentication, and never asks you to type a
password into Button Buddy. Native packages install the small system wake
helper with the package. A home or Setup AppImage installation requests an
additional first-use approval to install the same helper before applying a
wake choice. Subsequent changes use one privileged transaction. The helper
does not start a background service or add a passwordless authorization rule.
An upgrade that changes the helper can request another installation approval.
The managed copy must match its protected installation receipt; edited or
unrecognized helpers require administrator review before replacement.

Turning wake off saves an actual **off** policy for the selected device. It
releases any external hubs previously included by that device, restoring
their original state only when another saved policy does not still need
them. Selecting an external hub directly is read-only: include it through
the controller's path so shared ownership can be preserved.

**Restore previous settings** is a separate operation. It removes the saved
choice and restores the original flags on matching hardware. It does not
mean “turn wake off.” See [recovery](#remove-a-plan) below.

## Terminal controls

The CLI remains available for scripting and diagnosis. Substitute your actual
port for `1-8.1`; add `--id VVVV:PPPP` to require the expected vendor/product
identity. Commands without `--apply` only preview their plan.

```sh
button-buddy wake 1-8.1 --state enabled --parents
button-buddy wake 1-8.1 --state enabled --parents --apply
button-buddy wake 1-8.1 --state disabled --apply
```

Run as your regular user; the terminal path uses `sudo` for the system helper.
Add `--graphical` to use the desktop authorization prompt. `--parents` is only
valid for enabling wake; disabling one receiver must not disable shared hubs
needed by others. To check required tools, use System checks or
`button-buddy deps --features usb --check`.

The older `button-buddy wake PORT [--parents]` command still previews an on
plan. Use an explicit `--state` to replace an existing managed choice without
losing its original rollback state.

Save work, suspend the PC and try waking it with the controller. Compare the system journal and the power indicator if the display stays black. A working USB wake path and a blank HDMI screen can occur together.

Linux can reset temporary settings after a disconnect, mode change or reboot.
The temporary recovery record `/run/8bitdo-linux-1-8.1.wake` lasts until reboot
or undo. Updating a managed choice retains the original settings for later
restoration. A device change during authorization stops the operation.

## Keep the setting across boots

```sh
button-buddy wake 1-8.1 --state enabled --parents --persist
button-buddy wake 1-8.1 --state enabled --parents --persist --apply
```

The persistent plan writes `/etc/udev/rules.d/91-8bitdo-linux-1-8.1.rules`,
applies the current flags and reloads udev. `--state disabled --persist` saves
an off choice in the same way. Switching between temporary and persistent
choices is supported through the explicit state command or the app.

On future USB add events, each rule matches one kernel port and one
vendor/product ID. A hub rule matches the hub even while the receiver is
absent. The rule can match another unit of the same model in that port.
Moving the receiver, changing modes or renumbering buses may require a new
plan. Refresh the device list after reboot to check the current path. The
saved udev policy is separate from user-session login repair.

## Remove a plan

```sh
button-buddy wake 1-8.1 --undo
button-buddy wake 1-8.1 --undo --apply
```

The first command previews restoration; the second applies it and removes the
managed record. **Restore previous settings** performs the same operation in
the app. Originally enabled flags can be restored to enabled, and originally
disabled flags to disabled. Hubs needed by another saved controller remain
enabled. Empty ports and changed identities are not written. Edited or unsafe
records require review rather than being overwritten.

If applying a choice fails, the helper attempts rollback and reports any
remaining recovery problem. Review that error before retrying or testing
suspend. If a device was unplugged, its live flag disappears on disconnect;
the rule still needs removal. Undo can use the original port from a terminal
even when that receiver is no longer listed.

An interrupted transaction keeps a protected recovery journal for the current
boot. **Restore previous settings** first recovers that transaction, then
restores the original policy. Other wake changes wait until that recovery
finishes so they cannot overwrite a shared hub's saved state. When another
device occupies the same port, restoration uses the saved policy's identity
and changes live flags only on matching hardware.

Undo each plan before uninstalling. User-level uninstallers cannot remove system udev rules. If you already uninstalled, run the same command from a source checkout using `./bin/8bitdo-linux`.

See [Linux USB power management](https://docs.kernel.org/driver-api/usb/power-management.html), [udev rule matching](https://www.freedesktop.org/software/systemd/man/latest/udev.html) and [udevadm control](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html).
