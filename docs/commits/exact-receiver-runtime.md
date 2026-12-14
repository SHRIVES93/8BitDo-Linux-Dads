# Exact receiver runtime

## Problem

The reviewed desktop setup already retained a selected USB port, but the
generated controller service saved only the USB vendor/product ID. Runtime
enumeration therefore included identical receivers on other ports. Guide
capability checks also accepted an ancestor hub component as a port match,
and login repair could not preserve an exact receiver connection.

## Decision

Carry an optional validated USB port through the CLI, generated service,
runtime input discovery, guided setup, desktop selection and saved login
intent. New service enables resolve and revalidate exactly one connection;
an existing disconnected scoped connection stays dormant instead of adopting
another same-ID receiver. Only the nearest physical USB device component
matches, and existing joystick-node ownership verification remains in place.

Recognize old generated templates unchanged. An old ID-only watcher pauses
when several matching receivers are attached, including receivers without
active gamepad input. Resolving ambiguity resets the automatic reconnect
baseline. Guided setup explicitly reviews port migration, preserves a saved
connect trigger and restores the original port/trigger on failure. Version 2
login profiles store scoped receiver triples; version 1 profiles still load,
but cannot broaden or retarget an existing scoped watcher during login repair.

## Affected paths

src/button_buddy/reconnect.py adds device_port, resolve_port, exact runtime
filtering, legacy ambiguity handling and scoped service recognition.
quicksetup.py preserves scope in review, apply and rollback; startup.py
validates both profile versions and protects scoped login repair.
gui/devices.py passes and displays the selected port. docs/reconnect.md
documents setup, old-service behavior, connection identity and downgrade limits.
The reconnect, Guide button, quick setup, startup and desktop device tests
cover identical receivers, replacement, reused nodes and migration behavior.

## Constraints

Keep legacy unit bytes and filenames recognized, the current trigger defaults,
standalone Guide tap behavior, Steam virtual-input exclusion, preview-only
commands, the shared configuration transaction and unrelated service settings.
Do not infer a hardware serial identity: an identical receiver on the same
saved USB port is indistinguishable, and topology changes require reselection.
Do not rewrite custom service files or changed service registrations during
rollback. Older builds reject version 2 profiles and do not support --port;
the documented downgrade procedure disables these features before rollback.

## Verification

python3 -B -m unittest tests.test_reconnect tests.test_guide_button
tests.test_startup tests.test_quicksetup tests.test_devices_gui
tests.test_staging -q passed 104 tests with no skips. git diff --check passed.
The focused tests exercise real generated files and profile migration with
simulated USB topology, joystick packets, device-node reuse and systemd calls.
They do not establish physical controller, suspend/wake, display or HDMI audio
behavior. The API adapter is updated separately to consume the new port
argument and scoped receiver value.
