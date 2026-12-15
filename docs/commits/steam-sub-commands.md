# Steam sub commands

## Problem
Selecting a second key can replace Ctrl instead of extending the shortcut.

## Decision
Show the gear action and each row in the app and guide. Follow the selected letter in the app.

## Affected paths
web/src/pages.tsx
web/dist/assets/app.js
docs/user-guide.md

## Constraints
Illustrative layout only. Steam remains user-managed and the shortcut runs after resume.

## Verification
Checked the four rows, custom letter expression and bundle syntax. Steam and hardware tests pending.
