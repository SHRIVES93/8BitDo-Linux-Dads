# Optional decky prerequisites

## Problem

The desktop prerequisite checker did not identify Decky Loader or the
Button Buddy plugin. Players had to leave setup to discover whether the
optional Big Picture interface was installed or needed attention.

## Decision

Add a read-only optional report shared by Dependencies, Troubleshoot,
doctor and an explicit deps --with-decky CLI option. Check system and
legacy user service state, supported custom paths and plugin metadata and
payloads. Distinguish missing, unhealthy and unverifiable installations.
Keep the package plan independent, including after an optional recheck.
Link upstream Loader recovery and the project's plugin setup guide.

## Affected paths

src/button_buddy/decky.py provides the bounded detector and descriptions.
dependencies.py, doctor.py and gui/dependency_panel.py expose the optional
report; gui/__init__.py and gui/user_guide.py present diagnostics and help.
api.py skips self-detection for an already-running Decky client.
Focused detector, CLI, doctor, API and GUI tests cover these boundaries.
The dependency, Decky and diagnostics guides and unreleased changelog
describe the new workflow.

## Constraints

No installation, service restart, elevation, network request, plugin
execution or configuration write occurs during a check. Missing Decky
must not change package readiness or exit status. Use unknown for
inaccessible or ambiguous evidence, redact private paths and metadata,
and do not confuse service/file evidence with working Steam integration.
Keep the current version and plugin API. This source preview does not
publish a release; its companion feature card is a separate commit.

## Verification

python3 -B -m unittest tests.test_decky tests.test_decky_integration
tests.test_doctor tests.test_api -q: 64 tests passed.

python3 -B -m unittest discover -s tests -q: 253 tests completed,
234 passed and 19 display-dependent tests skipped. Local Xvfb GUI runs
could not connect because the workspace restricts display sockets;
the required Linux source CI job runs the full GUI suite with Xvfb.

python3 -B -m unittest discover -s packaging/decky -p 'test_*.py' -q:
four package integrity tests passed. bash packaging/build.sh source
built the source archive. git diff --check passed. Independent code
review found no blocking issues. A live Steam/Decky session and physical
controller navigation remain untested.
