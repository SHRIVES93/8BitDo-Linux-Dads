# Build and contribute

Keep changes reversible and report the hardware you actually tried.

- [Architecture and event ownership](../architecture/README.md)
- [Local companion API](companion-api.md)
- [Local browser service and recovery](browser-service.md)
- [Full browser action API](browser-api.md)
- [Release criteria](../releases.md)
- [Packaging](../../packaging/README.md)
- [Decky plugin and validation](../decky.md)
- [Publishing](../publishing.md)
- [Release and feature infographics](release-infographics.md)
- [Contributing](../../CONTRIBUTING.md)

## Documentation owners

**Write for a first install.** Assume the reader has never used PudgyPad.
Describe what they can do in this checkout. When a feature changes, replace
the old steps everywhere. Leave superseded interfaces, migrations, version
comparisons and previous names in Git history.

**Give each task one walkthrough.** Search for the old label or command.
Update the page below that owns the task. Elsewhere, explain when to use
it and link directly to the steps.

- **README and indexes** lead to the first useful action. Keep download
  instructions accurate about what’s available. A package name, service or
  file path must match the actual installation.
- **User guides** start with the result. Use short steps, exact button names
  and a visible sign of success. Keep warnings beside the action and link
  to recovery. Update affected F1 help and recapture outdated screenshots.
- **References** keep prerequisites, defaults, commands, side effects, failure
  cases and undo steps. Before cutting detail, check that it survives here.
  Update generated sections through their source.
- **Capability claims** need evidence. Follow the [event map](../architecture/README.md#events-and-actions)
  to the implementation and tests. Link physical results to the exact build
  and setup. For example, a verified USB setting still needs a wake test.
  Keep planned work on the roadmap.

| Information | Canonical source |
| --- | --- |
| Installation, service checks and removal | [Installation](../getting-started/install.md) |
| First setup, daily controls and Steam mapping | [Illustrated user guide](../user-guide.md); F1 gives concise help for the current screen |
| Event handlers, shared services and compatibility constraints | [Architecture](../architecture/README.md) |
| Browser authentication, process lifetime and interrupted-request recovery | [Browser service](browser-service.md); action shapes live in [browser API](browser-api.md) |
| Automatic setup changes, preservation and undo | [Setup reference](../quick-setup.md) |
| USB wake flags, persistence and rollback | [USB wake reference](../wake.md) |
| Saved preferences and login recovery | [Settings reference](../customization/settings.md) |
| Controller trigger details and display commands | [Controller triggers](../reconnect.md) and [display reference](../display.md) |
| Optional integration states and installation | [Decky guide](../decky.md) |
| Current hardware summary | `src/button_buddy/compatibility.py`; run `python3 tools/hardware_docs.py update`, then `python3 tools/hardware_docs.py check` |
| Motherboard/BIOS evidence for USB power-on after shutdown | `src/button_buddy/power_on_catalog.py`; [assessment and catalog policy](../power-on.md) |
| Copyable Wake-on-LAN research prompt | `src/button_buddy/wol_prompt.py`; regenerate [the prompt page](../wake-on-lan-ai-prompt.md) with `python3 -m src.button_buddy.wol_prompt > docs/wake-on-lan-ai-prompt.md` |
| Manual whole-system capability report format | `src/button_buddy/system_report.py`; [contributor instructions](../hardware-notes.md#system-capability-reports). Keep controller trial reports and recorded observations compatible. |
| Detailed hardware evidence and badge meanings | [Hardware reports](../hardware-notes.md) and [Pudgy Approved](../pudgy-approved.md#what-the-badges-mean) |
| Distro starting configurations and automated testing limits | [Adjacent configurations](../configurations.md); keep CI coverage aligned with the linked workflow and smoke tests |
| Future scope, completed changes and release gates | [Roadmap](../roadmap.md), [changelog](../../CHANGELOG.md) and [release criteria](../releases.md) respectively |
| Candidate testing and promotion evidence | [Field checklist](../releases.md#field-validation) and [acceptance records](../acceptance/README.md) |
| Stable/nightly selection and terminal commands | [Release channels](../release-channels.md); maintainer workflow in [publishing](../publishing.md#maintain-release-channels) |

### Review the change

Read the shortest path from the README to the task. Can someone do it,
check the result and recover? Can a maintainer trace the claim to code or
a field report? Record the relevant symbols, tests and limits in the change note.

`python3 -B -m unittest discover -s tests -p test_documentation.py` checks local files, images and section links. It also flags replaced launch commands and links to version-specific setup guides. Check external destinations separately. Historical notes are excluded.

## Change history

Use `git log -- <path>` and the notes in `docs/commits` and `docs/history` to
understand prior decisions. Keep those records intact. In active guides,
retain exact build identifiers where a test result, release check or
technical contract depends on them.

[Back to PudgyPad](../../README.md)
