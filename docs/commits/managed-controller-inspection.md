# Managed controller inspection

## Problem

Setup, login repair and the companion inferred receiver settings with separate
parsers for generated service files. Manual reconnect commands accepted any
file with the managed marker, so they could overwrite or remove a locally
edited unit which the automatic paths refused to change.

## Decision

Put file recognition in reconnect.inspect_unit with explicit missing,
pristine, modified and foreign states. Share its strict managed_receiver
accessor with login repair, companion actions and manual reconnect controls.
Use the same inspection for setup planning and rollback. Refuse modified
marker-prefixed files and ask for manual review instead of overwriting them.

## Affected paths

src/button_buddy/reconnect.py owns inspection and legacy template recognition.
startup.py and api.py use its public accessor; quicksetup.py uses its facts
for trigger preservation and rollback. Reconnect, setup and API tests cover
the shared boundary, with existing startup tests preserving custom services.

## Constraints

Keep generated legacy, connect and Xbox triggers, unit names and command
paths compatible. Never adopt a symlink, nonregular file, modified unit or
foreign content. Leave service-manager drop-in and fragment checks in setup
and repair. Read-only inspection creates no files and performs no service
action. This internal consolidation and protection fix adds no new feature
or release announcement.

## Verification

python3 -B -m unittest tests.test_reconnect tests.test_quicksetup
tests.test_startup tests.test_api -q: 66 tests passed. Tests verify legacy
recognition and rollback, deliberate trigger preservation, and that both
manual enable and disable leave edited marker-prefixed files untouched with
manual-review guidance. Symlinks, directories and foreign units remain
protected. git diff --check passed. Physical controllers, live systemd and
display behavior were not exercised.
