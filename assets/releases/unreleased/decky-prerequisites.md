# Check Decky at a glance — 0.29.0 development

**UNRELEASED SOURCE PREVIEW.** Optional Decky checks inside the app.

This card describes the source update that adds the optional checker. The
repository's existing base version is 0.29.0; this feature has not been
published as a new package release.

## Plain-text caption

1. **Open Dependencies.** Find **Optional: Steam Big Picture / Decky**.
2. **Review loader and plugin.** Read the local Loader service state and
   Button Buddy plugin-file status. The plugin version appears when valid
   package metadata is readable.
3. **Follow guides and check again.** Use **Decky install / recovery** or
   **Button Buddy plugin guide** if needed, then choose **Check Decky again**.

**You'll need:** A build of this source update. The optional report checks
local installation and service evidence; it does not require Decky to be
installed before the desktop application can be used.

**Good to know:** Decky stays optional. Service and file checks do not
confirm Steam loaded the plugin. Verify the Decky tab and Button Buddy panel
in Steam separately. The checker does not install software or restart
services, and its result does not change core package readiness.

Terminal equivalent: `button-buddy deps --check --with-decky`.
The same optional information is included in Troubleshoot and doctor.

[Read the Decky guide](https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/decky.md#check-decky-from-the-desktop)
· [Dependency-check instructions](https://github.com/SHRIVES93/button-buddy-95/blob/main/docs/dependencies.md#optional-steam-big-picture--decky)
· [Source repository](https://github.com/SHRIVES93/button-buddy-95)

No package-release URL is supplied because this is an unreleased source
preview, not a published release announcement.

## Alt text

Button Buddy ’95 source-preview infographic in cream, lime and cyan on a
dark pixel background. The penguin dad in glasses, white socks and lime clogs
holds a controller and examines a plug with a magnifying glass. Three cards
say to open Dependencies, review the loader and plugin, then follow the
guides and check again. The card is marked “0.29.0 development” and
“UNRELEASED SOURCE PREVIEW.” It says Decky stays optional and service and
file checks do not confirm Steam loaded the plugin.

## Verified source and scope

- Card type: feature.
- Template: `button-buddy-release-v1`.
- Retained reference: `assets/releases/templates/release-feature-v1.png`;
  kept unchanged.
- Release status: unreleased source preview.
- Feature status: implemented in this source update; not published as a
  package release.
- Base version: `VERSION` contains `0.29.0`.
- Behavior sources: `src/button_buddy/decky.py`,
  `src/button_buddy/dependencies.py`, `src/button_buddy/doctor.py`,
  `src/button_buddy/gui/dependency_panel.py`,
  `src/button_buddy/gui/__init__.py` and `docs/decky.md`.
- Implementation revision:
  [b0ea8be12e40600fe5dc45a25d31af80522a5cd8](https://github.com/SHRIVES93/button-buddy-95/commit/b0ea8be12e40600fe5dc45a25d31af80522a5cd8).
  The caption and image are a separate companion commit in the same feature change.
- Service detection and plugin files do not establish Steam UI readiness,
  plugin enablement, host compatibility or physical controller validation.
- No VERSION bump, release overview, release manifest or historical
  infographic backfill accompanies this source-only feature card.

## Generation

Created with the built-in `image_gen` tool and the retained PNG reference;
no API/CLI fallback was used. The exported image is
`assets/releases/unreleased/decky-prerequisites.png`.

### Final prompt

```text
Use case: infographic-diagram.
Asset type: one finished portrait 4:5 Button Buddy ’95 feature infographic for the source repository.
Primary request: Create the optional Decky prerequisite-check feature card using the attached retained template as the layout and style reference. This is a NEW feature card, and the reference is a visual reference only; preserve the original master.
Input image role: reference image for composition, visual hierarchy, palette, typography, pixel-art mascot identity, lighting and recurring brand elements.
Scene and subject: The cheerful black-and-white penguin dad with thick glasses, orange beak, white socks and lime-green clogs holds his gray game controller and examines a simple plug symbol with a magnifying glass. Preserve the neon pixel heart. This is a symbolic illustration, not a screenshot or a claim about a successful check.
Style: crisp polished pixel artwork, near-black subtly dotted background, cream headline, restrained lime-green and cyan outlines, accessible readable sans-serif body text. Keep the template's hierarchy: brand/status, large headline and mascot, three step cards, requirements/limits panel, call to action, tagline. Generous margins and phone-readable text.
Actual release status: unreleased source preview. Version label is the existing base version with the explicit word development; do not depict a published package release or say available in release. Make the full status line prominent and large, spanning the width if needed.

Render ONLY the following exact copy, with useful line wrapping:
Brand: "Button Buddy ’95"
Section label: "WHAT’S NEW"
Version: "0.29.0 development"
Status: "UNRELEASED SOURCE PREVIEW"
Headline: "Check Decky at a glance"
Benefit: "Optional Decky checks inside the app."
Row heading: "HOW TO USE IT"
Card 1 number: "01"
Card 1 title: "Open Dependencies"
Card 1 detail: "Find the optional Decky section."
Card 2 number: "02"
Card 2 title: "Review loader and plugin"
Card 2 detail: "See local status and plugin version."
Card 3 number: "03"
Card 3 title: "Follow guides and check again"
Card 3 detail: "Check Decky again"
Lower heading: "BEFORE YOU PLAY"
Left label: "YOU’LL NEED"
Left detail: "This source build"
Right label: "GOOD TO KNOW"
Right detail: "Decky stays optional."
Full-width limitation: "Service and file checks do not confirm Steam loaded the plugin."
Footer button: "READ THE GUIDE"
Footer supporting text: "Source preview"
Tagline: "Less tinkering. More gaming."

Constraints: retain the recognizable reference style and brand elements while changing the mascot activity for this feature. Use the stated final copy verbatim, remove every template placeholder. No download/release announcement or GET THE UPDATE label. No unsupported compatibility claim, checkmark that asserts readiness, invented screenshot, QR code, control highlights, extra logos, watermark, or obsolete production tagline. Return one finished flat infographic, not a product mockup.
```

