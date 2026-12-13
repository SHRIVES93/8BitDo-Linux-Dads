# Decky user session bridge

## Problem

Decky needs to operate the same installed Button Buddy application as the
desktop interface. Inheriting the loader's environment or starting another
listener could use the wrong settings, target the wrong display session, or
duplicate controller actions.

## Decision

Add a small unprivileged Python adapter with one allowlisted RPC. It sends
the versioned JSON request on stdin to a known installed launcher, imports
only the current user's graphical and XDG environment from systemd, and
returns the core's structured response. Serialize requests and bound each
subprocess by elapsed time and output size. Never retry a mutation.
On failure, signal the request's process group even after its leader exits,
allow up to 20 seconds for display restoration, then terminate remaining
members and bound pipe cleanup. Separately launched desktop processes keep
their own process group and remain running.

Use Decky's normal host-user execution without a root flag. Reject root,
an account mismatch, and an unsafe runtime directory rather than switching
users or guessing a home directory. Plugin load, reload, and removal do not
start, stop, or remove Button Buddy's installed services.

## Affected paths

- `plugins/decky/main.py`: `Plugin.request`, account/session resolution,
  launcher discovery, bounded subprocess execution, and protocol validation.
- `tests/test_decky_bridge.py`: adapter boundary tests, including real
  subprocess stdin, output limits, and timeout cleanup.

## Constraints

The desktop application must already be installed using its native package
or home installer. The adapter has no shell execution, caller-selected
executable, privileged setup, hardware listener, or separate settings store.
It supports API version 1 and explains missing or incompatible core installs.
It preserves explicitly exported custom XDG locations while rejecting the
loader's unrelated Python and display environment.

## Verification

`python3 -B -m unittest tests.test_decky_bridge -v` passed all 21 tests.
The tests cover non-default usernames, a root loader environment, mismatched
accounts, private runtime ownership, allowlisted environment parsing,
installed launcher discovery, protocol errors, serialization, no retries,
and lifecycle independence. Real subprocess tests verify that shell-looking
JSON is passed literally, both output streams are bounded, and a timeout
terminates the child. Additional real-process cases verify cleanup when a
descendant outlives its parent, preservation of the restoration grace period,
and survival of an application launched in a separate session/process group.

No live Decky, KDE Wayland session, Steam Big Picture, USB receiver, display
refresh, or suspend/resume hardware was available for these tests. Those
remain explicit integration checks before claiming tested hardware support.
