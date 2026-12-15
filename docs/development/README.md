# Build and contribute

Keep changes reversible and report the hardware you actually tried.

- [Architecture and event ownership](../architecture/README.md)
- [Local companion API](companion-api.md)
- [Local browser service and recovery](browser-service.md)
- [Full browser action API](browser-api.md)
- [Release criteria](../releases.md)
- [0.30.1 candidate acceptance](../release-acceptance-0.30.1.md)
- [Packaging](../../packaging/README.md)
- [Decky plugin and validation](../decky.md)
- [Publishing](../publishing.md)
- [Release and feature infographics](release-infographics.md)
- [Contributing](../../CONTRIBUTING.md)

## Documentation owners

| Information | Canonical source |
| --- | --- |
| First setup, daily controls and Steam mapping | [Illustrated user guide](../user-guide.md); F1 gives concise help for the current screen |
| Browser authentication, process lifetime and interrupted-request recovery | [Browser service](browser-service.md); action shapes live in [browser API](browser-api.md) |
| Automatic setup changes, preservation and undo | [Setup reference](../quick-setup.md) |
| Saved preferences and login recovery | [Settings reference](../customization/settings.md) |
| Controller trigger details and display commands | [Controller triggers](../reconnect.md) and [display reference](../display.md) |
| Optional integration states and installation | [Decky guide](../decky.md) |
| Current hardware summary | `src/button_buddy/compatibility.py`; run `python3 tools/hardware_docs.py update`, then `python3 tools/hardware_docs.py check` |
| Motherboard/BIOS evidence for USB power-on after shutdown | `src/button_buddy/power_on_catalog.py`; [assessment and catalog policy](../power-on.md) |
| Copyable Wake-on-LAN research prompt | `src/button_buddy/wol_prompt.py`; regenerate [the prompt page](../wake-on-lan-ai-prompt.md) with `python3 -m src.button_buddy.wol_prompt > docs/wake-on-lan-ai-prompt.md` |
| Manual whole-system capability report format | `src/button_buddy/system_report.py`; [contributor instructions](../hardware-notes.md#system-capability-reports). Keep controller trial reports and recorded observations compatible. |
| Detailed hardware evidence | [Hardware notes and reports](../hardware-notes.md) |
| Distro starting configurations and automated testing limits | [Adjacent configurations](../configurations.md); keep CI coverage aligned with the linked workflow and smoke tests |
| Future scope, completed changes and release gates | [Roadmap](../roadmap.md), [changelog](../../CHANGELOG.md) and [release criteria](../releases.md) respectively |
| 0.30.1 candidate identity, field checklist and promotion evidence | [Candidate acceptance](../release-acceptance-0.30.1.md); link completed human reports without changing the tested tag |
| Stable/nightly selection and terminal commands | [Release channels](../release-channels.md); maintainer workflow in [publishing](../publishing.md#maintain-release-channels) |

Link to the owner instead of copying its procedure into another page. Keep README and section indexes short. When a label changes, update the user guide and its matching F1 topic together; capture current screenshots before embedding them. Distinguish unreleased source behavior from the guide at the installed release tag.

`python3 -B -m unittest discover -s tests -p test_documentation.py` checks local files, images and links to plain Markdown headings or explicit anchors. Check external links separately. Historical change notes are excluded.

## Historical context

The [original setup notes](../session-notes.md) preserve the experiments that started the project. `docs/commits` and `docs/history` preserve change context; they are historical records, not extra copies of current instructions. Leave their descriptions of earlier behavior intact.

[Back to PudgyPad](../../README.md)
