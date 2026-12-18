# PudgyPad user guide

Open **PudgyPad** from the applications menu or run `pudgypad gui`. The app opens in your default browser and works offline on this PC. You don’t need an account. If your session expires, reopen the launcher.

[First setup](#first-setup) · [USB wake](#choose-usb-wake-for-each-device) · [Find a screen](#find-a-screen) · [TV controls](#tv-controls) · [Big Picture](#big-picture) · [Quiver layouts](#quiver-layouts) · [Login repair](#login-repair) · [Xbox/Guide/Home + X](#repeat-the-refresh-with-xboxguidehome--x) · [Troubleshooting](#troubleshooting)

## First setup

**Use the TV or monitor you’ll play on for setup and testing.** Over [Remote Desktop (RDP) or SSH](troubleshooting/README.md#using-the-browser-app-through-remote-desktop), PudgyPad may find the receiver but get a permission error when it tries to read the controller.

[Install PudgyPad](getting-started/install.md), open it and choose **Set up a controller** on Home. To add another, choose **My controllers → Add a controller**.

1. **Your controller** — Search by model, color or edition. Choose **Verified** for models with a [tested setup](pudgy-approved.md#results-so-far), **Unverified** for the others or **All** to clear the filter. Select your model, then its **Colorway**. For example, choose **Ultimate 3-mode Controller for Xbox → Rare 40th Anniversary Edition**. Leave the colorway unspecified if you’re unsure. Choose a name, label color and optional preferred player, then **Save & connect**. If the model is missing, choose **All → Another controller / I’m not sure**.
2. **Connect** — For built-in Bluetooth, choose [PC Bluetooth](#bluetooth-and-missing-tools) under **Connection method**. For USB, plug in your receiver or data cable and turn on the controller in the [right mode](usb.md). Select **Look again** and pick the matching card. If you have a Pro 3 receiver, you can [choose a layout and review Home shortcuts](controllers/pro3.md) here. Choose **Use this connection**.
3. **USB wake** or **Bluetooth wake** — To wake the PC with this controller, [review the USB settings](#choose-usb-wake-for-each-device) and, for PC Bluetooth, the [controller’s permission](#bluetooth-and-missing-tools). You can continue without making changes. Skipping leaves previous choices in place.
4. **TV & Steam** — Choose [Console setup](#console-setup) for desktop startup and sign-in options, or **Skip for now**. To start playing without a second press, choose [Automatically launch on controller wake](#launch-on-controller-wake). The separate TV button setup needs a supported 8BitDo USB receiver and a local Plasma Wayland session. Choose **Review the complete plan**. If there are [changes to make](quick-setup.md#what-tv--steam-setup-changes) and no blockers, choose **Apply reviewed setup** and confirm. For repeat refreshes, try the optional [Guide + X community layout](#repeat-the-refresh-with-xboxguidehome--x). Select **Continue to testing** when ready or to skip TV setup on [another desktop](configurations.md#partial-feature-path-for-gnome-cinnamon-and-other-desktops).
5. **Test & finish** — With the PC awake and the default TV trigger enabled, wait for the receiver to connect. Tap **Xbox/Guide/Home** alone. This refreshes all displays once per connection. Expect two seconds of darkness and a possible pause in HDMI audio. Check that picture and sound return. If you use Steam, choose **Open Steam Big Picture** and test the buttons.
6. To test wake, check [firmware support](wake.md#check-the-bios-or-uefi-first). Follow the [sleep and wake test](#test-wireless-controller-wake) for your connection.
7. Choose **Worked**, **Didn’t work** or **Not tested** for each result. Select **Save my observations**, then **Finish setup** to see the summary. **Back home** returns to your controller cards.

[What each test checks](quick-setup.md#answer-the-test-questions) · [Fix a problem](#troubleshooting) · [Set up the optional Xbox/Guide/Home + X shortcut](#repeat-the-refresh-with-xboxguidehome--x)

## Test wireless controller wake

Putting the PC to sleep can leave the controller connected. To test a fresh
connection, start with the steps for your connection type.

1. Save your work and keep a keyboard or the PC’s power button within reach. Check that the controller works while the PC is awake.
2. **USB receiver or 8BitDo USB Wireless Adapter** — Turn off the controller using the table below and wait for its player lights to go out. Leave the receiver in the same port. Unplugging it can reset temporary wake settings. **PC Bluetooth** — Keep the controller connected so PudgyPad can verify it.
3. In **Test & finish**, choose **Test sleep & wake** and confirm. With PC Bluetooth, turn off the controller if needed once the PC sleeps. If PudgyPad can’t verify an [idle USB receiver](wake.md#shared-hub-wake-for-8bitdo-usb-adapters), use **Sleep** from the desktop. Keep the saved connection.
4. Once the PC is asleep, wait 15 seconds (20 for a docked Pro 3). **Turn the controller back on** in the same mode.
5. Check the PC’s lights or fans before touching another device. If the PC stays asleep, use your fallback and mark controller wake **Didn’t work**. Once reconnected, check input, picture, audio and Steam separately. A blank TV can hide an awake PC.

| Controller | Turn off | Turn back on |
| --- | --- | --- |
| 8BitDo with a power switch | Note the current mode and switch the controller off. | Switch back to the same mode. |
| [Docked Pro 3](controllers/pro3.md#test-sleep-with-the-controller-docked) | Place it on the powered dock for ten seconds. | Lift it and press **Start** if needed. |
| Nintendo Switch Online | [Tap and release SYNC once](https://en-americas-support.nintendo.com/app/answers/detail/a_id/56727/) on the controller. Holding SYNC starts pairing. Leave the adapter’s button alone. | Try **Home** on N64 or Genesis, **Start** on NES or SNES, or **A** on a Famicom pad without Start. |

## Console setup

In **TV & Steam** or **Settings**, choose **Review console options**.
You can start Steam and hide the pointer while keeping both password prompts.
Each choice applies to your desktop account across controllers. Skipping
leaves existing settings alone.

| Choose | What to check |
| --- | --- |
| **Start Big Picture at login** | Sign out and back in. Steam should open in Big Picture once. This works independently of the resume helper. |
| **Hide the pointer after 5 seconds** | On Plasma Wayland with the Hide Cursor effect, leave the mouse still for five seconds. Move it to bring the pointer back. |

**Keep login and automatic locking on for shared PCs.** Anyone who can
start or wake an unlocked PC could read files, use signed-in apps or buy
games. A separate gaming account can limit what they can reach. Each
of the following choices needs its own risk acknowledgment.

- **Turn off automatic locking** skips Plasma’s lock at session start,
  after inactivity and on wake. You can still lock manually. The display
  can still turn off to protect the screen.
- **Open KDE Login Screen** opens Plasma Login or SDDM settings. Select
  **Automatically log in**, choose your account and Plasma session, leave
  immediate login after logout off and select **Apply**. Approve the change
  in KDE. Disk encryption and KDE Wallet can still ask for passwords.

Save your work and sign out and back in after Plasma changes. Check idle,
sleep and manual locking while you’re present. Restart to test automatic
login. [Restore previous settings](quick-setup.md#console-settings) before
sharing the PC or removing PudgyPad.

## Plex in Big Picture

Use **TV & Steam → Console setup → Review Plex HTPC** during setup or
find the same option in **Settings**. It works independently of wake and
sign-in settings. You need native Steam on Linux for the library changes.

1. Choose **Install Plex HTPC** if it's missing. This downloads the TV app from Flathub. If the option is unavailable, install [Plex HTPC](https://flathub.org/apps/tv.plex.PlexHTPC) through your software center and select **Recheck Plex**.
2. Sign in to Steam once. Choose **Steam → Exit**, then **Recheck Plex**. If you see several accounts, choose the number matching your Steam friend code.
3. Choose **Add Plex to Steam** for a new shortcut with artwork. Already have a shortcut? Keep it and use **Add Plex artwork** to fill empty slots.
4. For an XInput controller, choose **Install Plex controls**. Select **Open Steam Big Picture**, find **Plex HTPC** and enable Steam Input for that shortcut. Under **Controller Layout**, select the current layout, then **Templates → PudgyPad Plex HTPC → Apply Layout**. Save any custom layout first.
5. Launch Plex and sign in there. Try the D-pad to browse, **A** to select, **B** to go back and **X** to pause. Hold **Select** for one second to exit. Check that you return to Big Picture.

If Steam doesn't show a matching template, expand **Plex controller buttons**
in PudgyPad and assign the listed keyboard keys to the shortcut manually.
[Review what changed or undo it](quick-setup.md#plex-htpc).

## Launch on controller wake

Try this if you want the TV to refresh and Steam Big Picture to open when
you pick up a controller. You can explore the controls without connecting
hardware in **My controllers → Edit → Controller wake & shortcuts**. Use
your local desktop to link a controller and test it.

1. In **Connect**, choose **Connection method**. For **8BitDo USB Wireless Adapter** or **8BitDo USB Wireless Adapter 2**, pair one controller to the adapter and choose the USB device while the pad works. For [PC Bluetooth](#bluetooth-and-missing-tools), choose the connected controller on the correct radio. Use **2.4 GHz receiver** for the controller’s own dongle. Select **Use this connection**.
2. Check the controller’s Bluetooth wake permission where available and [USB wake](#choose-usb-wake-for-each-device) separately. Enabling launch leaves the PC’s wake settings unchanged.
3. Under **TV & Steam**, select **Automatically launch on controller wake → Review wake options → Save wake options**. Enable the resume helper or restart it after updating. Keep Steam running or allow **Start Steam if closed** in Settings.
4. [Test wireless controller wake](#test-wireless-controller-wake) using the steps for your connection. Watch for one TV refresh and one Big Picture launch when the pad reconnects.
5. Repeat with a keyboard wake while the pad stays off. The helper should leave the TV and Steam alone. Test again after restarting the PC. In **Test & finish**, record only what you observed for this controller and connection.

**What changes for this PC.** While any controller has this option on, the
resume helper waits up to 15 seconds for a new input from a selected connection.
If one appears and stays connected, the helper waits at least the saved resume
delay and asks Plasma Wayland to turn all screens off for two seconds and back
on. Audio can pause. It requests Big Picture once unless the system Steam hook
already handles it. A missing display tool does not block the Steam request.

A different device could wake the PC just before a pad reconnects. PudgyPad
cannot tell those events apart. A pad that stays connected throughout sleep
will not trigger this routine. If the PC stays asleep, check hardware wake first.
A successful pairing alone cannot confirm wake. Bluetooth and NSO results
still need physical tests. See the [tested setups](pudgy-approved.md#results-so-far).

To return to the ordinary resume routine, turn the option off for every
controller and save. The automatic reconnect watcher defers to this option
for the same receiver. Manual refresh and separate Home controls still work.

### Buttons while awake

In **Controller wake & shortcuts**, expand **Button shortcuts while awake**.
Try **Start + Select** for Big Picture and **Select + B** for a TV refresh.
Hold either pair for two seconds. A and B use the south and east positions
reported by Linux. Printed labels can differ. These shortcuts need a readable
Linux joystick and the resume helper. Games and emulators receive the inputs
too, so choose unused combinations. With [HDMI Slap](hdmi-cec.md) enabled,
the held TV refresh shortcut asks the TV to select the PC input.

**Optional sleep shortcut.** Holding **Start + Select + B** for four seconds
suspends the PC without a further prompt. Save your work before testing.
All shortcuts start off. To remove one, choose **Off** or clear its checkbox
and save. Changing the model, connection or method clears the linked actions
unless you explicitly select them again.

## Your saved controllers

**Home** and **My controllers** show saved controller cards. Open a card to revisit connection and setup. Choose **Edit**, then **Save label** to change a name, colorway, label color or preferred player. **Colorway** describes the controller you own. **Label color** helps you spot its card in PudgyPad. The photo may show another finish. Neither selection changes the controller LEDs.

In **Edit → Steam player & connection**, choose the player you actually checked in Steam and **Record my Steam check**. The result is a dated manual observation. PudgyPad does not read or change Steam’s live order. Changing model, linked connection or preferred player clears an older Steam observation. Changing the name, colorway or label color preserves it. Select **Not checked / clear check** to remove a previous observation.

**Forget linked connection** also clears its wake launch and shortcuts. **Remove this label**, followed by its confirmation, removes the personal label while preserving hardware settings and test history. A USB link identifies a receiver at a port, not a unique controller behind that receiver. To change the model, open the controller’s setup and go **Back** to **Your controller**. See the [label and player reference](quick-setup.md#names-colors-and-steam-players).

## Check firmware

1. Open **My controllers → Edit → Firmware & updates**, or expand **Firmware & updates** in **Test & finish**. Connect the saved device and choose **Check firmware version**.
2. Check which device the reading belongs to. A wireless controller and its USB receiver can run different firmware. **Version unavailable** means Linux could not confirm the installed version. You can still use the official links.
3. Follow the manufacturer’s instructions for your exact edition. For the Pro 3, open the [8BitDo web updater](https://web.8bitdo.com/) in Chrome or Chromium and choose **Controller** or **Receiver**. For a standalone USB Wireless Adapter, use the [Upgrade Tool](https://support.8bitdo.com/firmware-updater.html). Check [8BitDo’s software list](https://app.8bitdo.com/) for other models, including the Rare 40th Anniversary edition.
4. After an update, reconnect the device, check again and retest input and wake.

PudgyPad reads a version only when you ask. USB checks use the optional
`fwupdmgr` tool. Direct Bluetooth checks use the controller’s optional
firmware revision field. The check stays local. 8BitDo manages release
notes, available versions and installation on its own site or in its software.

## Choose USB wake for each device

For a Pro 3, [check receiver wake in Connect](controllers/pro3.md#check-receiver-wake-without-moving-the-layout) before saving a different port. If you see **Receiver wake unavailable**, a direct connection may still offer [Shared hub wake](wake.md#shared-hub-wake-for-the-pro-3). This separate option persists across reboots and lets other devices on that hub wake the PC too. Choose **Skip USB wake** to leave the settings alone.

Open your controller’s setup and select its connection. Check the device and port. For [PC Bluetooth](#bluetooth-and-missing-tools), USB wake affects the entire radio. Other devices sharing it may also wake the PC. Changing the radio setting leaves the controller’s own permission alone.

1. Leave **Keep this wake setting after reconnects and restarts** checked to save it for this device and port. Clear it for a temporary test.
2. **Include supported external USB hubs** is off by default. Select it only if you want to enable the hubs shown in the review. Other devices on those hubs may wake the PC too.
3. Choose **Review wake settings** to see what will change. Check the list, then choose **Apply wake settings**. Approve any administrator prompt on your desktop. The browser never asks for your password.
4. Look for **Wake settings were verified**. That confirms the Linux settings. Choose **Continue to TV & Steam** and test physical wake in **Test & finish**. If approval failed or you cancelled, check the current setting before retrying.

**To turn wake off**, expand **Disable or restore USB wake**, choose **Review disable wake**, then **Apply wake settings**. **To undo PudgyPad’s changes**, choose **Review restore policy**, then **Restore wake policy**. This restores the previous settings, which may have allowed wake.

**Receiver missing?** Reconnect it and choose **Connect → Look again**. To remove a saved policy while the receiver is unplugged, use **Connect → Review saved wake policy restore**. Reconnect the receiver before testing.

[Check firmware, saved rules and recovery](wake.md) · [Starting from full shutdown](power-on.md#read-the-result)

## Find a screen

Press **F1** for offline **Help & recovery**. Opening help keeps your draft and applies no changes. Choose **Close help**, press **Esc** or tap **B** to return. Save your work before switching pages.

| I want to… | Open |
| --- | --- |
| Identify a controller, link its connection, configure wake, and test it | **Home → Set up a controller**, or a card in **My controllers** |
| Change a saved controller’s name, color, or manually observed Steam player | **My controllers → Edit** |
| Pair or reconnect a Bluetooth controller | **Connect → PC Bluetooth** in setup, or **Bluetooth** for pairing alone |
| Change Steam, delay, or display preferences | **Settings → Steam / After resume / Display / Display mode** |
| Change the resume helper or the receiver trigger | **Settings → Background helpers & recovery** |
| Save or restore a working setup | **Settings** or **Help & recovery → Background helpers & recovery** |
| Register the optional TV shortcut | **Settings → TV refresh shortcut** |
| Review observations and export a selected report | **Test history** |
| Check prerequisites, motherboard guidance, or an interrupted action | **Help & recovery** |

Use **Tab**, **Shift+Tab** or the arrow keys to move and **Enter** to select. On a standard gamepad, use the D-pad or left stick to move, **A** to select and **B** to go back. If the controller doesn’t respond, press a button with the browser tab active. Use a keyboard for text entry. **Esc** closes a confirmation dialog.

PudgyPad opens at **200%** unless your browser has a saved size for this local address. Choose 100%, 125%, 150% or 200% from the **Size** menu at the top. Hold **Ctrl+Shift** and press **+** or **−** to resize the app, or **0** to reset it to 200%. Browser zoom works independently.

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

## Quiver layouts

**Experimental.** Try original Nintendo 64 controls in the Linux releases of
Zelda 64: Recompiled 1.2.2 and Banjo: Recompiled 1.0.2. Keep the default
in-game bindings. The two games assign L, C-up and C-down differently.
PudgyPad prepares separate launch flags for each. Test PC wake separately.

1. Open **Settings → Quiver layouts** and select the game in your default
   Quiver library. Choose how the Nintendo Switch Online N64 controller connects.
2. **Direct Bluetooth** is selected first. [Pair with the PC](#bluetooth-and-missing-tools),
   turn on the controller and choose **Check Quiver**. A matching Linux
   `hid-nintendo` controller (`057e:2019`) needs no calibration. ZR opens
   the game menu. The first flag lets Linux handle Nintendo Classic pads
   in this game. The second maps the N64 buttons.

   **8BitDo adapter (XInput)** requires one matching adapter (`045e:028e`,
   xpad). Select **Check Quiver → Learn buttons**, then press and release
   each button as prompted. Choose **Undo last press** to correct mistakes.
   If two buttons send the same signal, check the adapter mode.
3. Select **Copy launch flags**. In that game’s Quiver page, open
   **Manage → Setup → Launch options → Launch flags**. Paste everything
   at the start, leave a space before any previous options and save. Avoid
   combining this with another SDL controller mapping. To set up the other
   game, select it on the same PudgyPad page and choose **Check Quiver**
   again. XInput keeps the learned buttons until you switch connections or
   leave the page.
4. Start the game from Quiver. If Steam is translating the inputs, use
   the game’s own Steam entry. Create it with **Add to Steam** in Quiver
   if needed, choosing **Launch through Quiver** when offered. Restart
   Steam if prompted. Under the game shortcut’s **Properties → Controller**,
   disable Steam Input for that shortcut and relaunch. Leave the launcher’s
   layout alone.
5. Test movement, A, B, Z, L, R, Start and all four C buttons. Check that
   a C press activates its item or action without moving the camera.
   Try another project to confirm that its layout is independent.

**Other controllers** with the same device ID may use these bindings in
the same game. Quiver keeps the flags even after you uninstall PudgyPad.
To undo or switch connections, remove the copied `SDL_GAMECONTROLLERCONFIG=…`
and, for Bluetooth, `SDL_JOYSTICK_HIDAPI_NINTENDO_CLASSIC=0`. Keep any
unrelated flags, restore the shortcut’s Steam Input choice and restart the game.

**Prefer Steam Input?** Skip the launch flag and use **Manual Steam Input
layout** in PudgyPad. Enable Steam Input on the game’s own shortcut and
assign the listed outputs in **Controller Layout**. If you customized
the game’s controls, follow those bindings instead. Launch that shortcut
directly from Steam each time.

## Login repair

Guided setup includes login repair in its reviewed plan when applicable. For an existing working setup, choose **Settings → Background helpers & recovery → Save setup for login**. This saves the current managed reference. If a later update already broke the setup, inspect **Saved setup details** and use **Restore saved setup** instead of replacing the reference with the broken state.

At login, PudgyPad checks the saved managed preferences, services, trigger, and Plasma shortcut. The controller can be off, and login repair does not itself open Steam or refresh the TV. Managed edits keep the recovery copy in sync. Save again after intentional manual edits if they should become the new reference.

**Disable login recovery** stops automatic repair and clears the recovery copy while preserving current settings. **Stop helper** independently stops automatic resume actions; **Stop shortcut** stops the controller TV monitor. [Backups, exclusions, and terminal commands](customization/settings.md#repair-settings-at-login).

<a id="repeat-the-refresh-with-xbox--x"></a>

## Repeat the refresh with Xbox/Guide/Home + X

The wizard skips this step for a saved [Pro 3 layout](controllers/pro3.md). Once active, it handles **Home + X** directly. Adding a Steam mapping too can refresh the TV twice.

Use this optional shortcut if the picture disappears again while the controller remains connected. It lets you repeat the TV refresh without reconnecting the controller. With the default controller helper enabled, the first standalone Xbox/Guide/Home tap after connecting already refreshes the TV once; you can skip this Steam mapping and keep that behavior.

Linux must already be awake. By default this shortcut switches all displays off for two seconds and back on, leaving the TV’s input alone.

**TV on another input?** With a separate Pulse-Eight USB-CEC adapter and the Python bindings for libCEC, you can [try HDMI Slap](hdmi-cec.md). This experimental option changes the manual shortcut to request the PC input once. Keep your Steam mapping. The first solo Guide tap, automatic refresh and resume actions stay the same.

Open **TV & Steam → Optional: repeat TV refresh with Xbox/Guide/Home + X** in the wizard, or **Settings → TV refresh shortcut**. PudgyPad checks Plasma for your existing shortcut and preserves conflicting or edited assignments.

### Use the community layout

**Save your current Guide Button Chord Layout in Steam first.** Applying the preset replaces the whole layout. To keep your other chords or use a different letter, [set up one button manually](#set-up-one-button-manually).

1. Connect the controller. In **Steam Settings → Controller**, turn on **Enable Guide Button Chords for controllers**.
2. In PudgyPad, keep **Ctrl+Alt+Shift+R** and choose **Open PudgyPad layout in Steam**. Confirm with **Open community layout**. PudgyPad registers or reuses the keyboard shortcut and asks Steam to preview `steam://controllerconfig/443510/3857532588`.
3. Check that the preview matches your controller and maps **Guide + X** to those four keys. Review the other chords, then choose **Apply Layout** in Steam. [Test the shortcut](#test-the-shortcut).

If the preview never opens or the layout is unavailable for your controller, the registered keyboard shortcut stays ready. Try opening the layout again or use the manual steps.

### Set up one button manually

1. For the default keys, choose **Set up manually**. For another letter, choose it before installation and select **Prepare shortcut & open Steam**. If you already have a custom shortcut, choose **Open Steam to map Xbox/Guide/Home + X**.
2. Confirm the keys to register or reuse in Plasma. PudgyPad requests Steam’s settings. If Steam stays closed, open the settings yourself.
3. In **Steam Settings → Controller**, scroll down to **Non-Game Controller Layouts**.

   ![Controller selected in Steam Settings](../assets/steam-controller.webp)

4. Turn on **Enable Guide Button Chords for controllers**. Choose **Edit** beside **Guide Button Chord Layout**. Desktop Layout is the row above it.

   ![The Guide Button Chords toggle and the lower Edit button](../assets/steam-chords.webp)

5. Open **Edit Layout → Buttons**. Check what X does first. If you want to keep that action, use an unused button instead. Select **X → Keyboard → Right Shift** for **Command 1**.
6. Open the gear beside **Command 1** and choose **Add sub command**, directly below **Add extra command**. Select the new row and choose **Keyboard → Alt**. If Right Shift disappears, restore it and select the new row.

   ![The X gear menu showing Add sub command between Add extra command and Edit multi-binding timing](../assets/steam-menu.webp)

7. Return to the same gear twice more. Add **Control**, then **R** or the letter PudgyPad shows. Leave **Cycle Commands** off. Expand X and check for **one Command 1 and three indented Sub Command rows**. Save the layout.

   ![X expanded with Right Shift as Command 1 and Alt, Control and R as sub commands](../assets/steam-binding.webp)

### Test the shortcut

Expand **Test shortcut** once you see **Desktop shortcut ready**. With Linux awake, try the keyboard combination first. Then hold **Xbox/Guide/Home** and tap **X** or your chosen button with Steam running. Look for one refresh and check that audio returns. In **Test & finish**, record what happened under **Controller shortcut**. [Troubleshoot the keyboard and controller separately](display.md#check-keyboard-and-controller-separately).

![Hold Xbox/Guide/Home and tap X to repeat the TV refresh after configuring the optional Steam shortcut.](../assets/8bitdo-linux-xbox-x-comic.png)

**Undo** — In **Desktop shortcut options**, choose **Remove shortcut** to remove the managed Plasma assignment. Restore your saved Guide Button Chord Layout separately in Steam. [USB wake](#choose-usb-wake-for-each-device) is independent of this shortcut.

## Bluetooth and missing tools

Use **PC Bluetooth** to pair directly with Linux through the PC’s built-in radio or a standard Bluetooth adapter. If you’re switching from an 8BitDo USB Wireless Adapter, unplug it before pairing. To keep using it, [choose its USB connection](#launch-on-controller-wake) instead.

1. In **Connect**, choose **Pair a Bluetooth controller** or select **PC Bluetooth** under **Connection method**. Check the adapter name and radio number (such as `hci0`). A built-in radio may also show an internal USB port and ID. If already connected, skip to step 4. If it’s off, confirm **Turn on Bluetooth**. Other paired devices may reconnect. Scanning uses your default radio. Use desktop Bluetooth settings to change the default or turn the radio off.
2. Put the controller in [pairing mode](controllers.md#set-the-hardware-mode). On an NSO N64, hold **SYNC** until the lights cycle. Choose **Look for controllers** to scan for ten seconds.
3. Check the name and address. Optionally select **Trust the controller I choose** to allow later reconnections. Leaving it unchecked preserves existing trust. Confirm **Pair & connect** or **Connect** for a paired device. Watch for a prompt on the desktop.
4. Under **Connected controllers**, select the matching card and choose **Use this connection**. If the card is missing, try **Refresh Bluetooth** and [check the controller mode](controllers.md#if-something-goes-wrong).
5. In **Bluetooth wake → Controller wake**, choose **Allow controller wake** if available and confirm. Look for **Allowed**. To revoke permission, choose **Turn off controller wake**. Under **Bluetooth radio wake**, [review the radio’s USB settings](#choose-usb-wake-for-each-device) separately. You can continue without changing either setting.

**Test wake with PC Bluetooth.** Check input while the PC is awake. Save your work and keep a keyboard handy. Leave the controller connected when you choose **Test sleep & wake**. Once the PC sleeps, turn the controller off if it’s still on. On an NSO N64, tap **SYNC** once and wait for the lights to go out. After 15 seconds asleep, turn the controller back on (press **Home** on N64). Check whether the PC resumes before touching the keyboard. Steady controller lights alone don’t confirm wake.

For pairing alone, open **Bluetooth** from the main menu. PudgyPad uses the PC’s Bluetooth service, BlueZ. Scanning starts only when requested.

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

If you prefer a physical solution, the [remote power-button section](wake-on-lan.md#physical-remote-power-button) explains how a compatible receiver can operate the motherboard power switch, including the basement-PC/living-room-TV example.

[More troubleshooting](troubleshooting/README.md) · [Back to PudgyPad](../README.md)
