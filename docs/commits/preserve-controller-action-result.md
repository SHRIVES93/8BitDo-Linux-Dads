# Preserve controller action result

## Problem

A successful controller enable or disable immediately refreshed USB details.
If that read failed, the generic worker error hid the successful mutation and
left the previous receiver choice visible. A queued selection event could also
replace the completion notice after the stale device list was cleared.

## Decision

Collect USB discovery and saved-watcher inspection independently. Keep the
successful action message while reading and report incomplete details separately.
Clear failed device results and disable Apply until a valid receiver can be read;
show fresh saved-trigger facts when available, or unknown state otherwise. Keep
read failures visible across selection callbacks and ignore empty selection
notifications instead of replacing the completion message.

## Affected paths

gui/devices.py separates action completion from scan results and preserves the
latest read diagnostics. test_devices_gui.py covers failed post-enable discovery,
failed post-disable reads, fresh watcher facts, stale selection clearing and a
queued selection refresh.

## Constraints

Only a successful CLI action receives a success message. A failed read cannot
re-enable Apply, invent observed service state or repeat the mutation. Keep the
existing worker, confirmations, disconnected disabling and ownership safeguards.
This is a result-handling fix, not a feature or release announcement.

## Verification

python3 -B -m unittest tests.test_devices_gui tests.test_reconnect -q passed all
21 focused tests. git diff --check passed. The full suite was not repeated for
this focused follow-up; integration CI covers the real Tk widgets. No physical
controller or live service mutation was exercised here.
