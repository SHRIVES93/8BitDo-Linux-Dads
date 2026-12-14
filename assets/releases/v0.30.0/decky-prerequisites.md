# Check Decky First — v0.30.0

**Available in preview.** See local Decky Loader and Button Buddy plugin status from the desktop.

1. Open **Troubleshoot → System checks**.
2. Under **Optional: Button Buddy in Steam**, select **Check Decky**. Read the Loader service and plugin-file results. Use **Decky install / recovery** for upstream guidance if needed.
3. Open Steam Big Picture and verify the **Decky** tab and **Button Buddy** plugin there. File and service evidence alone cannot confirm that the interface loads.

**You’ll need:** Button Buddy host **0.30.0**. Decky is optional and its absence does not block ordinary desktop setup. To use the companion, install Decky and the matching plugin **0.1.0** separately for the same user and host.

**Good to know:** this is a local, read-only check. It does not install, repair or restart Decky and does not ask for administrator access. Custom or unreadable installations can report **unknown**. Confirm the Steam interface separately. Physical plugin behavior, SteamOS Gaming Mode and Armada remain unverified.

[Try the preview](https://github.com/SHRIVES93/button-buddy-95/releases/tag/v0.30.0) · [Read check results and limits](https://github.com/SHRIVES93/button-buddy-95/blob/v0.30.0/docs/decky.md#check-decky-from-the-desktop)

## Image alt text

The Button Buddy penguin inspects a desktop screen. The v0.30.0 card directs players to Troubleshoot and System checks, then Check Decky, and finally verification in Steam; the local check is read-only.

## Authoring and verification

- Card type: feature.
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
Use case: ads-marketing. Create one finished Button Buddy ’95 release infographic from the attached reference as the visual master. Preserve its portrait 4:5 layout, generous margins, crisp pixel art, near-black dotted background, cream pixel headings, readable sans-serif body, lime and cyan accents. Keep the recognizable friendly glasses-wearing penguin with orange beak, white socks, lime-green clogs, gray controller and neon pixel heart. Replace every placeholder; use only the exact supplied copy below. Do not invent screenshots, logos, feature claims, controller button highlights, compatibility badges, store approval marks, URLs or QR codes. Keep all text legible on a phone. Do not claim hardware testing, USB wake, CEC or Armada support. Footer links are in the accompanying caption, so render the supplied short caption-link wording, not an invented link. Card type: feature. Change the penguin scene to the penguin inspecting a desktop monitor with a magnifying glass and holding a small gray controller. Use neutral inspection symbols, not a large success checkmark implying the user's system passed.
Exact visible copy, arranged in the reference hierarchy:
Header: "Button Buddy ’95"
Header chip: "WHAT’S NEW"
Version: "v0.30.0"
Status chip: "Available in preview"
Headline: "CHECK DECKY FIRST"
Benefit: "See local Loader and plugin status from the desktop."
Row heading: "HOW TO USE IT"
Panel 01 title: "SYSTEM CHECKS"
Panel 01 detail: "Open Troubleshoot"
Panel 02 title: "CHECK DECKY"
Panel 02 detail: "Optional: Button Buddy in Steam"
Panel 03 title: "VERIFY IN STEAM"
Panel 03 detail: "Open the Decky tab and plugin"
Requirements heading: "BEFORE YOU PLAY"
Left label: "YOU’LL NEED"
Left detail: "Button Buddy host v0.30.0"
Right label: "GOOD TO KNOW"
Right detail: "Read-only check. Does not install or restart Decky."
Call to action: "TRY THE PREVIEW"
Beside call to action: "Guide linked in caption"
Tagline: "Less tinkering. More gaming."
No other text.
```
