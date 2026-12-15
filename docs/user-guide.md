# PudgyPad user guide

Choose your controller’s picture, give it a familiar name and color, then follow its connection, USB wake, TV and Steam setup, and a real-world test. PudgyPad opens in your ordinary browser and keeps its work on this PC. There is no account, cloud dashboard, or required internet connection for the interface.

These instructions cover this **development checkout**, including the local browser application. They do not announce a new stable release. Open the Linux applications-menu entry or run `button-buddy gui`. The launcher starts the local service and opens an authenticated browser tab; use the launcher again if a tab says its session has ended. The optional `button-buddy gui --native` command keeps the older Tk interface available during the transition. Its detailed controls are described in the [pre-browser guide](https://github.com/SHRIVES93/pudgypad/blob/7007a5acfde8a4783d1ab5a1cb33eabe0cce9fe4/docs/user-guide.md). For an installed **v0.32.0**, use that [tagged guide](https://github.com/SHRIVES93/pudgypad/blob/v0.32.0/docs/user-guide.md) and its [release page](https://github.com/SHRIVES93/pudgypad/releases/tag/v0.32.0); for **v0.31.1**, use its [tagged guide](https://github.com/SHRIVES93/pudgypad/blob/v0.31.1/docs/user-guide.md).

[First setup](#first-setup) · [TV sizing](#reading-from-the-couch) · [USB wake](#choose-usb-wake-for-each-device) · [Find a screen](#find-a-screen) · [TV controls](#tv-controls) · [Big Picture](#big-picture) · [Login repair](#login-repair) · [Xbox/Guide/Home + X](#repeat-the-refresh-with-xboxguidehome--x) · [Troubleshooting](#troubleshooting)

## Reading from the couch

The browser interface starts at **150%**. Use **Size** at the top to choose 100%, 125%, 150%, or 200%. This preference is remembered by the browser for the local app address. The page scrolls and its cards reflow when controls need more room. Your browser’s own zoom and full-screen controls also remain available.

**Ctrl+Shift++** enlarges the app (hold Ctrl and Shift and press the **=** key on a US keyboard). **Ctrl+Shift+-** shrinks it; **Ctrl+Shift+0** restores 150%. Ordinary Ctrl-plus/minus remains the browser’s zoom control. **F1** opens the local **Help & recovery** panel without discarding the current setup page or its draft. **Esc** closes help or a confirmation dialog. Choosing a different page through navigation leaves that page’s unsaved draft behind; saved settings and labels are retained.

Use **Tab**, **Shift+Tab**, and arrow keys to move, then **Enter** to choose. Text fields and menus retain their normal keyboard behavior. A standard-mapped gamepad can use the D-pad or left stick to move, **A** to select, and **B** to go back. Press a controller button while this page is active if the browser has not exposed the gamepad yet. A keyboard or pointer remains useful for names and text entry.

## First setup

[Install PudgyPad](getting-started/install.md), open it and choose **Set up a controller** on Home. To add another, choose **My controllers → Add a controller**.

1. **Your controller** — Search by model or edition. Pick a photo or **Another controller / I’m not sure**. Choose a name, color and optional preferred player, then **Save & connect**. The photo is a label. [Check tested hardware](hardware-notes.md) for compatibility.
2. **Connect** — Plug in your receiver or data cable and turn on the controller in the [right mode](usb.md). Select **Look again**, pick the matching card and choose **Use this connection**. For Bluetooth, [pair your controller](#bluetooth-and-missing-tools).
3. **USB wake** — Want to wake the PC with this controller? [Review and apply wake settings](#choose-usb-wake-for-each-device). Otherwise choose **Skip USB wake**. Skipping leaves any previous changes in place.
4. **TV & Steam** — Automatic TV setup needs a supported 8BitDo USB receiver and a local Plasma Wayland session. Choose **Review the complete plan**. If there are [changes to make](quick-setup.md#what-tv--steam-setup-changes) and no blockers, choose **Apply reviewed setup** and confirm. Select **Continue to testing** when ready or to skip TV setup on [another desktop](configurations.md#partial-feature-path-for-gnome-cinnamon-and-other-desktops).
5. **Test & finish** — With the PC awake and the default TV trigger enabled, wait for the receiver to connect. Tap **Xbox/Guide/Home** alone. This refreshes all displays once per connection. Expect two seconds of darkness and a possible pause in HDMI audio. Check that picture and sound return. If you use Steam, choose **Open Steam Big Picture** and test the buttons.
6. If you want to test sleep, **save your work** and keep a keyboard or the power button within reach. Check [firmware support](wake.md#check-the-bios-or-uefi-first), then choose **Test sleep & wake** and confirm. Try waking the PC with the controller. If you needed the fallback, mark controller wake **Didn’t work**.
7. Choose **Worked**, **Didn’t work** or **Not tested** for each result. Select **Save my observations**, then **Finish setup** to see the summary. **Back home** returns to your controller cards.

[What each test checks](quick-setup.md#answer-the-test-questions) · [Fix a problem](#troubleshooting) · [Set up the optional Xbox/Guide/Home + X shortcut](#repeat-the-refresh-with-xboxguidehome--x)

## Your saved controllers

**Home** and **My controllers** show saved controller cards. Open a card to revisit connection and setup. **Edit** changes its name, label color, or preferred player, then **Save label** commits those choices. Label colors do not change controller LEDs, and a preferred player does not assign Steam’s player order.

In **Edit → Steam player & connection**, choose the player you actually checked in Steam and **Record my Steam check**. The result is a dated manual observation. PudgyPad does not read or change Steam’s live order. Changing model, linked connection, or preferred player clears an older Steam observation; changing name or color preserves it. Select **Not checked / clear check** to remove a previous observation.

**Forget linked connection** removes the label’s connection link. **Remove this label**, followed by its confirmation, removes the personal label while preserving hardware settings and test history. A USB link identifies a receiver at a port, not a unique controller behind that receiver. To change the model, open the controller’s setup and go **Back** to **Your controller**. See the [label and player reference](quick-setup.md#names-colors-and-steam-players).

## Choose USB wake for each device

Open your controller’s setup and select its connection. On **USB wake**, check the device and port. For Bluetooth, the setting applies to every device sharing that USB adapter. If the adapter has no usable USB wake path, keep another way to wake the PC.

1. Leave **Keep this wake setting after reconnects and restarts** checked to save it for this device and port. Clear it for a temporary test.
2. **Include supported external USB hubs** is off by default. Select it only if you want to enable the hubs shown in the review. Other devices on those hubs may wake the PC too.
3. Choose **Review wake settings** to see what will change. Check the list, then choose **Apply wake settings**. Approve any administrator prompt on your desktop. The browser never asks for your password.
4. Look for **Wake settings were verified**. That confirms the Linux settings. Choose **Continue to TV & Steam** and test physical wake in **Test & finish**. If approval failed or you cancelled, check the current setting before retrying.

**To turn wake off**, expand **Disable or restore USB wake**, choose **Review disable wake**, then **Apply wake settings**. **To undo PudgyPad’s changes**, choose **Review restore policy**, then **Restore wake policy**. This restores the previous settings, which may have allowed wake.

**Receiver missing?** Reconnect it and choose **Connect → Look again**. To remove a saved policy while the receiver is unplugged, use **Connect → Review saved wake policy restore**. Reconnect the receiver before testing.

[Check firmware, saved rules and recovery](wake.md) · [Starting from full shutdown](power-on.md#read-the-result)

## Find a screen

Use the navigation bar or **F1** for offline **Help & recovery**. The F1 panel can be closed with **Close help**, **Esc**, or the controller’s **B** button. Opening help does not apply an action.

| I want to… | Open |
| --- | --- |
| Identify a controller, link its connection, configure wake, and test it | **Home → Set up a controller**, or a card in **My controllers** |
| Change a saved controller’s name, color, or manually observed Steam player | **My controllers → Edit** |
| Pair or reconnect a Bluetooth controller | **Bluetooth** |
| Change Steam, delay, or display preferences | **Settings → Steam / After resume / Display / Display mode** |
| Change the resume helper or the receiver trigger | **Settings → Background helpers & recovery** |
| Save or restore a working setup | **Settings** or **Help & recovery → Background helpers & recovery** |
| Register the optional TV shortcut | **Settings → TV refresh shortcut** |
| Review observations and export a selected report | **Test history** |
| Check prerequisites, motherboard guidance, or an interrupted action | **Help & recovery** |

## TV controls

![Power on the controller, wait for the receiver to connect and tap the center Xbox/Guide/Home button.](../assets/8bitdo-linux-xbox-steps.png)

The default gives you **one successful refresh per connection**. Steam may also open its Guide interface. Further taps leave the display alone until the next connection. This trigger requires no Steam Input binding.

To change it deliberately, open **Settings → Background helpers & recovery → Choose the receiver shortcut manually**. Select the exact receiver and choose **First Xbox/Guide/Home tap after connection** or **When the controller connects**, then **Review receiver shortcut**. The confirmation identifies the receiver and explains the brief display/audio interruption. Reconnect mode requires gamepad input to disappear when the pad turns off and reappear on connection. **Stop shortcut** stops the controller monitor while preserving its wake settings and personal label. [Trigger details](reconnect.md).

Before trying sleep, save your game and keep a keyboard or the PC’s power button available. A lit receiver confirms a wireless link; it does not prove Linux resumed. If the PC stays asleep, [check hardware wake](wake.md) or consider [Wake-on-LAN](wake-on-lan.md). The TV refresh runs once Linux is awake and does not change the TV’s selected input.

## Big Picture

1. In **Settings → Steam**, choose **Steam installation**. Start with **auto**. In **After resume**, a five-second **Resume delay** is a useful starting value.
2. Enable **Open Steam Big Picture** and, if desired, **Start Steam if closed**. If an [existing sleep hook opens Big Picture](display.md#keep-an-existing-big-picture-hook), let it own that action and turn off the duplicate PudgyPad preference.
3. Review the **Display** choices. If the controller trigger already handles recovery and no automatic display action is wanted, turn all display actions off. Screen-power refresh cannot combine with power-on or display-mode cycling. Choose **Review & save preferences**, review the changes, then **Save preferences**.
4. Under **Background helpers & recovery**, use **Enable helper** when PudgyPad should run its saved routine after resume. The controller wizard’s **Test saved resume routine** performs a revision-checked copy of those saved actions immediately.

Display mode cycling is an advanced fallback. The app requires a supported active output, a different listed temporary timing, a fresh review, and explicit HDMI-risk acceptance. **Display modes & a temporary test → Review temporary mode test** previews the exact change and restoration. HDMI changes can cause loud soundbar noise even while muted; disconnect affected audio equipment before accepting that option. Check picture, audio, HDR, VRR, color, refresh rate, and other displays afterward. Saving preferences alone does not run a display test.

## Login repair

Guided setup includes login repair in its reviewed plan when applicable. For an existing working setup, choose **Settings → Background helpers & recovery → Save setup for login**. This saves the current managed reference. If a later update already broke the setup, inspect **Saved setup details** and use **Restore saved setup** instead of replacing the reference with the broken state.

At login, PudgyPad checks the saved managed preferences, services, trigger, and Plasma shortcut. The controller can be off, and login repair does not itself open Steam or refresh the TV. Managed edits keep the recovery copy in sync. Save again after intentional manual edits if they should become the new reference.

**Disable login recovery** stops automatic repair and clears the recovery copy while preserving current settings. **Stop helper** independently stops automatic resume actions; **Stop shortcut** stops the controller TV monitor. [Backups, exclusions, and terminal commands](customization/settings.md#repair-settings-at-login).

<a id="repeat-the-refresh-with-xbox--x"></a>

## Repeat the refresh with Xbox/Guide/Home + X

Use this optional shortcut if the picture disappears again while the controller remains connected. It lets you repeat the TV refresh without reconnecting the controller. With the default controller helper enabled, the first standalone Xbox/Guide/Home tap after connecting already refreshes the TV once; you can skip this Steam mapping and keep that behavior.

Linux must already be awake. The refresh switches all displays off for two seconds and back on; it does not power on the PC or change the TV’s selected input.

1. Expand **Optional: repeat TV refresh with Xbox/Guide/Home + X** in the wizard’s **TV & Steam** step, or open **Settings → TV refresh shortcut**. Choose **Prepare shortcut & open Steam**. PudgyPad checks Plasma and shows the exact keyboard shortcut for review. It reuses an existing managed shortcut, including a different letter, and preserves conflicting or modified assignments. You can choose another letter before installing a new shortcut.
2. Confirm the review. PudgyPad registers the desktop shortcut and requests Steam’s settings together. An existing shortcut uses **Open Steam to map Xbox/Guide/Home + X** instead; it is checked and reused. **Desktop shortcut ready** confirms the keyboard assignment. The Steam controller assignment still needs your review, save and test.
3. In **Steam Settings → Controller**, scroll down to **Non-Game Controller Layouts**.

   ![Controller selected in Steam Settings](../assets/steam-controller.webp)

4. Turn on **Enable Guide Button Chords for controllers**. Choose **Edit** beside **Guide Button Chord Layout**. Desktop Layout is the row above it.

   ![The Guide Button Chords toggle and the lower Edit button](../assets/steam-chords.webp)

5. Open **Edit Layout → Buttons**. Check what X does first. If you want to keep that action, use an unused button instead. Select **X → Keyboard → Right Shift** for **Command 1**.
6. Open the gear beside **Command 1** and choose **Add sub command**, directly below **Add extra command**. Select the new row and choose **Keyboard → Alt**. If Right Shift disappears, restore it and select the new row.

   ![The X gear menu showing Add sub command between Add extra command and Edit multi-binding timing](../assets/steam-menu.webp)

7. Return to the same gear twice more. Add **Control**, then **R** or the letter PudgyPad shows. Leave **Cycle Commands** off. Expand X and check for **one Command 1 and three indented Sub Command rows**. Save the layout.

   ![X expanded with Right Shift as Command 1 and Alt, Control and R as sub commands](../assets/steam-binding.webp)

   This shortcut refreshes the TV after the PC resumes. [USB wake](#choose-usb-wake-for-each-device) is a separate setup step.

8. With Steam running, hold **Xbox/Guide/Home** and tap **X** or your chosen button. Check whether the TV picture recovered and record the controller-shortcut observation. [Steam mapping details](display.md#map-a-controller-shortcut).

If the Steam settings request cannot be confirmed, the registered keyboard shortcut stays ready. Choose **Try opening Steam again**, or open Steam’s settings yourself and follow the same mapping instructions. A successful launch request does not establish that a controller binding was saved or worked.

![Hold Xbox/Guide/Home and tap X to repeat the TV refresh after configuring the optional Steam shortcut.](../assets/8bitdo-linux-xbox-x-comic.png)

If you stop after preparing the desktop shortcut, its keyboard combination still works by itself. Xbox/Guide/Home + X keeps its existing Steam assignment until you map it. PudgyPad prepares the managed Plasma shortcut and requests Steam’s settings; it does not edit Steam Input layouts. **Desktop shortcut options** contains the separate installation and removal controls. **Remove shortcut** removes the managed desktop assignment; any Steam chord you created remains yours to edit in Steam.

## Bluetooth and missing tools

Turn on the PC radio, put the controller in pairing mode, and open **Bluetooth**. Verify the selected radio, then choose **Look for controllers** for a ten-second scan. Check the device name, address, and adapter before **Pair & connect**; use **Connect** for an already paired device. **Trust the controller I choose** is an explicit optional choice to allow later reconnection. An existing trust setting is preserved when this choice is off.

Scanning and new connection initiation use the desktop’s default radio. To use another one, make it the default in desktop Bluetooth settings first. Already connected devices can still be managed on their exact radio. A paired name does not establish controller input or wake support. After pairing, choose **Set up a controller** and link its Bluetooth connection. [Bluetooth reference](controllers.md).

For missing software, open **Help & recovery → Check the tools this PC needs**. Select the feature groups, choose **Check selected tools**, and read the package summary. **Review & install tools** requires a fresh review and desktop administrator approval where needed. [Dependency reference](dependencies.md). Use **Help & recovery → Optional: Decky companion → Check Decky** to inspect an existing Loader/plugin installation only when you request it. The optional [Decky companion](decky.md) remains separate and is not required for this browser interface; this check does not install Loader.

## Troubleshooting

Choose **Help & recovery → Run checks again** and treat PC wake, picture, sound, and Steam input separately.

| Symptom | Try this first |
| --- | --- |
| No gamepad input | Check the controller mode and data-capable cable; open its setup and **Connect → Look again**. [USB checks](usb.md) |
| Receiver lights up but the PC stays asleep | Wake with a keyboard or the power button, then inspect the exact USB wake path and firmware settings. [Wake help](wake.md) |
| Linux is awake but the TV is blank | Check the TV input. Use the controller setup’s reviewed **Test display refresh** when the app is visible. [Display help](display.md) |
| TV refreshes twice | Review **Settings → Display** and other existing refresh scripts; keep one intended owner for each automatic action. |
| Steam stays closed | Check **Steam installation**, **Start Steam if closed**, and the **Resume helper** in Settings. |
| An update changed the setup | Inspect **Saved setup details**, then review **Restore saved setup**. Check missing tools separately. |
| This tab says its session ended | Reopen PudgyPad from the desktop launcher. The launch link is temporary; bookmarking it does not replace the launcher. |
| An action disconnected or the app restarted | Use **Check request status**. The service retains request identities across restarts and browser origins. It does not automatically replay work. |

For an unknown outcome, inspect the actual current state before choosing **I reviewed the current setup**. That button only acknowledges the uncertain receipt; it does not retry or cancel an action. A queued or running request cannot be dismissed this way. Current-state reads and recovery guidance remain available while new changes are blocked.

**Test history** lets you choose one linked controller and **Download support report**. The same export is available in **Help & recovery** and at the end of setup. It contains allowlisted selected-connection diagnostics and observations; review the JSON before sharing. The app uploads nothing. Closing the browser tab does not stop background helpers or cancel a submitted change.

### Explore wake options and contribute a system report

Open **Help & recovery → Explore wake options** to read and **Copy AI prompt**. Paste it into an AI model of your choice to begin hardware-specific Wake-on-LAN research. It asks for the exact motherboard, BIOS and network adapter, requests manufacturer sources, and keeps packet arrival, suspend wake and shutdown power-on separate. The prompt contains no detected system details; decide what to share with that model. [Read the prompt without the app](wake-on-lan-ai-prompt.md).

**Download system report draft** creates a separate JSON template for your whole setup; no controller selection is needed. Fill it in with a text editor, keep unknowns and untested features explicit, and record the BIOS changes, OS changes and added hardware needed for each configuration. Report USB standby power separately from USB wake, and each CEC action separately from display refresh. Review the file before contributing it through the [system report guide](hardware-notes.md#system-capability-reports). The existing selected-controller support report remains available for troubleshooting.

In the native fallback app, use **Troubleshoot → Explore wake options → Copy AI prompt** or **New system report**. If you prefer a physical solution, the [remote power-button section](wake-on-lan.md#physical-remote-power-button) explains how a compatible receiver can operate the motherboard power switch, including the basement-PC/living-room-TV example.

[More troubleshooting](troubleshooting/README.md) · [Back to PudgyPad](../README.md)
