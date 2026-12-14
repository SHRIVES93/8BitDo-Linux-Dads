# Local browser client

The canonical [user guide](../docs/user-guide.md) describes the interface.
This directory contains the standalone React/TypeScript client and its
deterministic static build. The authenticated Python service serves `dist/`
and the repository's existing controller and mascot artwork. Node is a build
and test dependency only; ordinary installations use the committed bundle.

## Build and review

Use Node 22 or newer:

```sh
cd web
npm ci
npm run format:check
npm run check
npm test
npm run build
git diff --exit-code -- dist
```

Commit source changes and their regenerated `dist` together. `npm run format`
keeps source and test JSX readable using the pinned formatter. Exact versions
and the lockfile pin React, ReactDOM, Rollup, TypeScript, and the test tooling.
`scripts/build.mjs` emits no timestamps or absolute paths, replaces React's
development flag at build time, and carries React/ReactDOM/scheduler license
notices into every installed format. There is no CDN, remote font, analytics,
service worker, or runtime Node service.

`npm run preview` starts a **static-only** development server at
`http://127.0.0.1:4173`. It has no control API or hardware access. Launch the
production application through its normal desktop launcher to use actual
devices; do not replace the authenticated service with this preview server.

## Client boundaries

- `client.ts` owns protocol validation, bootstrap/cookie/CSRF exchange, durable
  request IDs, cross-origin operation discovery, and receipt acknowledgement.
  The launch secret is removed from the fragment before asynchronous work and
  is never saved. Only the CSRF proof is stored in origin-scoped sessionStorage;
  it cannot authenticate without the HttpOnly session cookie.
- One localStorage key per operation avoids cross-tab lost updates. New
  mutations fail before transmission if the UUID cannot be persisted. The
  service admission index recovers IDs after a browser profile or port change.
  No mutation retries automatically. Known completion is acknowledged after
  reading its matching receipt; an unknown outcome needs deliberate review.
- `Wizard.tsx` and `pages.tsx` call the shared application API. They do not infer
  hardware identity from a catalog photo, own configuration files, or recreate
  system setup logic. Every reviewed apply sends the original choices and the
  server's fingerprint. Physical tests are explicit user observations.
- `navigation.ts` adds spatial keyboard and standard gamepad navigation while
  retaining native form control behavior. Native dialogs contain focus and
  restore it on close. F1 help leaves the current wizard mounted. CSS supports
  the stored 150% default, 100/125/150/200% sizes, narrow screens, reduced motion,
  and forced colors. The bundle needs no inline script or style CSP allowance.

## Automated browser checks

```sh
npx playwright install --with-deps chromium firefox
npm run build
npm run test:e2e
```

The fixture tests intercept only their own page's API calls. They cover reviewed
setup, explicit physical observations, disconnect/reload without duplicate
mutations, expiry, configuration conflicts, Bluetooth identity/trust,
selected-report download, server-side recovery discovery, keyboard/gamepad
navigation, mobile reflow, TV sizing, and absence of third-party requests.
Screenshots are written to `test-results` and the HTML report to
`playwright-report`; failed cases retain their trace. These tests do not access
the user's browser or any real hardware.

For the real transport integration, start the repository's
`tests/browser_server.py` fixture on port 4174 with
`BUTTON_BUDDY_TEST_TOKEN` set to a test-only string of at least 32 characters.
Set `BUTTON_BUDDY_REAL_SERVER=http://127.0.0.1:4174` and the same token for the
Playwright run. The fixture uses the production security/queue/static layer,
real harmless backend reads, and private temporary profile writes. It refuses
hardware mutations. Tests run one worker so the two browser projects do not
race the fixture's shared optimistic profile revision.

An existing Chromium binary can be selected for development with
`BUTTON_BUDDY_CHROMIUM_EXECUTABLE=/absolute/path/to/chromium`; release CI uses
Playwright's pinned browsers. Passing fixture tests does not establish physical
controller wake, TV recovery, HDMI audio, Steam order, firmware support, or a
working desktop authorization prompt. Record those on the actual system and
build through the app's test flow.
