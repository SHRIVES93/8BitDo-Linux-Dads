<p align="center">
  <a href="README.md"><img src="assets/8bitdo-linux-icon.png" width="80" height="80" alt="PudgyPad home"></a>
</p>

# Contributing

[Build packages](packaging/README.md) · [Check release criteria](docs/releases.md) · [Edit the right guide](docs/development/README.md#documentation-owners)

## Help confirm another configuration

I welcome [issues](https://github.com/SHRIVES93/pudgypad/issues/new?template=controller-report.md)
and pull requests even if I don’t own your controller. For a controller bug,
fix or compatibility claim, include evidence from real hardware in the issue
or PR. You can also link a tester’s report for the same build and setup.
Need help getting started? [Request a setup guide](docs/controllers/README.md#request-a-setup-guide)
before testing.

- **One controller** — Follow the [field checklist](docs/hardware-notes.md#field-reports).
  Give the model, mode, receiver or connection, Linux session and exact build.
  Describe the steps, expected result and what happened in each trial.
  Include the completed trial table or a reviewed hardware report.
  Add a redacted log excerpt, screenshot or short clip when it helps
  show what happened. Failures and partial tests count.
  Mark anything you skipped as untested.
- **A whole PC** — Use a [system capability report](docs/hardware-notes.md#system-capability-reports)
  for each configuration. Separate sleep from shutdown, USB power from wake,
  and each HDMI-CEC action. Include any changes or extra hardware.
  Run `pudgypad hardware system-check --require-result PATH` before sharing.

Testing another desktop or distro? Check the [starting configurations](docs/configurations.md).
Review the full file for private data. Put extra context and source URLs in
the issue. For bugs, include the distro, desktop session, systemd version,
Steam installation, affected USB IDs and only relevant journal excerpts.
Remove addresses, usernames, serial numbers and unrelated device names.

When updating compatibility, link the report for each feature and keep
conflicting results visible. A successful community test can earn
[Community Verified](docs/pudgy-approved.md#what-the-badges-mean).
I reserve **Pudgy Approved** for features I’ve tested myself.
Software checks alone cannot confirm physical behavior.

Before proposing a default display-mode cycle, document its effect on HDMI audio, HDR, VRR, color range, resolution, refresh rate, and multi-display layouts.

## Send changes through a pull request

List the checks you ran and their results. For a controller fix, show what
happened before and after the change on the same setup. For new support,
test the proposed build and link or include the results. For changes that
don’t affect hardware, describe how you checked the code or documentation.

Write for someone setting up PudgyPad for the first time. When the steps
change, update the [main walkthrough](docs/development/README.md#documentation-owners)
and remove outdated directions from related pages.

Use a topic branch and open a pull request against `main`, including for maintainer changes. The [main branch rules](https://github.com/SHRIVES93/pudgypad/rules/29402164) require the commit context check, Linux source and native builds, the checksum bundle and Setup AppImage. The bundle also requires successful Decky validation. Use a merge commit so the reviewed commits and their notes keep their IDs. When retiring a distribution artifact, remove its obsolete required check only after verifying that every remaining build is still gated.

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
Dependabot proposes weekly Actions, browser and Decky npm, and Python updates;
it does not merge them.
Check upstream release notes and the actual pinned change, keep the npm lockfile
in sync, and let the normal package, host and plugin checks run before merging.

Bot proposals follow the same atomic-commit/context-note rules. Before merging,
recreate the reviewed update as a normal commit with its completed
`tools/change.py new <slug>` note and a human explanation; rerun checks on that
commit. There is no bot-account exception to the required context check or an
automatic-merge path. Avoid broad dependency churn while investigating a failure.

Keep the browser and Decky compiler pins independent. The browser uses the
standalone TypeScript CLI before Rollup and can use TypeScript 7; Decky's
Rollup adapter requires the TypeScript 5 compiler API. Defer Decky compiler
majors until the adapter supports them and tests, packaging, and Game Mode
validation succeed. Review browser compiler majors explicitly; do not treat
them as routine patch updates.

Keep explicit `@types/node` pins on 22.x until the supported runtime floor
changes; Dependabot ignores Node typing majors and Decky compiler majors.
Review upstream compatibility and regenerate lockfiles when intentionally
raising that floor.

Both npm projects support Node 22 or newer. CI runs unit tests, type checks
and builds on Node 22 and 24; Node 24 also runs Chromium and Firefox and
produces the release Decky ZIP. The required bundle waits for both Node legs
in each frontend workflow. Keep the existing context check and release gates
in place.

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
