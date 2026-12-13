# Shortcut gui worker fixture

## Problem

The first PR source run executed all 292 tests under Xvfb and failed only the
two ShortcutWizardTests: entering Shortcut expected one inspection but observed
zero. The fixture passed worker=None while replacing App.run with an immediate
lambda. Navigation now deliberately avoids automatic work without a worker, so
that fixture no longer represented the production dispatcher.

## Decision

Keep the real App.run implementation. After flushing the initial workerless Home
events, provide a completed-Future executor for mocked shortcut backends. Wait
for Tk's normal deferred completion before asserting action results. This models
the busy guard that coalesces queued hub and notebook navigation events. Turn an
unexpected error dialog into a test failure instead of a modal CI hang.

## Affected paths

tests/test_shortcut_gui.py adds CompletedWorker and a bounded settle helper,
updates the fixture and pumps completion after explicit actions. No production
file changes. Existing assertions for exactly one initial inspection, consent,
shortcut ownership, mapping and removal remain intact.

## Constraints

Keep real Tk widgets and production navigation/worker dispatch. Do not weaken
assertions, skip the affected tests or perform real desktop/Steam operations.
The fake executor invokes only patched shortcut functions. This is a test-fixture
repair, not a feature or release change.

## Verification

python3 -B -m unittest tests.test_shortcut tests.test_shortcut_gui -q completed
14 tests: 12 backend tests passed and the two actual-Tk tests skipped locally
because display sockets are unavailable. git diff --check passed. The next
source CI run must execute both affected tests under Xvfb; the previous source
run passed all other 290 tests, including the new layout and navigation checks.
