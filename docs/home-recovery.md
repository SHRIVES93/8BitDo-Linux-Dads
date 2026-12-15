# Recover a home installation

Use this guide for [home installs](getting-started/install.md#install-from-a-checkout) and the Setup AppImage. For distribution packages, use [your package manager](getting-started/install.md#service-and-removal).

## What an update keeps

The installer checks your settings and prepares the app before replacing files. It preserves the saved login profile and the listener’s enabled and running states independently. If the user service manager cannot report a stable state, installation stops before replacement.

Settings backups live beside `config` in `~/.config/resume-display/config.backup-*` or under `$XDG_CONFIG_HOME/resume-display/`. The installer prints the path. If activation fails, recovery restores the app files and listener state. System packages installed as dependencies stay installed.

## If setup stops

1. Run `./install.sh --recover` from the same checkout and desktop account, with the same home and XDG directories. It finishes an interrupted operation without installing a new version or downloading dependencies. A normal install or removal also checks for pending recovery before touching managed files.
2. Check the terminal for a conflicting file, edited backup or unsupported recovery journal. The installer leaves unrecognized files alone. Keep the journal and `.button-buddy-*` backup directories beside the affected files. Do not delete them to bypass an error. Use only one installation method at a time.
3. Check `~/.local/state/button-buddy/install.log` or `$XDG_STATE_HOME/button-buddy/install.log`. This log records timestamps and stages without device details or settings. A `rolled-back` event followed by `failed` means setup failed and recovery completed. `files-restored` without `rolled-back` means listener restoration may still be pending.
4. Check the listener with `systemctl --user status resume-display.service`. Review `journalctl --user -u resume-display.service -b` locally before sharing any excerpts. Recovery restores files even if the user manager is unavailable; it keeps the pending journal until the service state can be restored. Sign back into your desktop and rerun `./install.sh --recover`.
5. To restore settings, close the app, save your current config elsewhere, then copy your chosen backup over `config` in that same directory. Run `pudgypad config` to validate it. The listener reads settings on the next resume.

## How recovery protects your files

The private `install-transaction.json` journal records the plan before files move. Each backup stays on the destination filesystem. The installer flushes writes and directory changes between steps. Until activation commits, recovery rolls back interrupted work. After that point it finishes cleanup. You can retry an interrupted recovery.

Recovery requires journal format 1, matching home and XDG locations, valid managed paths and the expected file identities and contents. It preserves edited files, unexpected additions and incomplete backups for manual review. The journal includes paths and hashes. Check it for private data before sharing.

Tests interrupt staging, replacement, activation, recovery and cleanup with a simulated service manager. Real power loss, filesystem damage or missing backups may still require manual recovery. A crash during staging can leave unused temporary files.

## Remove the home installation

Disable [reconnect refresh](reconnect.md#stop-and-remove-it) if enabled. Run `./uninstall.sh` from the checkout. If Plasma refuses to remove the managed TV shortcut, check it in your desktop session and try again. Personal scripts, Steam Input bindings, settings, backups and downloaded packages stay in place. [Undo saved USB wake rules](wake.md) separately before removing the helper.

The removal transaction covers application files and the resume listener. Removing the login-repair entry and unregistering the Plasma shortcut also changes desktop state through their existing commands. Those external operations are not an atomic part of file recovery. After an interrupted removal, check [login repair](user-guide.md#login-repair) and Plasma's shortcut settings before enabling either feature again.
