# Review controller wake and shortcuts in the browser

## Problem

Players need to see which connection they are testing, especially when
the pad has no Home button or the receiver looks like an Xbox controller.

## Decision

Offer a connection picker, optional launch and held shortcut controls,
and a separate resume helper action. Show what to try before testing and
make the controls visible from an unlinked label for review.

## Affected paths

The browser changes are in `web/src/Wizard.tsx`, `App.tsx`, components,
styles and types. The packaged app and browser fixtures live in
`web/dist` and `web/e2e`. See the user guide and controller references.

## Constraints

Only save on confirmation. A wake setting and helper activation are
separate decisions. Keep the verified badge specific to the tested setup.

## Verification

Strict TypeScript checks passed with local substitutes for the compiler
and React types. The isolated DOM smoke tests passed for the USB adapter,
native Bluetooth, existing receiver and the packaged JavaScript. Four
documentation checks passed. CI checks the locked build and both browsers.
Hardware testing is pending.
