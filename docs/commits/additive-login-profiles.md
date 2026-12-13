# Additive login profiles

## Problem

Login profiles required exactly the current config field set. Adding a
setting would invalidate every older profile. Simply allowing that missing
field would also make whole-dict comparisons rewrite configuration and create
a backup at every login.

## Decision

Freeze the original version-one required fields and allow later supported
fields to be absent until explicitly saved. During restore, compare against
the saved fields merged with current values, preserving newer values and
defaults without adopting them into saved intent. Keep the existing version
and bytes for compatible profiles. Renamed, removed or reinterpreted fields
still require an explicit schema migration.

## Affected paths

src/button_buddy/startup.py validates the stable profile field contract and
builds the effective restore target. tests/test_startup.py simulates a
supported new setting and checks compatibility, intent tracking and repeat
login behavior.

## Constraints

Do not invent consent for new settings or replace unrelated current values.
Keep missing original fields, unknown fields and unsupported schema versions
invalid; require the version to be an integer rather than accepting True as
version one. Reads do not rewrite profiles. HDMI mode and duplicate Steam
hook safeguards remain intact. This compatibility fix adds no new feature
or release announcement.

## Verification

python3 -B -m unittest tests.test_startup tests.test_config_concurrency
tests.test_quicksetup tests.test_api -q: 65 tests passed. The new-field
regression verifies that restore preserves a newer live value, a second
restore changes neither config timestamp nor backups, unrelated saves do not
adopt the new value, and an explicit save adds it to the profile. Invalid
schema, unknown-field and missing-original-field cases remain rejected.
git diff --check passed. No live desktop or hardware validation was performed.
