# Recover companion requests without replay

## Problem

A companion could lose its response when closed or disconnected, leaving no durable
request identity for the next panel to inspect. Automatically repeating it could
apply a physical or configuration change twice.

## Decision

Expose opt-in UUID receipts on mutations and a read-only operation_status action.
Retain canonical reviewed parameters, enforce normal-user access before opening the
ledger, and return stored envelopes for repeated IDs. Decky remembers a pending ID
in browser storage when available and queries it after reopening; it never resubmits
an interrupted request. Older clients retain their existing request shape.

## Affected paths

Companion API, Decky bridge/client, API/client regressions and API documentation.
The persistence and process-death tests live in the separate operations module change.

## Constraints

Receipts do not guarantee exactly-once hardware effects or make a killed worker
survive. Unknown outcomes require current-state inspection and a deliberate new
request. Storage failures do not grant permission to replay; completed errors are
stored results. No controller process is attached to panel lifetime.

## Verification

30 API tests and 15 ledger tests passed, including duplicate same-ID requests,
changed-parameter conflicts, normal-user enforcement and process interruption.
Decky tests cover reopen/query without repeating the mutation; TypeScript checking
passes. No live Steam, browser service worker or physical controller test was run.
