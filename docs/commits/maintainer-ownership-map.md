# Maintainer ownership map

## Problem

The architecture map predated controller triggers, saved-login recovery and the companion interface. Maintainers had no clear owner for shared instructions, and the release page led with historical milestones instead of the next candidate's acceptance criteria.

## Decision

Document the event-to-action owners and the shared systemd, managed-unit and saved-intent contracts. Link the architecture from development and assign canonical documentation responsibilities. Lead release guidance with current acceptance and validation, while retaining all earlier milestone rows in a labeled historical section and keeping rollback instructions installed. Mark original session notes as historical evidence.

## Affected paths

docs/architecture/README.md, docs/development/README.md, docs/releases.md and docs/session-notes.md.

## Constraints

Keep docs/commits and docs/history immutable. Preserve historical observations, rollback guidance, compatibility aliases and package paths. Use the existing documentation structure rather than adding a framework. The root integration supplies shared backend helpers and stages architecture documentation. This is internal/documentation maintenance without a release or new user-facing feature.

## Verification

Compared event boundaries with session.py, reconnect.py, display.py, quicksetup.py and startup.py, and checked the backend worktree's systemd.unit_state, reconnect.inspect_unit/managed_receiver and startup.read_profile/track_change contracts. python3 -B -m unittest discover -s tests -p test_documentation.py passed two tests. A local Python/Pandoc scan checked 244 active Markdown local links, images and heading fragments without failures. git diff --check passed. Physical release validation remains pending and the guide now requires the exact candidate commit.
