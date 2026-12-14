# Visual controller catalog

## Problem

Linux device names and similar controller names make first-run setup difficult
for someone who recognizes their controller by appearance. The Ultimate 3-mode
Rare edition, standard Ultimate 3-mode and Pro 3 must not be conflated, and a
picture must not imply that every device or wake behavior has been tested.

## Decision

Add a local catalog of 30 model records with real 8BitDo product thumbnails,
searchable names and aliases, short connection notes and an unidentified-model
fallback. Ship static 220 × 165 PNGs so the picker is usable without networking
or a runtime image-processing dependency. Preserve provenance, selected GIF
frame numbers and original/output hashes. Give the maintainer's exact Rare
model its recorded-hardware label; all other entries remain untested here.

## Affected paths

- `src/button_buddy/controller_catalog.py`: copied model lookups and local search.
- `assets/controllers/`: manufacturer photo thumbnails, attribution and manifest.
- `tests/test_controller_catalog.py`: search, identity separation, fallback,
  connection distinctions, source integrity and distribution size checks.

## Constraints

Model records contain no USB IDs, Bluetooth addresses or wake actions. Actual
device discovery remains a separate step. The photos are identification aids,
not an exhaustive sales inventory or a compatibility promise. Keep product
image rights separate from the original code's MIT license. The Zero 2 USB
port is not a gameplay connection; the 64 2.4G receiver is console-specific.
Do not generate a feature infographic for this development preview.

## Verification

`python3 -m unittest tests.test_controller_catalog -v` passed all 8 tests.
Reviewed an image contact sheet for all 30 models and the candidate GIF frames
for similar product variants. Every shipped image's PNG header, dimensions,
file name, digest and official source URL are checked by the offline tests.
The thumbnails total 830,777 bytes. Product pages and FAQs were checked on
December 14, 2026; no physical controller, Linux input, Steam order or hardware
wake behavior was tested by this catalog change.
