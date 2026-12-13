# Decky controller interface

## Problem

Players using Steam Big Picture cannot reach Button Buddy's desktop controls
without leaving the couch interface. A second settings implementation would
drift from the installed application and could repeat recovery actions.

## Decision

Add an optional Decky panel using native controller controls and an unprivileged
Python RPC bridge. The panel reads the installed application's versioned status,
sends one validated action at a time, and refreshes authoritative state after
each change. Settings writes carry the displayed revision; failed writes are
never retried. Keep the desktop app accessible and offer a separate explicit
Exit Big Picture action only when the desktop capability and Steam API exist.

## Affected paths

`plugins/decky/src` implements the panel, protocol checks, and request state.
Plugin metadata, npm lockfile, TypeScript settings, and Rollup configuration
produce `dist/index.js`. `plugins/decky/tests/client.test.ts` checks protocol
failures, conflicts, duplicate presses, disconnects, and panel subscriptions.
The plugin license includes notices for bundled libraries and icon artwork.

## Constraints

Use the installed core and shared settings; do not add hardware listeners,
change services at panel mount or unload, acquire root, or run automatic retries.
Gate display refresh and login-profile replacement behind native confirmation
dialogs. Preserve disconnected receiver choices and existing unsupported
settings. Physical wake still depends on firmware and hardware. Steam Deck
Gaming Mode is not treated as an already-running KDE desktop.

## Verification

`npm test` in `plugins/decky`: 11 behavioral client/protocol tests passed.
`npm run build`: strict TypeScript checking and the Decky Rollup bundle passed.
Dependencies are pinned in `package.json` and the committed npm lockfile.
No live Steam, controller, or CachyOS session was available. Controller focus,
modals, and desktop handoff remain manual acceptance checks in the Decky guide.
