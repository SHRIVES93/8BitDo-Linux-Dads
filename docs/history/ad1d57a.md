# feat: introduce Button Buddy ’95

Give the app a consistent identity while preserving installed command and service names. This commit also handles older launcher upgrades.

## Source

Reconstructed summary of `ad1d57ad9ef34d9f9f5237627eae35b9bb80bb32`. Intent is inferred. Original subject follows.

feat: introduce Button Buddy ’95 by 8BitDo Linux Dads

## Affected paths

```text
CONTRIBUTING.md
README.md
VERSION
assets/8bitdo-linux-banner.png
assets/8bitdo-linux-icon.png
assets/8bitdo-linux-social.png
bin/8bitdo-linux
bitdo/__init__.py
bitdo/cli.py
bitdo/gui.py
bitdo/shortcut.py
desktop/8bitdo-linux.desktop
docs/controllers.md
docs/display.md
docs/hardware-notes.md
docs/publishing.md
docs/releases.md
docs/session-notes.md
docs/usb.md
docs/wake.md
install.sh
packaging/README.md
packaging/arch/PKGBUILD.in
packaging/debian/control.in
packaging/rpm/8bitdo-linux.spec.in
systemd/user/resume-display.service.in
tests/test_gui.py
tests/test_shortcut.py
```

## Verification

Inspect with `git show ad1d57ad9ef34d9f9f5237627eae35b9bb80bb32`. Historical tests were not rerun.
