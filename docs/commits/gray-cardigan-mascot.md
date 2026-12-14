# Gray cardigan mascot

## Problem

The maintainer wants the penguin to feel like an approachable, cozy,
hardworking dad. The shared app and project artwork needs a consistent gray
cardigan, and future illustrations need a current clothing reference.

## Decision

Dress the existing mascot in an open heather-gray cardigan with small dark
buttons along one edge, practical pockets, relaxed sleeves and ribbed trim.
Leave it fully unbuttoned, with separate front panels so the existing
checkered pixel heart stays clear. Update the
four canonical images in place so their existing consumers inherit the
same appearance. Preserve his familiar face, glasses, socks, lime clogs,
controller, pixel heart and neon palette.

Update alt text and the current brand guidance. The retained release
template still supplies layout; the current mascot supplies clothing for
future eligible artwork.

## Affected paths

- `assets/8bitdo-linux-icon.png`, `assets/8bitdo-linux-banner.png` and
  `assets/8bitdo-linux-social.png`: app, documentation and Decky preview art.
- `assets/mascot/dad.png`: all eight desktop app poses.
- `assets/branding/README.md` and `assets/mascot/README.md`: appearance,
  asset dimensions and stable sprite order.
- `README.md`: accessible descriptions of the changed artwork.
- `docs/development/release-infographics.md`: current mascot references
  and cardigan instructions for future eligible illustrations.

## Constraints

- Keep filenames and RGB PNG encoding compatible with existing consumers.
- Keep icon 500 x 500, banner 2172 x 724, social 1280 x 640 and sprite sheet
  1774 x 887; preserve the sheet's four-column, two-row geometry and order:
  setup, settings, inspect, sleep, coffee, ready, family, play.
- Preserve the children's appearance, action props, recognizable poses and
  full checkered heart logo. Keep the cardigan fully unbuttoned in all poses.
- Leave historical release art, the retained template and instructional
  graphics intact. This requested mascot update creates no infographic,
  release, version change or runtime behavior change.

## Verification

- Visually reviewed the four replacement images, fully open cardigan,
  unobstructed checkered hearts, character traits, social title and eight
  ordered poses.
- Decoded and verified all four PNGs, checking their exact original
  dimensions and RGB encoding.
- `python3 -B -m unittest tests.test_documentation tests.test_staging
  tests.test_appimage`: passed all 6 tests.
- `git diff --check`: passed.
- No physical controller or TV behavior changed; hardware was not retested.
