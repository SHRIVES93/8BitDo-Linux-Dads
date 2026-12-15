<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Wake from suspend over USB

The PC must receive a hardware wake signal before a desktop action can run. A light or vibration confirms that the controller has responded, but the host can still be asleep. Keep an alternative wake method available while setting this up.

## Power on after shutdown

The unreleased source after v0.32.0 adds a separate **Power on after shutdown**
check beside the USB wake controls. It detects the motherboard/system and
BIOS version, matches reviewed manufacturer documentation and shows the
available firmware steps automatically. **Show power-on guidance** explains
the result and how to test your receiver. Missing evidence stays unknown;
the Linux wake flag is not used as proof of S5 support. See the
[shutdown power-on assessment](power-on.md) for its coverage, privacy and
testing limits. The controls below continue to configure Linux wake from
sleep independently of that result.

## Check the BIOS or UEFI first

Use the manufacturer manual for your exact motherboard model, hardware
revision and BIOS. Similar names on another board do not establish the same
wake behavior or supported power states.

1. Restart the PC and enter firmware setup using the key shown at startup (often **Delete** or **F2**). Note the original settings before changing anything.
2. Follow the documented USB-wake steps for the sleep state and port you use. A board may offer **Wake from USB** or **Resume by USB Device** under a power-management menu, or handle it automatically. These names are examples, not settings every board has.
3. Use a USB port that keeps standby power during sleep. Try a rear motherboard port directly while testing. If the manual says **ErP** or **Deep Sleep** cuts power in the state you need, disable that option only if necessary. Standby power consumption may increase.
4. Save and restart. Follow the Linux checks below, then test from suspend. A powered receiver can still lack wake support. If a USB keyboard wakes the PC on the same port but the controller does not, check the receiver's wake capability before changing more settings.

**Xbox/Guide/Home + X** runs through Steam Input once Linux is awake. If the PC resumes but the TV stays blank, [refresh the display](display.md) instead of changing wake settings.

If you want an Ethernet wake option, start with the
[hardware-specific WOL research prompt](wake-on-lan-ai-prompt.md). WOL support,
packet delivery and successful wake need separate checks. The maintainer's
attempts did not produce a successful WOL wake; the chosen
[physical remote power button](wake-on-lan.md#physical-remote-power-button)
is still untested. You can stop troubleshooting and choose another wake method.

## Inspect the connection

Open **Home** and select the controller's receiver or adapter. Guided setup
enables wake and remembers the choice for restart. Individual on/off,
temporary and restore controls are available under **Customize → USB & receiver**. The list shows each
USB port separately, including receivers with the same vendor/product ID.
**Show other USB devices too** exposes unfamiliar devices without calling them
confirmed controllers. A connected Bluetooth pad targets its USB adapter only
when Linux's hardware path identifies the matching port and USB ID. The
adapter's policy applies to its Bluetooth devices together. The app explains
when that mapping is unavailable or the radio has no USB connection.

The current kernel flag and Button Buddy's saved preference are separate.
`button-buddy devices` shows the [USB inventory](usb.md) from a terminal.

| State | Meaning |
| --- | --- |
| `enabled` | Wake is on now. Choose **Use this adapter and save wake** on Home to remember it for restart and include its capable external hubs. The receiver still needs to signal a wake event. |
| `disabled` | Wake is off. Select the receiver or adapter on Home, then choose **Use this adapter and enable wake**. Button Buddy handles enabling and saving it. |
| `unsupported` or `unavailable` | The flag is empty or absent. Check pairing, controller mode, firmware, USB port and standby power. |
| `unreadable` | The kernel value could not be read. Recheck the device and system permissions. |

The app keeps unsupported or unreadable devices visible but cannot enable a
missing wake capability. Enabling a parent hub alone cannot supply it. In the
[reference setup](hardware-notes.md), enabling a hub helped the Steam puck.
The 8BitDo receiver did not wake the machine in that recorded configuration.

## Change wake in the app

### Guided setup

1. Select the receiver or adapter your controller uses on **Home**. No wake
   settings change just by selecting it.
2. Review the short description of the selected adapter and any external USB
   hubs that will be included. Choose **Use this adapter and enable wake**,
   or **Use this adapter and save wake** when the current flag is already on.
3. Approve the desktop administrator prompt. The application enables the
   adapter and its capable external hubs and saves that on choice for restart.
   Other devices on those hubs may also wake the PC. Root hubs, host-controller
   flags and BIOS/UEFI settings remain unchanged.
4. Button Buddy reads the selected port and USB ID again, checks that wake
   is on, checks the saved restart preference and included hubs, then moves
   to the optional TV setup. A failed or cancelled change stays on the wake
   step with a reason and a retry or restoration action. Reconnect missing
   hardware and refresh before choosing it again. **Skip USB wake** continues
   without applying a new choice.

This confirms Linux settings only. Test physical wake separately. Home's
normal setup handles persistence and external hubs automatically; it does
not ask you to interpret or enable diagnostic root/host flags.

### Individual changes

Under **Customize → USB & receiver**:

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
