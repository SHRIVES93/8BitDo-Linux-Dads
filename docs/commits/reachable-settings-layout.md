# Reachable settings layout

## Problem

Grouped settings and nested System checks can exceed the minimum window height,
especially with display-mode controls or optional Decky details visible. Fixed
wrapping also risks clipping help text when the window narrows.

## Decision

Use one small scrollable container for Customize pages and System checks. Keep
controls reachable by the scrollbar, mouse wheel and keyboard focus without
increasing the existing minimum window size. Wrap instructional text to the
available width. Keep embedded reports, device lists, scrollbars and selection
controls responsible for their own wheel behavior.

## Affected paths

gui/components.py provides ScrollablePage and responsive message wrapping.
gui/__init__.py and dependency_panel.py use the container. test_gui_layout.py
checks that primary actions scroll fully into view at both 900x690 and 760x610,
including full display options, required tools, optional Decky and recovery.

## Constraints

Scrolling and keyboard focus must never invoke an action or change a preference.
Preserve the existing minimum size, top-level navigation and asynchronous action
guards. This is a reachability fix accompanying consolidation, not a new feature
or release announcement.

## Verification

python3 -B -m unittest discover -s tests -q completed 268 tests: 248 passed and
20 real-Tk tests skipped because this executor has no working X display. An
attempt using the existing unpacked Xvfb failed before widget creation because
the environment does not allow X display listening sockets. The Linux source
CI job must run the new layout tests under Xvfb before merge. git diff --check
passed. Real desktop scaling and physical controller/TV trials remain untested.
