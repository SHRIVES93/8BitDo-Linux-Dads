# Your controllers, one guided setup — v0.31.0

**Available in preview.** Home lists connected controllers and receivers and
guides you through per-device USB wake, optional TV/Steam setup and testing.
The wake controls are usable in the guide itself and also remain available in
Customize for later changes.

1. **Find devices:** connect your controllers and receivers and refresh the
   list. Detected gamepads, known receivers and USB Bluetooth adapters appear
   separately. Connected Bluetooth controllers are listed through BlueZ. The
   explicit all-USB option helps identify an unfamiliar receiver; it does not
   claim that every USB device is a controller.
2. **Choose USB wake:** select a USB device and turn wake on or off. Remember
   the choice after restart, or use a temporary trial. Review external hubs
   before including them. Save an already-enabled choice or restore previous
   settings without a terminal command. The operating system handles
   administrator authentication.
3. **Test your setup:** continue through optional TV/Steam controls and check
   PC wake, gamepad input, TV picture and audio separately. Finishing the guide
   does not claim that any physical test passed.

**You’ll need:** The Linux desktop app, connected devices and a usable kernel
USB wake flag for each device you want to control. Firmware and hardware must
support the intended wake behavior. TV automation still targets the existing
8BitDo USB and Plasma Wayland setup.

**Good to know:** Root hubs and host controllers are observe-only. External
hubs can affect other attached devices; saved shared requirements are kept
when one receiver is turned off. Bluetooth wake belongs to the adapter.
Home/AppImage installs can need a first-use helper installation approval in
addition to the wake change. No new physical wake success is claimed.

[Try the preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.31.0)
· [Read the guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.0/docs/user-guide.md#first-setup)
· [USB wake details](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.0/docs/wake.md)

## Image alt text

Button Buddy’s glasses-wearing pixel penguin presents two
controllers and their receivers beside simple on/off symbols. Three panels
show finding connected devices, choosing USB wake for each device and testing
PC wake, picture, input and sound separately. The v0.31.0 card is labeled
available in preview and states that administrator approval is required and
physical wake is not guaranteed.

## Production brief

- Card type: feature; template `button-buddy-release-v1`.
- Release version: 0.31.0; release status: preview; feature status: available.
- Headline: Your controllers. One guided setup.
- Benefit: See connected devices and choose USB wake in the app.
- Penguin scene: Retained penguin with two controllers and their receivers,
  plus abstract on/off symbols; no fabricated application screenshot or
  implied successful hardware test.
- Row heading: How to use it
- Panel 1: Find devices / Review controllers and receivers.
- Panel 2: Choose USB wake / Turn it on or off for each device.
- Panel 3: Test your setup / Check PC, picture, input and sound.
- You’ll need: Linux desktop and USB wake-capable hardware.
- Good to know: Administrator approval required. Physical wake is not guaranteed.
- Call to action: Try the preview
- Tagline: Less tinkering. More gaming.
- Verified source: v0.31.0 implementation in `usb.py`, `wake.py`,
  `wake_helper.py`, `gui/usb_wake.py`, `gui/quick_setup.py`, and the matching
  user guide and wake reference. Release tests and review determine readiness;
  the graphic supplies no hardware evidence.
- Generation: Built-in image generation from the retained master PNG and the
  exact copy above. Keep the master unchanged.
