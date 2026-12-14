# Your Couch Companion — v0.30.0

**Available in preview. The Decky companion is experimental.** Common controls move into Steam Big Picture while the full desktop application remains available.

1. **Decky controls:** install the matching host and plugin to check status, adjust shared settings, request a confirmed TV refresh, manage login repair, or open the desktop app.
2. **Check Decky:** open **Troubleshoot → System checks → Optional: Button Buddy in Steam → Check Decky** for local service and plugin-file evidence.
3. **Simpler setup:** Home owns automatic setup; Customize and Troubleshoot provide focused controls and guidance.

**You’ll need:** Button Buddy host **0.30.0**, the separately installed **0.1.0** plugin ZIP, and Decky on the same PC. The first validation target is CachyOS with KDE Plasma Wayland and native Steam Big Picture. TV refresh requires Plasma Wayland and its display tools.

**Good to know:** physical Decky controller navigation, suspend/resume, TV recovery and audio tests on this release are pending. SteamOS Gaming Mode and Armada remain unverified. A successful build or local Decky check does not establish hardware behavior or Steam UI injection. USB wake depends on hardware and firmware; CEC features remain planned. The obsolete standalone Flatpak checklist is retired; Flatpak Steam remains a separate host-app option.

[Try the preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) · [Read the Decky guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.0/docs/decky.md) · [Read the user guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.0/docs/user-guide.md)

## Image alt text

Button Buddy’s penguin relaxes with a controller beside the v0.30.0 preview highlights: Decky controls, local Decky checks, and one Home setup path. The card identifies host 0.30.0, plugin 0.1.0, and pending hardware testing.

## Authoring and verification

- Card type: release overview.
- Release status: preview; publication candidate **v0.30.0**.
- Feature status: available in preview.
- The release and guide links above are the intended tagged publication URLs; this card is prepared for the candidate and is published with that release.
- Source revision reviewed: `a2f2e82913575aa318658e1fb0d1ee5a90168eb1`.
- Verified source: `CHANGELOG.md`, `docs/decky.md`, `src/button_buddy/api.py`, `src/button_buddy/gui/dependency_panel.py`, and `plugins/decky/src/index.tsx`; release version is assigned by the release preparation.
- Retained visual master: `assets/releases/templates/release-feature-v1.png`, template `button-buddy-release-v1`.
- Render method: built-in image generation with the retained PNG as reference. No source/master artwork changes.
- Visual review completed: final PNG copy, versions, availability, control labels, requirements, mascot consistency and legibility match this brief. Hardware validation remains pending.

## Exact generation prompt

```text
Use case: ads-marketing. Create one finished Button Buddy ’95 release infographic from the attached reference as the visual master. Preserve its portrait 4:5 layout, generous margins, crisp pixel art, near-black dotted background, cream pixel headings, readable sans-serif body, lime and cyan accents. Keep the recognizable friendly glasses-wearing penguin with orange beak, white socks, lime-green clogs, gray controller and neon pixel heart. Replace every placeholder; use only the exact supplied copy below. Do not invent screenshots, logos, feature claims, controller button highlights, compatibility badges, store approval marks, URLs or QR codes. Keep all text legible on a phone. Do not claim hardware testing, USB wake, CEC or Armada support. Footer links are in the accompanying caption, so render the supplied short caption-link wording, not an invented link. Card type: release overview. Change the penguin scene to a cheerful penguin relaxing on a couch with its gray controller, a small symbolic TV beside it; no readable screen UI.
Exact visible copy, arranged in the reference hierarchy:
Header: "Button Buddy ’95"
Header chip: "NEW RELEASE"
Version: "v0.30.0"
Status chip: "Available in preview"
Headline: "YOUR COUCH COMPANION"
Benefit: "Common controls in Big Picture. Full settings on desktop."
Row heading: "RELEASE HIGHLIGHTS"
Panel 01 title: "DECKY CONTROLS"
Panel 01 detail: "Status and shared settings"
Panel 02 title: "CHECK DECKY"
Panel 02 detail: "Local service and file checks"
Panel 03 title: "SIMPLER SETUP"
Panel 03 detail: "One Home setup path"
Requirements heading: "BEFORE YOU PLAY"
Left label: "YOU’LL NEED"
Left detail: "Host 0.30.0 + plugin 0.1.0 + Decky"
Right label: "GOOD TO KNOW"
Right detail: "Experimental plugin. Hardware tests pending."
Small line below requirements: "First target: Plasma Wayland + native Steam Big Picture"
Call to action: "TRY THE PREVIEW"
Beside call to action: "Guide linked in caption"
Tagline: "Less tinkering. More gaming."
No other text.
```
