# Setup from the couch — v0.31.0

**Available in preview.** This release brings connected controllers, USB wake
choices and optional TV setup into one guided Home flow. The desktop also
opens in TV mode and supports keyboard zoom.

## Release highlights

1. **Device list:** review detected USB gamepads, known receivers, USB Bluetooth
   adapters and connected Bluetooth controllers. Identical USB receivers keep
   separate rows by port. An explicit all-USB view helps identify unfamiliar
   receivers without advertising universal controller support.
2. **USB wake:** turn a selected device on or off, save the choice after
   restart, include external hubs explicitly or restore previous settings.
   Desktop authentication replaces terminal hopping. Shared hub ownership and
   interrupted-transaction recovery protect other saved device choices.
3. **TV mode:** the main desktop window opens maximized with larger controls.
   Ctrl+Shift+plus enlarges, Ctrl+minus reduces and Ctrl+0 restores the initial
   TV size. Changes last for the current application session.

**You’ll need:** The Linux desktop application. Wake changes require
administrator approval and a usable kernel USB wake flag. TV automation
retains its 8BitDo USB and Plasma Wayland requirements. Native packages include
the system wake helper; home/AppImage installations can request an additional
first-use installation approval.

**Good to know:** Physical controller wake, TV/audio recovery and couch
readability still need testing on the exact packaged build. Root hubs and
host controllers are observe-only. The optional Decky plugin stays at 0.1.0
with host API 1 and remains experimental. This release does not establish
Decky marketplace acceptance, Armada support or new hardware successes.

Published v0.30.0 and v0.30.1 remain unchanged. Install this fixed v0.31.0
preview when testing the new wizard; a moving nightly may contain later code.

[Try the preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.31.0)
· [First setup](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.0/docs/user-guide.md#first-setup)
· [Wake reference](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.0/docs/wake.md)

## Image alt text

Button Buddy’s glasses-wearing pixel penguin sits beside a TV
and connected controllers. Three panels describe the device list, per-device
USB wake controls and larger TV-mode controls. The v0.31.0 release overview
is labeled available in preview and states that hardware wake and couch
readability still need testing.

## Production brief

- Card type: release; template `button-buddy-release-v1`.
- Release version: 0.31.0; release status: preview.
- New features: `guided-usb-wake`, `tv-mode`.
- Headline: Setup from the couch
- Benefit: Find your controllers, choose USB wake and enlarge the app for TV.
- Penguin scene: Retained penguin on a couch with controller, keyboard and
  USB receivers beside a TV showing abstract larger interface blocks.
- Row heading: Release highlights
- Panel 1: Device list / Review connected controllers and receivers.
- Panel 2: USB wake / Choose on or off inside guided setup.
- Panel 3: TV mode / Larger controls and keyboard zoom.
- You’ll need: Linux desktop. Administrator approval for USB wake.
- Good to know: Hardware wake and couch readability still need testing.
- Call to action: Try the preview
- Tagline: Less tinkering. More gaming.
- Verified source: v0.31.0 source and documentation, including TV zoom from
  merged commit `99b22720f21d3bb5b67f1e91c37fb56b35c491ec`, and the guided USB
  wake implementation and regression tests in the same release.
- Generation: Built-in image generation from the retained master PNG and the
  exact brief above. Preserve the master; review this exported graphic against
  the actual code and pending physical-validation status.
