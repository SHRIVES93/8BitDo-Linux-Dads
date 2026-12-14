# Visual controller onboarding

## Problem

The first setup screen exposed connection tables and wake details before a person could identify their controller. Similar 8BitDo names made selection difficult, and several identical controllers had no familiar labels. Users also needed a clear distinction between the player they prefer and an assignment they actually checked in Steam.

## Decision

Start Home with the offline product-photo catalog, then a short name, color and preferred-player form. Save separate private labels and return to readable controller cards. Hand off to the existing device guide through an explicit Connect step, linking only the actual detected USB port/ID or Bluetooth address/adapter. Keep technical tables and TV checks behind disclosure buttons and retain Customize and Troubleshoot. Record Steam player numbers only after the user explicitly checks them in Steam; include the confirmation date and never claim to read or change live Steam order. Use calmer colors, sans-serif headings and the existing zoom and keyboard navigation.

Profile writes use revision checks and nonblocking locking. Retain the committed profile returned by the backend, so a failed optional refresh cannot turn a successful save into a duplicate on retry. Reloading discards stale edits explicitly. Opening a different profile resets its hardware target, plan and session answers. The current source guide describes a development checkout and links to the published v0.32.0 instructions for existing installations.

Keep wrapped messages stable while their notebook page is hidden. Let the outer viewport follow later widget requests so 400% controls remain reachable, while nested pages retain their existing settled-content layout trigger. This avoids both clipped controls and feedback from intermediate text layouts.

## Affected paths

`src/button_buddy/gui/controllers.py` owns the photo picker, label form, saved cards and manual Steam checks. The application wires it around `QuickSetup`; that guide gains connection cards, explicit connection linking, details disclosures and return navigation. Shared colors and the in-app guide are updated. README, `docs/user-guide.md` and `docs/quick-setup.md` explain the actual boundaries. Real Tk regression tests cover the new screens, and `tools/capture_gui_review.py` includes them in the existing review matrix.

## Constraints

Choosing a picture, name, color or preferred player must not apply hardware or Steam settings. A catalog entry never establishes tested support. Keep exact target/readback checks, setup approvals, shared-hub explanations, existing service behavior and the five physical-test observations. A USB label identifies a receiver at a port, not a unique physical controller. Rebinding, changing model or changing preferred player clears manual Steam confirmation; cosmetic edits preserve it. No stable release, version bump, generated infographic or hardware certification is part of this change.

## Verification

Ran `/usr/bin/python3 -B -m unittest discover -s tests -v` under Xvfb/Tk 8.6: all 527 tests passed with no skips. Focused runs include 18 controller-home regressions and 25 combined layout/zoom tests, covering 125% keyboard zoom, 400% controls, exact connection linking, stale edits, and committed writes whose subsequent refresh would fail. The capture tool generated 228 real Tk views at desktop, TV, 200% and 400% zoom without callback errors or hardware operations; the photo, identity and saved-card screens were visually inspected. `git diff --check` passed. Exact-commit package builds and GitHub checks are recorded in the pull request. Physical controller wake, TV/audio behavior and Steam order remain untested on hardware here.
