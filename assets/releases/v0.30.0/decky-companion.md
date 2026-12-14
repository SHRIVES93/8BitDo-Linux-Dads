# Button Buddy in Steam — host v0.30.0 / plugin v0.1.0

**Available in preview. Experimental.** Check status and adjust shared Button Buddy settings from Steam Big Picture.

1. Install Button Buddy host **0.30.0** and set it up on the desktop. Install the separate **0.1.0** plugin ZIP through Decky’s manual installation option.
2. Open **Quick Access Menu → Decky → Button Buddy**.
3. Review the displayed host version and status. Use **Refresh status** after desktop changes. Shared controls include resume preferences, controller monitoring, confirmed TV refresh, login repair, and **Open desktop app** when the session supports it.

**You’ll need:** Decky and the compatible Button Buddy host installed for the same desktop user on the same PC. The plugin ZIP does not install the host. The first validation target is CachyOS, KDE Plasma Wayland, and native Steam Big Picture. TV refresh requires Plasma Wayland and its display tools.

**Good to know:** the plugin is experimental and physical controller navigation, suspend/resume, TV recovery and audio testing are pending. SteamOS Gaming Mode and Armada are unverified. Removing the plugin leaves the host’s existing services and preferences in place. The plugin operates on the local host; it cannot run while the PC is suspended. This release is distributed directly as a ZIP and does not claim an official store listing.

[Try the preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) · [Read the Decky guide](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.0/docs/decky.md)

## Image alt text

The Button Buddy penguin holds a controller beside a television. The experimental companion card shows installing the host and plugin ZIP, opening Button Buddy in Decky, and reviewing status and shared settings.

## Authoring and verification

- Card type: feature.
- Release status: preview; publication candidate **v0.30.0**.
- Feature status: experimental.
- The release and guide links above are the intended tagged publication URLs; this card is prepared for the candidate and is published with that release.
- Source revision reviewed: `a2f2e82913575aa318658e1fb0d1ee5a90168eb1`.
- Verified source: `CHANGELOG.md`, `docs/decky.md`, `src/button_buddy/api.py`, `src/button_buddy/gui/dependency_panel.py`, and `plugins/decky/src/index.tsx`; release version is assigned by the release preparation.
- Retained visual master: `assets/releases/templates/release-feature-v1.png`, template `button-buddy-release-v1`.
- Render method: built-in image generation with the retained PNG as reference. No source/master artwork changes.
- Visual review completed: final PNG copy, versions, availability, control labels, requirements, mascot consistency and legibility match this brief. Hardware validation remains pending.

## Exact generation prompt

```text
Use case: ads-marketing. Create one finished Button Buddy ’95 release infographic from the attached reference as the visual master. Preserve its portrait 4:5 layout, generous margins, crisp pixel art, near-black dotted background, cream pixel headings, readable sans-serif body, lime and cyan accents. Keep the recognizable friendly glasses-wearing penguin with orange beak, white socks, lime-green clogs, gray controller and neon pixel heart. Replace every placeholder; use only the exact supplied copy below. Do not invent screenshots, logos, feature claims, controller button highlights, compatibility badges, store approval marks, URLs or QR codes. Keep all text legible on a phone. Do not claim hardware testing, USB wake, CEC or Armada support. Footer links are in the accompanying caption, so render the supplied short caption-link wording, not an invented link. Card type: feature. Change the penguin scene to the penguin holding its gray controller beside a large symbolic television with a small gear and heart symbol. No fake app screenshot and no button highlights.
Exact visible copy, arranged in the reference hierarchy:
Header: "Button Buddy ’95"
Header chip: "WHAT’S NEW"
Version: "Host v0.30.0 · Plugin v0.1.0"
Status chip: "Available in preview"
Small status: "Experimental"
Headline: "BUTTON BUDDY IN STEAM"
Benefit: "Check status and adjust shared settings from Big Picture."
Row heading: "HOW TO USE IT"
Panel 01 title: "INSTALL BOTH"
Panel 01 detail: "Host app + plugin ZIP"
Panel 02 title: "OPEN DECKY"
Panel 02 detail: "Choose Button Buddy"
Panel 03 title: "CHECK STATUS"
Panel 03 detail: "Review controls and settings"
Requirements heading: "BEFORE YOU PLAY"
Left label: "YOU’LL NEED"
Left detail: "Decky + host app on the same PC"
Right label: "GOOD TO KNOW"
Right detail: "TV refresh needs Plasma Wayland. Hardware tests pending."
Call to action: "TRY THE PREVIEW"
Beside call to action: "Guide linked in caption"
Tagline: "Less tinkering. More gaming."
No other text.
```
