# HDMI Slap — switch back to your PC

**Optional, experimental and off by default.** If Apple TV takes over while
your PC is awake, use your existing manual refresh shortcut to ask the TV
for the PC input. This requires a separate [Pulse-Eight USB-CEC adapter](https://www.pulse-eight.com/p/104/usbhdmi-cec-adapter),
a TV with HDMI-CEC enabled and the libCEC Python bindings. Physical testing
is still pending. You can use all the usual screen refresh features without it.

## Before the adapter arrives

Open a terminal on the gaming PC with this version of PudgyPad installed.

```sh
pudgypad cec status
```

This checks the software, USB devices and the physical HDMI address reported
by each connected display. It leaves settings alone and sends no CEC messages.
A missing adapter is expected at this step.

On CachyOS or Arch, install the optional [libcec package](https://archlinux.org/packages/extra/x86_64/libcec/files/)
if the check reports missing bindings.

```sh
sudo pacman -S --needed libcec
```

On other distributions, look for the libCEC bindings for the system Python
(often `python3-cec`). Run the check again as your desktop user.
PudgyPad uses the serial adapter directly through libCEC.

## Plug it in

Use the [separate HDMI connection recommended by Pulse-Eight](https://support.pulse-eight.com/support/solutions/articles/30000053070-what-is-the-maximum-supported-resolution-of-the-usb-cec-adapter-)
for a long cable run, HDR or high refresh rates. Their inline limit is
4K at 60 Hz with 4:2:0 chroma and a total HDMI cable length of 2 metres.

1. Leave the GPU connected to the TV through its usual video cable. Keep the soundbar on ARC/eARC and the other players on their existing inputs.
2. Connect the adapter's **TV** side to a spare HDMI input on that TV with a short HDMI cable under 2 metres. Leave the **PC** HDMI side empty.
3. Connect the adapter's USB port to the gaming PC with a **data** cable. If the PC is in another room, extend the USB data connection to the TV. A TV USB power port cannot carry commands from the PC.
4. Enable HDMI-CEC on the TV (BRAVIA Sync on Sony). Select the PC picture and sign in locally. Keep the TV remote handy.
5. Run `pudgypad cec status` again. Look for one Pulse-Eight adapter and the available Python bindings.

**Use the PC's video address.** A route such as `2.3.0.0` can include
another device in the HDMI path. Keep the whole address. The Linux connector
name `HDMI-A-1` and the adapter's spare input number do not tell you which
route to request.

### If the serial port denies access

Skip this step if the adapter is accessible. If you see a permission error,
try your unlocked local desktop first. On a systemd desktop you can grant
the active local user access to the two supported Pulse-Eight serial USB IDs
with an optional [udev rule](https://wiki.archlinux.org/title/Udev).
This is a system setting that remains after uninstalling PudgyPad.

Preview the rule with `pudgypad cec udev-rule`. It works even before the
adapter arrives. If you want this access, run the following once. The first
command refuses to overwrite an existing file.

```sh
pudgypad cec udev-rule | sudo dd of=/etc/udev/rules.d/70-pudgypad-cec.rules conv=excl status=none
sudo udevadm control --reload-rules
```

Unplug and reconnect the adapter's USB cable. Repeat `pudgypad cec status`
as your normal desktop user. To undo the permission change, remove only the
rule you created, reload and reconnect USB again.

```sh
sudo rm /etc/udev/rules.d/70-pudgypad-cec.rules
sudo udevadm control --reload-rules
```

## Test and enable

If your audio equipment has ever popped loudly during an HDMI change,
disconnect it before testing. Muting may not prevent a pop.

```sh
pudgypad cec setup
```

1. Review the PC route. Press **Enter** to accept a single detected route. With multiple displays or no detection, enter the known four-part physical address for the PC. If unsure, cancel with **Ctrl+C**.
2. Confirm the live test. You have **eight seconds** to switch to Apple TV with the remote. Leave Apple TV on. PudgyPad sends one **Active Source** request. Opening libCEC can register the device and update the adapter's own settings.
3. Check the TV. If the PC picture appears and stays selected, answer **yes**. Otherwise return with the remote and answer **no**. A successful send alone cannot confirm a switch.
4. Confirm separately to save. Setup keeps the same keys and can update an existing PudgyPad-managed Plasma launcher. It leaves custom scripts and Steam Input mappings alone. For a one-time trial without saving, run `pudgypad cec test`.

After a package upgrade, sign out and back in once to reload existing
controller helpers and Plasma shortcuts. Use the same USB port on future
connections. Run setup again if you move the adapter or change your HDMI path.

## Test the controller

Switch to Apple TV again. Try one of the following while Linux is awake.

- **Pro 3 with a [PudgyPad layout](controllers/pro3.md)** — Hold **Home (♥)** and tap **X**. The usual Big Picture request still runs. Skip the duplicate Steam mapping.
- **[Managed Plasma shortcut](display.md#map-a-controller-shortcut)** — Try the keyboard keys, then hold **Xbox/Guide/Home** and tap **X** with Steam running.
- **Controller with a configured held refresh combination** — Use the same combination you already assigned.

Check picture and audio separately. Switch back to Apple TV with the remote
and wait. PudgyPad should leave it there until you press the shortcut again.
It sends no explicit power or standby commands. First solo taps, automatic
reconnect, PC wake and resume keep their existing behavior.

## Recover or turn it off

- **No adapter or permission denied** — Check the USB data connection, close other CEC clients and check read/write access to the reported `/dev/ttyACM*` device. Review the [local access rule](#if-the-serial-port-denies-access). Run PudgyPad as your normal user.
- **Wrong input or no switch** — Return using the TV remote. Check HDMI-CEC on the TV and any receiver, then recheck the PC route. Try `pudgypad cec test`. If a receiver or HDMI extender reports an unexpected route, verify the actual PC path before entering an override. A competing device may reclaim the input.
- **Correct input but blank picture** — Try `pudgypad display refresh --apply` for the [two-second screen refresh](display.md#refresh-all-screens-for-two-seconds). That can interrupt HDMI audio. An enabled CEC shortcut never falls back to blanking screens on an error.
- **Command works but the controller does nothing** — Review the [shortcut checks](display.md#check-keyboard-and-controller-separately). A personal shortcut that runs a custom script still runs that script.

To restore the standard manual screen refresh, run the command below.
It removes PudgyPad's saved CEC choice, keeps your keys and leaves the
adapter's own settings and installed packages alone.

```sh
pudgypad cec disable
```

To share results, use the [system capability report](hardware-notes.md#system-capability-reports).
Record `cec_input_switch` based on the TV's actual behavior, including the
TV, adapter, HDMI path and whether the input stayed selected. Leave untested
power and wake actions marked untested.
