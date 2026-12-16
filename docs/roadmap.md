<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# PudgyPad roadmap

**The goal is one fewer remote to dig out of the couch.** Pick up a
controller, connect it and land in Steam Big Picture on the right TV input.

PudgyPad can [refresh the picture](reconnect.md) on Plasma Wayland once
Linux is awake. [Waking the PC](power/README.md) depends on the hardware
and firmware. TV power and input control through HDMI-CEC are planned.

## More 2.4 GHz 8BitDo controllers

We want setup to suggest a receiver and mode when the match is clear,
and ask you to choose when two controllers look alike to Linux.

### First controllers to test

| Controller | What to check |
| --- | --- |
| 8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition | Test the first Xbox/Guide/Home tap with the packaged app on the [reference setup](hardware-notes.md). |
| Pro 3 Bluetooth Gamepad in [2.4 GHz mode](controllers.md#set-the-hardware-mode) | [Direct USB results](hardware-notes.md#pro-3-direct-usb-test) cover XInput, persistence and TV refresh. Next check wake attribution, hub restore after reboot, Steam double input, Switch layout and HDMI audio. |
| [Ultimate 2 Wireless](https://www.8bitdo.com/ultimate-2-wireless-controller/) | Compare the charging dock with a direct USB connection. |
| [Ultimate 2C Wireless](https://www.8bitdo.com/ultimate-2c-wireless-controller/) | Test the center button and check whether gamepad input disappears when the controller turns off. |

Compare the printed model, firmware, mode and USB ID with physical input
before and after connection. Exclude Steam virtual controllers. Try two
reconnects with each trigger and check for one refresh per connection.
Later taps should reach Steam. Keep the manual shortcut available.

Publish [results by setup](controllers/README.md#extended-family) after
reviewing two suspend trials. A shared USB ID cannot confirm a whole family.

## 8BitDo Bluetooth adapters

The goal is the same routine as a 2.4 GHz dongle. Wait for the controller
to connect, then tap Xbox/Guide/Home once to bring the picture back.

1. Pair a compatible controller with the [8BitDo Wireless USB Adapter](https://www.8bitdo.com/wireless-usb-adapter/) and [USB Wireless Adapter 2](https://www.8bitdo.com/usb-wireless-adapter-2/) separately. [Pairing with Linux](controllers.md#pair-over-bluetooth) uses a different path.
2. Record the adapter, firmware, USB ID, output mode and controller. Check physical gamepad input and Guide button events over two reconnects with the adapter plugged in.
3. If Linux reliably signals each connection, test the first tap and [automatic reconnect](reconnect.md#automatic-reconnect-instead) separately. Check that idle time, held buttons and extra taps leave the TV alone.
4. If the gamepad stays visible, try the [manual shortcut](display.md#map-a-controller-shortcut) or a custom Steam Input binding. Record [wake from sleep](wake.md), controller input, TV recovery and Big Picture separately.

## Nintendo Switch Online controllers

Bring [Nintendo Switch Online classic controllers](https://www.nintendo.com/us/online/nintendo-switch-online/classic-games/)
to Linux game night. Start with **SNES and Nintendo 64**, then try **NES,
SEGA Genesis and GameCube**. Each model needs its own tests.

- Guide Bluetooth pairing and identify the physical controller. Check reconnect after a power cycle and PC resume.
- Test each layout in Big Picture and a game, including the N64 stick and C buttons. Try Home when available or offer a shortcut that leaves game controls intact. Keep the keyboard fallback.
- Record pairing, reconnect, Steam input, display recovery and wake. Leave other controller profiles untouched.

## HDMI-CEC for TV power and input selection

HDMI Consumer Electronics Control (CEC) lets compatible devices send commands
over HDMI. PudgyPad would send them from an awake Linux PC.

1. **Check compatibility.** Look for a [Linux CEC adapter](https://docs.kernel.org/userspace-api/media/cec/cec-intro.html), transmission support and permissions. Keep the check read-only and setup usable without CEC.
2. **Test each action.** Try turning on the TV and selecting the PC input independently. Compare direct HDMI with a receiver or soundbar in the path.
3. **Make automation optional.** Let players choose which action runs on a first tap, reconnect or resume. Combine overlapping events into one request. Leave other inputs alone by default. Never send TV standby on disconnect.

Test two cycles with the TV off, already on and showing another input.
Check picture, input and sound separately, including soundbar pops.
Steam should open even if the adapter is missing or the TV ignores a request.
Keep [screen refresh](display.md#refresh-all-screens-for-two-seconds) available independently.

## HDMI Slap

You paused for snacks. Apple TV claimed the screen. Your game is still
running. **HDMI Slap is a proposed shortcut to take the input back.**

- Keep the [Xbox/Guide/Home + X shortcut](display.md#map-a-controller-shortcut) set to two-second refresh by default. Offer CEC on compatible setups, with an option to skip the blackout.
- Send one CEC **Active Source** message with the PC’s HDMI physical address per deliberate press. Ignore key repeats. Leave Apple TV powered on.
- Switch away mid-game and test that the picture and sound return on request. Switch away again and verify the TV stays there. Keep manual input selection available if CEC fails.

## One PC and two rooms

One CachyOS PC in the basement runs Steam and renders the game on an RTX
4090. A long HDMI cable carries the picture to the 4K family room TV.
The 2.4 GHz USB receiver sends controller input back to the same PC.
No streaming client is needed.

The planned guide will show both rooms, cable length and type, receiver
location, soundbar routing and competing TV inputs. Check CEC across the
whole run separately from video. The couch checklist will distinguish a
[sleeping PC](power/README.md), a TV on another input and an awake PC with
[no picture](display.md). Include the [TV shortcut](display.md#map-a-controller-shortcut)
and [Big Picture hook](display.md#keep-an-existing-big-picture-hook).

## A printable Wake-on-LAN button

**Press Start before you pick up the controller.** The proposed button
needs a [working network wake path](wake-on-lan.md). A [physical remote](wake-on-lan.md#physical-remote-power-button)
connected to the motherboard power switch is another option.

- Prototype a USB-powered ESP32 with a momentary arcade button. Try [ESPHome Wake-on-LAN](https://esphome.io/components/button/wake_on_lan/) over local Wi-Fi to the PC’s wired Ethernet adapter, or trigger the Home Assistant action.
- Publish enclosure and cap STL files, editable designs, parts, wiring, sample configuration and assembly steps. Remove network credentials and actual addresses from examples.
- Check Ethernet and firmware settings. Try two wakes from sleep, a held button and a press with the PC awake. Send one packet per press. Distinguish packet delivery from confirmed wake. Test shutdown startup separately.

## Help test from your couch

- **Controller** — Follow the [two-trial checklist](hardware-notes.md#field-reports) and [share a report](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md) with the printed model, receiver ID, firmware and trigger.
- **HDMI-CEC** — [Describe your TV setup](https://github.com/SHRIVES93/pudgypad/issues/new), including the TV model, adapter, HDMI path and desired actions. Omit personal details, serial numbers and raw logs.
- **Whole PC** — Share a [system capability report](hardware-notes.md#system-capability-reports) for one configuration. Separate sleep from shutdown, USB power from wake and CEC actions from picture recovery. List any BIOS, software or hardware changes.

Failed and partial results help us find combinations that could support a
Steam Machine-style setup with dependable couch controls.
