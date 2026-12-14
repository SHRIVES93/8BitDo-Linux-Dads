# Local browser service

The default interface in current source is an offline browser app. React and
TypeScript own the screens; the existing Python modules own controller setup,
settings, services and recovery. The browser and optional Decky plugin use the
same core behavior. The [browser action contract](browser-api.md) documents
available operations; the [companion contract](companion-api.md) remains stable.

`button-buddy gui` opens the user's default browser and starts an on-demand
`button-buddy-web.service` in the systemd user manager. Closing the tab does not
stop an action. Resume and controller watcher services operate independently of
the interface. The optional native fallback is `button-buddy gui --native`.

## Ownership and boundaries

| Layer | Responsibility |
| --- | --- |
| `web/src` | Controller setup, review, explicit confirmations, readable status and saved operation IDs. No hardware commands or administrator credentials. |
| `browser_launch.py` | Normal-user desktop launch, private service discovery, sanitized session environment and idle-only restart after an update. |
| `web_service.py` | Loopback HTTP, browser authentication, bounded process execution and a single mutation worker. |
| `browser_api.py` | Strict versioned actions, fresh review fingerprints and exact device bindings, using the existing Python core. |
| `operations.py` | Durable receipts, ownership and interruption recovery. An uncertain result never authorizes replay. |
| Existing helpers | Narrow administrator-approved package, driver and USB policy operations. OS prompts stay outside the browser. |

The server uses the reviewed, hash-verified Waitress wheel included with the
app. Neither Node.js nor pip runs on an installed user's machine. See the
[dependency update instructions](../../vendor/python/README.md) before updating
the wheel, its license and its lock together.

## Authentication

The server only binds `127.0.0.1` on an automatically allocated port. There is no
LAN binding flag, reverse proxy support, cloud service, remote control endpoint
or CORS permission. Host, peer address and browser Origin must match exactly.

The per-login `$XDG_RUNTIME_DIR/button-buddy` directory must be owned by the user
and private. The singleton service lock and `service.json` have mode 0600. The
metadata records PID, port, build identity, installation root, environment
fingerprint and a random launch token. Symlinked/shared runtime files are
refused. Metadata is removed on a clean exit; stale metadata cannot establish a
healthy service by itself.

The launcher passes the token in the URL fragment. JavaScript immediately
removes that fragment and exchanges the token at `POST /api/session`. It does
not persist the launch token. The response sets an HttpOnly, SameSite=Strict
cookie and returns a separate per-session proof, retained in this origin's
sessionStorage. API requests require both, as well as the exact Origin and
`X-Button-Buddy-Client: 1` marker. The proof travels in `X-Button-Buddy-CSRF`.
Loopback cookies cross port boundaries, so the separate proof prevents another
local server from using a cookie it receives on its own port. Opening another
tab reuses the session instead of logging out the first tab.

Sessions last twelve hours and are bounded to 32. A restart invalidates them;
reopen the installed launcher to establish a fresh session. Runtime controls
`GET /api/health` and idle-only `POST /api/shutdown` use the private bearer token
from metadata and never return it. Ordinary browser requests cannot use these
controls with their session cookie.

Static responses come from an explicit, cached allowlist of the built interface,
controller photos, icon and mascot. URL paths are never joined to filesystem
paths. Content policy permits only local scripts, styles and images; frames,
plugins and inline executable content are blocked. All responses use no-store,
nosniff, no-referrer and same-origin resource headers. The HTTP server does not
log request bodies or launch tokens and never exposes Python tracebacks.

## Operations and interruptions

The interface saves each new operation UUID before sending a mutation to
`POST /api/request`. The service also durably records its ID, action name and
request fingerprint before accepting it. It never saves a replayable job
payload. Acceptance returns HTTP 202 with `queued` or the existing operation
state. A single worker runs mutations; read-only checks can continue.
Each call runs through `button-buddy web-api` in a separate process so legacy
stdout redirection and hardware commands cannot interfere between HTTP threads.

The core ledger records running ownership before effects and the complete
response before completion. Closing a page does not cancel its process. On
reopen, poll `operation_status` for the saved UUID. Completed requests return
their saved response; changed parameters with the same UUID are rejected.
If a process dies after an effect, the result becomes `outcome_unknown`. Inspect
the current state and choose a deliberate new action; neither layer retries it
automatically. A queued action that never reached its process can be absent
after service termination. Absence is displayed for review, never replayed.
Authenticated `operation_list` discovers these admissions after a changed port
or from another browser, independently of origin-scoped localStorage. Completed
results are acknowledged after reading; uncertain or absent results need an
explicit review before acknowledgment. Acknowledgment removes the attention
marker without deleting a receipt. It cannot hide queued/running work, and
acknowledgment does not create another queued operation or receipt.

The queue holds at most 16 outstanding actions. The service retains a bounded
cache of 128 recent responses for transport errors before a durable receipt;
normal completed receipts remain in the existing disk ledger. Requests are
limited to 16 KiB, response output to 8 MiB for reads and 256 KiB for mutations,
stderr to 64 KiB, and each subprocess to 45 seconds for reads or ten minutes
for an ordinary mutation. Reviewed setup, wake and package changes leave the
administrator prompt and transaction lifetime to their existing helpers instead
of killing a valid transaction after an arbitrary wait. The single mutation
worker still bounds concurrency. The ledger has its own stricter response/storage limits. Four
HTTP workers and bounded connections prevent unbounded process fan-out.

A service termination gives the mutation worker a short grace period, then
terminates only owned API process groups. Privileged or external effects may
have outlived a process; an interrupted receipt remains uncertain. Normal
updates and removal first request idle shutdown and refuse to replace a busy
home installation. A changed build fingerprint prevents new actions on an old
service, while existing operation status stays readable. Reopen the launcher
after work finishes to load the new interface and backend together.

## Validation

Run `python3 -B -m unittest discover -s tests` for the host and transport suite.
It covers real child-process crashes after effects, receipt recovery without
replay, queue serialization, live reads, authentication, Origin/Host checks,
private runtime files, update detection and bounded process output/time.

The browser workflow runs TypeScript checks, client tests, a deterministic
production build and Chromium/Firefox flows. `tests/browser_server.py` serves
the real HTTP/security layer and real API in an isolated temporary home. It
allows only harmless controller-label mutations; hardware/service changes are
refused by the fixture. Browser screenshots and traces are review evidence,
separate from release files. Required package bundling depends on this workflow.

Automated tests do not establish physical controller wake, HDMI audio, TV
readability or a desktop's administrator prompt. Keep those observations in
the existing [field acceptance process](../releases.md#field-validation).
