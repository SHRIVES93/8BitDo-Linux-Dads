# Shared systemd observations

## Problem

Doctor discarded systemctl output for nonzero missing-unit exits while setup
and Decky parsed it correctly. Companion status also queried both user
services twice, allowing its diagnostics and controls to describe different
observations of the same request.

## Decision

Share a bounded raw systemd property query, retaining scope and requested
properties and distinguishing missing units from an unavailable manager.
Keep each consumer's policy and public response format. Collect the two
Button Buddy user services once per API status request and reuse those facts
in its diagnostic report and control state.

## Affected paths

src/button_buddy/systemd.py owns the raw probe. session.py preserves its
existing user-service wrapper; doctor.py, decky.py and api.py reuse the
observations. tests/test_systemd.py covers the query boundary, and doctor,
Decky and API tests cover consumer compatibility and request-level reuse.

## Constraints

Checks remain local, read-only and bounded, with no retained cache. Preserve
system versus user service scope, custom Decky properties, diagnostic
redaction, the companion JSON schema and session.unit_state's empty-dict
failure result. This internal consolidation and bug fix adds no new feature
or release announcement.

## Verification

python3 -B -m unittest tests.test_systemd tests.test_doctor tests.test_decky
tests.test_api tests.test_quicksetup tests.test_startup -q: 94 tests passed.
Regression coverage includes nonzero missing-unit exits, inaccessible
managers, property filtering, separate scopes and no repeated user-service
queries within a companion status request. git diff --check passed. Live
systemd, Steam/Decky, controller and display behavior was not exercised.
