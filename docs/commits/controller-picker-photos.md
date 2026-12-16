# Controller picker photos

## Problem

Twelve models used the same generic icon in setup and saved profiles.
Players had to identify similar controllers by name, and generated setup
guides lacked a photo for those models.

## Decision

Bundle one manufacturer thumbnail for each Nintendo, Xbox and PlayStation
model. Derive the local photo path from the stable model ID in `_model`.
Keep the existing finish override for the Rare edition. Link the alternate
NES, Famicom, Mega Drive and white Xbox One references in the photo guide.

## Affected paths

- `assets/controllers/` holds RGB PNGs, source records and the photo guide.
  `docs/controllers/README.md` links to the comparisons.
- `src/button_buddy/controller_catalog.py` supplies images to setup,
  saved profiles, the browser service and generated controller guides.
- The catalog, browser API, web service and guide tests under `tests/`
  check local paths, manufacturer hosts, file integrity and fallback behavior.
  `web/e2e/` checks that the SNES photo loads in the picker.

## Constraints

Keep model IDs, bindings, connection guidance and verification evidence
unchanged. Unknown controllers retain the generic icon. The app requires
no image downloads. Original photos and marks retain their own rights.

## Verification

- 132 focused Python tests passed, including photo integrity, API, generated
  guides, static assets, native staging, home upgrades and documentation.
  `python3 tools/hardware_docs.py check` passed.
- Reviewed the 12 thumbnails alongside existing photos. A DOM smoke test
  exercised the shipped app at 200% with all 41 model images, each new
  selection, NSO search and the unknown fallback. All three browser unit
  test files passed with the available local compiler.
- A wider run passed 209 of 211 tests. The same two tests failed on the
  base checkout because local sockets and the desktop runtime directory
  are restricted. The home recovery case passed with a private runtime
  directory. The pinned npm build and Playwright need CI. No physical
  controller, wake behavior or TV was tested.
