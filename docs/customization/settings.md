# Settings and login repair

Choose what happens when the PC resumes and which settings PudgyPad restores at login. [Controller triggers](../reconnect.md), [Bluetooth pairing](../controllers.md) and [USB wake](../wake.md) have separate controls.

## Resume actions

[Set up Big Picture](../user-guide.md#big-picture) to save your Steam, delay and display choices. The **Resume helper** runs them when Linux wakes. In **Settings → Background helpers & recovery**, check for **Running** and **Starts at login**.

Automatic [display actions](../display.md) default to off. Leave them off if the controller handles TV recovery. **Test saved resume routine** runs the saved actions immediately, including any display changes. Check the [HDMI warning](../display.md#optional-hdmi-mode-cycle) before testing a resolution change.

## Configure

```sh
pudgypad config
pudgypad config RESUME_DELAY=5 STEAM_CLIENT=auto START_STEAM=0
```

Settings live at `~/.config/resume-display/config` or under `XDG_CONFIG_HOME`. The listener reads the file at every resume. Use simple `KEY=value` lines. Shell commands are rejected. See the [defaults](../../config/resume-display.conf.example).

- Set `START_STEAM=1` to launch Steam even if closed. The default only requests Big Picture from a running client. Choose `auto`, `native` or `flatpak` for `STEAM_CLIENT`. Set `OPEN_STEAM_BIG_PICTURE=0` to skip Steam entirely.
- Choose a delay from 0 to 60 seconds. `pudgypad resume` runs the saved actions immediately.
- **Changing resolution can cause loud HDMI audio noise even when muted.** Disconnect affected audio equipment before testing.

## Repair settings at login

[Save a working setup for login](../user-guide.md#login-repair) to keep a private copy of resume preferences, enabled services, receiver ID and port, trigger and managed Plasma shortcut. The check runs when you sign in to the graphical desktop. The controller can be off. Repair leaves healthy services running and never starts Steam or refreshes the TV.

| Command | What it does |
| --- | --- |
| `pudgypad startup status` | Show which settings and services are covered. |
| `pudgypad startup restore` | Check and repair your saved setup now in your local desktop session. |
| `pudgypad startup enable` | Save the current setup as the new reference and enable automatic repair. |
| `pudgypad startup disable` | Remove the login check and clear its saved copy. Keep your current settings and services. |

If the setup breaks, check **Saved setup details** before choosing **Restore saved setup**. Saving again replaces the working reference. **Disable login recovery** stops login checks. **Stop helper** controls the separate resume listener.

Changes made through PudgyPad update the saved copy. Stopping the watcher, disabling the listener or removing the app’s shortcut through PudgyPad takes that item out of repair. If you edit files or use systemctl directly, run `pudgypad startup enable` afterward to keep your edits. Otherwise the next login can undo them.

The snapshot lives beside your config in `~/.config/resume-display/startup.json`. The launcher lives in `~/.config/autostart/io.github.SHRIVES93.ButtonBuddy.Restore.desktop`. Both follow `XDG_CONFIG_HOME`. Repair backs up changed settings as `config.before-login-*` before writing. If the snapshot or launcher itself is lost, check your settings and enable repair again.

Repair skips edited or masked services, conflicting shortcuts and settings that need manual review, including reactivating an HDMI mode switch. A missing system package needs reinstallation. Check errors with `pudgypad startup restore`. Steam Input layouts, personal scripts, pairing, firmware and system packages remain under your control. [Persistent USB wake rules](../wake.md) already run when the device appears and require separate administrator approval.
