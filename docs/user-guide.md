# Button Buddy ’95 user guide

**Got ten minutes before bedtime?** Set up the receiver, test one Xbox tap with the PC awake, then launch a game. The other settings can wait.

[First setup](#first-setup) · [Find a screen](#find-a-screen) · [TV controls](#tv-controls) · [Big Picture](#big-picture) · [Login repair](#login-repair) · [Xbox + X](#repeat-the-refresh-with-xbox--x) · [Troubleshooting](#troubleshooting)

## First setup

1. [Install Button Buddy ’95](getting-started/install.md) and open it from the Linux applications menu or run `button-buddy gui`. Use the desktop app for these steps. The optional Flatpak is a separate checklist.
2. Sign in to KDE Plasma on Wayland. Plug in your 2.4 GHz USB receiver and turn on your 8BitDo controller in XInput mode. Wait for it to connect. Using Bluetooth instead? [Pair your pad](#bluetooth-and-missing-tools).
3. On **Home**, select your receiver if prompted. Read **Proposed changes**. If you see a blocker, fix the issue shown and choose **Check again**.
4. Choose **Set everything up for me**. Approve any required packages and leave the controller connected until verification finishes. If Home already says you’re good to go, skip to the test.
5. **Keep Linux awake.** Press and release the center **Xbox** button alone. All screens should go dark for two seconds, then return. HDMI audio may briefly pause. Choose **Launch Steam Big Picture** to play now if Steam is installed.

![Home with a selected receiver, proposed changes, checks and the green Set everything up for me button at bottom left.](../assets/guides/home.png)

*These screenshots show the v0.29.0 desktop app with example device and service data. Your port, USB ID and proposed changes will vary.*

For a walkthrough with individual approvals choose **Home → Advanced · Step by step**. Return with **Automatic setup**. See [what setup changes and how to undo it](quick-setup.md#verify-or-undo).

## Find a screen

Choose **User guide** at the top right or press **F1** to open offline help for the current screen. Pick a topic with the mouse or arrow keys. The green **Open** button takes you to that screen. **Esc** closes the guide and leaves your work in place.

![The offline guide with eight topics on the left, instructions for Home on the right and Open Home at bottom right.](../assets/guides/guide.png)

| I want to… | Open |
| --- | --- |
| Check my setup or launch Steam now | **Home** |
| Change the TV trigger or inspect USB wake | **Customize → USB & receiver** |
| Pair or reconnect a Bluetooth controller | **Customize → Bluetooth** |
| Change what happens when Linux wakes | **Customize → After resume** |
| Check the listener or restore saved settings | **Customize → Service** |
| Set up a repeatable Xbox + X refresh | **Customize → Shortcut** |
| Check a blank TV or a missing controller | **Troubleshoot** |
| Review and install missing tools | **Dependencies** at the top right |

## TV controls

![Power on the controller, wait for the receiver to connect and tap the center Xbox button.](../assets/8bitdo-linux-xbox-steps.png)

The default gives you **one successful refresh per connection**. Steam may also open Guide. Further taps leave the display alone until the next connection. No Steam binding is required for this trigger.

To change it, select your physical controller under **Customize → USB & receiver**. Choose **Use Xbox button** for the default or **Refresh on reconnect** to skip the tap. Reconnect mode requires the gamepad input to disappear when you turn the pad off and reappear when it connects. **Stop watcher** removes the trigger. [Check which mode works for your receiver](reconnect.md).

**Before trying suspend**, save your game and keep a keyboard handy. On Home, choose **Check wake settings**, select the receiver and choose **Preview wake path**. A lit receiver only confirms the wireless link. If the PC stays asleep, [check USB wake in firmware and Linux](wake.md) or [use Wake-on-LAN](wake-on-lan.md). The TV refresh runs once Linux is awake and leaves the TV input selection alone.

## Big Picture

![After resume showing a five-second delay, automatic Steam client selection, Big Picture enabled and Leave screens unchanged.](../assets/guides/resume.png)

1. Under **Customize → After resume**, select your Steam client. Start with **auto** and a five-second delay.
2. Check **Open Steam Big Picture**. Leave Steam running or check **Allow starting Steam when closed**. If a [sleep hook already opens Big Picture](display.md#keep-an-existing-big-picture-hook), let that hook handle Steam and clear the app’s Big Picture checkbox.
3. Choose **Leave screens unchanged** if the controller handles the refresh. Select **Save settings**. Switching resolution can cause loud HDMI audio noise and saving a mode switch tests it immediately.
4. If Button Buddy should handle resume, open **Customize → Service → Status**. Choose **Enable at login** if the resume listener is off. **Run saved actions** performs those actions immediately, including any enabled display changes.

## Login repair

![Service showing the listener controls in the first row and Save for login, Repair now and Turn off login repair in the second.](../assets/guides/service.png)

**New setup** includes login repair in the proposed plan. **Already set up?** Choose **Customize → Service → Save for login** once while everything works. This replaces the saved reference, so use **Repair now** instead if an update already broke things.

At desktop login, Button Buddy checks your saved preferences, enabled services, controller trigger and managed Plasma shortcut. Your controller can be off. Repair leaves Steam and the TV alone. Edits made in the app update the saved copy. Save again after intentional manual edits or login repair may undo them.

**Turn off login repair** clears the recovery copy and keeps your current settings. **Disable** stops the separate resume listener. [See backups, exclusions and terminal commands](customization/settings.md#repair-settings-at-login).

## Repeat the refresh with Xbox + X

Use this optional fallback if the TV loses the picture again while you’re still connected.

1. Under **Customize → Shortcut** on Plasma 6 Wayland, choose **Check shortcut**. Create an available shortcut or keep an existing one. Test the keys with the PC awake.
2. In Steam, open **Settings → Controller → Guide Button Chord Layout → Edit Layout → Buttons**. Check whether X already has an action you want to keep.
3. For the default shortcut, assign **Ctrl** to X. Use **Add Sub Command** for **Alt**, **Shift** and **R**. Leave **Cycle Commands** off and save. If you picked another letter, use it instead of R.
4. With Steam running, hold **Xbox** and tap **X**. This repeats the two-second refresh. If only the keyboard works, [review the Steam mapping](display.md#map-a-controller-shortcut).

![Shortcut wizard on the Steam Input step, showing Xbox plus X mapped to Ctrl plus Alt plus Shift plus R.](../assets/guides/shortcut.png)

## Bluetooth and missing tools

For Bluetooth, enable the PC radio, put your controller into pairing mode and open **Customize → Bluetooth → Scan for 10 seconds**. Verify the name and address before choosing **Pair & connect**. For a paired pad choose **Known devices → Reconnect**. [Bluetooth pairing](controllers.md) alone does not provide the USB receiver’s one-tap refresh.

For missing software, open **Dependencies**. Select the features you need, choose **Check again**, review the packages and choose **Install missing packages**. Afterward, choose **Check again → Back to app**. [More installation options](dependencies.md).

## Troubleshooting

On **Troubleshoot**, choose **Check again**. Check the PC, picture and Steam separately.

| Symptom | Try this first |
| --- | --- |
| No gamepad input | Check XInput mode, connect the pad, then choose **USB & receiver → Refresh devices**. [USB checks](usb.md) |
| Receiver lights up but PC stays asleep | Wake with a keyboard or the power button. [Check hardware wake](wake.md) |
| Linux is awake but the TV is blank | Check the TV input. When you can see the app, use **Test TV refresh**. It briefly blanks every screen. [Display help](display.md) |
| TV refreshes twice | Under **After resume**, choose **Leave screens unchanged** and save. Check for other refresh scripts. |
| Steam stays closed | Check the selected client, **Allow starting Steam when closed** and the listener under **Service**. |
| Update changed the setup | Check **Service → Status**. If a saved profile exists, choose **Repair now**. Reinstall missing tools separately. |

**New test report** creates a local draft. Review it before sharing. [More troubleshooting](troubleshooting/README.md) · [Back to Button Buddy](../README.md)
