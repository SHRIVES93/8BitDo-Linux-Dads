<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="8BitDo Linux home"></a>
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
8bitdo-linux config WAKE_DISPLAY=1 REFRESH_DISPLAY_MODE=0
```

This sends a DPMS request. Whether the TV responds depends on the display and its
power settings. It does not switch the TV's input or send HDMI-CEC commands.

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
8bitdo-linux config --accept-hdmi-risk WAKE_DISPLAY=0 REFRESH_DISPLAY_MODE=1 KSCREEN_OUTPUT=HDMI-A-1 KSCREEN_TEMP_MODE=1920x1080@60 KSCREEN_RETURN_MODE=
```

Setting `KSCREEN_RETURN_MODE=3840x2160@60` limits cycling to times when the
display is already at that timing. A mismatch skips the operation. The helper
never disables a screen or forces it to a fixed return resolution.

## Map a controller shortcut

Create a KDE custom command shortcut for `8bitdo-linux display wake`. Use the
absolute executable path printed by `command -v 8bitdo-linux` if Plasma cannot
find the command. Assign an unused key combination such as Ctrl+Alt+Shift+Y.
In Steam Input's Desktop Layout,
assign that same key combination to a controller button. If the Guide button
opens Steam, use a different button or a Guide button chord.

## Turn off automatic display actions

```sh
8bitdo-linux config WAKE_DISPLAY=0 REFRESH_DISPLAY_MODE=0
```

During a cycle the helper holds a per-user lock, defers normal shutdown signals,
and asks KScreen to restore the original mode even if the first command fails.
It checks the result and retries restoration once. A forced kill, unplugged cable
or compositor failure can still interrupt recovery. Use KDE Display Configuration
to restore the mode manually if needed. Check the service journal with
`journalctl --user -u resume-display.service -b`.

KDE documents the command behavior in its
[KScreen Doctor source](https://github.com/KDE/libkscreen/blob/master/src/doctor/doctor.cpp)
and the output and mode fields in the
[configuration serializer](https://github.com/KDE/libkscreen/blob/master/src/configserializer.cpp).
