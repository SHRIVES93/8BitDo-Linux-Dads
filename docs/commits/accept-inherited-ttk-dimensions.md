# Accept inherited ttk dimensions

## Problem

The first real-Tk CI run for PR #32 failed during zoom registration before
the display assertions could run. The runner's ttk widgets expose inherited
`wraplength` as an empty value, which cannot be passed to `winfo_pixels` as
a distance. A second failure came from `ttk.Scrollbar`: its Python class
inherits `tk.Scrollbar`, but it has no widget `width` option because ttk
controls that dimension through the style.

## Decision

Parse optional widget distances through the existing Tcl-list conversion
and only register nonempty results. Preserve inherited blank defaults,
explicit zero dimensions and positive wrap lengths without a broad exception
handler. Apply the same representation handling to text-tag distances and
frame/canvas sizes. Read a scrollbar widget width only when the widget lists
that option; ttk scrollbar sizing continues through its shared style.

Add focused registration regressions using a real headless Tcl interpreter
for option-list parsing and widget specifications that reject unsupported
`cget` keys. This exercises the two CI causes even on hosts without X.

## Affected paths

- `src/button_buddy/gui/zoom.py`: `DesktopZoom.collect` optional dimensions
  and classic scrollbar width detection.
- `tests/test_desktop_zoom.py`: blank/empty-list/zero/positive wrap lengths
  and the distinct classic versus ttk scrollbar option surfaces.

## Constraints

Do not change theme inheritance, configured text wrapping, form state or
style-based ttk scrollbar scaling. Do not suppress unrelated Tcl errors.
Tests must not read or modify USB, service, package or user settings.

## Verification

- Original failure evidence: PR #32 head
  `9c85269d75f5a3b0d932c1ec3868945bd39438ad`, Linux workflow run
  `49213599194`, source job `151398773595`; `bad screen distance ""` and
  `unknown option "-width"` during widget registration.
- `python3 -B -m unittest tests.test_desktop_zoom -v`: 13 tests collected;
  both new regressions and the DPI arithmetic test passed. Ten real-Tk
  tests skipped because the local environment has no display.
- `python3 -m py_compile src/button_buddy/gui/zoom.py tests/test_desktop_zoom.py`:
  passed.
- `git diff --check`: passed.
- Real-Tk CI must rerun to provide the geometry and screenshot evidence;
  this headless result does not establish rendering or hardware behavior.
