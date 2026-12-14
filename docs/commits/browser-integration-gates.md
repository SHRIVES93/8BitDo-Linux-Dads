# Browser integration gates

## Problem

Host and native-package checks cannot establish that the new browser interface
authenticates, renders or completes its workflows, or that its real user service
survives disconnects and upgrades. Generated frontend files also need a gate
against source drift before they are shipped without a Node runtime.

## Decision

Add a reusable browser workflow, required transitively by the protected package
bundle. Rebuild and compare the shipped assets, run TypeScript/client checks,
exercise Chromium and Firefox, and independently test the real systemd user
service. Serve browser integration through the production HTTP/security layer
and real backend in a temporary home; permit only controller-label writes in
that fixture. Keep screenshots/traces separate from release assets. Add reviewed
dependency-update proposals for the frontend and pinned HTTP dependency.

## Affected paths

- `.github/workflows/browser.yml`, `.github/workflows/packages.yml`: browser,
  service and bundle gates, review artifacts.
- `tests/browser_server.py`: production transport with an isolated safe backend
  fixture for actual browser tests.
- `.github/dependabot.yml`, `CONTRIBUTING.md`: dependency review and reproducible
  frontend expectations.

## Constraints

Retain every existing required package, Python and Decky check and pin external
Actions to reviewed commits. No bot auto-merge, production credentials, hardware
effects or permission to promote a stable release. User-service testing uses a
unique transient unit and private files; it does not bypass a graphical-session
guard or establish polkit/Steam/physical behavior.

## Verification

- Integrated host suite: 764 cases ran, 706 passed and 58 display-dependent
  cases skipped because this executor has no X display.
- `npm ci`, `npm run check`, `npm test`, `npm run build`: passed in `web`;
  23 client/navigation tests passed and generated output matches committed
  source. The 34 Chromium/Firefox cases compile for hosted execution.
- An isolated production `web-service`/`web-api` HTTP smoke passed local
  authentication, an actual controller-label mutation, idle shutdown, discovery
  after a forced port change, acknowledgement and retained durable receipts.
- Real systemd user-manager and browser execution are deliberately left to this
  required hosted workflow: this executor cannot access a user manager or
  download the browser payloads. Their result must be green before merge.
