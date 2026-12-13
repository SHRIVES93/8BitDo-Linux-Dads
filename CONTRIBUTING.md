<p align="center">
  <a href="README.md"><img src="assets/8bitdo-linux-icon.png" width="80" height="80" alt="Button Buddy ’95 home"></a>
</p>

# Contributing

See the [release plan and validation matrix](docs/releases.md) and [package build instructions](packaging/README.md). For hardware reports, record whether the OS resumed, whether the screen lit up and whether Steam received input separately. Include only the affected device. Remove Bluetooth addresses, nearby device names and any private journal entries.

Please include the distribution, desktop environment/session type, systemd version, Steam installation type, controller/receiver USB IDs, and relevant service journal when reporting a problem. Redact usernames, serial numbers, IP addresses, and other private data.

Hardware-specific wake behavior should be reported as an observation with the exact model and connection path, not as a guarantee for an entire controller brand.

Before proposing a default display-mode cycle, document its effect on HDMI audio, HDR, VRR, color range, resolution, refresh rate, and multi-display layouts.

## Send changes through a pull request

Use a topic branch and open a pull request against `main`, including for maintainer changes. The [main branch rules](https://github.com/SHRIVES93/button-buddy-95/rules/29402164) require the commit context check, Linux source and native builds, the checksum bundle and Setup AppImage. The bundle also requires successful Decky validation. Use a merge commit so the reviewed commits and their notes keep their IDs. When retiring a distribution artifact, remove its obsolete required check only after verifying that every remaining build is still gated.

## Include an infographic with new features and releases

Every newly available user-facing feature needs a matching infographic, and
every release announcement needs an overview using the same design. Follow
the [release infographic guide](docs/development/release-infographics.md) and
reuse the checked-in master, including when another person or AI assistant
prepares the update. Keep the mascot, palette and layout consistent; replace
the headline, scene, instructions and requirements for the actual feature.

Commit the exported PNG, a plain-text Markdown caption, useful alt text and
the release manifest alongside the release work. Include a card for each
new feature listed in the manifest. Review the graphics against the tested
revision, especially controller buttons, release status and hardware claims.
Internal, preparatory and documentation-only changes without a release need
no announcement; explain why in the PR. A bug-fix release still gets an
overview, with an empty new-feature list when appropriate.

Before opening the release PR, run
`python3 tools/release_infographics.py check origin/main..HEAD` after
committing the assets. The existing required `check` job enforces the
manifest and graphics for new version changes. See the guide for what
automation checks and what reviewers must verify visually.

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
