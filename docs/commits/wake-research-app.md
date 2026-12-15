# Wake research app

## Problem

The hardware research prompt and new whole-system report need a discoverable
entry point in both app interfaces. Existing support exports require a selected
controller, which would unnecessarily block someone researching Ethernet wake
or documenting a complete build.

## Decision

Add Explore wake options to browser Help & recovery and native Troubleshoot.
Both use shared static resources, offer readable/copyable prompt text, and
create a manual system-report draft independently of controller selection.
Retain manual copy when clipboard access fails. Link the wake/remote-button
guide and contribution instructions; keep the existing selected-controller
support export in place.

Provide a read-only target-free browser action returning the prompt, fresh
draft and documentation links. Download the JSON in the browser or create an
exclusive private file in the native app. Update user help, navigation,
documentation ownership, roadmap scope and Unreleased notes together, and
rebuild the deterministic shipped browser assets.

## Affected paths

`wake_research.py` and the browser API; the native research window, app entry
and F1 help; the browser panel, resource reader, download helper and fixture
tests; API/native regression tests; generated `web/dist`; README and canonical
user/developer navigation, roadmap and changelog.

## Constraints

No selected controller, credentials or system details are required for this
research entry. It changes no settings and sends nothing to an AI service or
report endpoint. Browser draft defaults are preserved exactly. Native creation
does not overwrite a prior report. Keep accessible text selection, keyboard
focus and the existing TV zoom behavior. This is unreleased source work, not a
stable release, product recommendation or physical hardware acceptance.

## Verification

The full local Python suite passed on Python 3.12.16: 799 tests collected with
61 environment-dependent skips and no failures. Focused API tests cover the
target-free action, rejected extra parameters, no probing and no settings or
server-file writes. Three native window tests are present but skipped locally
because this host has no X display; hosted tests exercise clipboard fallback,
cancel/exclusive draft creation, preserved preferences and zoom reachability.

Browser `npm ci`, TypeScript checking, all 26 Node tests, formatting and the
offline bundle build pass with Node 24.24.0. Focused Playwright specs cover the
no-controller copy/download flow with no uploads or mutation requests and a
blocked clipboard at 200% size on a narrow viewport. They compile, but local
execution is blocked: the installed Chromium wrapper has no engine and the
pinned Playwright engine download returned HTTP 403. Hosted Chromium/Firefox
and package checks remain required. No physical wake, HDMI-CEC, TV, audio or
remote-button success is claimed.
