# Desktop first install

## Problem

Opening the Setup AppImage could exit without showing first-time players what to do.

## Decision

Review prerequisites in a desktop dialog, recheck the exact package list and defer new login services to setup.

## Affected paths

AppRun, first-run.sh, AppImage metadata, home.py, AppImage guide and tests.

## Constraints

Keep existing installations, the terminal installer and the separate system authorization dialog intact.

## Verification

Three dispatcher tests and ten home setup tests passed with simulated package approval and user services.
