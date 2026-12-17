# Keep Pudgy on Home at 200%

## Problem

Home hid Pudgy at the default 200% interface size, even on a 4K display.
The sidebar also changes width as the window resizes.

## Decision

Use the available width of the Home content to place the existing portrait.
On wide screens, keep the full illustration with its caption below Pudgy’s
feet. At intermediate widths, let the description and setup button use the
space under both columns. On small screens, put Pudgy beside “Good to be
home” so the heading gets the full row.

## Affected paths

- `web/src/styles.css` and the rebuilt `web/dist/assets/app.css` adjust
  the Home grid, portrait and caption at 200%.
- `web/e2e/app.spec.ts` checks that the sprite decodes, the visible frame
  fits in the viewport and the page fits horizontally at four sizes.

## Constraints

Preserve the sprite crop, existing zoom settings, other pages and setup
actions. The full image contains multiple poses, so measure the frame.

## Verification

In `web/`, offline `npm ci`, `npm run check`, `npm test` and two matching
`npm run build` runs passed. The portrait visibility check failed on the
original CSS. Four focused Playwright cases passed in Firefox with the
built files served through route interception because the local preview
port was unavailable. They covered Home, zoom, keyboard and gamepad input.

A Firefox layout sweep from 320 to 3840 pixels found no overlap between
the portrait and the heading or setup button, and no increase in page
width. The existing tool cards at 320–360 pixels and top bar at 701–702
pixels still extended past the window in the sampled sizes. Chromium
could not start locally. No physical TV or controller was tested.
