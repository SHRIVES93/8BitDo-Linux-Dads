# Portable installer crash injection

## Problem

The new Python 3.9 CI leg exposed that pathlib's cached filesystem accessor
bypasses later patches to os.rename and os.mkdir. The installer performed real
operations, but the tests never reached their forced-exit hooks and falsely
failed with normal return codes instead of exercising crash recovery.

## Decision

Patch Path.rename and Path.mkdir in the isolated crash-driver process, call the
original methods to perform real operations, then terminate at the same named
boundaries. Keep journal, service and cleanup injection points unchanged.

## Affected paths

tests/test_home_recovery.py and this context note.

## Constraints

Production recovery is unchanged. Tests must still abruptly terminate the real
installer subprocess after actual filesystem operations; do not replace the
operations with mocks or weaken exit/status assertions. All state is confined
to the existing private fixture.

## Verification

The Python 3.9 hosted failure identified cached pathlib accessors; the hooks now
wrap the API invoked by the installer directly. All 29 home-recovery tests pass
locally on Python 3.12, including staging, rename, service, cleanup and repeated
recovery exits. The updated Python 3.9 matrix must verify the reported floor
failure in hosted CI; no local 3.9 interpreter is available.
