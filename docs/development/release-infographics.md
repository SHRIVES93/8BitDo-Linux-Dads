# Release and feature infographics

Reuse accurate artwork whenever possible. Create a graphic only when it helps
a reader follow a guide or illustrates fully tested features in a published
stable release.

For announcements, verify the exact `stable-latest` target, build results,
human field evidence and feature acceptance against the
[release criteria](../releases.md) and [publishing guide](../publishing.md).
Use one overview per stable feature release. Add another card only when it
teaches something essential.

Skip artwork for previews, nightlies, candidates, experimental or planned
features, routine fixes, maintenance, version bumps and individual commits
or PRs. Leave stable artwork until after promotion. A documentation edit or
passing CI alone never requires a graphic.

## Start with the master

- Template ID: `button-buddy-release-v1`
- Reference PNG: `assets/releases/templates/release-feature-v1.png`
- [View the master](https://github.com/SHRIVES93/pudgypad/blob/main/assets/releases/templates/release-feature-v1.png)
- [Manifest example](https://github.com/SHRIVES93/pudgypad/blob/main/assets/releases/templates/manifest.example.json)
- [Copy and caption template](https://github.com/SHRIVES93/pudgypad/blob/main/assets/releases/templates/copy.template.md)

Preserve the template PNG and save finished graphics separately. The
[AI disclosure](../../README.md#ai-disclosure-and-a-note-from-a-tired-dad)
covers the template artwork.

Use the [icon](../../assets/8bitdo-linux-icon.png) and
[portraits](../../assets/mascot/dad.png) for Pudgy’s appearance. Keep his gray
cardigan fully unbuttoned with his plain white belly visible.

Keep his glasses, orange beak, white socks, lime-green clogs, and gray controller
recognizable. Only the PudgyPad wordmark carries a hanging pixel heart.
Use a near-black background, cream headline and lime/cyan accents. Change
the penguin's pose to explain the feature.
Keep **Less tinkering. More gaming.** as the tagline.
Prefer a portrait 4:5 composition, short pixel-font headings and a readable
body font. Keep all information legible on a phone.

## Choose a card

| Section | Feature card | Release overview |
| --- | --- | --- |
| Headline | Feature name or player benefit | Release name or theme |
| Supporting line | What this makes easier | What players can do |
| Version and status | Feature availability and tested build | Stable release and version |
| Penguin scene | Demonstrate the feature's purpose | Illustrate the release theme |
| Three-card row | Setup, action and result | Up to three release highlights |
| Before you play | Hardware, connection, setup, compatibility and limits | Setup, requirements and known limits |
| Footer | Try the feature | Get the release |

Use fewer panels when appropriate. Do not invent an extra step to fill a
box. A larger release can use additional images; do not shrink all its
details into one unreadable graphic. Put longer instructions and clickable
release/guide links in the Markdown caption.

## Prepare the copy

Fill this brief from the exact release documentation or tested revision:

```text
Card type: feature / release
Version:
Release status: preview / stable / unreleased
Feature status: available / experimental / planned
Headline: 2–6 words
Benefit: one short sentence
Penguin scene:
Row heading: How to use it / Release highlights
Panel 1 title and detail:
Panel 2 title and detail:
Panel 3 title and detail:
You'll need:
Good to know:
Call to action:
Release URL:
Guide URL:
Verified source: release tag or commit and relevant documentation
Plain-text caption:
Alt text:
```

For release announcements, use the accepted stable version and only
validated available features. For documentation graphics, identify the
actual version or source revision being explained and accurately describe
any experimental or unverified limitations. Do not generate separate
preview or planned-feature announcements. Do not invent a version, delivery
date or hardware-test result.

A pictured control is an instruction. Verify its label and highlight. Keep
controller connection, waking the PC, refreshing the display, switching the
TV input and opening Steam distinct. Check support claims against evidence
for the stated controller models and features.

## Generate the infographic

Supply the master PNG for layout and style, the current mascot reference
for his appearance, and the completed brief. Use the available
image-generation capability, or have a designer follow the same visual
system. A reusable prompt is:

> Create a PudgyPad release or feature infographic using the retained
> template PNG as the layout and style reference. Use the current mascot
> reference for his cozy heather-gray cardigan, fully unbuttoned from neck
> to hem with separate front panels, small dark buttons along the edge,
> pockets and ribbed trim. Leave his plain white belly unobstructed
> by the cardigan, with no fastened buttons or closed placket across it.
> Preserve his glasses,
> orange beak, white socks, lime-green clogs,
> and gray controller, with cream lettering, a dark pixel
> background and lime/cyan accents. Use a heart only as a charm hanging
> from the final d in the PudgyPad wordmark.
> Change the penguin's activity to illustrate the supplied feature. Use the
> completed brief as the only source of feature facts. Keep the headline,
> short benefit, version, availability label, panel row, requirements strip,
> call to action and tagline in the same visual hierarchy. For a feature,
> use “How to use it”; for a release, use “Release highlights”. Remove unused
> panels and reflow the layout. Render the supplied final copy exactly and
> replace every placeholder. Highlight controls only when verified. Use a
> portrait 4:5 canvas, crisp pixel artwork, large readable text, generous
> margins and restrained neon decoration. Do not add claims, screenshots,
> compatibility badges or QR codes that are absent from the brief. Return
> one finished flat infographic, not a mockup.

Inspect the finished PNG for wording, version, status, control labels,
hardware details, clipping, readability and mascot consistency. Keep a
plain-text equivalent and useful alt text. A URL printed inside an image
is not clickable.

## Commit graphics when needed

Documentation illustrations belong beside the relevant guide, with useful
alt text and a complete text equivalent. Prefer an existing screenshot or
illustration before generating a new image.

For a stable feature announcement, use `assets/releases/vX.Y.Z/`:

| File | Purpose |
| --- | --- |
| `manifest.json` | Version, template, new-feature list and card references |
| `release.png` / `release.md` | One consolidated overview and caption |
| `<feature-slug>.png` / `<feature-slug>.md` | Optional instructional card and caption |

Copy the example manifest and fill in `new_features` with tested features.
Include exactly one overview and at most one optional instructional card per
feature. Keep distinct filenames for each asset.

Submit artwork in a documentation PR after promotion. Use the full merged
documentation commit for image URLs. Keep the release tag, payloads and
checksums unchanged.

## Validate committed artwork

Run:

```bash
python3 tools/release_infographics.py check origin/main..HEAD
```

The required **Commit context / check** job validates existing version
manifests in the proposed Git tree. Missing manifests and version changes
do not trigger an artwork requirement. If a manifest is present, validate
its single overview, optional feature cards, declared feature slugs,
unique local PNG and Markdown paths, meaningful copy and useful alt text.
PNGs must be at least 256 pixels on each side; alt text must contain at
least four words and companion Markdown at least eight. Unchanged copies
of the blank master, invalid images, placeholders and untracked files
referenced by manifests are rejected.

Reviewers still check readability, whether artwork adds value, correct
controller labels and accuracy of hardware and availability claims.
Automated checks do not certify physical behavior or stable acceptance.

## Publish with the update

Verify the caption and feature status against the exact build. Link the
software release tag and relevant guide. Reuse reviewed artwork in docs
and social posts when it helps the reader. Keep published assets intact.

Image generation and publishing are deliberate release steps. The
repository does not call a paid image API or publish announcements in the
background.
