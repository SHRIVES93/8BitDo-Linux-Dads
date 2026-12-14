# Preserve table identities and status

## Problem

Visual review of the passing `2c906b0` capture found clipped cell values at
400%: a Bluetooth address lost its final character and Home's `Not supported`
status touched the next column. Heading measurements were correct, but
Treeview could shrink stretched columns below their scaled original widths
because only headings and the original small minimum were protected. Some
connection/status values also need more room than their original baseline.

## Decision

Keep each column's original scaled width as a minimum, and protect the
larger of its heading or current non-name cell values using the appropriate
rendered font plus an 18-pixel margin at 100% (scaled with zoom). All three
tables use `name` for their arbitrary device-name column; those names keep
their baseline width and remain manually widenable. Fixed identities,
connection types, drivers and status/preference values remain complete.

Put the policy in the existing zoom registry's shared `fit_columns` method.
Run it when zoom is applied and after the existing Home, USB and Bluetooth
inventory completion callbacks populate rows, so late inventory and
refreshes at an unchanged zoom receive the same protection. Refresh sizing
preserves already-widened columns; zoom resets from retained original
baselines and measured current data, avoiding cumulative scaling.

The tradeoff is more horizontal scrolling in narrow windows instead of
clipping a fixed identity or status inside its column. Long arbitrary names
remain bounded until users widen the column. The passing viewport/focus
implementation is unchanged.

## Affected paths

- `src/button_buddy/gui/zoom.py`: shared heading/body measurement and
  protected baseline minimums.
- `src/button_buddy/gui/devices.py`: fit USB and Bluetooth columns after
  successful inventory callbacks populate their rows.
- `src/button_buddy/gui/quick_setup.py`: fit Home columns after its combined
  USB/Bluetooth inventory callback.
- `tests/test_desktop_zoom.py`: real late-inventory cell-bound regression.
- `tests/test_devices_gui.py`: supply the zoom collaborator in the existing
  callback fixture.

## Constraints

Preserve original dimension baselines, selection, row values and manually
widened names on inventory refresh. Do not change control actions, USB
settings, controller matching, viewport layout, focus behavior or the zoom
font sizes. Tests inject inventory results and never execute their hardware
or service work callbacks. This routine preview correction needs no new
artwork under the repository's selective infographic policy.

## Verification

- `python3 -B -m unittest tests.test_desktop_zoom tests.test_devices_gui tests.test_guided_devices_gui -v`:
  46 tests collected; 33 headless tests passed and 13 real-Tk tests skipped
  locally because no display is available. Existing discovery and failure
  callbacks continue to pass with the new sizing collaborator.
- `python3 -m py_compile src/button_buddy/gui/zoom.py src/button_buddy/gui/devices.py src/button_buddy/gui/quick_setup.py tests/test_desktop_zoom.py tests/test_devices_gui.py`:
  passed.
- `git diff --check`: passed.
- `python3 -B -m unittest discover -s tests`: 416 tests in 12.000 seconds;
  380 passed and 36 display-dependent tests skipped locally.
- The new real-Tk regression invokes all three production inventory
  completion paths after mapping at 100%, computed TV mode, 200%, 400% and
  100% again. It measures actual cell bounding boxes against body-font text
  plus the scaled margin for a deep USB port, hexadecimal USB ID, Bluetooth
  address, connection type and status/preference values. It also checks
  repeated fitting, restored minimums, selection and a widened name column.
- Linux/Xvfb CI and refreshed table screenshots must verify the new actual
  rendering. No physical-controller wake outcome is claimed by these tests.
