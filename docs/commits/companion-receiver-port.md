# Carry exact receiver selection through companions

## Problem

The runtime can now bind a receiver's USB port, but the companion listed one
choice per vendor/product ID and discarded the physical selection on apply.

## Decision

Expose and validate the optional receiver port in API 1. Reuse the core resolver
before passing the exact port to the CLI, which revalidates inside its transaction.
Show identical connected receivers as separate Decky choices and preserve a saved
disconnected port. Older single-receiver clients can omit the additive field.

## Affected paths

Companion API, Decky protocol and receiver controls, API/client regression tests,
and the local API contract documentation.

## Constraints

No second watcher or new hardware access method. A port binding does not identify
an identical replacement on the same port. Ambiguous old selection cannot enable
a watcher for every matching receiver. Existing unsupported devices remain excluded.

## Verification

API tests: 28 passed. Decky client tests: 13 passed, including identical receivers
and legacy responses. TypeScript checking passed. Physical receivers and live
Steam/Decky navigation require hardware testing; none was claimed here.
