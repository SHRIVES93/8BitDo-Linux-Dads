# System checks navigation

## Problem

Dependencies replaced the whole desktop hub with a separate navigation mode.
Each package check also waited for optional Decky detection, even when a player
only needed required tools. Returning to the panel reset feature selections.

## Decision

Keep Overview and System checks inside Troubleshoot. Route prerequisite fixes,
device-tool links and F1 to the same destination, preserving the feature choices
between visits. Run Decky only from its explicit Check Decky action; both normal
package checks and Overview omit that optional scan. Preserve the package plan,
its validity and failure text when an optional scan succeeds or fails.

## Affected paths

gui/__init__.py owns stable nested navigation and Overview. dependency_panel.py
separates required operations from the optional detector. Device, shortcut and
offline-help links use open_system_checks. The dependency, Home and user-guide
tests exercise destinations, scan isolation, failure state and feature choices.

## Constraints

Keep one existing background worker and serialized foreground actions. No check
installs Decky, changes desktop readiness, writes preferences or opens a browser
implicitly. Retain package approval, terminal fallback and redacted unknown
optional results. This consolidates existing capabilities without a new release.

## Verification

python3 -B -m unittest tests.test_dependencies_gui tests.test_user_guide
tests.test_home_gui tests.test_gui tests.test_resume_gui tests.test_quick_gui -v
completed 27 tests: 12 passed and 15 real-Tk tests skipped without an X display.
Headless checks prove package operations and Overview omit Decky and optional
errors preserve an invalid package plan. git diff --check passed. CI runs widget
navigation under Xvfb; live package authorization and Decky remain untested here.
