# Review shared wake for direct USB wireless adapters

## Problem

A Bluetooth controller paired to a USB Wireless Adapter can lack a
per-device wake switch. The adapter may change its USB ID while idle.

## Decision

Offer a separate shared hub review for recognized direct adapters.
For the observed 3106 to 3107 transition, allow testing with the pad
off while keeping the active binding for later verification.

## Affected paths

See `wake.shared_root`, `wake_helper.shared_request`, the shared wake
and idle trial handlers in `browser_api.py`, their browser and USB wake
tests, and the wake and browser API references.

## Constraints

Require the reviewed product, ID and physical port on the same root.
Preserve explicit consent and rollback. Neither a generic emulated Xbox ID
nor an idle adapter can grant permission to enable a shared root.

## Verification

165 tests passed across browser API, USB wake, verification and quick
setup. Firmware and hardware behavior still need local trials.
