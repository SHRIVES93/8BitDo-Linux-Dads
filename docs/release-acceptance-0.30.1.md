# Accept the 0.30.1 stable candidate

This checklist prepares host **0.30.1**, optional Decky plugin **0.1.0** and host API **1** for a deliberate release decision. Preparing it records no completed hardware trials. Publish the candidate as a prerelease and keep it that way until the [release criteria](releases.md#field-validation), package checks and human review are satisfied. The [v0.30.1 release page](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.1) owns the current publication status.

The reference target is **CachyOS, KDE Plasma on Wayland and native Steam in the logged-in desktop session**. Use the actual controller, receiver and TV/audio connection path from the [hardware notes](hardware-notes.md), and record their current details. Those historical observations do not establish results for this candidate. Unavailable configurations remain unverified; acceptance of this setup does not confirm other distributions, controllers or display paths.

## Identify the exact candidate

Complete this record in the [human configuration report](https://github.com/SHRIVES93/button-buddy-95/issues/new?template=controller-report.md) before testing. Link that report from the release notes when it is reviewed. Use the [field-report format](hardware-notes.md#field-reports); put context outside its fixed JSON schema in the issue body.

| Record | Required value |
| --- | --- |
| Fixed release | `v0.30.1` and its release URL |
| Full source commit | The 40-character commit named by that release; verify it against the candidate tag |
| Installed host | `0.30.1`; record the selected installation method and previous version when upgrading |
| Tested download | Exact package/archive filename and verified SHA-256; use `SHA256SUMS` or the AppImage sidecar |
| Build evidence | Exact-commit Linux/Decky and AppImage workflow runs linked from the release |
| Optional plugin | `0.1.0` ZIP from the same release, or explicitly not installed |
| Test context | Tester, test date, CachyOS and Plasma versions, Wayland session, kernel, systemd, GPU/driver and native Steam |
| Hardware | Exact controller/receiver model, firmware when known, mode, USB ID when applicable, connection path and TV/audio setup |

Use the fixed candidate, not `nightly-latest` or another checkout with the same numeric version. Preserve private backups and redact personal logs, device addresses and unrelated devices before sharing evidence. Unknown firmware or model details stay unknown rather than being guessed.

## Install, upgrade and preserve settings

Follow the [installation and removal guide](getting-started/install.md) for the chosen format. Use one installation method at a time; the Setup AppImage installs the same persistent home application. Record which formats were actually tried rather than treating one install as proof for all formats.

- [ ] Save the current settings shown by `button-buddy config`, enabled-service state and existing personal TV shortcut/Steam Input choices before changing the installation.
- [ ] Install the exact candidate as the regular desktop user and sign out and back in. Record dependency prompts, application launch, service health and any errors.
- [ ] Test the upgrade from the previously used released version using that installation method. Check that settings and deliberate trigger/display choices survive, and that enabled services use the new application.
- [ ] Check the configured controller trigger. Test the first standalone Xbox tap and subsequent Steam Guide behavior, and test the optional automatic reconnect trigger separately with only the intended trigger active. Record each result; a successful reconnect does not establish hardware wake.
- [ ] Confirm that one event causes one configured action and that stopping the listener leaves Steam running. If another Steam sleep hook exists, keep one owner for the Big Picture request.
- [ ] Follow the [recovery instructions](home-recovery.md) for a home install and the [rollback guidance](releases.md#rolling-back) for a downgrade. Record the recovery path actually exercised; do not deliberately interrupt power to manufacture a failure.

After the trials below, follow the canonical removal steps. Record whether managed services and shortcuts are removed, settings are preserved and personal scripts/Steam Input mappings remain intact. Undo any opt-in USB wake policy separately. Reinstall the same candidate if continuing to use it.

- [ ] Removal and subsequent installation checked; settings and personal shortcuts accounted for.

## Repeat the physical trial twice

Use the [two-trial field checklist](hardware-notes.md#repeat-the-trial-twice). Save work first and keep another way to wake the PC. For each trial, record `pass`, `fail`, `uncertain` or `untested` as appropriate; do not convert a skipped check into a pass.

| Outcome | Trial 1 | Trial 2 |
| --- | --- | --- |
| Controller/receiver connection | Not recorded | Not recorded |
| PC resume and journal evidence; controller attempt or fallback wake | Not recorded | Not recorded |
| Steam receives controller input after resume | Not recorded | Not recorded |
| Big Picture request count and owner; one when the action is enabled | Not recorded | Not recorded |
| Xbox + X/manual two-second DPMS refresh and every connected screen returning | Not recorded | Not recorded |
| TV picture recovery | Not recorded | Not recorded |
| Audio recovery, assessed separately | Not recorded | Not recorded |

Keep the existing working personal shortcut available while checking the managed one. If using the shortcut wizard, check conflict handling and removal without losing that personal setup. Test DPMS refresh separately from resolution changes; opt-in mode cycling is not required to claim a DPMS result. Record display layouts and modes actually tried, leaving unavailable layouts unverified.

A receiver light, vibration or reconnect is not proof that the PC woke. The historical 8BitDo receiver wake failures remain documented limits, not a requirement to make that hardware wake before accepting TV recovery. If controller wake fails, record it and use the fallback wake method to assess the remaining outcomes. Keep hardware wake, controller input, display recovery and audio separate.

## Optional Decky companion

The companion remains **experimental**. Use the matching ZIP and [Decky guide](decky.md) if testing it. Record loading and controller navigation in native Steam Big Picture, status/API reporting, shared settings, confirmed TV refresh and the desktop link separately. Verify that removing the plugin leaves the host's services and settings intact.

If Decky is unavailable, record it as untested. A successful host acceptance does not validate the plugin, Steam Deck Gaming Mode, Armada, Decky with Flatpak Steam or other desktops. The normal automated Decky build and archive checks remain required even when the physical plugin trial is not performed.

## Review and promote the same files

- [ ] A human report identifies the exact candidate commit, installation method, test environment and separate outcomes. Link failures, workarounds and untested cases as well as passes.
- [ ] Review the report against the [release criteria](releases.md#field-validation). Resolve regressions affecting the intended stable scope or document a clear limit; do not broaden claims beyond the evidence.
- [ ] Confirm all required PR and exact-commit build checks passed, and verify the published files against their checksums and retained CI artifacts. Container and automated results remain separate from physical observations.
- [ ] Review the candidate and staged stable announcement text, PNGs and alt text. In `assets/releases/v0.30.1/`, `release.png`/`release.md` are the active candidate overview; `stable-release.png`/`stable-release.md` are a precommitted alternative for use only after acceptance. The normal manifest keeps its single candidate overview and empty new-feature list.
- [ ] Record the acceptance decision and evidence links in a focused documentation PR. Later evidence can be committed after the candidate tag; it must identify the tested commit and does not require rebuilding the package.
- [ ] After approval, follow [candidate promotion](publishing.md#prepare-and-promote-a-stable-candidate): update the release classification and notes, switch to the staged stable overview pinned to `v0.30.1`, and synchronize `stable-latest` through the existing workflow.

Preserve `v0.30.0`, the `v0.30.1` candidate tag and every published file. Promotion changes release metadata and the discovery pointer, not the tested software. Any change to packaged bytes requires a new version and acceptance of that candidate. A `0.x` stable selection does not claim final 1.0 API maturity; the optional Decky feature remains experimental and untested platforms remain unverified.
