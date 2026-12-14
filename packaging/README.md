<p align="center">
  <a href="../README.md"><img src="../assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Build Button Buddy ’95 packages

Build the source archive once from the commit you plan to release. The script reads the three-part version from `VERSION` and exports committed files from Git. Uncommitted edits stay outside the archive.

The builder adds a deterministic `BUILD_COMMIT` file containing that exact
40-character source SHA. It matches the source tar's Git PAX identity and is
installed beside `VERSION` in native packages. The Setup AppImage carries the
same marker in its payload. Do not commit or edit this generated file; archives
and installations that predate it have an unknown installed source identity.

```sh
bash packaging/build.sh source
```

Copy `dist/8bitdo-linux-X.Y.Z.tar.gz` to the same path on each builder. Use the same version of the checkout on each host. You can also pass the archive path as the second argument to a package command. The builders unpack that archive and use the recipes it contains. All the builds stage files with `make install DESTDIR=… PREFIX=/usr` and leave the resulting packages in `dist/`.

| Builder | Required tools and packages | Command | Output |
| --- | --- | --- | --- |
| Arch or CachyOS | `base-devel python glib2 systemd xdg-utils bluez bluez-utils kmod`, unprivileged account | `bash packaging/build.sh arch` | `.pkg.tar.zst` and AUR metadata archive |
| Debian or Ubuntu | `dpkg-dev make tar gzip coreutils` | `bash packaging/build.sh deb` | `_all.deb` |
| Fedora | `rpm-build make python3 tar gzip coreutils` | `bash packaging/build.sh rpm` | `.noarch.rpm` and `.src.rpm` |

Use a clean `dist/` per version to keep release checksums scoped to a single build. The desktop packages declare Python, xdg-utils, GLib, systemd, BlueZ and USB utilities as dependencies. Leave Plasma and Steam optional. Python Tk is optional for `button-buddy gui --native` during the browser migration. For a command-line home install use `./install.sh --minimal`. See [dependency setup](../docs/dependencies.md).

## Offline browser runtime

The normal application shortcut and `button-buddy gui` open the locally served
browser interface in the user's default HTTP browser. Install an intact release
and configure a desktop browser; Node.js, npm and pip are not needed to install
or run it. The compiled `web/dist` tree is committed alongside its frontend
sources. Native and home staging copy it verbatim, and source archives and the
Setup AppImage carry those same committed files and the existing artwork.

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

The same jobs also run `tests/native-package-smoke.sh` with the actual built
native artifact and a digest-pinned previous v0.30.1 preview package. This
separate test uses apt/dpkg, dnf/rpm or pacman to install the previous package,
upgrade to the candidate, reinstall and remove it. It launches the installed CLI
from a clean user environment, checks package ownership and the exact installed
source SHA, and checks that user settings and a personal script survive. The
baseline downloader verifies the size and SHA-256 recorded in
`tests/native-baseline.json` before exposing a package to the container; an
unavailable or changed baseline fails the gate. Review and pin a newer real
baseline when the supported upgrade path changes, without using a moving tag.

This native test neither starts a real user systemd manager nor fakes one. It
does not test enabled-listener activation, login, reboot, suspend, display/audio
recovery, package downgrade or hardware. Those still need the booted desktop
and physical acceptance checks. Debian/Ubuntu images use version tags, while
Fedora and Arch continue to track their existing moving images; this is useful
compatibility coverage, not a frozen long-term OS support matrix.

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
real manager without sharing Button Buddy's runtime metadata. It verifies unit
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

The browser app starts `button-buddy-web.service` as an on-demand transient
systemd user unit. It has no login enablement and adds no persistent installer
journal target. Closing a tab leaves accepted work running. Opening the shortcut
again reuses the service when its build and desktop environment still match.
An idle older instance shuts down gracefully before the installed version starts;
an active operation is allowed to finish first. Existing resume and reconnect
services keep their established names and settings.

Before updating or removing native packages, run `button-buddy web-stop` in the
desktop user's terminal. It refuses to stop a service with active or queued work.
The home installer performs the same idle-only check before replacing its files,
using its existing installation lock and version 1 recovery journal. Its launcher
also refuses to start across an unfinished installation transaction. After an
upgrade, reopen the shortcut to start the installed browser service. Authentication
tokens remain in the private runtime directory and are never printed in a journal
or terminal command example.

The [TV shortcut wizard](../docs/display.md#map-a-controller-shortcut) works without the listener. If you want automatic resume actions, each desktop user can enable the listener independently. The package manager installs the unit and leaves activation to the user.

```sh
button-buddy enable
```

Repeat the command after an upgrade to restart an enabled listener. If you already use a Steam sleep hook, [avoid duplicate requests](../docs/display.md#keep-an-existing-big-picture-hook) before enabling.

When switching from a home-directory install, run the original checkout’s `./uninstall.sh` first. Otherwise the user unit in the home directory can override the packaged unit. Before package removal, follow the [canonical removal steps](../docs/getting-started/install.md#service-and-removal), including turning off login repair before stopping managed services.

## Prepare an AUR submission

The Arch job emits `8bitdo-linux-X.Y.Z-aur.tar.gz`. On Arch, `bash packaging/build.sh aur` can regenerate that metadata alone from the same release archive. It computes the SHA-256 digest of the archive and uses `makepkg --printsrcinfo` to produce metadata from the rendered recipe.

1. Upload the exact `8bitdo-linux-X.Y.Z.tar.gz` to the GitHub release tagged `vX.Y.Z`. A GitHub-generated source snapshot can have a different directory name or checksum.
2. Extract the AUR metadata archive into a separate directory. Review `PKGBUILD` and `.SRCINFO`. If you maintain the AUR package, update the maintainer line with your contact and regenerate `.SRCINFO` after any recipe changes.
3. From a clean directory containing just those two files, use `makepkg --verifysource` to confirm the published tarball matches the pin. Build the package in a clean Arch environment before submission.
4. Follow the [AUR submission guidelines](https://wiki.archlinux.org/title/AUR_submission_guidelines). Publish only the recipe and `.SRCINFO` to the AUR package repository. Keep the source archive and binary packages on the release.

## Distribution repositories

These builds produce downloadable packages. An AUR listing, a Debian or Ubuntu archive submission, and a Fedora COPR project each require a maintainer to publish through that channel. For openSUSE, use the Fedora spec as a starting point for a native [Open Build Service](https://openbuildservice.org/) project. Check the target’s xdg-utils, optional Tk, GLib and KDE dependency names, RPM macros and service policy there before advertising openSUSE support.

## Build the Decky plugin

The optional plugin uses Node.js 24, npm and Python 3.9 or newer to build. From the repository root:

```sh
bash packaging/decky/build.sh
python3 -B -m unittest discover -s packaging/decky -p 'test_*.py' -v
python3 -B packaging/decky/package.py --verify dist/button-buddy-decky-0.1.0.zip
```

The build installs the exact JavaScript dependencies in `plugins/decky/package-lock.json`, runs frontend tests and the TypeScript build, then creates `dist/button-buddy-decky-0.1.0.zip` with a neighboring SHA-256 file. Its version comes from the plugin's `package.json`. Packaging uses the current working tree, so prepare releases from a clean reviewed commit. The host application is installed separately; this ZIP requires its version 1 command interface. The first public preview pairs **host 0.30.0 with plugin 0.1.0** from the v0.30.0 release. Host v0.29.0 packages lack that interface. Use both artifacts from the same revision when testing development builds.

The archive contains one `ButtonBuddy/` directory with `plugin.json`, `package.json`, `main.py`, `LICENSE`, `dist/index.js` and `bridge.py` when present. The explicit file list excludes source maps, tests, caches, credentials and `node_modules`. Fixed entry ordering, timestamps and permissions make repeated packaging of the same built bytes reproducible. The verifier checks the layout, metadata, ZIP integrity and checksum.

The reusable Decky workflow tests and builds the ZIP and uploads **decky-plugin**. The Linux packages workflow runs it alongside the host **source** tests so each can report failures independently. An explicit Python 3.9/3.15 matrix also runs the host and Decky packaging tests. The required **bundle** job waits for the native packages, Decky and both Python versions, runs even when a dependency fails or is skipped, and explicitly requires every result to be successful. The final **linux-release** artifact includes the plugin ZIP and its checksum. The other required build checks continue to run.

The ZIP is suitable for manual installation through Decky. Plugin Store submission is a separate review process; see [Decky's template and distribution guidance](https://github.com/SteamDeckHomebrew/decky-plugin-template#distribution). Follow the [preview guide](../docs/decky.md) for installation and hardware validation.
