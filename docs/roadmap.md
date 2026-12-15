<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Button Buddy ’95 roadmap

**The goal is one fewer remote to dig out of the couch.** Pick up your 8BitDo controller, connect it, tap the center button and land in Steam Big Picture on the right TV input.

**Today** you can [refresh the picture](reconnect.md) on Plasma Wayland once Linux is awake. The current preview sends no HDMI-CEC commands. [Waking the PC](power/README.md) still depends on your hardware and firmware or a separate method such as Wake-on-LAN.

The milestones below are planned in order within each section. Timing depends on hardware tests. See the [release plan](releases.md) for the checks before 1.0.

## More 2.4 GHz 8BitDo controllers

| Milestone | What players will get | How we’ll check it |
| --- | --- | --- |
| 1. Identify the controller | Automatic setup will suggest the right mode and receiver, or ask you to choose when the match is ambiguous. | Compare the receiver’s USB ID before and after connecting, the physical gamepad input and the printed model. Exclude Steam virtual pads. |
| 2. Choose a working trigger | Use a single Xbox/Guide/Home tap when Linux can read it. Offer automatic refresh when reconnecting creates a new input device. Keep the manual shortcut available. | Test two reconnects, check for one refresh each time and confirm later Xbox/Guide/Home presses still work in Steam. Preserve custom settings. |
| 3. Publish results by setup | Look up what worked with a specific controller, firmware, mode and USB path. | Review two suspend trials per setup. Record PC wake, Steam input, picture and audio separately in the [compatibility table](controllers/README.md#extended-family). |

### First controllers to test

- **Ultimate 3-mode Controller for Xbox, Rare edition** — repeat the original living room setup with the packaged app and confirm the first Xbox/Guide/Home tap.
- **Pro 3 Bluetooth Gamepad in 2.4 GHz mode** — compare a direct USB port with a hub and verify which input appears when connected. See the [mode guide](controllers.md#set-the-hardware-mode).
- **[Ultimate 2 Wireless](https://www.8bitdo.com/ultimate-2-wireless-controller/)** — compare the receiver in its charging dock with a direct connection.
- **[Ultimate 2C Wireless](https://www.8bitdo.com/ultimate-2c-wireless-controller/)** — check the center button and whether Linux sees the gamepad disconnect while the dongle stays plugged in.

These are test candidates. A shared USB ID or a successful reconnect alone cannot establish support for an entire product family.

## 8BitDo Bluetooth adapters

**The goal is the same routine as a 2.4 GHz dongle.** Turn on the controller, wait for it to connect, then tap Xbox/Guide/Home once to bring the picture back. Later taps should work normally in Steam.

Test the [original 8BitDo Wireless USB Adapter](https://www.8bitdo.com/wireless-usb-adapter/) and [USB Wireless Adapter 2](https://www.8bitdo.com/usb-wireless-adapter-2/) separately. Pair a compatible Bluetooth controller with the adapter itself. [Direct Bluetooth pairing with Linux](controllers.md#pair-over-bluetooth) is a separate setup.

1. **Identify the adapter during automatic setup.** Record the model, firmware, USB ID, output mode and paired controller. Check which gamepad and Guide button events Linux sees.
2. **Test two reconnects with the adapter left plugged in.** If Linux exposes a reliable connection change, enable one refresh on the first standalone tap per connection. Offer [automatic refresh on reconnect](reconnect.md#automatic-reconnect-instead) as an alternative. Check that idle time, held buttons and later Xbox/Guide/Home presses never trigger extra refreshes.
3. **Show what works for each combination.** If the gamepad stays visible and no reliable reconnect signal exists, offer the [manual Xbox/Guide/Home + X shortcut](display.md#map-a-controller-shortcut) or a custom Steam Input binding. Test [PC wake from suspend](wake.md) separately from controller input, TV recovery and Big Picture on resume.

## Nintendo Switch Online controllers

Bring the [Nintendo Switch Online classic controllers](https://www.nintendo.com/us/online/nintendo-switch-online/classic-games/) to Linux game night. Start with **SNES and Nintendo 64**, then test **NES, SEGA Genesis and GameCube**. Each model is a candidate until tested.

1. Guide Bluetooth pairing and identify the physical controller. Check reconnect after a power cycle and after PC resume, including what Steam sees.
2. Test each layout in Big Picture and a game. Check the N64 stick and C buttons, for example. Offer a Home tap where available or a user-chosen shortcut that leaves game controls intact. Keep the keyboard fallback.
3. Publish results per model for pairing, reconnect, Steam input, display recovery and wake from suspend. Mark any unavailable action explicitly. Leave existing 8BitDo profiles alone.

## HDMI-CEC for TV power and input selection

HDMI Consumer Electronics Control (CEC) lets compatible devices send commands over HDMI. Button Buddy would send them from an **awake Linux PC**. A working HDMI picture alone doesn’t tell us whether Linux can send CEC commands.

1. **Check compatibility first.** Detect a [Linux CEC adapter](https://docs.kernel.org/userspace-api/media/cec/cec-intro.html), check permissions and transmission support, and explain missing hardware or tools. Make this check read-only. Keep setup usable without CEC.
2. **Try the TV controls separately.** Offer explicit tests to turn on the TV and select the PC as the active source. Test direct HDMI and paths through a receiver or soundbar. Check the picture, selected input and audio independently.
3. **Make it automatic by choice.** Let players enable either action for the first controller tap, reconnect or resume. Combine overlapping events so the TV switches once. Leave other inputs alone by default and never send a TV standby command on disconnect.

Before enabling automation, test two cycles with the TV off, already on and showing another input. Verify that a missing adapter or unresponsive TV can’t block Steam, that later Xbox/Guide/Home presses leave the TV alone and that soundbar audio returns without a pop. Keep the [existing two-second refresh](display.md#refresh-all-screens-for-two-seconds) available independently.

## HDMI Slap

You paused for snacks. Apple TV claimed the screen. Your game is still running. **Hold Xbox/Guide/Home and tap X** to ask for the gaming PC’s input back, even if you already used the first Xbox/Guide/Home tap.

- **Opt in once.** Keep the [Steam Input shortcut](display.md#map-a-controller-shortcut) and its current two-second refresh as the default. Offer HDMI Slap when a CEC adapter can transmit. Make the refresh independently selectable so a successful input switch can skip the blackout.
- **Send once per press.** Steam Input delivers the shortcut to the awake Linux desktop. Button Buddy broadcasts one CEC **Active Source** message with the PC’s HDMI physical address. Ignore key repeats. Leave Apple TV powered on and let the next deliberate input change stand.
- **Test the handoff.** Switch to Apple TV mid-game, press the shortcut and verify the TV returns to the PC with sound. Switch away again and check that the TV stays there until another press. If CEC is unavailable or the TV ignores the request, keep manual input selection and picture refresh available.

## One PC and two rooms

**The setup that started it all.** One CachyOS desktop in the basement runs Steam and renders the game on an RTX 4090. A very long HDMI cable carries the picture to the 4K family room TV. The 8BitDo controller sends input back to the same PC through its 2.4 GHz USB receiver. The TV is a second-room display for that PC. No streaming client is needed.

**Planned guide.** Draw the two rooms and label the HDMI run, USB receiver, soundbar and competing TV inputs. Confirm cable length and type, receiver placement and audio routing before labeling the diagram. Test CEC across the full run separately from video.

Include a couch-side checklist for three look-alike problems. Is the [PC still asleep](power/README.md)? Is the TV showing another source? Or is the right input selected with [no picture](display.md)? Show where the [original controller shortcut and Big Picture hook](session-notes.md#what-worked) fit.

## A printable Wake-on-LAN button

**Press Start before you pick up the controller.** The [Wake-on-LAN guide](wake-on-lan.md) offers hardware-specific research and an optional Home Assistant example. A printable network button remains a proposed sender for a setup with a confirmed wake path. A [physical remote connected to the motherboard power switch](wake-on-lan.md#physical-remote-power-button) is a separate fallback for people who choose it.

- **Prototype** a USB-powered ESP32 with a momentary arcade button. Try [ESPHome Wake-on-LAN](https://esphome.io/components/button/wake_on_lan/) to send a magic packet over local Wi-Fi to the PC’s wired Ethernet adapter. Also document how a button can trigger the existing Home Assistant action instead.
- **Make it printable.** Publish an enclosure and button cap as STL files, editable design files, a parts list, wiring diagram, sample configuration and assembly instructions. Keep network credentials and the actual PC address out of shared files.
- **Prove it works.** Check Ethernet and firmware wake settings. Test two wakes from suspend, a held button and a press while already awake. Send one packet per press. An indicator should distinguish a packet sent from a confirmed wake. Test startup from shutdown separately on compatible systems.

## Help test from your couch

**Have another 2.4 GHz controller?** Open **Troubleshoot → New test report**, follow the [two-cycle checklist](hardware-notes.md#field-reports) and [share a reviewed report](https://github.com/SHRIVES93/button-buddy-95/issues/new?template=controller-report.md). Include the model printed on the controller, receiver ID, firmware if known and which trigger you tried. Failed tests help too.

**Want to test CEC?** [Describe your TV setup](https://github.com/SHRIVES93/button-buddy-95/issues/new) with the TV model, any CEC adapter, the HDMI connection path and whether you want power, input switching or both. Omit serial numbers, personal details and raw logs.

**Have a complete living-room build?** Contribute a [system capability report](hardware-notes.md#system-capability-reports) for the same hardware, firmware and software configuration. Report WOL from sleep and shutdown, USB power and wake, and each CEC action separately. Show what worked with unchanged settings and what required BIOS changes, OS configuration, an adapter or another workaround. The long-term goal is a reproducible higher-end Steam Machine-style PC with dependable couch controls; no complete build is certified by this roadmap. Failed and partial results are useful steps toward that goal.
