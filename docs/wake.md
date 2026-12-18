<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Wake from suspend over USB

The PC must receive a hardware wake signal before a desktop action can run. A light or vibration confirms that the controller has responded, but the host can still be asleep. Keep an alternative wake method available while setting this up.

## Power on after shutdown

Wake from sleep and starting from full shutdown (S5) use different hardware capabilities. The [motherboard assessment](power-on.md#read-the-result) checks manufacturer documentation for your board and BIOS. An enabled Linux wake flag cannot establish S5 support.

## Check the BIOS or UEFI first

Use the manufacturer manual for your exact motherboard model, hardware
revision and BIOS. Similar names on another board do not establish the same
wake behavior or supported power states.

1. Restart the PC and enter firmware setup using the key shown at startup (often **Delete** or **F2**). Note the original settings before changing anything.
2. Follow the documented USB-wake steps for the sleep state and port you use. A board may offer **Wake from USB** or **Resume by USB Device** under a power-management menu, or handle it automatically. These names are examples, not settings every board has.
3. Use a USB port that keeps standby power during sleep. Try a rear motherboard port directly while testing. If the manual says **ErP** or **Deep Sleep** cuts power in the state you need, disable that option only if necessary. Standby power consumption may increase.
4. Save and restart. Follow the Linux checks below, then test from suspend. A powered receiver can still lack wake support. If a USB keyboard wakes the PC on the same port but the controller does not, check the receiver's wake capability before changing more settings.

**Xbox/Guide/Home + X** runs through Steam Input once Linux is awake. If the PC resumes but the TV stays blank, [refresh the display](display.md) instead of changing wake settings.

If the controller cannot wake your PC, explore [Wake-on-LAN or a physical remote power button](wake-on-lan.md).

## Inspect the connection

Run `pudgypad devices` to inspect the [USB inventory](usb.md). Match the port and USB ID, especially if two receivers look alike. A built-in Bluetooth radio can use an internal USB port. Its USB wake setting affects every device sharing the radio. The [individual controller’s Bluetooth wake permission](user-guide.md#bluetooth-and-missing-tools) is separate. Restoring USB wake leaves that permission unchanged.

The kernel flag describes the current connection. PudgyPad tracks the saved preference separately.

| State | Meaning |
| --- | --- |
| `enabled` | Linux allows wake now. You can save that choice without toggling it. The receiver still needs to send a wake signal. |
| `disabled` | Linux currently blocks wake for this device. [Review the device setting](user-guide.md#choose-usb-wake-for-each-device). |
| `unsupported` or `unavailable` | The flag is empty or absent. Check pairing, controller mode, firmware, USB port and standby power. |
| `unreadable` | The kernel value could not be read. Recheck the device and system permissions. |

If a receiver has no wake switch, it may still disconnect and reconnect when
the controller turns on. Some PCs can wake on that change at a
[shared USB hub](#shared-hub-wake-for-8bitdo-usb-adapters).

## Change wake in the app

### Guided setup

Follow the [USB wake steps](user-guide.md#choose-usb-wake-for-each-device) to review the exact connection before applying changes. PudgyPad rechecks the port, device ID and hub path, then reads back the live flag, saved policy and any included hubs. If verification fails, check the connection and [recovery instructions](#remove-a-plan) before retrying. Test physical wake separately.

### Individual changes

- **Persistence** controls whether Linux restores the choice on reconnect or restart. A temporary setting may reset on either event.
- **External hubs** are optional. Include them through the selected device. Other devices sharing those hubs may wake the PC. This choice leaves the root hub, host controller and firmware unchanged.
- **Disable** sets wake off. **Restore** removes the managed choice and recovers the original settings on matching hardware. Both leave a shared hub enabled while another saved device needs it.

Your desktop handles authentication through polkit. Never enter your password in PudgyPad. Distribution packages include the system wake helper. Home and Setup AppImage installations ask for permission to install it on first use. An updated helper may also require approval.

Each change uses one privileged transaction. The helper creates no background service or passwordless rule. Its installed copy must match its protected receipt. Edited or unrecognized helpers require administrator review before replacement.

<a id="shared-hub-wake-for-the-pro-3"></a>

### Shared hub wake for 8BitDo USB adapters

**Other devices on this hub could wake the PC.** The setting applies to all
its ports, even with the receiver unplugged. PudgyPad leaves it off unless
you opt in. An existing Linux wake setting stays as it was until you confirm.

1. Plug the receiver directly into the PC. In **Connect**, select the [Pro 3 receiver](controllers/pro3.md#check-receiver-wake-without-moving-the-layout) or choose your **8BitDo USB Wireless Adapter** or **8BitDo USB Wireless Adapter 2** under **Connection method**. Pair the controller to the adapter and select the USB row with gamepad input. Look for **Shared hub wake** here or in **USB wake**. It needs a USB 2 root hub with a wake switch on a PCI xHCI controller.
2. Choose **Review shared hub wake**. Check the hub, port and original setting. Choose **Enable shared hub wake** and approve the desktop prompt.
3. Check for **Saved for reboots** and **currently enabled**. Continue to **TV & Steam**. [Test wake](user-guide.md#test-wireless-controller-wake) with the pad off before sleep, then repeat after restarting the PC. Keep a keyboard or power button handy.
4. To turn the option off, open **Connect → Review hub restore → Restore hub setting**. This works with the receiver unplugged. It removes the startup rule and restores the first saved value. If wake was already enabled, it stays enabled.

**TV & Steam** shows the receiver and the shared hub separately. The receiver
can still say **unavailable** when the hub is enabled. **Test & finish** keeps
your observations with that setup. If you change hubs or remove the rule,
check wake, picture and audio again. A saved rule alone never records a pass.

For Bluetooth through an 8BitDo adapter, PudgyPad checks the product name
as well as the USB ID (`2dc8:3100`, `2dc8:3105` or `2dc8:3106`). Generic Xbox
IDs, idle adapters and PC Bluetooth radios cannot authorize shared hub wake.
If your adapter changes from `2dc8:3106` to `2dc8:3107` (**IDLE**) when the
pad turns off, keep the active connection saved. You can review a sleep test
with the idle adapter in the same port. For other ID changes, use the desktop
sleep control. Reconnect before recording the results.

There is one system-wide setting per hub. The rule in
`/etc/udev/rules.d/91-pudgypad-usb2-*.rules` matches the PCI controller address,
vendor and device and its USB 2 root. It survives a USB bus number change
and the receiver switching between idle and active IDs. Moving the dongle
to another hub leaves the old rule in place. Restore it before moving,
deleting the controller label or uninstalling. Changes to the receiver
policy, layout or external hubs leave this setting alone.

## Terminal controls

These commands manage device and external hub policies. Use the separate
[shared hub controls](#shared-hub-wake-for-8bitdo-usb-adapters) in the app for a supported root hub.

Replace `1-8.1` with your port. Add `--id VVVV:PPPP` to require a specific vendor and product ID. Run each command without `--apply` first to preview the plan.

```sh
pudgypad wake 1-8.1 --state enabled --parents
pudgypad wake 1-8.1 --state enabled --parents --apply
```

Run as your regular user. The terminal uses `sudo` for the system helper. Add `--graphical` to use the desktop authorization prompt. Check required tools with `pudgypad deps --features usb --check`.

The default state is `enabled`. Use `--state` explicitly to replace a managed choice and keep its original rollback state. Only include `--parents` when enabling wake through external hubs.

Save work and keep a keyboard or power button within reach. [Test wake using the steps for your connection](user-guide.md#test-wireless-controller-wake). Compare the system journal and the power indicator if the display stays black. A working USB wake path and a blank HDMI screen can occur together.

Linux can reset temporary settings after a disconnect, mode change or reboot.
The temporary recovery record `/run/8bitdo-linux-1-8.1.wake` lasts until reboot
or undo. Updating a managed choice retains the original settings for later
restoration. A device change during authorization stops the operation.

### Turn wake off

To turn off wake for this receiver, preview the change first. Shared hubs stay enabled if another saved device needs them. To return to the original settings instead, [remove the plan](#remove-a-plan).

```sh
pudgypad wake 1-8.1 --state disabled
pudgypad wake 1-8.1 --state disabled --apply
```

## Keep the setting across boots

```sh
pudgypad wake 1-8.1 --state enabled --parents --persist
pudgypad wake 1-8.1 --state enabled --parents --persist --apply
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
pudgypad wake 1-8.1 --undo
pudgypad wake 1-8.1 --undo --apply
```

The first command previews restoration. The second removes the managed record and restores the original flags, just like the [restore option in the app](user-guide.md#choose-usb-wake-for-each-device). Hubs needed by another saved controller remain
enabled. Empty ports and changed identities are not written. Edited or unsafe
records require review rather than being overwritten.

If applying a choice fails, the helper attempts rollback and reports any
remaining recovery problem. Review that error before retrying or testing
suspend. Unplugging a device clears the live flag but leaves the saved rule in place. Undo can use the original port from a terminal
even when that receiver is no longer listed.

An interrupted transaction keeps a protected recovery journal for the current
boot. Restoring first recovers that transaction, then
restores the original policy. Other wake changes wait until that recovery
finishes so they cannot overwrite a shared hub's saved state. When another
device occupies the same port, restoration uses the saved policy's identity
and changes live flags only on matching hardware.

Undo each plan before uninstalling. User-level uninstallers cannot remove system udev rules. If you already uninstalled, run the same command from a source checkout using `./bin/8bitdo-linux`.

See [Linux USB power management](https://docs.kernel.org/driver-api/usb/power-management.html), [udev rule matching](https://www.freedesktop.org/software/systemd/man/latest/udev.html) and [udevadm control](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html).
