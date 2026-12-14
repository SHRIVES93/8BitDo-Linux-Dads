# Local companion API

The installed `button-buddy api` (also `8bitdo-linux api`) command reads one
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
| `status` | `{}` | Application version, settings/revision, diagnostics, managed receiver, service state, login-repair status, warnings and available capabilities. |
| `settings` | `changes`, `revision` | Save a patch to `OPEN_STEAM_BIG_PICTURE`, `START_STEAM`, or `RESUME_DELAY`. Values are strings in the existing config format. |
| `refresh_display` | `confirm: true` | Run the existing two-second display power refresh with restoration safeguards. |
| `listener` | `enabled: boolean` | Enable or disable the installed resume listener and record that preference. |
| `receiver` | `enabled: true`, `id`, `trigger` | Enable the selected `2dc8:xxxx` receiver with `xbox` or `connect` behavior. |
| `receiver` | `enabled: false` | Disable the managed controller watcher. |
| `startup` | `operation`, `confirm: true` | `enable` snapshots the current setup; `restore` repairs it; `disable` opts out. |
| `open_desktop` | `{}` | Request the existing desktop application through the user's systemd manager. |

The API rejects unknown fields and unsupported actions. Additional privileged
setup, package installation and advanced HDMI mode changes stay in the desktop
workflow. A UI must obtain confirmation before sending a confirmed action.

`status` diagnostics may include a `power_on` object with the local
[motherboard/BIOS shutdown-wake assessment](../power-on.md). This is additive
within API 1; clients should tolerate absent or additional diagnostic fields.
Its manufacturer evidence is separate from action capabilities, current BIOS
settings and any physical receiver test. A documented motherboard result must
not enable a shutdown action or mark the receiver as tested.

## Shared state and sessions

Carry the revision returned by `status` with every settings patch. A
`settings_conflict` response means the stored preferences changed: reload them
and let the user review another attempt. Both the desktop form and API use
the same validation, lock and saved-login profile. Service changes and the
associated saved preference are serialized in the child CLI handler.

Read status after a mutation even when the requested change failed: an action
can fail after some work has already completed. An unreadable status is not
permission to repeat the action. Opening or closing a companion must never
start a second watcher or stop installed services.

Display, desktop and service actions require one identifiable active local
graphical session whose reported desktop and session type match the supplied
environment. Ambiguous logins and stale KDE/Gaming Mode environments fail
closed. Settings-only changes remain available without a live display.
Desktop launch reports that the request was accepted, not that a window was
visually verified. It does not leave Big Picture or switch login sessions.

Useful error codes include `unsupported_api`, `invalid_request`,
`wrong_user`, `settings_conflict`, `confirmation_required`,
`session_unavailable`, `display_unavailable`, `desktop_unavailable`, and
`action_failed`. Companions should display the supplied user-facing message
and require an explicit refresh after an uncertain result.

[Back to development](README.md)
