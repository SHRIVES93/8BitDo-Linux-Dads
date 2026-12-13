# Coordinated profile intent

## Problem

Settings, services and shortcuts changed their live state before separately
updating the saved login profile. An invalid or unwritable profile could
therefore report an error after a change had already happened, and every
writer repeated its own locking and tracking sequence.

## Decision

Use startup.track_change as the shared mutation coordinator. Validate saved
intent and prepare its private replacement before the live operation, keep
the shared transaction through both steps, and commit the profile only after
success. Preserve explicit opt-outs and update only deliberately changed
fields. Keep the low-level config writer independent of profile tracking and
expose read_profile for status callers. Setup retains its rollback behavior.

## Affected paths

startup.py owns tracking and staged profile writes. config.py, cli.py,
reconnect.py, shortcut.py and quicksetup.py route their existing operations
through it. api.py uses the public profile reader. Startup, setup and API
tests cover the coordination and failure boundaries.

## Constraints

Preserve public config signatures, CLI commands, JSON responses, existing
profile format, file permissions, revision checks and the shared lock name.
Do not adopt unrelated manual drift or enable opted-out repair. The live
operation and profile rename cannot form one filesystem transaction: a rare
late profile commit failure explicitly warns that the direct action may be
active and asks the user to save or disable repair before signing out.
Setup can roll back its own changes. This internal consolidation and bug
fix adds no new feature or release announcement.

## Verification

python3 -B -m unittest tests.test_config_concurrency tests.test_startup
tests.test_reconnect tests.test_shortcut tests.test_quicksetup tests.test_api
-q: 88 tests passed. New regressions cover invalid profiles before any live
mutation, write preparation failure, action failure and staged-file cleanup,
late profile commit errors, setup rollback, explicit-field tracking and
opt-out preservation. Existing competing-process and stale-revision tests
passed. git diff --check passed. Live systemd, Plasma, controller and display
behavior was not exercised.
