# Recovery only resume stop

## Problem

The explicit resume-stop button duplicated the working listener toggle during
normal operation, although its purpose was recovery when that toggle is unavailable.

## Decision

Render the button only when capabilities.listener is false and the existing
canStopListener guard confirms an active or known-enabled listener.

## Affected paths

plugins/decky/src/index.tsx narrows the button's render condition. The companion
API guide describes its recovery-only visibility.

## Constraints

Keep the normal toggle, client safeguards, explicit disable request, busy/error
gates and existing recovery tests unchanged. Do not infer unknown service state.

## Verification

npm run typecheck in plugins/decky passed. git diff --check passed. This is a
conditional-rendering refinement; no backend behavior or hardware path changed.
