# Local companion API

The installed `pudgypad api` command reads one
JSON request from standard input and writes one JSON response to standard
output. It exits after that request. There is no network listener, separate
configuration store, or persistent controller process attached to the API.

Run it as the normal desktop user. Requests are limited to 16 KiB. Protocol
version 1 is independent of the application and plugin release versions.

```json
{"api_version":1,"action":"status","parameters":{}}
```

Success has `{"api_version":1,"ok":true,"result":{...}}` and exit status 0.
Failure has `{"api_version":1,"ok":false,"error":{"code":"...","message":"..."}}`
and exit status 1. Human-readable progress goes to standard error. Do not
parse progress messages or retry mutations automatically after a timeout.

## Operations

| Action | Parameters | Result or effect |
| --- | --- | --- |
| `operation_status` | `id` | Read the durable result of an operation, or its running/unknown state; never repeat it. |
| `status` | `{}` | Application version, settings/revision, diagnostics, managed receiver, service state, login-repair status, warnings and available capabilities. |
| `settings` | `changes`, `revision` | Save a patch to `OPEN_STEAM_BIG_PICTURE`, `START_STEAM`, or `RESUME_DELAY`. Values are strings in the config format. |
| `refresh_display` | `confirm: true` | Run the two-second display power refresh with restoration safeguards. |
| `listener` | `enabled: boolean` | Enable or disable the installed resume listener and record that preference. |
| `receiver` | `enabled: true`, `id`, `trigger`, optional `port` | Enable the selected physical `2dc8:xxxx` receiver with `xbox` or `connect` behavior. |
| `receiver` | `enabled: false` | Disable the managed controller watcher. |
| `startup` | `operation`, `confirm: true` | `enable` snapshots the current setup; `restore` repairs it; `disable` opts out. |
| `open_desktop` | `{}` | Request the browser app through the user’s systemd manager. |

USB diagnostics and the managed receiver include their `port`. Pass it back
when enabling a receiver. Identical receivers can share a vendor/product ID.
If you omit the port, the backend needs a single connected match or an exact
saved connection. Ambiguous requests fail. The CLI rechecks the port inside
the settings transaction before changing the unit.

The API rejects unknown fields and unsupported actions. Additional privileged
setup, package installation and advanced HDMI mode changes belong in the browser
app. A UI must obtain confirmation before sending a confirmed action.

`status` diagnostics may include a `power_on` object with the local
[motherboard/BIOS shutdown-wake assessment](../power-on.md). Clients should
tolerate absent or additional diagnostic fields.
Its manufacturer evidence is separate from action capabilities, current BIOS
settings and any physical receiver test. A documented motherboard result must
not enable a shutdown action or mark the receiver as tested.

## Durable operation receipts

When `capabilities.operations` is true, a client can add a canonical UUID
`operation_id` to a mutation's parameters. Persist that ID **before** sending
and retain it if the connection closes. Reusing the ID with the same reviewed
request returns its stored result; reusing it with changed parameters fails.
`operation_status` takes `id` and returns `running`, `completed` (including the
original API envelope), `outcome_unknown`, or `not_found`. A completed error is
still a stored result, not permission to replay. Decky retains pending IDs in
browser storage when available and queries on reopening instead of resubmitting.
Each pending UUID has its own storage entry, so multiple panels cannot overwrite
each other's recovery pointers. A finishing request removes only its own entry.
Status and receipt queries can run while a mutation is in progress.
The Decky bridge serializes mutations only.
Clients check the requested UUID and receipt format before discarding a pointer,
and show the original saved error message when a completed operation failed.

The ledger commits a running receipt before effects begin. An interrupted
process or missing final result leaves the outcome unknown. The worker may
stop with its host, and external effects can occur before the ledger records
a result. Always inspect current state before retrying, even for requests
without operation IDs. See [storage and recovery limits](operation-records.md).

## Shared status contract

`protocol/status-v1.schema.json` is the source for the status fields consumed by
companions. Run `python3 tools/protocol_contract.py --write` after editing it;
the generated TypeScript type and runtime validator are checked for drift by CI.
The generator deliberately supports only the JSON Schema keywords used here and
rejects unknown keywords. The backend tests validate a real assembled status
against that schema. Python and TypeScript share synthetic status and recovery
fixtures for contract checks. Real hardware needs separate verification.

API 1 clients accept additional fields and optional capabilities. Treat a
missing capability as unavailable and reject unsupported major versions.
The installed core enforces strict request validation on mutations.

## Partial health and recovery

API 1 reports `health`, `capability_reasons` and explicit service `state` fields.
Clients ignore unknown additive fields. `active` only describes a process;
it never establishes that a display, controller wake or audio trial succeeded.
`unknown` means the manager could not be queried, `missing` means the unit is
absent, and `failed` remains distinct from an intentionally inactive service.

If settings cannot be parsed, status still returns diagnostics and services.
`settings` is empty, `revision` is an empty string, and `health.settings` has
`state: unavailable`, `reason: settings_unreadable`. `capabilities.settings`
is false. Never render these as editable defaults or write over the file.
Disable preference edits and service enablement. Keep saved-setup recovery
and independent diagnostics available. Preserve observed service states
even when an optional diagnostic fails.

When the normal listener toggle is unavailable, Decky shows **Stop resume
actions** if the listener is observed running or known enabled. This recovery
button sends only the explicit disable action. Unknown service state does not
become permission to start or stop a guessed service.

## Shared state and sessions

Carry the revision returned by `status` with every settings patch. A
`settings_conflict` response means the stored preferences changed: reload them
and let the user review another attempt. The browser and companion use
the same validation, lock and saved-login profile. Service changes and the
associated saved preference are serialized in the child CLI handler.

Read status after a mutation even when the requested change failed: an action
can fail after some work has already completed. An unreadable status is not
permission to repeat the action. Opening or closing a companion must never
start a second watcher or stop installed services.

Display, hardware and service changes require one identifiable active local
graphical session whose reported desktop and session type match the supplied
environment. Ambiguous logins and stale KDE/Gaming Mode environments fail
closed. Background resume and receiver actions use the same session selector. Settings-only changes remain available without a live display.

Opening the browser UI can also use that single matching session when logind
reports `Active=no` and `State=online`, as KDE Remote Desktop can do while sharing
a virtual display. This allowance applies only to the browser launcher and
`open_desktop`; it never permits a guarded hardware or desktop action. Status
advertises browser opening independently and includes the session restriction in
its warnings. For inactive sessions, missing/unknown state or a logged-out state
prevents opening. Missing activity, multiple local desktop logins, and mismatched
environments remain rejected.

Desktop launch reports that the request was accepted, not that a window was
visually verified. It does not leave Big Picture or switch login sessions.

Useful error codes include `unsupported_api`, `invalid_request`,
`wrong_user`, `settings_conflict`, `confirmation_required`,
`session_unavailable`, `display_unavailable`, `desktop_unavailable`, and
`action_failed`. Companions should display the supplied user-facing message
and require an explicit refresh after an uncertain result.

[Back to development](README.md)
