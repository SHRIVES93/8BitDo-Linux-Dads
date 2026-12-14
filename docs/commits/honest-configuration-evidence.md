# Honest configuration evidence

## Problem

The README described the maintainer's hardware as the easiest setup without making its limited, version-specific field evidence prominent. Other distributions had package support and automated checks but no single explanation of which configurations were proposals, which software paths CI exercised and which outcomes still required a person with real equipment. The controller report template did not capture enough distro and build context to confirm another setup.

## Decision

Replace the broad setup recommendation with a candid personal hardware list, including the owner's confirmed 8BitDo Ultimate 3-mode Wireless Controller Rare 40th Anniversary Edition. Preserve separate USB-device labels, failed wake paths and historical results. Add one canonical guide for adjacent distro configurations, with Plasma and partial-feature paths, exploratory immutable hosts and precise disclosure of real packages versus simulated service/display behavior. Invite fixes and field reports through the existing issue template and JSON workflow; describe how a linked human report supports only its stated configuration, build and outcomes.

## Affected paths

README.md, CONTRIBUTING.md and .github/ISSUE_TEMPLATE/controller-report.md; docs/configurations.md and hardware-notes.md; guide indexes and cross-links in docs/README.md, controllers/README.md, development/README.md, getting-started/README.md, getting-started/install.md, user-guide.md, quick-setup.md, dependencies.md and releases.md.

## Constraints

No runtime, default settings, workflow, package, version, report schema or compatibility catalog changes. Do not infer hardware success from a build, container, receiver light or AI review. Do not equate the Linux Pro 3 receiver label with the confirmed physical controller name or merge separate USB-ID observations. Keep old anchors, historical records, known failures and untested behavior. Reuse the existing setup procedures and contribution tooling. Limit the new tables to hardware/software details already described in the public project and the exact controller name the owner supplied for this list; link the existing layout rather than repeat room locations. This is documentation and reporting guidance for existing behavior, with no new user-facing feature or release announcement requiring an infographic.

## Verification

The existing documentation tests passed (2 tests), dependency-script tests passed (12), Steam tests passed (4), automatic-setup tests passed (22) and hardware/report-documentation tests passed (11): 51 tests in total. These use simulated external behavior and are not personal hardware trials. `python3 tools/hardware_docs.py check` and `git diff --check` passed. A local Pandoc AST check verified 288 local Markdown destinations and heading fragments across 37 active pages, including the configuration guide and issue template. CLI help confirmed `button-buddy setup --check`; implementation review confirmed the Plasma session and strict JSON-label requirements. Independent review caught and corrected the need to remove a managed shortcut before leaving Plasma. Official distribution sources support the desktop-version distinctions and are linked in the guide. No physical controller, GPU, HDMI, audio, SteamOS or complete distro desktop was tested locally; required CI runs separately on the proposed commit.
