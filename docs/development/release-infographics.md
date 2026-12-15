# Release and feature infographics

Infographics are a selective communication tool, not a development
deliverable. Generate a new image only in these two situations:

- A user-facing documentation update genuinely needs a visual explanation
  that existing artwork or a screenshot cannot already provide.
- One or more fully tested user-facing features have reached an accepted,
  published stable release (the `stable-latest` channel points to its exact
  release). Verify the release criteria, required builds, human field
  evidence and feature-specific acceptance before announcing availability.

Prefer reusing an accurate image. Use one consolidated overview for a stable
feature release, even if it contains several features. Create additional
feature cards only when essential for understanding. Do not create
announcement graphics for previews, nightlies, candidates, experimental or
planned features, routine fixes, maintenance, version bumps, commits or PRs.
Do not stage future stable artwork while acceptance is pending. A stable
fix-only release needs no new graphic. Documentation-only edits do not
automatically need graphics.

The repository's stable channel is a deliberately promoted fixed release,
not every merge to `main`. CI cannot establish human hardware acceptance or
decide that a visual is useful. See [release criteria](../releases.md) and
[publishing](../publishing.md). Existing graphics and historical releases
remain intact.

## Start with the master

- Template ID: `button-buddy-release-v1`
- Reference PNG: `assets/releases/templates/release-feature-v1.png`
- [View the master](https://github.com/SHRIVES93/button-buddy-95/blob/main/assets/releases/templates/release-feature-v1.png)
- [Manifest example](https://github.com/SHRIVES93/button-buddy-95/blob/main/assets/releases/templates/manifest.example.json)
- [Copy and caption template](https://github.com/SHRIVES93/button-buddy-95/blob/main/assets/releases/templates/copy.template.md)

These authoring assets live in the source repository. The PNG is a retained
visual reference for an image generator or designer, not a layered design
file. Preserve the master and create separate finished graphics. The
original artwork was AI-generated, consistent with the project's
[AI disclosure](../../README.md#ai-disclosure-and-a-note-from-a-tired-dad).

Use the [current icon](../../assets/8bitdo-linux-icon.png) and
[portraits](../../assets/mascot/dad.png) for the penguin's appearance
alongside the retained layout master. His open gray cardigan takes
precedence over the clothing in older artwork. Keep it fully unbuttoned,
with separate front panels leaving his plain white belly visible.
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
| Supporting line | What this makes easier | What improves in the update |
| Version and status | First released version and actual availability | Release version and preview/stable status |
| Penguin scene | Demonstrate the feature's purpose | Illustrate the release theme |
| Three-card row | How to use it: setup, action, result | Release highlights: up to three improvements |
| Before you play | Hardware, connection, setup, compatibility and limits | Upgrade steps, migration and compatibility changes |
| Footer | Update call to action | Update call to action |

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
TV input and opening Steam distinct. Earlier artwork can contain outdated
instructions; use it for style only. Claims about supported controller
families require evidence for that actual scope.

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
> This overrides older clothing in the template. Preserve his glasses,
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

Copy the example manifest and replace its placeholders. List the fully
validated features being announced in `new_features`. Use exactly one
overview and at most one optional card per declared feature. An existing
manifest with legacy preview or per-feature graphics is still valid.
If an older candidate already has a manifest, preserve its historical
artwork and use distinct stable filenames if necessary. Update the active
manifest only for the new announcement; never move the original release tag.

Commit announcement art in a documentation PR after stable promotion. Pin
image URLs to the full merged documentation commit containing the image,
rather than to a release tag that predates the artwork. The release's
software tag, payloads and checksums must stay unchanged.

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
referenced by manifests are rejected. Historical releases do not need
backfilling.

Reviewers still check readability, whether artwork adds value, correct
controller labels and accuracy of hardware and availability claims.
Automated checks do not certify physical behavior or stable acceptance.

## Publish with the update

1. For a documentation illustration, review against the actual guide and
   reuse it wherever appropriate.
2. For a stable feature announcement, first verify that the exact tested
   release has been promoted and `stable-latest` selects it. Confirm the
   features being announced were fully validated. No preview or nightly
   announcement graphics are necessary.
3. Commit the consolidated card, caption, alt text and manifest through a
   documentation PR. After merging, use the exact artwork commit in image
   URLs, and link the fixed software release tag and relevant user guide.
4. Reuse the same reviewed graphic for documentation and social posts when
   applicable. Leave existing published release graphics and assets intact.

Image generation and publishing are deliberate release steps. The
repository does not call a paid image API or publish announcements in the
background.
