# Guided setup reference

[First setup](user-guide.md#first-setup) walks you through the app. Use this reference to check what each step changes and [how to undo it](#verify-or-undo).

## One flow on Home

| Step | What changes |
| --- | --- |
| Your controller | Saves the model, optional colorway and private label. Each model shares a [verification badge](pudgy-approved.md#results-so-far) across finishes. Connection and wake checks still use the detected device. |
| Connect | [PC Bluetooth](user-guide.md#bluetooth-and-missing-tools) starts discovery on request. Turning on the selected radio and pairing or connecting each require confirmation. Trust is optional. Linking saves the exact USB port and ID or Bluetooth address and adapter. **Apply layout** starts a separate [Pro 3 service](controllers/pro3.md) immediately and at login. |
| USB wake or Bluetooth wake | Bluetooth controller permission and the adapter’s USB wake policy require separate confirmations. Saving USB wake across restarts and including external hubs are separate choices. [Wake flags and rollback](wake.md#change-wake-in-the-app) |
| TV & Steam | Rechecks the selected connection and [reviewed plan](#what-tv--steam-setup-changes) before applying changes. You can skip this step and keep existing services. |
| [Console setup](user-guide.md#console-setup) in TV & Steam | Optional desktop changes have their own review. Applying TV setup, enabling login repair and continuing to testing leave them alone. |
| Test & finish | Runs only the trials you select. Finishing shows saved results without applying skipped changes or marking unanswered checks as passed. |

## Names, colors and Steam players

[Controller labels](user-guide.md#your-saved-controllers) live in `controller-profiles.json` beside the main configuration. Two labels cannot claim the same connection. Review [wake launch and held shortcuts](user-guide.md#launch-on-controller-wake) separately for each connection. A USB link identifies the receiver at a port. It cannot distinguish individual pads behind it.

The preferred player is a label. A Steam player check is a manual observation with a UTC date. Changing model, connection or preferred player clears that observation. Renaming a controller or changing its colorway or label color preserves it. These choices leave LEDs and Steam’s live player order alone.

PudgyPad refuses stale or conflicting edits. If settings are busy, wait and reload the latest labels before editing again. Reloading discards the draft. PudgyPad preserves invalid or newer-format files for troubleshooting.

## Device and TV details

**Connection details** shows what Linux detected. **Show all USB devices** includes unfamiliar devices. BlueZ can expose a wake permission for each paired, connected gamepad. The separate USB settings apply only when PudgyPad can match the radio to a USB device.

Changing ports, USB IDs or hub paths can invalidate a pending plan. Identical receivers on the same port can look alike. Review it again. Setup never substitutes another receiver for an unsupported or missing one. You can still test input and available wake options without configuring the TV.

## What TV & Steam setup changes

- It checks the local Plasma Wayland session, active displays, required tools,
  physical joystick input and login services. A blocker stops the TV setup
  before it changes anything. Other USB wake choices remain independent.
- Where [automatic dependency installation](dependencies.md) is available, it
  requests missing GUI, USB and KScreen packages from the distribution's
  configured repositories. For an unbound Xbox interface it can load the
  system xpad module, which may bind other compatible controllers too.
- An active [Pro 3 layout](controllers/pro3.md) handles Home shortcuts for that connection. TV setup leaves the existing controller watcher alone. [Turn off the layout](controllers/pro3.md#turn-off-a-layout) separately.
- For a new setup without a layout, it checks the physical 8BitDo joystick's Xbox/Guide/Home button
  and enables [Xbox/Guide/Home button refresh](reconnect.md) for the selected USB ID. Each
  matching controller gets one successful refresh per connection. Wait for
  connection, then tap Xbox/Guide/Home alone to turn **all screens** off for two seconds
  and back on. HDMI audio can briefly pause. Setup does not change resolution
  or flash the display as an implicit test.
- It preserves explicit reconnect and resume display choices. To let the
  controller handle every refresh, turn off automatic [display actions](user-guide.md#big-picture).
  A saved resolution switch requires review before
  starting an inactive listener. The existing executable Steam sleep hook at
  `/usr/lib/systemd/system-sleep/steam-bigpicture` remains the owner of its
  Big Picture request, and PudgyPad disables its duplicate request.
- Otherwise, if the selected Steam client is installed and Big Picture is
  enabled in settings, setup starts the resume listener at login. It respects
  the choice about starting Steam when closed. Steam remains optional.
- After verification, it saves a private [login repair profile](customization/settings.md#repair-settings-at-login)
  for preferences, enabled services and the managed TV shortcut. Repeating
  setup respects an existing decision to turn off login repair.
- If an unchanged PudgyPad controller service is saved on disk but has
  not been registered by the desktop service manager, setup can review and
  perform that registration refresh itself. It checks the exact service again
  before starting it. Customized, foreign or unexpectedly active services still
  require review; setup does not replace them.

The broader device list does not extend the automatic TV watcher to every
controller. The watcher still targets the supported 8BitDo USB input path.
Steam Input mappings, firmware and Bluetooth pairings remain separate user
choices. USB wake is controlled by the preceding wizard step, not silently
enabled by the TV setup plan.

[HDMI Slap](hdmi-cec.md) is a separate, experimental option. It needs a
Pulse-Eight USB-CEC adapter and the Python bindings for libCEC. The read-only
`pudgypad cec status` check works before the adapter arrives. With the adapter
connected, `pudgypad cec setup` tests input switching and asks whether to save it.

## Console settings

Use **Settings → Console setup → Review console options** on the active
local desktop. You don’t need a controller to restore a setting. Changes
persist until you undo them, even if you remove PudgyPad.

| Control | Scope and recovery |
| --- | --- |
| **Remove Big Picture startup** | Removes only PudgyPad’s unchanged launcher in the user’s XDG autostart directory. It targets the native Steam or Flatpak installation selected at setup. Remove and reapply to switch clients. Check Steam’s Interface settings and desktop Autostart if another launcher already exists. |
| **Restore pointer settings** | Restores the changed Hide Cursor preferences in `kwinrc`. Setup requires Plasma Wayland with the KWin Hide Cursor effect (6.1 or newer). Typing preferences are untouched. |
| **Restore screen locking** | Restores the automatic locking preferences changed in `kscreenlockerrc`. Check **System Settings → Screen Locking** before leaving the PC unattended. Manual lock, display power saving and independent screen savers keep their own settings. |
| **Open KDE Login Screen** | Clear **Automatically log in** in Plasma Login or SDDM, select **Apply** and restart to check for the sign-in prompt. PudgyPad only requests that KDE open the settings page. |

Plasma changes use `kreadconfig6` and `kwriteconfig6`. PudgyPad saves
the original user overrides in `console-cursor.json` or `console-lock.json`
beside the [configuration file](customization/settings.md#configure).
If a write fails, PudgyPad tries to roll it back. If interrupted, recheck
and restore the saved settings here. Newer edits are preserved. If a
backup is unreadable, use **Screen Locking** or **Desktop Effects** in KDE.
Sign out and back in after restoring, then verify the result.

## Plex HTPC

[Review Plex HTPC](user-guide.md#plex-in-big-picture) reads local Flatpak
and Steam data only when you open the panel or recheck it. Each change
needs confirmation on the active local desktop. Exit Steam before editing
its files and keep it closed until the change finishes.

- **Install Plex HTPC** downloads `tv.plex.PlexHTPC` and its runtime for your account. If your user has no `flathub` remote, the confirmation explains that Flatpak can add it. Manage that source in your software center. A stable system installation also works. Remove the app separately through your software center.
- **Remove Plex shortcut** removes the unchanged PudgyPad entry and its unchanged artwork for the selected Steam account. If you edited the shortcut, manage it in Steam. Before replacing an existing `userdata/<account>/config/shortcuts.vdf`, PudgyPad saves a private `shortcuts.vdf.pudgypad-*.bak` beside it. If recovery is necessary, exit Steam and preserve the current file before restoring a backup. Restoring a whole backup can lose later shortcut changes.
- **Remove Plex artwork** keeps the shortcut and its icon. It removes only unchanged PudgyPad covers and the banner in `config/grid`. Custom images stay in place.
- **Remove Plex controls** removes unchanged Xbox 360 and Xbox One templates from `controller_base/templates` for all accounts in this Steam installation. Switch to a different active layout in Steam. The templates are local and do not change Guide chords.

If interrupted, recheck Plex before retrying. Removing PudgyPad leaves
Plex and the Steam changes in place.

## Terminal equivalent for TV setup

`pudgypad setup` previews the TV/Steam plan without installing packages,
starting services or flashing displays. If several receivers are connected,
use `pudgypad devices` and add your selected `--port 1-11.2` to the preview
and apply commands.

`pudgypad setup --apply` approves the current TV/Steam plan as your desktop
user. The desktop may prompt for administrator authentication. This command
does not apply USB wake settings; the [wake commands](wake.md#terminal-controls)
provide the same explicit per-device choice as the graphical guide.

## Verify or undo

[Test the controller trigger](user-guide.md#tv-controls) with Linux awake. Run the TV check again to inspect its services. Repeating setup skips working components.

In [Settings → Background helpers & recovery](user-guide.md#login-repair), **Stop shortcut** stops the controller monitor, **Stop helper** stops resume actions and **Disable login recovery** clears the recovery copy while keeping current settings. [Turn off Bluetooth controller wake](user-guide.md#bluetooth-and-missing-tools) and [restore USB wake](wake.md#remove-a-plan) separately.

When changing existing settings, TV setup saves a private
`config.before-setup-*` copy beside the [configuration file](customization/settings.md#configure).
If activation or verification fails, it attempts to restore preferences and
service states and reports recovery failures. Installed packages and loaded
drivers remain available. Check the plan again before retrying.

## Answer the test questions

Record controller input, the controller shortcut, wake from suspend, picture and audio separately. A successful command never supplies a passing answer. You can finish after a failed or skipped trial. [How to save observations](user-guide.md#first-setup)

Answers are saved privately with UTC dates for the exact selected connection.
Earlier successes, failures and untested answers remain in history when you
correct an answer or start a new trial. Starting a trial marks the affected
current checks **Not tested** before the action starts. Changes to relevant
settings, the kernel or the app build prompt a retest. Renaming a controller
or changing its color leaves results intact. The app also checks the selected USB port's current wake switch, saved
wake policy and actual upstream path, plus the enabled/running states of the
watcher and resume listener where they affect that check. Changed or unreadable
context keeps the older observation in history and asks for another test.
For PC Bluetooth, changes to the controller’s wake permission prompt a
recheck of wake, picture and audio.

These checks run in the background when you select a connection, re-enter its
test screen or record a new trial. They do not continuously monitor firmware,
GPU/Steam versions or an already-open screen. The dated answer remains a user
observation. Cancelling a trial confirmation preserves the prior current answers.
Closing and reopening the app retains the history. Unsupported or malformed
history files are preserved and reported, never silently reset.

**Download support report** saves a private JSON file for review. It
includes that connection's observations and bounded diagnostics, omits other
controllers and raw journals, and never uploads anything. These observations
do not identify the firmware wake source or establish hardware certification.
The export includes only approved public fields and checked value formats.
Arbitrary display names, local comparison hashes, raw DMI identity text and
unknown future metadata stay out of the shared copy; the original history is
preserved. The app keeps known motherboard catalog references, numeric display
modes and relevant service/wake states when available. Review the file before
sharing and add any additional hardware details deliberately.

### What the tests run

- **Open Steam Big Picture** (`pudgypad play`) starts the selected client even if the resume preference leaves Steam closed. **Open Steam controller settings** opens the input controls. Neither changes the resume preference. **Open Steam** on the final screen starts a fresh input trial.
- **Test display refresh** asks before running the display action. Test the physical button or Steam Input shortcut separately.
- **Test saved resume routine** runs the reviewed saved actions immediately. Check the [display and audio risks](user-guide.md#big-picture) first.
- **Test sleep & wake** asks before suspending the PC. Save your work and have a fallback ready. [Follow the steps for your connection](user-guide.md#test-wireless-controller-wake). With a USB receiver, turn the pad off before sleep. With PC Bluetooth, keep it connected until the PC sleeps. A receiver light or enabled flag alone cannot confirm controller wake.
