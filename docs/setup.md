# First run with Button Buddy ’95

**Home** checks your receiver and login services whenever you open the app. **Customize** groups the individual settings. **Troubleshoot** runs local checks. Return to this tab any time to check a new receiver.

## Automatic setup

On KDE Plasma Wayland, plug in the USB receiver, turn on the controller and let it connect. Select a receiver if you have more than one. The initial check is read-only. Choose **Check again** after connecting a device or resolving a blocker.

Review the listed changes, then click **Set everything up for me** once. Linux may ask you to authenticate. The app verifies the result before inviting you to test. Leave the computer awake. Once the controller connects, press and release Xbox by itself. All screens should switch off for two seconds and come back on. See [what changes and how to undo it](quick-setup.md).

## Advanced

Choose **Advanced · Step by step** to walk through the individual controls or **Skip setup** to keep your current setup. The **Automatic setup** button returns to the automatic checks.

Each step opens the relevant controls. Choose **Home** again to pick up where you left off in the same session.

1. **Check your setup** — Choose **Check compatibility** for a [read-only desktop report](diagnostics.md). Select **Check dependencies** and review the tools for your connection and desktop. Install any missing packages you need, then choose **Back to app**. See [dependency options](dependencies.md).
2. **Connect a controller** — Plug in a USB data cable or receiver, switch on the controller, and wait for a connection. Choose **USB & receiver** and look for gamepad inputs. For wireless pairing, enable Bluetooth in desktop settings, open **Bluetooth** and scan. See [pairing instructions](controllers.md).
3. **Bring the TV back** — On Plasma 6 Wayland, choose **Shortcut wizard**. Keep your working key combination or create one, then assign it in Steam Input. Test with the PC awake. Hold Xbox and tap X. The [TV shortcut](display.md#map-a-controller-shortcut) can briefly blank every display. [Waking a sleeping computer](wake.md) requires hardware support.
4. **Return to Big Picture** — For automatic actions, review **After resume** and **Service**. If a sleep hook already opens Steam, [avoid duplicate requests](display.md#keep-an-existing-big-picture-hook). The manual shortcut works independently.

**Next** and **Back** only move through the guide. **Finish** and **Skip setup** remember your choice by creating an empty `setup-seen` file beside your settings. They leave controller bindings, packages, services and display options unchanged. You can always return to **Home**.
