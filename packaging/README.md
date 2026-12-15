<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Build PudgyPad packages

Build the source archive once from the commit you plan to release. The script reads the three-part version from `VERSION` and exports committed files from Git. Uncommitted edits stay outside the archive.

The builder adds a deterministic `BUILD_COMMIT` file containing that exact
40-character source SHA. It matches the source tar's Git PAX identity and is
installed beside `VERSION` in native packages. The Setup AppImage carries the
same marker in its payload. Leave this file out of Git. A missing marker means
the installed source revision is unknown.

```sh
bash packaging/build.sh source
```

Copy `dist/8bitdo-linux-X.Y.Z.tar.gz` to the same path on each builder. Use the same version of the checkout on each host. You can also pass the archive path as the second argument to a package command. The builders unpack that archive and use the recipes it contains. All the builds stage files with `make install DESTDIR=… PREFIX=/usr` and leave the resulting packages in `dist/`.

| Builder | Required tools and packages | Command | Output |
| --- | --- | --- | --- |
| Arch or CachyOS | `base-devel python glib2 systemd xdg-utils bluez bluez-utils kmod`, unprivileged account | `bash packaging/build.sh arch` | `.pkg.tar.zst` and AUR metadata archive |
| Debian or Ubuntu | `dpkg-dev make tar gzip coreutils` | `bash packaging/build.sh deb` | `_all.deb` |
| Fedora | `rpm-build make python3 tar gzip coreutils` | `bash packaging/build.sh rpm` | `.noarch.rpm` and `.src.rpm` |

Use a clean `dist/` per version to keep release checksums scoped to a single build. The desktop packages declare Python, xdg-utils, GLib, systemd, BlueZ and USB utilities as dependencies. Plasma and Steam are optional. For a command-line home install use `./install.sh --minimal`. See [dependency setup](../docs/dependencies.md).

## Offline browser runtime

The application shortcut and `pudgypad gui` open the app in the desktop’s
default browser. Distro packages, home installs, source archives and the
Setup AppImage use the same committed `web/dist` tree and bundled artwork.
End users need no Node.js, npm or pip.

The HTTP server uses the unmodified Waitress wheel in `vendor/python` with its
license and the SHA-256 pin in `requirements-web.txt`. Staging and runtime verify
that pin. The [dependency maintenance instructions](../vendor/python/README.md)
explain how to review and refresh the pin, wheel and license together. Package
installation never resolves a newer Python package or downloads executable
frontend code.

Maintainers changing the interface run `npm ci && npm run build` in `web` and
commit the generated bundle with the source change. The browser CI check verifies
that a clean rebuild matches the committed output. Do not build a different UI
silently during distro packaging.

The package workflow runs `tests/dependencies-smoke.sh` in disposable Arch, Debian, Ubuntu and Fedora containers. It retrieves packages from configured repositories, checks the CLI and desktop report, then installs and reinstalls as a regular user with a simulated systemd user manager. Keep this test inside the disposable containers. It requires root to install packages and create a temporary user.

The same jobs run `tests/native-package-smoke.sh` with the built package and
a pinned baseline. The downloader requires the size and SHA-256 in
`tests/native-baseline.json`. A missing or changed baseline fails the check.
Pin the exact artifact when refreshing this fixture.

The test runs apt/dpkg, dnf/rpm or pacman through install, upgrade, reinstall
and removal. It launches the installed CLI in a clean user environment and
verifies file ownership, source SHA and preservation of settings and a personal
script. Debian and Ubuntu use versioned images. Fedora and Arch use moving
images. These jobs provide package coverage only. They omit user service
activation, login, reboot, suspend, display and audio recovery, downgrades
and physical hardware tests.

### Real user service check

On a booted Linux host with a running systemd user manager, run
`python3 -B tests/user-service-smoke.py` as an ordinary user. CI may start the
runner's manager with `sudo loginctl enable-linger "$USER"` and
`sudo systemctl start "user@$(id -u).service"`, then export
`XDG_RUNTIME_DIR=/run/user/$(id -u)` and
`DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus` before running the check.
These are CI host setup commands, not application installation requirements.

The test stages the actual installed app into a private directory, starts it in
a uniquely named transient unit with isolated home/config/state/runtime paths,
and uses real loopback HTTP with the bundled Waitress server. Its private runtime
links only the actual user's systemd control socket so manager commands reach the
real manager without sharing PudgyPad's runtime metadata. It verifies unit
PID ownership, authenticated health, bundled page delivery, survival after an
HTTP client disconnects, reuse, busy-operation preservation, an idle build
restart, durable result discovery and acknowledgement across that restart, and
graceful shutdown. Acknowledgement must retain the saved result.
The controlled operation changes only RESUME_DELAY in the temporary settings;
a real settings lock holds it long enough to test busy behavior. Cleanup can
stop only the uniquely named fixture unit. No production test hook, fake action
backend or graphical-session guard bypass is added.

This check does not open a browser window or demonstrate a real desktop login,
polkit approval, reboot, suspend, a hardware action, TV recovery or audio. It
fails if the actual user manager is unavailable instead of simulating one.

## Activate after installing

The launcher starts `button-buddy-web.service` on demand as a transient
systemd user unit. It requires no login enablement or installer journal entry.
A matching build and desktop environment can reuse a running service.
Closing the tab leaves accepted work running. A build or environment change
requires an idle restart. Authentication tokens stay in the private runtime
directory and must never appear in journals or terminal examples.

The home installer checks for idle shutdown before replacing files. It uses
an installation lock and a version 1 recovery journal. The launcher refuses
to start during an unfinished transaction. Use one installation method per
machine because a home unit overrides a packaged unit. Follow the
[service and removal guide](../docs/getting-started/install.md#service-and-removal)
for idle shutdown and login repair before removing packages.

The [TV shortcut](../docs/display.md#map-a-controller-shortcut) works without the
resume listener. Distro packages install the unit and leave activation to each
desktop user. [Check for duplicate Steam requests](../docs/display.md#keep-an-existing-big-picture-hook)
before enabling it with `pudgypad enable`.

## Prepare an AUR submission

The Arch job emits `8bitdo-linux-X.Y.Z-aur.tar.gz`. On Arch, `bash packaging/build.sh aur` can regenerate that metadata alone from the same release archive. It computes the SHA-256 digest of the archive and uses `makepkg --printsrcinfo` to produce metadata from the rendered recipe.

1. Upload the exact `8bitdo-linux-X.Y.Z.tar.gz` to the GitHub release tagged `vX.Y.Z`. A GitHub-generated source snapshot can have a different directory name or checksum.
2. Extract the AUR metadata archive into a separate directory. Review `PKGBUILD` and `.SRCINFO`. If you maintain the AUR package, update the maintainer line with your contact and regenerate `.SRCINFO` after any recipe changes.
3. From a clean directory containing just those two files, use `makepkg --verifysource` to confirm the published tarball matches the pin. Build the package in a clean Arch environment before submission.
4. Follow the [AUR submission guidelines](https://wiki.archlinux.org/title/AUR_submission_guidelines). Publish only the recipe and `.SRCINFO` to the AUR package repository. Keep the source archive and binary packages on the release.

## Distribution repositories

These builds produce downloadable packages. An AUR listing, a Debian or Ubuntu archive submission, and a Fedora COPR project each require a maintainer to publish through that channel. For openSUSE, use the Fedora spec as a starting point for a native [Open Build Service](https://openbuildservice.org/) project. Check the target’s xdg-utils, GLib and KDE dependency names, RPM macros and service policy there before advertising openSUSE support.

## Build the Decky plugin

The optional plugin uses Node.js 24, npm and Python 3.9 or newer to build. From the repository root:

```sh
bash packaging/decky/build.sh
python3 -B -m unittest discover -s packaging/decky -p 'test_*.py' -v
python3 -B packaging/decky/package.py --verify dist/button-buddy-decky-0.1.0.zip
```

The build uses `plugins/decky/package-lock.json`, runs frontend tests and
the TypeScript build, then creates the ZIP and a SHA-256 file. The filename
uses the version from `plugins/decky/package.json`. Run packaging from a
clean reviewed commit. The separately installed host must support
[companion API 1](../docs/development/companion-api.md). Build both components
from the same revision.

The archive contains one `ButtonBuddy/` directory with `plugin.json`, `package.json`, `main.py`, `LICENSE`, `dist/index.js` and `bridge.py` when present. The explicit file list excludes source maps, tests, caches, credentials and `node_modules`. Fixed entry ordering, timestamps and permissions make repeated packaging of the same built bytes reproducible. The verifier checks the layout, metadata, ZIP integrity and checksum.

The reusable Decky workflow tests and builds the ZIP and uploads **decky-plugin**. The Linux packages workflow runs it alongside the host **source** tests so each can report failures independently. An explicit Python 3.9/3.15 matrix also runs the host and Decky packaging tests. The required **bundle** job waits for the native packages, browser checks, Decky and both Python versions, runs even when a dependency fails or is skipped, and explicitly requires every result to be successful. The final **linux-release** artifact includes the plugin ZIP and its checksum.

The ZIP is suitable for manual installation through Decky. Plugin Store submission is a separate review process; see [Decky's template and distribution guidance](https://github.com/SteamDeckHomebrew/decky-plugin-template#distribution). Follow the [Decky guide](../docs/decky.md) for installation and hardware validation.
