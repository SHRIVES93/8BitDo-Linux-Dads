# Browser launch installation

## Problem

The new browser interface needs a durable normal-user process rather than a
process tied to a tab or an AppImage mount. The existing shortcut and dependency
plan still assumed Python Tk, and native/home staging did not carry web assets.
Replacing a live app during an accepted operation could lose its result or run
newly installed code in an old service session.

## Decision

Keep the installed aliases and desktop Exec text stable while routing gui to
the local browser launcher. Preserve the native interface through gui --native.
Start a transient systemd user service on demand with isolated Python and an
explicit environment allowlist. Authenticate health and idle-only shutdown using
private runtime metadata; reuse matching build/root/session identity, restart an
idle stale build, and preserve active or queued work. The browser opener receives
the fragment credential without printing it. Add web-api, web-service and
web-stop commands alongside the existing commands.

Copy the committed browser bundle, third-party notices and verified HTTP wheel
in native and home installs. Source/AppImage exports retain the committed assets.
Make xdg-utils the gui dependency and keep Tk in an explicit native-gui group.
Use the home installer's existing lock and six-target version 1 journal: the
browser files are part of the app tree, the desktop launcher is always staged,
and busy browser work refuses update/removal before any replacement. Document
the normal-user graceful stop before native package maintenance.

Provide a separate real-user-manager integration script. It uses an actual
staged app and real HTTP under a unique transient unit with private settings.
A real settings transaction temporarily blocks one harmless fixture setting
change so the check can observe busy preservation and durable result recovery.

## Affected paths

src/button_buddy/browser_launch.py, cli.py, dependency selection and the
companion API's desktop availability/opening functions; Makefile, native recipes,
packaging/home.py, packaging/install-web.py and the AppImage builder; launcher,
dependency, recovery, staging, source/native lifecycle and user-service checks;
installation, dependency, packaging and AppImage documentation.

## Constraints

Land after the browser API, service transport and compiled frontend commits.
Retain Python 3.9, strict normal-user/desktop checks, aliases, settings, profile
tracking and existing resume/reconnect service names. Add no autostart browser
unit, new installer journal format, runtime package resolution, arbitrary shell
command or controller action. Never force-stop work to update or remove the app.
Home recovery and native package-manager lifecycle remain distinct checks.
The native fallback stays available pending physical browser acceptance.

## Verification

python3 -B -m unittest discover -s tests -q passed 674 tests with 58
display-dependent skips in this environment. The targeted 98-test run passed
launcher/session identity, authenticated loopback control, shutdown races,
dependency selection, source export, all home recovery cases and companion
API regressions. Native staging and AppImage dispatch passed four tests using
the actual built browser bundle, including isolated import of the installed
verified Waitress wheel. After requiring frontend license notices, the 36
recovery/staging/documentation checks passed again.

The new user-service smoke script compiles, but cannot run on this executor:
systemctl --user cannot connect to its user bus. It must run as a required CI
check on a booted host with a real user manager. No real browser window, desktop
authorization, controller, TV, audio, suspend or reboot result is claimed.
Modified shell scripts pass bash -n; git diff --check passes.
