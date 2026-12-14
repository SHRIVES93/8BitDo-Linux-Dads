# Guided service registration repair

## Problem

TV setup sent users to a terminal when an unchanged saved controller service
had not been registered by the desktop service manager. Other missing-tool
errors also instructed users to copy commands even though normal setup
already had reviewed package and driver actions.

## Decision

Include service registration in the reviewed setup plan only when the saved
watcher is an exact Button Buddy file for the chosen receiver, the manager
reports it missing and inactive, and there are no overrides or foreign paths.
Applying that action reloads the user service manager, checks the resulting
registration and revalidates the unchanged setup before configuring services.
Use the verified registration state as the rollback baseline so an existing
file remains present if subsequent setup fails. Before restoring any existing
controller watcher's running state, recheck its exact owned file, receiver ID,
allowed trigger and live registration path without overrides. An external
edit during setup is left untouched and reported as incomplete recovery.

Replace terminal-copy instructions in these backend blockers with actionable
recovery text. If graphical administrator approval or automatic package
installation is unavailable, explain the distribution-tools requirement;
do not run an unreviewed shell command or launch the application as root.

## Affected paths

src/button_buddy/quicksetup.py adds a reviewed reload action, restricts its
eligibility in _services, and verifies it in _reload_services. The shared
_matches_changes guard keeps configuration changes within the reviewed plan.
Driver and dependency errors describe the next recovery step in plain text.

tests/test_quicksetup.py models registration separately from service startup.
New cases cover known files, edited and foreign files, overrides, transitional
states, missing files, failed reload verification, changes during reload,
concurrent listener changes, rollback and unavailable graphical installation.
Restart-time replacement and override regressions verify that rollback leaves
the replacement or customized service's bytes and running state untouched.

## Constraints

The check remains read-only; only applying its displayed action reloads the
user manager. Do not adopt customized services, start a different receiver,
change system services, broaden privileges or replace files during reload.
Keep saved connect triggers and configuration transactions intact. Package
and driver installation may remain after a later failure, as before. A
successful software check is not a physical wake, display or audio result.

## Verification

python3 -B -m unittest tests.test_quicksetup -q passed all 38 tests with zero
skips. The related backend suite covering quicksetup, startup, reconnect,
configuration concurrency, systemd, USB wake, dependency GUI and dependency
script ran 128 tests in the isolated backend checkout: 121 passed and seven
skipped because an X display or a regular user account was required in this
executor. git diff --check passed.

Independent review also simulated device replacement during reload and a
failed setup with a preexisting connect-trigger watcher. Both stopped or
restored safely without saving a new profile or losing the prior file.
Further independent checks confirmed that concurrent file replacements,
new service overrides and changed registration paths are left untouched
by rollback and reported as incomplete recovery.
These are simulated USB/systemd tests. Live authorization, controller wake,
TV recovery and HDMI audio remain untested on physical hardware.
