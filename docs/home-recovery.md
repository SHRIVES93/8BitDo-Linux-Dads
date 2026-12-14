# Recover a home installation

Run `./install.sh` from an unpacked release as the same desktop user each time. If you installed a distribution package, use its package manager for upgrades and removal.

## What an upgrade keeps

The home installer validates your settings and stages the new application before replacing the current files. It keeps the existing service's enabled and running states independently: a deliberately disabled listener stays disabled, and an inactive listener stays inactive. If the user manager cannot report a stable state, setup stops before replacing files. A fresh terminal installation enables and starts the listener; a fresh graphical Setup AppImage waits for setup approval.

Installation does not rewrite an existing config or saved login profile. If activation fails, recovery restores the previous application files and listener state. Packages installed during dependency setup remain installed.

Each upgrade saves a private copy of your settings beside the original in `~/.config/resume-display/config.backup-*`. If you use `XDG_CONFIG_HOME`, look in its `resume-display` directory. The installer prints the backup path. Installations from before the file manifest also leave the previous application directory in a private backup under `~/.local/lib`. Review those files before removing old backups.

## If setup stops

1. Run `./install.sh --recover` from the same release checkout and desktop account, with the same home and XDG directories. It finishes an interrupted operation without installing a new version or downloading dependencies. A normal install or removal also checks for pending recovery before touching managed files.
2. Check the terminal for a conflicting file, edited backup or unsupported recovery journal. The installer leaves unrecognized files alone. Keep the journal and `.button-buddy-*` backup directories beside the affected files. Do not delete them to bypass an error. Use only one installation method at a time.
3. Check `~/.local/state/button-buddy/install.log` or `$XDG_STATE_HOME/button-buddy/install.log`. This log records timestamps and stages without device details or settings. A `rolled-back` event followed by `failed` means setup failed and recovery completed. `files-restored` without `rolled-back` means listener restoration may still be pending.
4. Check the listener with `systemctl --user status resume-display.service`. Review `journalctl --user -u resume-display.service -b` locally before sharing any excerpts. Recovery restores files even if the user manager is unavailable; it keeps the pending journal until the service state can be restored. Sign back into your desktop and rerun `./install.sh --recover`.
5. To restore settings, close the app, save your current config elsewhere, then copy your chosen backup over `config` in that same directory. Run `button-buddy config` to validate it. The listener reads settings on the next resume.

The private `install-transaction.json` journal records a bounded plan before moving originals. Each backup stays on the destination's filesystem, including custom XDG locations. New contents, journal updates and rename directories are flushed before the next step. Until activation commits, interrupted work rolls back to the previous installation; after that commit, rerunning recovery only finishes backup cleanup. Recovery can itself be interrupted and retried. It verifies fixed managed paths, file identities and contents before restoring them. The journal contains local paths and file hashes, so review it before sharing.

Cleanup also verifies every saved original and replacement before discarding a
backup, including after installation or rollback has completed. An added or
edited file keeps the journal and backups available for your review; cleanup
does not treat the successful installation as permission to delete those edits.
An interruption partway through deleting a directory can leave contents whose
identity no longer matches. Recovery preserves that remainder for manual review
instead of guessing whether it came from cleanup or a later edit.

Automated tests abruptly terminate installer subprocesses during staging, file replacement, activation, recovery and cleanup. They simulate the user manager; they do not test a booted desktop or actual power cuts. Recovery depends on the filesystem and storage honoring flushes. Filesystem damage, lost backups or manual changes after an interruption can require manual recovery. A process killed while preparing the temporary staging directory can leave unused temporary files; they are not live application files.

## Upgrades and older versions

The saved formats each binary can read define its compatibility. The current home recovery journal is version 1. An unknown journal version, a changed home/XDG location or an invalid plan stops recovery without replacing managed files. Use the installer that created that journal to finish recovery before trying another release.

Normal upgrades preserve the existing `KEY=value` settings bytes and saved login profile. The candidate's config validator runs before replacement; unsupported future settings stop that upgrade without rewriting them. Keep the private settings backup and a separate copy of `startup.json` before intentionally trying an older release. An older app may reject newer profile versions or fields. Restore a backup that the older release understands only after saving the newer files elsewhere; do not delete unknown fields or replace a profile with defaults automatically. [Login repair](customization/settings.md#repair-settings-at-login) owns the saved setup format and its supported migrations.

Tests cover recovery journal version 1, refusal of unknown versions, preserved settings/profile bytes and rejection of invalid candidates. Other past release combinations need explicit validation. Native package upgrades and downgrades remain the package manager's responsibility.

## Remove the home installation

Disable [reconnect refresh](reconnect.md#stop-and-remove-it) if enabled. Run `./uninstall.sh` from the release checkout. If Plasma refuses to remove the managed TV shortcut, check it in your desktop session and try again. Personal scripts, Steam Input bindings, settings, backups and downloaded packages stay in place. [Undo saved USB wake rules](wake.md) separately before removing the helper.

The removal transaction covers application files and the resume listener. Removing the login-repair entry and unregistering the Plasma shortcut also changes desktop state through their existing commands. Those external operations are not an atomic part of file recovery. After an interrupted removal, check **Customize → Recovery** and Plasma's shortcut settings before enabling either feature again.
