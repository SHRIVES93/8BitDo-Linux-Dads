<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Recover a blank display on KDE Plasma

If Linux is awake but the TV is blank, try these commands in your local Plasma Wayland session with `kscreen-doctor` installed. If the controller vibrates but the PC is still asleep, start with [USB wake](wake.md).

[Use a controller to refresh the TV](user-guide.md#tv-controls) · [Set up a repeatable shortcut](#map-a-controller-shortcut)

## Check HDMI and audio without refreshing the TV

In **Test & finish → Picture & sound**, choose **Check HDMI and audio**.
You can also run `pudgypad display diagnose`. The check leaves the screens
and audio devices alone. Run it again after a problem for a fresh snapshot.

The snapshot shows the HDMI link, output and power state reported by Linux.
It lists counts and the last local time for suspend, resume, display requests,
NVIDIA flip timeouts and PipeWire ALSA broken pipes seen in the last 15 minutes
of this boot. Some logs may be unavailable. The summary omits raw entries
and device names.

Check the picture and sound separately. A connected link can still show a
blank screen. Broken pipes can come from any output, and a refresh notice
alone cannot tell you whether the TV recovered. If you hear a loud pop,
stop testing until the affected audio equipment is isolated.

## Try waking the screens first

On Plasma Wayland, request power on for **all screens** without changing their
resolution or refresh rate.

```sh
pudgypad display wake
```

If that works, save the same request for the [resume helper](customization/settings.md#resume-actions).
If the TV needs more time to reconnect, adjust **Resume delay (seconds)**
under **After resume**. That delay applies to the saved routine. The first
solo Pro 3 Home tap still requests a two-second refresh.

```sh
pudgypad config WAKE_DISPLAY=1 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
```

The wake action sends a DPMS request. Whether the TV responds depends on the display and its
power settings. It does not switch the TV's input or send HDMI-CEC commands.

## Refresh all screens for two seconds

This turns **all screens** off for two seconds, then back on. It leaves resolution, refresh rate and audio settings alone. The [CachyOS tests](hardware-notes.md#hdmidisplay-observations) restored the picture, but HDMI audio was inconsistent. If you have heard loud noise on this setup, isolate the affected audio equipment before testing. Software mute did not prevent a pop during mode changes.

Preview the request without touching the display or starting Steam.

```sh
pudgypad display refresh
```

When ready for every screen to go dark briefly, run the refresh once.

```sh
pudgypad display refresh --apply
```

For the same action on resume, select **Settings → Display → Refresh screen power for two seconds**. Turn off the other display actions, then [save your preferences and enable the resume helper](user-guide.md#big-picture). This command saves the same preference.

```sh
pudgypad config WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=1 REFRESH_DISPLAY_MODE=0
```

The default is off. The helper rejects combining this action with wake-only
or resolution cycling. It attempts to turn the screens back on even if the off
request fails, and retries a failed on request once. If necessary, run
`kscreen-doctor --dpms on` in the same Plasma session. A successful command
cannot confirm that the TV is showing a picture.

## Keep an existing Big Picture hook

If a system sleep hook already opens Steam Big Picture, let it handle Steam. You can run the manual display command without enabling the resume helper. From a checkout, use `./bin/8bitdo-linux display refresh --apply`.

For an automatic TV refresh alongside the hook, turn off PudgyPad’s Steam request before enabling the resume helper. Use these commands for a distribution package.

```sh
pudgypad config OPEN_STEAM_BIG_PICTURE=0 WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=1 REFRESH_DISPLAY_MODE=0
pudgypad enable
```

For a source install, use `./bin/8bitdo-linux config` with the same settings
before `./install.sh`. The installer starts the service immediately. PudgyPad
warns about an executable `/usr/lib/systemd/system-sleep/steam-bigpicture`
when enabling or checking status with both Steam actions enabled. It never
edits that file or your shortcut.

On a PC **without** a separate Steam hook, use the following settings to
request Big Picture after five seconds, even if native Steam is closed.
The TV refresh remains a manual shortcut.

```sh
pudgypad config RESUME_DELAY=5 OPEN_STEAM_BIG_PICTURE=1 STEAM_CLIENT=native START_STEAM=1 WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
```

With both automatic actions enabled in the helper, it waits for the resume
delay, refreshes the screens and then requests Big Picture. The two-second
display interval adds to the delay before Steam opens.

## Optional HDMI mode cycle

> **Audio warning** — Changing HDMI modes can cause a loud soundbar pop even when muted. The [CachyOS test](hardware-notes.md#hdmidisplay-observations) reproduced this with PipeWire muted. Disconnect affected audio equipment before testing. If you hear a pop, leave mode cycling off.

List active outputs and their modes. An asterisk marks the current mode. Pick a
**different** resolution or refresh rate supported by the same output. For example,
on a 4K TV that also accepts 1080p at 60 Hz, preview the change first.

```sh
pudgypad display list
pudgypad display cycle HDMI-A-1 1920x1080@60
```

Without `--apply` the command only displays the proposed change. If the preview
matches your setup, the following command switches for about two seconds.

```sh
pudgypad display cycle HDMI-A-1 1920x1080@60 --apply
```

Use `1920x1080@59.94` for 59.94 Hz. If two modes have the same timing, you can
use a mode ID from the current listing for a manual cycle. IDs can change when
devices reconnect, so save a unique timing in your configuration.

To run a cycle after every resume, explicitly enable the audio-sensitive option.
This example leaves the return-mode guard empty so PudgyPad captures the
active mode on each resume. Check picture, audio, HDR, VRR, color, refresh rate
and other displays after a manual test before saving this setting.

```sh
pudgypad config --accept-hdmi-risk WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=1 KSCREEN_OUTPUT=HDMI-A-1 KSCREEN_TEMP_MODE=1920x1080@60 KSCREEN_RETURN_MODE=
```

Setting `KSCREEN_RETURN_MODE=3840x2160@60` limits cycling to times when the
display is already at that timing. A mismatch skips the operation. The helper
never disables a screen or forces it to a fixed return resolution.

## Map a controller shortcut

If the picture disappears again while Linux is awake, [map Xbox/Guide/Home + X in Steam](user-guide.md#repeat-the-refresh-with-xboxguidehome--x). Steam Input sends a keyboard shortcut to Plasma. This works even with the resume helper and automatic refresh turned off.

Use Plasma 6 Wayland with `busctl` and `kscreen-doctor`. Run `pudgypad deps --features display --apply` if you need those tools.

- The community layout sends **Ctrl+Alt+Shift+R**. If another action uses those keys, choose a different letter, select **Check again** and use the manual Steam steps.
- If a keyboard shortcut already runs your own TV script, test the keys first. You can map them directly in Steam. The app leaves personal scripts and Steam Input layouts alone.
- Registering the shortcut leaves the display unchanged. By default, pressing it has the same effect as `pudgypad display refresh --apply`. Expect every screen to go dark for two seconds and a possible pause in HDMI audio.

With [HDMI Slap](hdmi-cec.md) enabled, the managed shortcut requests the PC input once. If the adapter fails, PudgyPad leaves the screens on. Select the PC input with your remote. Run `pudgypad cec disable` to restore the shortcut’s normal refresh. The direct display command and **Test display refresh** always use screen power.

### Check keyboard and controller separately

With Linux awake, choose **Test display refresh** in **Test & finish** and confirm. That checks only the display action. Then try the keyboard shortcut. Once the picture returns, hold **Xbox/Guide/Home** and tap **X** in Steam.

| What happens | What to check |
| --- | --- |
| The display test fails | Check the Plasma Wayland session and `kscreen-doctor`. See [recovery](#recovery-and-troubleshooting). |
| The display test works but the keyboard does nothing | Run `pudgypad shortcut status`. Check **Refresh TV** under Plasma's **Shortcuts** and confirm the keys match. |
| The keyboard works but Xbox/Guide/Home + X does nothing | Check the connected controller's [Guide Button Chord Layout](https://wiki.archlinux.org/title/Steam_Input_Configurator) and confirm all four keys are sent together. |
| The PC is asleep | See [USB wake](wake.md). The shortcut requires a running desktop session. |

### Manage the shortcut from a terminal

Preview first. Only the command with `--apply` creates a shortcut. You can
substitute any uppercase letter A through Z, keeping all three modifiers.

```sh
pudgypad shortcut status
pudgypad shortcut install --key Ctrl+Alt+Shift+R
pudgypad shortcut install --key Ctrl+Alt+Shift+R --apply
```

Use an installed copy. Running from a checkout ties the shortcut to that
checkout's absolute path. Plasma stores the key binding. The helper creates
one launcher under `$XDG_DATA_HOME/kglobalaccel` (normally
`~/.local/share/kglobalaccel/io.github.SHRIVES93.RefreshTV.desktop`).
It uses the live [KGlobalAccel interface](https://github.com/KDE/kglobalaccel/blob/master/src/org.kde.KGlobalAccel.xml)
and leaves the shared KDE configuration file to Plasma.

### Remove the shortcut

Before uninstalling, open **Settings → TV refresh shortcut → Desktop shortcut options**. Choose **Remove shortcut** and confirm. You can also remove it from a terminal in the same Plasma session.

```sh
pudgypad shortcut remove --apply
```

Only the helper's matching launcher and binding are removed. For a new
letter, remove the old shortcut first and repeat setup. If the launcher or
binding has been edited outside PudgyPad, review it in Plasma's
**Shortcuts**. Restore your previous Xbox/Guide/Home button binding in Steam if desired.
An existing personal script, keyboard shortcut or sleep hook stays intact.

## Turn off automatic display actions

```sh
pudgypad config WAKE_DISPLAY=0 REFRESH_DISPLAY_DPMS=0 REFRESH_DISPLAY_MODE=0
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
