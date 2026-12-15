# Desktop package approval

## Problem

The graphical installer runs without a terminal. If desktop authorization fails,
a text password prompt cannot accept input. The generic package failure gives
the user little indication of what to check.

## Decision

Use the desktop authentication agent for reviewed installs. Report a cancelled
prompt and an unavailable approval separately. Preserve the package manager's
diagnostics for transaction failures.

## Affected paths

`bin/dependencies` handles authorization. `tests/test_deps_script.py` exercises
the prompt and checks that neither failure starts a package transaction.

## Constraints

Keep the existing package allowlist and require the same reviewed package list.
Leave interactive terminal installs and their sudo prompts unchanged.

## Verification

Bash syntax and the dependency script tests passed. The tests use a temporary
CachyOS filesystem with stand-ins for pkexec and pacman. A real KDE password
prompt still needs a desktop test.
