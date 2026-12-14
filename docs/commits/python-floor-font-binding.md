# Python floor font binding

## Problem

The new Python 3.9 CI job found that the desktop could not open: the zoom
controller passed a root argument to nametofont, which that Python version
does not accept. This affected every GUI flow before the user could act.

## Decision

Bind each existing named font through Font(root=..., name=..., exists=True),
which supports the declared Python floor and keeps the correct Tk interpreter.
Retain that one wrapper and its initial size for reversible zoom.

## Affected paths

src/button_buddy/gui/zoom.py and this context note.

## Constraints

Do not raise the Python minimum or fall back to the implicit default root.
Existing fonts remain owned by Tk and their original sizes remain available.

## Verification

The existing desktop zoom, layout, controller setup, and guide tests exercise
this initialization. The local headless suite checks non-display behavior;
hosted Python 3.9 and 3.15 jobs must run those GUI tests under Xvfb before merge.
The original Python 3.9 failure was observed in the PR's hosted job logs.
