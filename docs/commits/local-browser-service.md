# Local browser service

## Problem

The browser needs a local transport that remains alive when a page disconnects.
A plain HTTP wrapper around native handlers would expose global stdout
redirection, permit competing mutations, lose request identity after a port
change and risk repeating an action whose reply was lost.

## Decision

Add a loopback-only Waitress service with private runtime discovery, strict
Host/Origin checks, launch-token exchange, HttpOnly cookies plus a separate
origin-bound proof, local-only content policy and an explicit static allowlist.
Serialize mutations in one bounded queue, persist their admission before HTTP
acceptance and invoke the validated API in isolated processes. The existing
ledger remains authoritative over terminal transport caches. Preserve action
lifetime across tab closure and allow status/discovery/acknowledgment after an
update while requiring a relaunch before new work.

Bound read and ordinary mutation execution, output, queue size and connections.
Keep administrator-prompt transactions under the existing helper lifetime.
Terminate owned descendants when a timed-out API parent has already exited;
service shutdown can still interrupt work and must report uncertainty.

## Affected paths

- `src/button_buddy/web_service.py`: runtime files, authentication, WSGI app,
  verified HTTP server, action worker, subprocess supervision and shutdown.
- `tests/test_web_service.py`: wire HTTP, trust-boundary, queue, process,
  restart, receipt and runtime regressions.
- `docs/development/browser-service.md`: ownership, transport and recovery
  contract, bounds and hardware validation limits.

## Constraints

Only the normal desktop user can start the service. No public binding, CORS,
arbitrary command/path route, browser password collection or root service.
Bootstrap tokens never enter server logs or persistent browser storage.
Admission stores no replayable jobs. Reused IDs cannot start an admitted job
again; acknowledgement cannot hide queued/running work or delete receipts.
Keep existing CLI/companion action semantics, installed paths and privileged
helper scope. Native fallback, frontend and launcher wiring land separately.

## Verification

- `python3 -B -m unittest discover -s tests -p 'test_web*.py' -v`: 28 passed.
- Actual loopback HTTP checked authentication, exact Origin, local bind and
  oversized-body rejection through the bundled Waitress parser.
- Actual child processes checked interruption after an effect, receipt recovery
  without replay, orphan-descendant cleanup, bounded output/time and explicit
  shutdown of an approval wait. No controller or display action was issued.
- Signal-driven shutdown closes admission before HTTP response draining;
  new actions are refused during that interval.
- `python3 -B -m unittest discover -s tests -p test_documentation.py -v`:
  2 passed before the frontend guide integration.
- Browser flows and booted systemd lifecycle remain integration gates for the
  complete feature. No physical wake, TV/audio, polkit or couch acceptance is
  inferred from these automated checks.
