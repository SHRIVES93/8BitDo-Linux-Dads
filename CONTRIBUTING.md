<p align="center">
  <a href="README.md"><img src="assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Contributing

See the [release plan and validation matrix](docs/releases.md) and [package build instructions](packaging/README.md). For hardware reports, record whether the OS resumed, whether the screen lit up and whether Steam received input separately. Include only the affected device. Remove Bluetooth addresses, nearby device names and any private journal entries.

Please include the distribution, desktop environment/session type, systemd version, Steam installation type, controller/receiver USB IDs, and relevant service journal when reporting a problem. Redact usernames, serial numbers, IP addresses, and other private data.

Hardware-specific wake behavior should be reported as an observation with the exact model and connection path, not as a guarantee for an entire controller brand.

Before proposing a default display-mode cycle, document its effect on HDMI audio, HDR, VRR, color range, resolution, refresh rate, and multi-display layouts.

## Help confirm another configuration

If you can contribute changes or confirm a working setup on another distribution, desktop, GPU or controller, please do. The [adjacent configurations](docs/configurations.md) are starting points for testing. The maintainer has not personally tested them. Automated tests and distro containers check specific software paths; they do not establish physical controller wake, TV recovery or audio behavior.

Use the [configuration report](https://github.com/SHRIVES93/button-buddy-95/issues/new?template=controller-report.md) and [field checklist](docs/hardware-notes.md#field-reports). Record the exact distribution and desktop versions, session, kernel, controller/receiver and firmware when known, GPU/driver, Steam type, installation method, test date and Button Buddy version or source commit. Include fixes, workarounds, failures and partial results. Mark anything you did not try untested. Put context absent from the existing JSON schema in the issue body.

For a complete living-room build, use the separate [system capability report](docs/hardware-notes.md#system-capability-reports). The app exports a manual draft; the CLI provides `button-buddy hardware system-new PATH` and `system-check PATH`. Record motherboard/BIOS, CPU/PSU, NIC/driver, USB path and display/CEC/audio-chain models and firmware when known. Keep WOL, USB power and USB wake results separate for sleep and full shutdown; record specific CEC actions and any optional remote power button independently. Distinguish not tested, works, intermittent, fails and documented unsupported outcomes. BIOS changes, OS changes and added hardware can all apply to one build, so record each separately and keep one configuration per report.

Before contributing the JSON, run `button-buddy hardware system-check --require-result PATH` and review the full file for personal information. A configured capability, enabled wake flag, generated draft or awake packet capture is not a successful hardware test. Unsupported claims need an affirmative source for the exact model/action/state; name the manual and page in JSON and put its matching primary-source URL in the issue body, because JSON text fields reject URLs. Partial and failed reports are welcome; unknowns need not be invented. Nothing uploads automatically, and neither validation nor manual review certifies an entire build as working out of the box. Existing controller reports and dated observation history retain their own formats.

To add a community-confirmed result, link the human field report and state which outcomes worked on that exact configuration and build. Retain conflicting reports and known failures. A passing build, generated report, AI review or container check must not promote a whole distribution or controller family to confirmed. Follow the [documentation ownership map](docs/development/README.md#documentation-owners) when updating the configuration guide, detailed evidence or generated controller summary.

## Send changes through a pull request

Use a topic branch and open a pull request against `main`, including for maintainer changes. The [main branch rules](https://github.com/SHRIVES93/button-buddy-95/rules/29402164) require the commit context check, Linux source and native builds, the checksum bundle and Setup AppImage. The bundle also requires successful Decky validation. Use a merge commit so the reviewed commits and their notes keep their IDs. When retiring a distribution artifact, remove its obsolete required check only after verifying that every remaining build is still gated.

## Use infographics selectively

Follow the [infographic guide](docs/development/release-infographics.md).
Create a new graphic only when a user-facing documentation update benefits
from a visual, or when fully tested features have reached the stable channel.
Reuse existing accurate graphics first. Default to one consolidated overview
per stable feature release; additional cards are justified by instructional
need, not the number of features. Do not create graphics for previews,
nightlies, experimental features, routine fixes, refactors, roadmap items or
individual commits and PRs. An unrelated documentation edit does not
justify artwork.

Review new images against the tested behavior and documented requirements.
Keep a plain-text equivalent, useful alt text and the applicable release
manifest. Use the existing template and branding.

The required commit-context job checks the integrity of committed release
manifests and assets, if present. Version changes and missing manifests are
not artwork failures. Run
`python3 tools/release_infographics.py check origin/main..HEAD` to validate
the assets that are present. Stable acceptance and all required build and
hardware checks remain unchanged.

## Make one change per commit

Can someone revert this change without losing an unrelated improvement?
Keep a behavior change, its regression test and directly affected instructions
together. Split unrelated fixes, formatting and artwork. Use `git add -p` for
mixed files and review `git diff --cached`. Each commit should work on its own.

1. Run `python3 tools/change.py new plasma-launcher-removal` with a fresh,
   descriptive slug. Fill in the generated Markdown file.
2. Describe the observed problem, chosen approach, affected paths and symbols,
   constraints to preserve, and verification commands with actual results.
   Identify untested hardware. Omit sensitive logs and private reasoning.
3. Stage the note alongside its change. Git links them through the same commit.
   Find the original SHA later with `git log --diff-filter=A -- docs/commits/<slug>.md`.
   Leave old notes as historical records. Give reversions their own note.
4. Write a Conventional Commit. Use a short imperative subject with an optional
   scope. After a blank line explain what went wrong, why this approach helps
   and what users or maintainers gain. Mention tradeoffs when relevant.
   Use ! before the colon for breaking changes and explain migration in the body.
5. Run `python3 tools/change.py check HEAD^..HEAD` after committing and
   `python3 tools/change.py check origin/main..HEAD` before opening a PR.
   Amend incomplete local commits before sharing. Preserve separate commits
   when merging a multi-change PR.

Example based on the Plasma launcher fix

```text
fix(plasma): keep the TV shortcut removable after first use

Opening the shortcut once could leave it behind during uninstall.
Recognize the launcher after Plasma updates it so users can try the
shortcut and still remove it cleanly.
```

Accepted types are feat, fix, docs, test, refactor, perf, build, ci, chore,
style and revert. The checker skips merge commits. Reviewers still need to
verify that the change has one purpose and the explanation matches the diff.

## Review dependency updates

External GitHub Actions use full commit revisions with readable version comments.
Dependabot proposes weekly Actions and Decky npm updates; it does not merge them.
Check upstream release notes and the actual pinned change, keep the npm lockfile
in sync, and let the normal package, host and plugin checks run before merging.

Bot proposals follow the same atomic-commit/context-note rules. Before merging,
recreate the reviewed update as a normal commit with its completed
`tools/change.py new <slug>` note and a human explanation; rerun checks on that
commit. There is no bot-account exception to the required context check or an
automatic-merge path. Avoid broad dependency churn while investigating a failure.

The Linux workflow explicitly tests Python 3.9, the declared compatibility floor,
and Python 3.15, the current stable language series when this matrix was added.
Both run the host suite with a virtual display and the Decky packaging tests;
the existing required bundle fails if either leg fails. Distribution Python and
desktop integration continue to run in the source/native jobs. At each new
stable Python series, review and update the upper matrix entry. Testing a legacy
language floor does not extend that interpreter's upstream security support;
users should take their interpreter updates from their supported distribution.

The required package bundle also depends on the browser workflow. Browser
changes need `npm ci`, `npm run check`, `npm test` and `npm run build` in `web/`;
commit the deterministic `web/dist` output with its source. Hosted CI exercises
Chromium, Firefox and the real local service. Keep browser screenshots/traces
in review artifacts, separate from release artwork. Browser dependency updates
follow the same reviewed commit rules as Decky. A Waitress update must refresh
the vendored wheel, hash pin and license together using
`tools/update_web_dependency.py`; an unbundled pin change intentionally fails.
