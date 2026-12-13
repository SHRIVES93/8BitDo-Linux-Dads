# Login repair

## Problem

Updates can reset preferences, disable a login service or break a shortcut. Re-running setup requires an awake controller and can lose the original trigger.

## Decision

Save the last approved settings in a private JSON profile. An independent desktop autostart entry checks that profile at login and only repairs missing or changed components. Keep deliberate changes in sync and offer status, repair and opt-out commands.

## Affected paths

The startup module, CLI, config, session, reconnect, shortcut and quicksetup changes handle profile capture and repair. The home installer includes the listener template and removes the managed launcher. The settings and install guides describe recovery. Startup and shortcut tests cover the behavior.

## Constraints

Never replay resume actions, install packages or grant system permissions at login. Respect conflicts, masks, user scripts and HDMI warnings. Manually edited preferences can be backed up and replaced. Refresh the profile to retain external changes.

## Verification

Ran python3 -B -m unittest discover -s tests. 120 passed and 12 GUI tests skipped locally. Staged documentation passed 131 reference checks. A temporary home with simulated systemctl and loginctl passed desktop-file-validate, reinstall, config reset, missing config recovery and removal. Physical hardware was unavailable.
