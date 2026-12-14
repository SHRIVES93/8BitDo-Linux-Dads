# Local browser controller interface

## Problem

The local service and companion interface did not provide a complete ordinary-browser replacement for controller setup. Users still needed the native window for photos and personal labels, exact connection choice, reviewed wake/setup changes, full preferences, Bluetooth, recovery, and physical observations. A browser client also needs durable interrupted-request recovery, safe launch authentication, and controls that remain usable from the couch.

## Decision

Add a standalone React/TypeScript client with a deterministic Rollup bundle committed in `web/dist`, so installed source/native/home/AppImage layouts need no Node runtime. Reuse the existing local controller photos, icon, and mascot sprite. Keep system behavior in the shared application API: the browser sends exact discovered targets and reviewed fingerprints, then records only explicit user observations. Provide the complete guided setup alongside settings, Bluetooth, shortcuts, helper/recovery controls, prerequisite checks, history, and selected allowlisted JSON download.

Strip the launch fragment before asynchronous work. Exchange it for the service's HttpOnly session cookie and origin-scoped sessionStorage CSRF proof; never store the launch secret. Persist each mutation UUID before submission in a separate localStorage key. Discover unacknowledged service admissions across browser profiles or changing ports, traverse opaque pagination, and reconcile matching durable receipts. Never replay a mutation automatically. Acknowledge known completion after reading it; uncertain/not-found work needs a deliberate current-state review. A failed history check or unavailable durable browser storage blocks changes.

Start at a stored 150% interface size, support 100/125/150/200%, keyboard shortcuts, spatial arrow/gamepad navigation, native focus-contained dialogs, reduced motion, and responsive reflow. F1 opens offline help without unmounting the current setup draft. Update the canonical user guide to actual browser labels and preserve its existing section anchors; link the older native guide instead of duplicating two current procedures.

## Affected paths

`web/src/client.ts` owns authenticated transport and recovery; `types.ts` defines the browser contract. `App.tsx`, `Wizard.tsx`, `pages.tsx`, and shared components provide the interface. `navigation.ts` and `styles.css` cover interaction and responsive sizing; `download.ts` creates the local selected report. `web/scripts`, exact package versions/lockfile, static HTML, and tracked `web/dist` supply reproducible builds and MIT notices. Node tests cover transport/navigation, and Playwright specifications cover browser flows plus the root-owned real service fixture. `docs/user-guide.md` is the canonical updated user documentation; `web/README.md` documents client development and validation boundaries.

## Constraints

No cloud account, CDN, analytics, service worker, generated artwork, Rust migration, firmware writes, arbitrary command execution, or duplicate system-setting logic. Preserve exact receiver/radio selection, stale-revision and stale-plan checks, desktop administrator approval, HDMI-risk review, shared hub ownership, preserved settings, dated manual Steam order, and separate input/trigger/wake/picture/audio observations. Navigation cannot apply hidden changes. UI bootstrap and mutation admission remain the authenticated service's responsibility. The native fallback and optional Decky companion remain available. This is unreleased development work, not new hardware certification.

## Verification

`npm run check`, `npm test`, and `npm run build` pass: 23 Node tests cover fragment removal, proof storage, persist-before-send, storage failure, no replay after disconnection, queued/running and existing-admission polling, mismatched/malformed receipts, independent tabs, unknown outcomes, completed errors, expiry, version skew, cross-origin discovery with opaque pagination, blocked unreadable server history, acknowledgement failure, the initial failed-status recovery gate, and spatial focus selection. The build includes React/ReactDOM/scheduler license notices and only local runtime assets; a repeated build produced identical hashes for all four shipped files. Source and tests use a pinned formatter for readable JSX. Focused review additionally corrected target-switch answer contamination, late history reads, trial invalidation, recovered-error visibility, the authoritative installed shortcut key, and restore access for an unplugged saved receiver. Their browser regressions are included with the hosted suite.

`python3 -B -m unittest discover -s tests -p test_documentation.py -v` passes both local-link checks. The two existing native `test_user_guide.py` cases are skipped in this host because no X display is available; the native implementation is unchanged. Playwright Chromium/Firefox specs compile, but this host cannot execute them: pinned browser downloads return HTTP 403 and the existing `/usr/bin/chromium` launcher has no `/usr/lib/chromium/chromium` binary. The attempted Chromium run failed before every test started, not on application assertions. Hosted browser execution and screenshot inspection remain required before acceptance. No physical controller, TV/audio, suspend/wake, Steam order, or desktop authorization prompt was tested here.
