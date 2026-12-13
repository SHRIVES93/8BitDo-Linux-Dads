<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Recover a blank display on KDE Plasma

Use these commands in your logged-in desktop session with `kscreen-doctor` installed.
They can help when Linux has resumed but a TV is still blank. A controller vibrating
only confirms a connection to its receiver. For a sleeping PC, start with
[USB wake](wake.md).

## Try waking the screens first

On Plasma Wayland, request power on for **all screens** without changing their
resolution or refresh rate.

```sh
8bitdo-linux display wake
```

If that works, enable the same request on resume.

```sh
8bitdo-linux config WAKE_DISPLAY=1 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
```

This sends a DPMS request. Whether the TV responds depends on the display and its
power settings. It does not switch the TV's input or send HDMI-CEC commands.

## Refresh all screens for two seconds

If waking the screens leaves your TV blank, try the sequence from the
[CachyOS TV shortcut](hardware-notes.md#hdmidisplay-observations). On Plasma
Wayland it asks KScreen to turn **all screens** off, waits two seconds, then
asks KScreen to turn them back on. It leaves resolution, refresh rate and
audio settings alone. HDMI audio may briefly drop out. The reference user
reports quiet operation with their local setup. Other equipment can behave
differently.

Preview the request without touching the display or starting Steam.

```sh
8bitdo-linux display refresh
```

When ready for every screen to go dark briefly, run the shortcut once.

```sh
8bitdo-linux display refresh --apply
```

In the desktop app, choose **After resume → Plasma display action → Refresh
all screens**. **Test screen refresh** asks for confirmation and only tests
the display. Choose **Save settings** to repeat it on resume with the listener
enabled. The equivalent configuration is

```sh
8bitdo-linux config WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=1 REFRESH_DISPLAY_MODE=0
```

The default is off. The helper rejects combining this action with wake-only
or resolution cycling. It attempts to turn the screens back on even if the off
request fails, and retries a failed on request once. If necessary, run
`kscreen-doctor --dpms on` in the same Plasma session. A successful command
cannot confirm that the TV is showing a picture.

## Keep an existing Big Picture hook

The original CachyOS setup has a separate `steam-bigpicture` system sleep
hook. It waits five seconds after sleep and asks native Steam to open Big
Picture. It never runs the TV script. The login entry starts Steam normally.

If that hook is already working, you can use the manual display command
without enabling the helper's service. To try it from an extracted release
without installing anything, run `./bin/8bitdo-linux display refresh --apply`.

If you want automatic display refresh alongside the hook, disable the helper's
Steam action before enabling the service. From a native package, run

```sh
8bitdo-linux config OPEN_STEAM_BIG_PICTURE=0 WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=1 REFRESH_DISPLAY_MODE=0
8bitdo-linux enable
```

For a source install, use `./bin/8bitdo-linux config` with the same settings
before `./install.sh`. The installer starts the service immediately. The helper
warns about an executable `/usr/lib/systemd/system-sleep/steam-bigpicture`
when enabling or checking status with both Steam actions enabled. It never
edits that file or your shortcut.

On a PC **without** a separate Steam hook, use the following settings to
request Big Picture after five seconds, even if native Steam is closed.
The TV refresh remains a manual shortcut.

```sh
8bitdo-linux config RESUME_DELAY=5 OPEN_STEAM_BIG_PICTURE=1 STEAM_CLIENT=native START_STEAM=1 WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
```

With both automatic actions enabled in the helper, it waits for the resume
delay, refreshes the screens and then requests Big Picture. The two-second
display interval adds to the delay before Steam opens.

## Optional HDMI mode cycle

> **Audio warning** — Changing HDMI modes can cause a loud soundbar pop even
> with PipeWire muted. This happened in earlier tests on the
> [reference PC](hardware-notes.md#hdmidisplay-observations), which now resumes
> quietly. Disconnect affected audio equipment before experimenting. If you
> hear a pop, leave mode cycling off.

List active outputs and their modes. An asterisk marks the current mode. Pick a
**different** resolution or refresh rate supported by the same output. For example,
on a 4K TV that also accepts 1080p at 60 Hz, preview the change first.

```sh
8bitdo-linux display list
8bitdo-linux display cycle HDMI-A-1 1920x1080@60
```

Without `--apply` the command only displays the proposed change. If the preview
matches your setup, the following command switches for about two seconds.

```sh
8bitdo-linux display cycle HDMI-A-1 1920x1080@60 --apply
```

Use `1920x1080@59.94` for 59.94 Hz. If two modes have the same timing, you can
use a mode ID from the current listing for a manual cycle. IDs can change when
devices reconnect, so save a unique timing in your configuration.

To run a cycle after every resume, explicitly enable the audio-sensitive option.
This example clears the old return-mode guard and captures the actual active
mode on each resume.

```sh
8bitdo-linux config --accept-hdmi-risk WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=1 KSCREEN_OUTPUT=HDMI-A-1 KSCREEN_TEMP_MODE=1920x1080@60 KSCREEN_RETURN_MODE=
```

Setting `KSCREEN_RETURN_MODE=3840x2160@60` limits cycling to times when the
display is already at that timing. A mismatch skips the operation. The helper
never disables a screen or forces it to a fixed return resolution.

## Map a controller shortcut

![The penguin sees “No signal”, holds Xbox and taps the blue X, then cheers as Steam Big Picture returns to the TV.](../assets/8bitdo-linux-xbox-x-comic.png)

On the CachyOS reference PC, **hold Xbox (Guide) and press X** while the PC
is awake. Steam Input sends a keyboard shortcut to Plasma, which runs
`~/.local/bin/refresh-tv.sh`. The script turns all screens off for two seconds
and back on. The separate Big Picture hook runs automatically after resume.

### 1. Set up the keyboard shortcut

Install the helper and open **Button Buddy ’95 → Customize → Shortcut** in your Plasma 6
Wayland session. Use your regular account. The wizard needs `busctl` from
systemd and `kscreen-doctor` from KScreen. Choose **Check display tools**
or run `8bitdo-linux deps --features display --apply` to install missing tools.
The manual shortcut works with
automatic display actions off and the resume service disabled.

- **New setup** — Choose **Ctrl+Alt+Shift+R** and select **Check shortcut**.
  If Plasma already uses it, choose a different letter and check again.
  Select **Create shortcut** and confirm. The wizard registers the shortcut
  with Plasma, then checks which action owns the key combination.
- **Working TV script** — Select the combination that already runs your
  script and choose **Use existing shortcut**. Confirm that the keys work.
  The wizard skips registration. It can detect an executable
  `~/.local/bin/refresh-tv.sh` but cannot infer how you mapped it.
  If the controller already works too, you can skip the Steam changes.

Creating a shortcut does not blank the screens. The command it runs is
`8bitdo-linux display refresh --apply`. It affects **every screen** for two
seconds. HDMI audio may briefly drop out.

### 2. Assign X in Steam Input

Connect your controller and select **Open Steam settings**. This can start
native or Flatpak Steam. The wizard leaves your Steam files alone.

1. In **Controller**, find **Guide Button Chord Layout**. If necessary, show
   advanced settings. Choose **Edit Layout → Buttons**.
2. Check what **X** currently does while holding Guide. Keep a record of the
   original action so you can restore it. You can choose an unused button
   instead. The Guide button is implicit in this layout.
3. For the default shortcut, assign **Ctrl** to **X**. Use the gear menu and
   **Add Sub Command** for **Alt**, **Shift** and **R** one at a time.
   Substitute the letter you chose in step 1. Leave **Cycle Commands** off
   so Steam sends all the keys together. Save the layout in Steam.

### 3. Check keyboard and controller separately

Keep the computer awake. Test the keyboard combination, wait for the picture
to return, then hold **Xbox** and tap **X** in Steam. The wizard's **Test
display only** button runs the display command after confirmation, bypassing
both mappings. You can close the app after setup.

| What happens | What to check |
| --- | --- |
| The display test fails | Check the Plasma Wayland session and `kscreen-doctor`. See [recovery](#recovery-and-troubleshooting). |
| The display test works but the keyboard does nothing | Run `8bitdo-linux shortcut status`. Check **Refresh TV** under Plasma's **Shortcuts** and confirm the keys match. |
| The keyboard works but Xbox + X does nothing | Check the connected controller's [Guide Button Chord Layout](https://wiki.archlinux.org/title/Steam_Input_Configurator) and confirm all four keys are sent together. |
| The PC is asleep | See [USB wake](wake.md). The shortcut requires a running desktop session. |

### Manage the shortcut from a terminal

Preview first. Only the command with `--apply` creates a shortcut. You can
substitute any uppercase letter A through Z, keeping all three modifiers.

```sh
8bitdo-linux shortcut status
8bitdo-linux shortcut install --key Ctrl+Alt+Shift+R
8bitdo-linux shortcut install --key Ctrl+Alt+Shift+R --apply
```

Use an installed copy. Running from a checkout ties the shortcut to that
checkout's absolute path. Plasma stores the key binding. The helper creates
one launcher under `$XDG_DATA_HOME/kglobalaccel` (normally
`~/.local/share/kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop`).
It uses the live [KGlobalAccel interface](https://github.com/KDE/kglobalaccel/blob/master/src/org.kde.KGlobalAccel.xml)
and leaves the shared KDE configuration file to Plasma.

### Remove the shortcut

Before switching installs or removing the native package, choose **Shortcut →
Remove shortcut** and confirm. Alternatively, run the following command
in the same Plasma account.

```sh
8bitdo-linux shortcut remove --apply
```

Only the helper's matching launcher and binding are removed. For a new
letter, remove the old shortcut first and repeat setup. If the launcher or
binding has been edited outside the wizard, review it in Plasma's
**Shortcuts**. Restore your previous Guide button binding in Steam if desired.
An existing personal script, keyboard shortcut or sleep hook stays intact.

## Turn off automatic display actions

```sh
8bitdo-linux config WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
```

## Recovery and troubleshooting

The helper uses one per-user lock for all display requests. During a
resolution cycle it defers normal shutdown signals
and asks KScreen to restore the original mode even if the first command fails.
It checks the result and retries restoration once. A forced kill, unplugged cable
or compositor failure can still interrupt recovery. Use KDE Display Configuration
to restore the mode manually if needed. Check the service journal with
`journalctl --user -u resume-display.service -b`.

KDE documents the command behavior in its
[KScreen Doctor source](https://github.com/KDE/libkscreen/blob/master/src/doctor/doctor.cpp)
and the output and mode fields in the
[configuration serializer](https://github.com/KDE/libkscreen/blob/master/src/configserializer.cpp).
