# Manage each connected device's USB wake setting

## Problem

Discovery hid controllers outside the original 8BitDo/Steam receiver filter.
Wake setup only enabled a path and required terminal sudo; turning it off meant
restoring an earlier state, which could itself be enabled. That prevented the
desktop setup flow from offering an accurate per-device on/off control.

## Decision

Discover gamepad inputs at their nearest physical USB device, known receivers
without active input, and USB Bluetooth adapters. Keep unclassified devices and
hubs behind an explicit all-devices view; a hub cannot be selected as a controller.
Expose current and saved wake state, persistence and shared-parent ownership to
the GUI without capturing input events.

Use a standalone standard-library helper for one authorized USB wake transaction.
Native packages install the root-owned helper. Home/AppImage installs copy it to
a fixed system path on first use, then verify its bytes and protected ancestry
before every execution. Run the fixed system Python with `-I -S`; never import
the user's application as root. A protected digest receipt permits an approved
update of an unchanged managed helper and rejects edited or unknown copies.
No authorization policy or password cache is installed.

Support explicit enabled/disabled policies and migrate canonical legacy records.
Turning a receiver off releases its hub claims, restoring original hub settings
only after the last dependent saved policy releases them. A global root-owned lock
serializes transactions. A bounded recovery journal preserves both live and saved
originals across interrupted replacements and failed rollback; other devices
cannot change policy until the interrupted transaction is recovered.

## Affected paths

- `src/button_buddy/usb.py`: discovery, device classification and JSON wake metadata.
- `src/button_buddy/wake.py`: preview, read-only status, helper bootstrap and authorization.
- `src/button_buddy/wake_helper.py`: validated requests, shared ownership, records and recovery.
- `Makefile`, `bin/dependencies`, native package templates: helper staging, isolated system Python and pkexec prerequisites.
- `tests/test_usb_wake.py`, `tests/test_staging.py`, `tests/test_deps_script.py`: synthetic hardware, privileged boundaries and installed layout.

## Constraints

Keep the original command names, preview-before-apply CLI and legacy undo records.
USB wake discovery does not broaden the 8BitDo-only TV refresh watcher. Root hubs,
host controllers and firmware remain observe-only. A disabled or absent kernel
wake flag must never be presented as a successful physical wake test. Rules stay
bound to the selected port and USB vendor/product ID. An administrator's modified
rule, helper or receipt is not silently overwritten. An ordinary toggle uses one
OS authorization; first installation or a managed helper update may need another.

## Verification

- `python3 -B -m unittest discover -s tests -p test_usb_wake.py -v`: 32 passed. Covers nearest-device input ownership, receiver/radio visibility, human-readable current versus saved policy, explicit off versus undo, shared hubs, legacy migration, stale identity and hub topology, replaced-device policy identity, forbidden paths, edited/symlink rules, authorization cancellation, managed helper updates and receipt trust checks, rollback failure and interrupted migration/undo recovery.
- `python3 -B -m unittest discover -s tests -p test_staging.py -v`: 1 passed; the staged native helper matches the source bytes and executable mode.
- `python3 -B -m unittest discover -s tests -p test_deps_script.py -v`: 14 passed, including distribution-specific pkexec and isolated system-Python checks.
- `python3 -m py_compile src/button_buddy/usb.py src/button_buddy/wake.py src/button_buddy/wake_helper.py`: passed.
- `git diff --check`: passed.

Tests use synthetic sysfs and root-owned-file fixtures. Real administrator dialogs,
USB reconnect/reboot persistence, suspend wake, TV picture and HDMI audio have not
been physically tested for this change.
