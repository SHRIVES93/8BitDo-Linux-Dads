# Recover a home installation

Run `./install.sh` from an unpacked release as the same desktop user each time. If you installed a distribution package, use its package manager for upgrades and removal.

## What an upgrade keeps

The home installer validates your settings and stages the new application before replacing the current files. It keeps the existing service's enabled and running states. A fresh installation enables and starts the listener. If activation fails, the installer attempts to restore the previous files and service state. Packages installed during dependency setup remain installed.

Each upgrade saves a private copy of your settings beside the original in `~/.config/resume-display/config.backup-*`. If you use `XDG_CONFIG_HOME`, look in its `resume-display` directory. The installer prints the backup path. Installations from before the file manifest also leave the previous application directory in a private backup under `~/.local/lib`. Review those files before removing old backups.

## If setup stops

1. Check the terminal for a conflicting file or edited launcher. The installer leaves unrecognized files alone. Keep a copy before moving the file aside. Use only one installation method at a time.
2. Check `~/.local/state/button-buddy/install.log` or `$XDG_STATE_HOME/button-buddy/install.log`. This log records timestamps and stages without device details or settings. A `rolled-back` event followed by `failed` means setup failed and the recovery steps ran. A `files-restored` event alone means you should also check the listener.
3. Check the listener with `systemctl --user status resume-display.service`. Review `journalctl --user -u resume-display.service -b` locally before sharing any excerpts. If the user manager was unavailable, sign back into your desktop and rerun setup.
4. To restore settings, close the app, save your current config elsewhere, then copy your chosen backup over `config` in that same directory. Run `button-buddy config` to validate it. The listener reads settings on the next resume.

A forced shutdown or power loss during a file swap can interrupt recovery. Keep any `.button-buddy-*` directories next to affected files until you have checked the contents and recovered the previous version.

## Remove the home installation

Disable [reconnect refresh](reconnect.md#stop-and-remove-it) if enabled. Run `./uninstall.sh` from the release checkout. If Plasma refuses to remove the managed TV shortcut, check it in your desktop session and try again. Personal scripts, Steam Input bindings, settings, backups and downloaded packages stay in place. [Undo saved USB wake rules](wake.md) separately before removing the helper.
