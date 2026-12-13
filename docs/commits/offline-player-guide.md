# Offline player guide

## Problem

The setup tour explains the first run, but players need help with individual settings after setup, including how to recover a working configuration.

## Decision

Offer F1 and a header button from each desktop screen. Keep the guide in the installed Python package, reuse the penguin portraits and let readers navigate to the existing controls.

## Affected paths

The desktop App, gui/user_guide.py, tests/test_user_guide.py, README, release plan, VERSION and changelog.

## Constraints

Reading a topic must work offline during a check and leave unsaved edits intact. Only an explicit jump may navigate. Keep confirmations on the destination screen.

## Verification

Ran python3 -B -m unittest discover -s tests. 122 tests passed locally and 15 display tests skipped without X. The two new GUI tests exercise keyboard access, navigation, busy checks and unsaved edits under X in CI. Physical controller and TV tests remain pending.
