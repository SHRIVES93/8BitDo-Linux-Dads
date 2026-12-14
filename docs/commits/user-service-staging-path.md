# User service staging path

## Problem

The hosted user-service check failed before it could import Button Buddy.
Its deliberate spaces-and-dollar launcher path was passed through Make's
DESTDIR variable, which expanded the dollar text and staged files somewhere
other than the expected fixture directory.

## Decision

Run the real native staging recipe in a separate plain temporary directory
under /tmp, then move the complete installed tree into the deliberate launcher
path. Extract this setup into a helper shared with a regular host regression
check. The regression stages and relocates the actual app, then imports the
same modules as the service check through isolated Python away from the source
tree and verifies the resulting installation root.

## Affected paths

tests/user-service-smoke.py (stage_app and main) and tests/test_staging.py.

## Constraints

Keep spaces and the literal dollar sign in the eventual launcher paths.
Preserve relative installed symlinks by moving the entire staged tree.
Change only the test harness, not production Make variables, launcher rules,
user-service behavior, authorization or package installation policy.

## Verification

python3 -B -m unittest tests.test_staging -v passes both actual staging checks,
including the isolated import from the relocated literal-dollar path.
python3 -m py_compile tests/user-service-smoke.py and git diff --check pass.
The local executor still has no usable systemd user manager; the hosted
lifecycle job must rerun to verify the remaining real-user-service checks.
