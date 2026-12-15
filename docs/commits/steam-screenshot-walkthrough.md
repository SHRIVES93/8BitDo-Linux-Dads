# Steam screenshot walkthrough

## Problem
The two adjacent menu actions are easy to confuse. The original guide also started with a different modifier from the captured setup.

## Decision
Follow the supplied Right Shift example. Pair each instruction with its local WebP and allow only the four screenshot URLs. The image files require a separate push from the desktop that captured them.

## Affected paths
web/src/pages.tsx
web/dist/assets/app.js
docs/user-guide.md
src/button_buddy/web_service.py
packaging/home.py
Makefile
web/scripts/preview.mjs

## Constraints
The PC must already be awake. The example uses R while the app follows the saved letter. Keep older installs usable if the optional files are absent.

## Verification
Parsed both Python files and checked preview syntax. Exercised the transpiled walkthrough with R and T and verified four image references. Image delivery, full build and live Steam remain unverified.
