# Button Buddy ’95 user guide

**Got ten minutes before bedtime?** Choose your controller's picture, give it a familiar name and color, then let Home guide you through its connection, USB wake choices, optional TV controls and a real-world test.

These instructions cover this **development checkout**, including the visual controller picker, saved labels and automatic motherboard and BIOS power-on check. They do not describe a new stable release. For an installed **v0.32.0**, use the [guide at that release tag](https://github.com/SHRIVES93/button-buddy-95/blob/v0.32.0/docs/user-guide.md); its [release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.32.0) records the exact build and preview publication status. For **v0.31.1**, use its [tagged guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.31.1/docs/user-guide.md). Press **F1** for help that matches your installed build.

[First setup](#first-setup) · [TV sizing](#reading-from-the-couch) · [USB wake](#choose-usb-wake-for-each-device) · [Find a screen](#find-a-screen) · [TV controls](#tv-controls) · [Big Picture](#big-picture) · [Login repair](#login-repair) · [Xbox + X](#repeat-the-refresh-with-xbox--x) · [Troubleshooting](#troubleshooting)

## Reading from the couch

The desktop app starts maximized in TV mode. The initial size takes screen height and desktop scaling into account. Use **Ctrl+Shift++** (hold Ctrl and Shift and press the **=** key on a US keyboard) to enlarge the main window’s contents. **Ctrl+-** shrinks them and **Ctrl+0** restores TV mode. Use the percentage button at the top to switch between desktop size and TV mode. Scrollbars appear when the controls need more room. Zoom changes last until you close the app.

## First setup

USB wake controls use the Linux settings exposed by your devices. The optional TV setup targets an 8BitDo USB receiver in a local KDE Plasma Wayland session. See [my tested hardware](hardware-notes.md) for recorded results and [adjacent configurations](configurations.md) for other distributions or desktops. Those starting points have not been personally tested by the maintainer.

1. [Install Button Buddy ’95](getting-started/install.md) and open it from the Linux applications menu or run `button-buddy gui`.
2. **Your controller:** choose its photo, or use **I’m not sure / another controller**. Search for an exact model when similar controllers look alike. Product photos identify models; their presence does not establish support. Choose **Continue**, set a familiar name, an app color and an optional preferred player, then **Save & connect**.
3. **Connect:** plug in the receiver or cable and turn on the controller. Choose **Refresh devices**, select its connection card, and choose **Use this device**. **Show device details** reveals the USB table and the option to show unidentified devices. This step saves the label's connection without changing hardware settings.
4. **USB wake:** if wake is **Off**, choose **Use this adapter and enable wake**. If wake is already **On**, the button says **Use this adapter and save wake**. Approve the desktop administrator prompt. Button Buddy enables wake for that adapter and its capable external USB hubs, remembers the choice for restart, and reads the settings back before moving to TV setup. The hubs being included are listed before you apply; other devices on those hubs may also wake the PC. **Skip USB wake** makes no further hardware changes and does not undo an earlier attempt.
5. **TV & Steam:** read what Button Buddy will change, then choose **Apply recommended setup**. It installs supported missing tools, loads the system driver if needed, configures its TV/Steam services and checks the result. **Show technical details** reveals the underlying checks. The optional **Xbox + X shortcut** opens within this step. You can skip TV setup and retain your current settings. A Bluetooth adapter or unsupported device is never silently replaced by another connected receiver.
6. **Test & finish:** follow the questions and choose **Yes, it worked**, **No, it didn't** or **Not tested**, then **Next check**. Test controller input in Steam and the TV trigger while Linux is awake first. For the default trigger, reconnect the controller and press and release **Xbox** alone: all screens should go dark for two seconds and return, and HDMI audio may briefly pause. **Launch Steam Big Picture**, **Test screen refresh** and **Try suspend** run the requested actions in the app. Display refresh and suspend require confirmation. The guide separately asks whether the selected controller woke the PC, whether the picture returned after resume and whether sound returned. Failed checks show next steps, and **Previous check** lets you correct an answer.

Changes apply when you choose their buttons; **Continue** and **Finish setup** do not apply hidden changes. Finish keeps unanswered checks marked **Not tested** and shows your actual answers. Dated answers are saved privately for that exact connection. Switching controllers shows its own history. Relevant settings, kernel or app build changes mark affected checks for retesting; names and colors do not. Starting a new trial keeps the older history and marks its current checks untested. Reopening Home reads current devices and preferences. Use **Customize** for individual controls later. See [what setup changes, preserves and how to undo it](quick-setup.md).

The in-app guide performs supported commands for you; it does not require copying a preview into a terminal. You still handle physical steps such as reconnecting the controller, choosing its hardware mode, changing BIOS/UEFI USB wake settings if required, or mapping the optional Xbox + X chord in Steam. **Test screen refresh** verifies the display action only, not the controller trigger. A keyboard or power button waking the PC does not count as a successful controller wake. These saved answers are your observations, not an automatically published compatibility report. **Save selected diagnostics** creates a local file containing that connection’s history and bounded diagnostic details. Review it before sharing; the app uploads nothing.

## Your saved controllers

Home shows the saved controller cards when you return. **Edit** changes a name,
color or preferred player. Colors are app labels, not controller LED settings.
**Set up connection** starts a fresh hardware choice; USB links identify a
receiver at a port, not a unique physical controller. **Save for later** returns
to your cards. **Remove controller label** leaves hardware settings intact.

**Steam player** guides you to check the controller in Steam. Choose its observed
player and **I checked this in Steam** to record a dated, manual observation.
The app does not read or change Steam's live order. Preferred player is only
your preference. Changing the model, linked connection or preferred player
clears a previous check; names and colors do not. See the [label and player
reference](quick-setup.md#names-colors-and-steam-players).

## Choose USB wake for each device

Home guides you through enabling wake for the selected adapter. A cancelled prompt, a failed change or an unconfirmed saved setting keeps you on the USB wake step with an explanation. Reconnect an adapter that disappeared and choose **Refresh devices** before trying again. Recovery errors show **Restore previous settings** when the selected device has a saved choice that must be restored first.

For individual changes later, open **Customize → USB & receiver** and select a device. **Guided setup** starts Home with that exact selection after checking that it is still connected. **USB wake** shows its current kernel setting; **Preference** on Home shows whether Button Buddy has saved an on/off choice. Use **Turn USB wake on** or **Turn USB wake off**. **Save current choice** remembers an already-enabled or already-disabled setting without toggling it first. Clear **Remember after restart** for a temporary trial.

In Customize, **Also enable the external USB hubs shown above** lets you choose the hub scope manually. Turning one controller off leaves hubs enabled while another saved controller policy still needs them. **Restore previous settings** removes that device's managed choice and restores its earlier flags on matching hardware. It is different from deliberately keeping wake off.

When Linux identifies a Bluetooth controller's USB adapter, selecting that controller targets its matching adapter and shows the adapter's USB port. A Bluetooth pad has no separate USB wake switch, and changing its adapter can affect every device using it. An unmatched or non-USB radio needs a different wake method; the app offers **Skip USB wake**. Devices without a usable kernel wake flag stay visible with their actual status and guidance. Root hubs and the host controller are shown for diagnosis in Customize and remain unchanged by setup.

The desktop may request administrator approval. A home or Setup AppImage installation can request an additional approval on first use to install the system wake helper. Button Buddy does not collect your password.

An **On** flag is a configured permission, not a completed wake test. If an upstream flag remains off, review that path and the PC's BIOS/UEFI wake settings before relying on suspend. See [USB wake, persistence and recovery](wake.md).

**Power on after shutdown** is a separate automatic check beside the wake
controls. It reads your motherboard and BIOS details and shows whether the
manufacturer documents USB power-on for that model, explicitly excludes it,
or leaves the result unknown. Choose **Show power-on guidance** for available
firmware steps and a separate receiver test. You do not need to identify the
board or search for its manual yourself. The check does not change firmware
settings, shut down the PC or claim that the selected receiver has passed.
Unknown shutdown support does not prevent setting up wake from sleep.
[What the power-on assessment can establish](power-on.md).

## Find a screen

Choose **User guide** at the top right or press **F1** to open offline help for the current screen. Pick a topic with the mouse or arrow keys. The **Open** button takes you to that screen. **Esc** closes the guide and leaves your work in place.

| I want to… | Open |
| --- | --- |
| Find connected controllers, configure wake and test setup | **Home** |
| Change a device's wake choice or the TV trigger later | **Customize → USB & receiver** |
| Pair or reconnect a Bluetooth controller | **Customize → Bluetooth** |
| Change or test resume actions and check their status | **Customize → After resume** |
| Save or restore a working setup | **Customize → Recovery** |
| Set up a repeatable Xbox + X refresh | **Customize → Shortcut** |
| Check a blank TV or a missing controller | **Troubleshoot → Overview** |
| Review missing tools or the optional Decky integration | **Troubleshoot → System checks** |

## TV controls

![Power on the controller, wait for the receiver to connect and tap the center Xbox button.](../assets/8bitdo-linux-xbox-steps.png)

The default gives you **one successful refresh per connection**. Steam may also open Guide. Further taps leave the display alone until the next connection. No Steam binding is required for this trigger.

To change it, select your physical controller under **Customize → USB & receiver**. Under **Refresh TV when**, choose **First Xbox tap after connection** or **Controller reconnects**, then **Apply trigger**. Reconnect mode requires the gamepad input to disappear when you turn the pad off and reappear when it connects. **Turn off controller refresh** removes the trigger. [Check which mode works for your receiver](reconnect.md).

**Before trying suspend**, save your game and keep a keyboard handy. Use **Home** to enable wake for your chosen receiver. Inspect its detailed USB path and upstream flags in **Customize → USB & receiver**. A lit receiver only confirms the wireless link. If the PC stays asleep, [check USB wake in firmware and Linux](wake.md) or [use Wake-on-LAN](wake-on-lan.md). The TV refresh runs once Linux is awake and leaves the TV input selection alone.

## Big Picture

1. Under **Customize → After resume**, select your Steam client. Start with **auto** and a five-second delay.
2. Check **Open Steam Big Picture**. Leave Steam running or check **Allow starting Steam when closed**. If a [sleep hook already opens Big Picture](display.md#keep-an-existing-big-picture-hook), let that hook handle Steam and clear the app’s Big Picture checkbox.
3. Choose **Leave screens unchanged** if the controller handles the refresh. Select **Save settings**. Saving a mode change validates the selected output and timings. Switching resolution can cause loud HDMI audio noise.
4. Choose **Check status**, then turn on **Run actions after resume** if Button Buddy should handle resume. **Test resume actions** performs the saved actions immediately, including any enabled display changes.

## Login repair

**New setup** includes login repair in the proposed plan. **Already set up?** Choose **Customize → Recovery → Save setup for login** once while everything works. This replaces the saved reference, so use **Repair now** instead if an update already broke things.

At desktop login, Button Buddy checks your saved preferences, enabled services, controller trigger and managed Plasma shortcut. Your controller can be off. Repair leaves Steam and the TV alone. Edits made in the app update the saved copy. Save again after intentional manual edits or login repair may undo them.

**Turn off login repair** clears the recovery copy and keeps your current settings. To stop automatic resume actions, clear **After resume → Run actions after resume** separately. [See backups, exclusions and terminal commands](customization/settings.md#repair-settings-at-login).

## Repeat the refresh with Xbox + X

Use this optional fallback if the TV loses the picture again while you’re still connected.

1. Expand **Optional Xbox + X shortcut** in **Home → TV & Steam**, or use **Customize → Shortcut** later. On Plasma 6 Wayland, choose **Check shortcut**. Create an available shortcut or keep an existing one. Test the keys with the PC awake.
2. In Steam, open **Settings → Controller → Guide Button Chord Layout → Edit Layout → Buttons**. Check whether X already has an action you want to keep.
3. For the default shortcut, assign **Ctrl** to X. Use **Add Sub Command** for **Alt**, **Shift** and **R**. Leave **Cycle Commands** off and save. If you picked another letter, use it instead of R.
4. With Steam running, hold **Xbox** and tap **X**. This repeats the two-second refresh. If only the keyboard works, [review the Steam mapping](display.md#map-a-controller-shortcut).

![Hold Xbox and tap X to repeat the TV refresh after configuring the optional Steam shortcut.](../assets/8bitdo-linux-xbox-x-comic.png)

## Bluetooth and missing tools

For Bluetooth, enable the PC radio, put your controller into pairing mode and open **Customize → Bluetooth → Scan for 10 seconds**. Verify the name and address before choosing **Pair & connect**. For a paired pad choose **Known devices → Reconnect**. [Bluetooth pairing](controllers.md) alone does not provide the USB receiver’s one-tap refresh.

For missing software, open **Troubleshoot → System checks**. Select the features you need, choose **Check again**, review the packages and choose **Install missing packages**. Check again afterward to verify the result. **Check Decky** runs the separate optional Loader/plugin check when you need it. [More installation options](dependencies.md).

## Troubleshooting

On **Troubleshoot → Overview**, choose **Check again**. Check the PC, picture and Steam separately.

| Symptom | Try this first |
| --- | --- |
| No gamepad input | Check XInput mode, connect the pad, then choose **USB & receiver → Refresh devices**. [USB checks](usb.md) |
| Receiver lights up but PC stays asleep | Wake with a keyboard or the power button. [Check hardware wake](wake.md) |
| Linux is awake but the TV is blank | Check the TV input. When you can see the app, use **Test TV refresh**. It briefly blanks every screen. [Display help](display.md) |
| TV refreshes twice | Under **After resume**, choose **Leave screens unchanged** and save. Check for other refresh scripts. |
| Steam stays closed | Check the selected client, **Allow starting Steam when closed** and **Run actions after resume** under **After resume**. |
| Update changed the setup | Open **Recovery → Check status**. If a saved profile exists, choose **Repair now**. Reinstall missing tools separately. |

**New test report** creates a local draft. Review it before sharing. [More troubleshooting](troubleshooting/README.md) · [Back to Button Buddy](../README.md)
