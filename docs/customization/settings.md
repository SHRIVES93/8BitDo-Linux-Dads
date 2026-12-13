# Settings and login repair

The [user guide](../user-guide.md#find-a-screen) covers everyday controls. This reference owns saved resume preferences and recovery behavior. [Controller triggers](../reconnect.md), [Bluetooth pairing](../controllers.md) and [USB wake](../wake.md) have separate controls.

## Resume actions

Under **Customize → After resume**, **Save settings** stores your Steam, delay and display choices. **Run actions after resume** enables or disables the listener that performs them when Linux wakes. **Check status** verifies the listener; **Test resume actions** immediately runs the saved actions, including enabled display changes.

Choose **Leave screens unchanged** when your controller trigger handles TV recovery. Automatic display actions are off by default. [Display options](../display.md) explain the two-second refresh and the optional resolution cycle.

## Configure

```sh
button-buddy config
button-buddy config RESUME_DELAY=5 STEAM_CLIENT=auto START_STEAM=0
button-buddy resume
```

Settings live at `~/.config/resume-display/config` or under `XDG_CONFIG_HOME`. The listener reads the file at every resume. Use simple `KEY=value` lines. Shell commands are rejected. See the [defaults](../../config/resume-display.conf.example).

- Set `START_STEAM=1` to launch Steam even if closed. The default only requests Big Picture from a running client. Choose `auto`, `native` or `flatpak` for `STEAM_CLIENT`. Set `OPEN_STEAM_BIG_PICTURE=0` to skip Steam entirely.
- Choose a delay from 0 to 60 seconds. The manual `resume` command runs the configured actions immediately.
- **Changing resolution can cause loud HDMI audio noise.** The [CachyOS reference PC](../../docs/hardware-notes.md#hdmidisplay-observations) now uses a DPMS refresh script and the owner reports quiet operation. Earlier mode changes produced a loud soundbar pop even with software mute.

## Repair settings at login

Automatic setup offers login repair as part of the reviewed plan. For an existing setup, choose **Customize → Recovery → Save setup for login** once or run `button-buddy startup enable`. This takes a private snapshot of your current resume preferences, enabled Button Buddy services, controller ID, trigger and managed Plasma shortcut. It registers a check at **graphical desktop login**. The controller can be off. A healthy login leaves running services alone. Repair never runs the resume action, starts Steam or cycles the TV.

| Command | What it does |
| --- | --- |
| `button-buddy startup status` | Show which settings and services are covered. |
| `button-buddy startup restore` | Check and repair your saved setup now in your local desktop session. |
| `button-buddy startup enable` | Save the current setup as the new reference and enable automatic repair. |
| `button-buddy startup disable` | Remove the login check and clear its saved copy. Keep your current settings and services. |

Use **Repair now** on **Recovery** to check the saved setup immediately. **Turn off login repair** stops these checks. The separate **Run actions after resume** toggle only controls the resume listener.

Changes made through Button Buddy update the saved copy. Stopping the watcher, disabling the listener or removing the app’s shortcut through Button Buddy takes that item out of repair. If you edit files or use systemctl directly, run `button-buddy startup enable` afterward to keep your edits. Otherwise the next login can undo them.

The snapshot lives beside your config in `~/.config/resume-display/startup.json`. The launcher lives in `~/.config/autostart/io.github.SHRIVES93.ButtonBuddy.Restore.desktop`. Both follow `XDG_CONFIG_HOME`. Repair backs up changed settings as `config.before-login-*` before writing. If the snapshot or launcher itself is lost, check your settings and enable repair again.

Repair skips edited or masked services, conflicting shortcuts and settings that need manual review, including reactivating an HDMI mode switch. A missing system package needs reinstallation. Check errors with `button-buddy startup restore`. Steam Input layouts, personal scripts, pairing, firmware and system packages remain under your control. [Persistent USB wake rules](../wake.md) already run when the device appears and require separate administrator approval.
